#!/usr/bin/env python3
"""
Prado OBD - application de bureau Windows (fenêtre native, sans navigateur).

Au démarrage, un écran propose :
  - Simulation (sans voiture)
  - Voiture : choix du port COM de l'adaptateur OBD-II, protocole optionnel

Lancement depuis les sources :
    python prado_obd_app.py
Version .exe : voir le README (section « Application Windows »).
Auteur : Tidiany Alassane Diagana
"""
import argparse
import os
import socket
import subprocess
import sys
import threading

from flask import jsonify, request
from werkzeug.serving import make_server

import prado_obd as core

APP_NAME = "Prado OBD"

# Mots qui signalent un port probablement relié à un adaptateur OBD
OBD_HINTS = ("obd", "elm", "vlinker", "vgate", "bluetooth", "ch340", "ch341",
             "ftdi", "usb-serial", "usb serial", "cp210", "pl2303", "silicon labs")


class State:
    """Moteur courant + état de la connexion, partagés avec le serveur interne."""

    def __init__(self):
        self.eng = None
        self.status = "idle"      # idle | connecting | ok | error
        self.msg = ""
        self.lock = threading.Lock()
        self.attempt = 0

    def stop(self):
        with self.lock:
            eng, self.eng = self.eng, None
        if eng:
            eng.stop()
        self.status, self.msg = "idle", ""


def list_ports():
    try:
        from serial.tools import list_ports as lp
    except ImportError:
        return []
    out = []
    for p in lp.comports():
        desc = p.description or ""
        txt = f"{p.device} {desc} {p.hwid or ''}".lower()
        out.append({"device": p.device, "description": desc,
                    "likely": any(h in txt for h in OBD_HINTS)})
    out.sort(key=lambda x: (not x["likely"], x["device"]))
    return out


def open_folder(path):
    os.makedirs(path, exist_ok=True)
    if sys.platform.startswith("win"):
        os.startfile(path)  # noqa: S606 (dossier local de l'appli)
    elif sys.platform == "darwin":
        subprocess.Popen(["open", path])
    else:
        subprocess.Popen(["xdg-open", path])


def build_app(state, interval):
    app = core.create_app(lambda: state.eng, desktop=True)

    @app.get("/api/ports")
    def ports():
        return jsonify(list_ports())

    @app.get("/api/status")
    def status():
        return jsonify({"status": state.status, "msg": state.msg})

    @app.post("/api/connect")
    def connect():
        cfg = request.json or {}
        state.stop()
        state.attempt += 1
        attempt = state.attempt

        if cfg.get("mode") == "sim":
            eng = core.Engine(core.SimSource(), interval)
            eng.start()
            state.eng, state.status, state.msg = eng, "ok", "Simulation"
            return jsonify({"status": "ok"})

        port = (cfg.get("port") or "").strip() or None
        protocol = (cfg.get("protocol") or "").strip() or None
        baud = int(cfg["baud"]) if str(cfg.get("baud") or "").isdigit() else None
        state.status = "connecting"
        state.msg = f"Connexion à {port or 'l’adaptateur (détection automatique)'}…"

        def work():
            try:
                src = core.ObdSource(port, baud, protocol)
            except Exception as e:  # port occupé, pilote absent…
                if attempt == state.attempt:
                    state.status, state.msg = "error", f"Impossible d’ouvrir le port : {e}"
                return
            if attempt != state.attempt:          # l'utilisateur a annulé entre-temps
                try:
                    src.conn.close()
                except Exception:
                    pass
                return
            if not src.connected():
                st = ""
                try:
                    st = str(src.conn.status())
                    src.conn.close()
                except Exception:
                    pass
                state.status = "error"
                if "ELM" in st or "OBD" in st:
                    state.msg = ("L’adaptateur répond, mais pas la voiture. Mets le contact (ou démarre "
                                 "le moteur), puis réessaie. Si ça ne passe toujours pas, force le "
                                 "protocole dans les options avancées : 3 ou 5 pour les Prado anciennes.")
                else:
                    state.msg = (f"Aucun adaptateur trouvé{' sur ' + port if port else ''}. Vérifie qu’il "
                                 "est bien branché (USB) ou appairé dans Windows (Bluetooth), choisis "
                                 "le bon port COM, ou essaie la vitesse 38400 dans les options avancées.")
                return
            eng = core.Engine(src, interval)
            eng.start()
            state.eng = eng
            state.status = "ok"
            state.msg = f"Connecté ({src.conn.protocol_name()}) – {len(src.supported())} paramètres"

        threading.Thread(target=work, daemon=True).start()
        return jsonify({"status": "connecting"})

    @app.post("/api/disconnect")
    def disconnect():
        state.attempt += 1
        state.stop()
        return jsonify({"ok": True})

    @app.post("/api/open-logs")
    def open_logs():
        try:
            open_folder(core.LOG_DIR)
            return jsonify({"ok": True, "dir": core.LOG_DIR})
        except Exception as e:
            return jsonify({"ok": False, "dir": core.LOG_DIR, "msg": str(e)})

    return app


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def main():
    p = argparse.ArgumentParser(description="Prado OBD - application de bureau")
    p.add_argument("--sim", action="store_true", help="démarrer directement en simulation")
    p.add_argument("--interval", type=float, default=0.5)
    p.add_argument("--port", type=int, default=0, help="port du serveur interne (0 = libre)")
    p.add_argument("--no-window", action="store_true", help="serveur seul (tests)")
    a = p.parse_args()

    state = State()
    if a.sim:
        eng = core.Engine(core.SimSource(), a.interval)
        eng.start()
        state.eng, state.status = eng, "ok"

    port = a.port or free_port()
    server = make_server("127.0.0.1", port, build_app(state, a.interval), threaded=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{port}/"

    if a.no_window:
        print(f"Serveur interne : {url}  (Ctrl+C pour quitter)")
        try:
            threading.Event().wait()
        except KeyboardInterrupt:
            pass
    else:
        try:
            import webview
        except ImportError:
            import webbrowser
            print("pywebview absent : ouverture dans le navigateur à la place.")
            webbrowser.open(url)
            threading.Event().wait()
            return
        webview.create_window(APP_NAME, url, width=1320, height=880, min_size=(900, 620),
                              background_color="#0e1116", text_select=True)
        webview.start()   # bloque jusqu'à la fermeture de la fenêtre

    state.stop()
    server.shutdown()


if __name__ == "__main__":
    main()
