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


def error_file():
    d = os.path.join(os.path.expanduser("~"), "Documents", "Prado OBD")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, "erreur.txt")


def fatal(title):
    """Affiche l'erreur dans une boîte de dialogue Windows et l'écrit dans Documents\\Prado OBD\\erreur.txt."""
    import traceback
    detail = traceback.format_exc()
    path = ""
    try:
        path = error_file()
        with open(path, "w", encoding="utf-8") as f:
            f.write(title + "\n\n" + detail)
    except Exception:
        pass
    msg = (f"{title}\n\nCause probable : le composant Microsoft Edge WebView2 manque ou est cassé. "
           "Installe-le depuis https://go.microsoft.com/fwlink/p/?LinkId=2124703 puis relance l’appli."
           f"\n\nDétails enregistrés dans :\n{path}")
    if sys.platform.startswith("win"):
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, msg, APP_NAME, 0x10)
    else:
        print(msg + "\n" + detail)


def selftest(out):
    """Vérifie, sans ouvrir de fenêtre, que tout ce qu'il faut est dans le .exe."""
    import json
    res = {}
    try:
        import webview  # noqa: F401
        res["webview"] = "ok"
        if sys.platform.startswith("win"):
            from webview.platforms import winforms  # noqa: F401  (charge pythonnet + WebView2)
            res["winforms"] = "ok"
    except Exception as e:
        import traceback
        res["error"] = f"{type(e).__name__}: {e}"
        res["trace"] = traceback.format_exc()
    res["static"] = os.path.exists(os.path.join(core.BASE_DIR, "static", "start.html"))
    with open(out, "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1)


def main():
    p = argparse.ArgumentParser(description="Prado OBD - application de bureau")
    p.add_argument("--sim", action="store_true", help="démarrer directement en simulation")
    p.add_argument("--interval", type=float, default=0.5)
    p.add_argument("--port", type=int, default=0, help="port du serveur interne (0 = libre)")
    p.add_argument("--no-window", action="store_true", help="serveur seul (tests)")
    p.add_argument("--selftest", metavar="FICHIER", help="vérification du .exe (sans fenêtre)")
    a = p.parse_args()
    if a.selftest:
        selftest(a.selftest)
        return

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
            webview.create_window(APP_NAME, url, width=1320, height=880, min_size=(900, 620),
                                  background_color="#0e1116", text_select=True)
            webview.start(gui="edgechromium" if sys.platform.startswith("win") else None)
        except Exception:
            fatal("La fenêtre de l’application n’a pas pu s’ouvrir.")
    state.stop()
    server.shutdown()


if __name__ == "__main__":
    main()
