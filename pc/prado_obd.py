#!/usr/bin/env python3
"""
Prado OBD - lecture des données moteur en temps réel (OBD-II / ELM327)
Toyota Land Cruiser Prado 2008 4.0 essence (1GR-FE, V6, 2 bancs)

Lancement :
    python prado_obd.py --sim                # mode simulation (sans voiture)
    python prado_obd.py                      # détection automatique de l'adaptateur
    python prado_obd.py --port COM5          # port précis (Windows)
Puis ouvrir http://localhost:5000 dans le navigateur.
"""
import argparse
import csv
import json
import math
import os
import random
import sys
import threading
import time
from datetime import datetime

from flask import Flask, Response, jsonify, request, send_from_directory

# ---------------------------------------------------------------------------
# Paramètres lus en continu : (clé, commande python-OBD, libellé, unité)
# ---------------------------------------------------------------------------
PARAMS = [
    ("rpm",        "RPM",               "Régime moteur",           "tr/min"),
    ("speed",      "SPEED",             "Vitesse",                 "km/h"),
    ("coolant",    "COOLANT_TEMP",      "Température liquide",     "°C"),
    ("load",       "ENGINE_LOAD",       "Charge moteur",           "%"),
    ("throttle",   "THROTTLE_POS",      "Papillon",                "%"),
    ("intake",     "INTAKE_TEMP",       "Température admission",   "°C"),
    ("maf",        "MAF",               "Débit d'air (MAF)",       "g/s"),
    ("timing",     "TIMING_ADVANCE",    "Avance allumage",         "°"),
    ("stft1",      "SHORT_FUEL_TRIM_1", "Correction courte B1",    "%"),
    ("ltft1",      "LONG_FUEL_TRIM_1",  "Correction longue B1",    "%"),
    ("stft2",      "SHORT_FUEL_TRIM_2", "Correction courte B2",    "%"),
    ("ltft2",      "LONG_FUEL_TRIM_2",  "Correction longue B2",    "%"),
    ("o2_b1s1",    "O2_B1S1",           "Sonde O2 B1S1",           "V"),
    ("o2_b1s2",    "O2_B1S2",           "Sonde O2 B1S2 (aval)",    "V"),
    ("o2_b2s1",    "O2_B2S1",           "Sonde O2 B2S1",           "V"),
    ("o2_b2s2",    "O2_B2S2",           "Sonde O2 B2S2 (aval)",    "V"),
] + [
    (f"af_s{i}", f"O2_S{i}_WR_CURRENT", f"Sonde A/F n°{i} (courant)", "mA") for i in range(1, 9)
] + [
    ("voltage",    "ELM_VOLTAGE",       "Tension batterie",        "V"),
    ("runtime",    "RUN_TIME",          "Temps depuis démarrage",  "s"),
]
META = {k: {"label": l, "unit": u} for k, _, l, u in PARAMS}

# Données figées (mode 02, trame 00) : clé -> (PID, décodage des octets de données)
FREEZE_PIDS = {
    "rpm":      (0x0C, lambda b: (b[0] * 256 + b[1]) / 4),
    "speed":    (0x0D, lambda b: b[0]),
    "coolant":  (0x05, lambda b: b[0] - 40),
    "load":     (0x04, lambda b: b[0] * 100 / 255),
    "throttle": (0x11, lambda b: b[0] * 100 / 255),
    "maf":      (0x10, lambda b: (b[0] * 256 + b[1]) / 100),
    "intake":   (0x0F, lambda b: b[0] - 40),
    "timing":   (0x0E, lambda b: b[0] / 2 - 64),
    "stft1":    (0x06, lambda b: (b[0] - 128) * 100 / 128),
    "ltft1":    (0x07, lambda b: (b[0] - 128) * 100 / 128),
    "stft2":    (0x08, lambda b: (b[0] - 128) * 100 / 128),
    "ltft2":    (0x09, lambda b: (b[0] - 128) * 100 / 128),
}


def decode_dtc(b0, b1):
    return "PCBU"[b0 >> 6] + str((b0 >> 4) & 3) + f"{b0 & 0xF:X}{b1:02X}"


# Dossier des fichiers de l'appli (dans le .exe, PyInstaller les extrait dans sys._MEIPASS)
BASE_DIR = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
if getattr(sys, "frozen", False):
    # Application installée : trajets dans Documents\Prado OBD\trajets
    LOG_DIR = os.path.join(os.path.expanduser("~"), "Documents", "Prado OBD", "trajets")
else:
    LOG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs")


# ---------------------------------------------------------------------------
# Analyse simple : transforme les valeurs en alertes lisibles
# ---------------------------------------------------------------------------
def analyse(v):
    alerts = []

    def add(level, msg):
        alerts.append({"level": level, "msg": msg})

    rpm = v.get("rpm")
    running = rpm is not None and rpm > 300
    c = v.get("coolant")
    if c is not None:
        if c >= 105:
            add("danger", f"Surchauffe : {c:.0f} °C. Arrête-toi et laisse refroidir (n'ouvre pas le radiateur à chaud).")
        elif c >= 100:
            add("warn", f"Température élevée : {c:.0f} °C (normal ≈ 85–95 °C).")
        elif running and c < 70 and (v.get("runtime") or 0) > 900:
            add("warn", f"Moteur froid après 15 min ({c:.0f} °C) : thermostat resté ouvert ?")

    volt = v.get("voltage")
    if volt is not None:
        if running and volt < 13.2:
            add("warn", f"Charge faible : {volt:.1f} V moteur tournant (attendu 13,5–14,7 V). Vérifier alternateur/courroie.")
        elif running and volt > 15.0:
            add("danger", f"Surtension : {volt:.1f} V. Régulateur d'alternateur suspect.")
        elif not running and volt < 12.2:
            add("warn", f"Batterie faible : {volt:.1f} V moteur arrêté.")

    for b in ("1", "2"):
        st, lt = v.get("stft" + b), v.get("ltft" + b)
        if st is None or lt is None:
            continue
        tot = st + lt
        if tot > 15:
            add("warn", f"Banc {b} trop pauvre (correction totale +{tot:.0f} %) : prise d'air, MAF encrassé, pression d'essence faible ou injecteurs.")
        elif tot < -15:
            add("warn", f"Banc {b} trop riche (correction totale {tot:.0f} %) : injecteur qui fuit, sonde ou pression d'essence trop haute.")
    l1, l2 = v.get("ltft1"), v.get("ltft2")
    if l1 is not None and l2 is not None and abs(l1 - l2) > 10:
        add("info", f"Écart entre bancs ({l1:+.0f} % / {l2:+.0f} %) : le problème est probablement d'un seul côté du V6 (prise d'air ou injecteur de ce banc).")

    maf = v.get("maf")
    if running and maf is not None and rpm is not None and 600 < rpm < 900 and (v.get("throttle") or 0) < 20:
        if maf < 2.5:
            add("info", f"MAF au ralenti bas ({maf:.1f} g/s, ≈ 3–5 g/s attendu sur un 4.0) : capteur MAF à nettoyer ?")

    if running and rpm is not None and rpm < 500:
        add("warn", "Ralenti très bas / instable.")
    return alerts


# ---------------------------------------------------------------------------
# Source de données : simulation
# ---------------------------------------------------------------------------
class SimSource:
    name = "Simulation"

    def __init__(self):
        self.t0 = time.time()
        self.dtcs = [("P0171", "System Too Lean (Bank 1)"),
                     ("P0300", "Random/Multiple Cylinder Misfire Detected")]
        self.pending = [("P0174", "System Too Lean (Bank 2)")]
        self.target = None  # "idle" | "2500" | None, piloté par le test guidé

    def connected(self):
        return True

    def supported(self):
        return [k for k, *_ in PARAMS if not k.startswith("af_") or k in ("af_s1", "af_s5")]

    def read(self):
        t = time.time() - self.t0
        drive = (math.sin(t / 20) + 1) / 2            # 0..1 : phases d'accélération
        rpm = 700 + drive * 2600 + random.uniform(-40, 40)
        speed = max(0, drive * 110 + random.uniform(-2, 2))
        throttle, maf = 12 + drive * 50, 3.8 + drive * 60
        if self.target:
            rpm = (720 if self.target == "idle" else 2500) + random.uniform(-25, 25)
            speed, throttle, maf = 0, (16 if self.target == "idle" else 22), 3.8 + (rpm - 700) * 0.004
        coolant = max(80, min(92, 30 + t * 0.6)) + random.uniform(-0.5, 0.5)
        lean1 = max(3, 16 - (rpm - 700) / 150)  # prise d'air simulée sur le banc 1
        o2 = lambda: round(0.45 + 0.4 * math.sin(t * 3 + random.random()), 2)
        return {
            "rpm": round(rpm), "speed": round(speed), "coolant": round(coolant, 1),
            "load": round(20 + drive * 55, 1), "throttle": round(throttle, 1),
            "intake": round(38 + random.uniform(-1, 1), 1), "maf": round(maf, 1),
            "timing": round(12 + drive * 18, 1),
            "stft1": round(random.uniform(-2, 3), 1), "ltft1": round(lean1, 1),
            "stft2": round(random.uniform(-3, 3), 1), "ltft2": round(1 + random.uniform(-1, 1), 1),
            "o2_b1s1": o2(), "o2_b1s2": round(0.7 + random.uniform(-0.03, 0.03), 2),
            "o2_b2s1": o2(), "o2_b2s2": round(0.7 + random.uniform(-0.03, 0.03), 2),
            "af_s1": round(random.uniform(-0.05, 0.05), 3), "af_s5": round(random.uniform(-0.05, 0.05), 3),
            "voltage": round(14.1 + random.uniform(-0.1, 0.1), 2), "runtime": int(t),
        }

    def get_dtc(self):
        return list(self.dtcs)

    def get_pending(self):
        return list(self.pending)

    def get_freeze(self):
        if not self.dtcs:
            return None
        return {"dtc": "P0171", "values": {"rpm": 2450, "speed": 64, "coolant": 87, "load": 42.0,
                "throttle": 18.0, "maf": 14.5, "intake": 38, "timing": 24.0,
                "stft1": 3.9, "ltft1": 18.0, "stft2": 0.0, "ltft2": 2.3}}

    def clear_dtc(self):
        self.dtcs, self.pending = [], []
        return True

    def info(self):
        return {"protocol": "Simulation", "port": "-", "vin": "SIMULATION"}


# ---------------------------------------------------------------------------
# Source de données : vraie voiture via ELM327 (python-OBD)
# ---------------------------------------------------------------------------
class ObdSource:
    name = "OBD-II"

    def __init__(self, port=None, baud=None, protocol=None):
        import obd
        self.obd = obd
        self.port, self.baud, self.protocol = port, baud, protocol
        self.conn = None
        self.cmds = {}
        self.connect()

    def connect(self):
        obd = self.obd
        self.conn = obd.OBD(portstr=self.port, baudrate=self.baud, protocol=self.protocol,
                            fast=False, timeout=1.0)
        self.cmds = {}
        if not self.conn.is_connected():
            return
        for key, cname, *_ in PARAMS:
            cmd = getattr(obd.commands, cname, None)
            if cmd is None:
                continue
            if cname == "ELM_VOLTAGE" or self.conn.supports(cmd):
                self.cmds[key] = cmd

    def connected(self):
        return self.conn is not None and self.conn.is_connected()

    def supported(self):
        return list(self.cmds.keys())

    @staticmethod
    def _num(val):
        if val is None:
            return None
        if hasattr(val, "magnitude"):
            val = val.magnitude
        try:
            return round(float(val), 3)
        except (TypeError, ValueError):
            return None

    def read(self):
        out = {}
        for key, cmd in self.cmds.items():
            r = self.conn.query(cmd)
            if not r.is_null():
                out[key] = self._num(r.value)
        return out

    def get_dtc(self):
        r = self.conn.query(self.obd.commands.GET_DTC)
        return [] if r.is_null() else [(c, d) for c, d in r.value]

    def get_pending(self):
        r = self.conn.query(self.obd.commands.GET_CURRENT_DTC)
        return [] if r.is_null() else [(c, d) for c, d in r.value]

    def _raw(self, cmd_hex):
        """Envoie une commande OBD brute, renvoie les octets de données (sans l'en-tête mode/PID)."""
        from obd import OBDCommand
        n = len(cmd_hex) // 2
        c = OBDCommand("RAW_" + cmd_hex, "raw", cmd_hex.encode(), 0,
                       lambda msgs: bytes(msgs[0].data[n:]) if msgs and msgs[0].data else None)
        r = self.conn.query(c, force=True)
        return None if r.is_null() else r.value

    def get_freeze(self):
        """Données figées au moment du défaut (mode 02, trame 00)."""
        b = self._raw("020200")
        if not b or len(b) < 2 or (b[0] == 0 and b[1] == 0):
            return None
        values = {}
        for key, (pid, fn) in FREEZE_PIDS.items():
            try:
                d = self._raw(f"02{pid:02X}00")
                if d:
                    values[key] = round(float(fn(d)), 2)
            except Exception:
                pass
        return {"dtc": decode_dtc(b[0], b[1]), "values": values}

    def clear_dtc(self):
        self.conn.query(self.obd.commands.CLEAR_DTC)
        return True

    def info(self):
        vin = None
        try:
            r = self.conn.query(self.obd.commands.VIN)
            if not r.is_null():
                vin = r.value.decode() if isinstance(r.value, (bytes, bytearray)) else str(r.value)
        except Exception:
            pass
        return {"protocol": self.conn.protocol_name(), "port": self.conn.port_name(), "vin": vin}


# ---------------------------------------------------------------------------
# Boucle de lecture + enregistrement CSV
# ---------------------------------------------------------------------------
class Engine:
    def __init__(self, source, interval):
        self.src = source
        self.interval = interval
        self.lock = threading.Lock()
        self.latest = {}
        self.alerts = []
        self.ts = None
        self.rate = 0.0
        self.logging = False
        self.log_file = None
        self._writer = None
        self._fh = None
        self.error = None
        self.running = True

    def stop(self):
        self.running = False
        if self.logging:
            self.stop_log()
        conn = getattr(self.src, "conn", None)
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass

    def start(self):
        threading.Thread(target=self._loop, daemon=True).start()

    def _loop(self):
        while self.running:
            t0 = time.time()
            try:
                with self.lock:
                    if not self.src.connected():
                        self.error = "Adaptateur non connecté"
                        time.sleep(2)
                        if self.running and hasattr(self.src, "connect"):
                            self.src.connect()
                        continue
                    vals = self.src.read()
                self.error = None
                self.latest, self.alerts = vals, analyse(vals)
                self.ts = datetime.now().isoformat(timespec="seconds")
                if self.logging and self._writer:
                    self._writer.writerow({"time": self.ts, **vals})
                    self._fh.flush()
            except Exception as e:  # on garde la boucle en vie
                self.error = f"Erreur de lecture : {e}"
            dt = time.time() - t0
            self.rate = round(1 / max(dt, self.interval), 1)
            time.sleep(max(0, self.interval - dt))

    def start_log(self):
        os.makedirs(LOG_DIR, exist_ok=True)
        name = datetime.now().strftime("trajet_%Y-%m-%d_%H-%M-%S.csv")
        self.log_file = os.path.join(LOG_DIR, name)
        self._fh = open(self.log_file, "w", newline="", encoding="utf-8")
        self._writer = csv.DictWriter(self._fh, fieldnames=["time"] + [k for k, *_ in PARAMS],
                                      extrasaction="ignore")
        self._writer.writeheader()
        self.logging = True
        return name

    def stop_log(self):
        self.logging = False
        if self._fh:
            self._fh.close()
        self._fh = self._writer = None
        return os.path.basename(self.log_file) if self.log_file else None


# ---------------------------------------------------------------------------
# Serveur web
# ---------------------------------------------------------------------------
def create_app(engine, desktop=False):
    """engine : un Engine, ou une fonction qui renvoie l'Engine courant (appli bureau)."""
    E = engine if callable(engine) else (lambda: engine)
    app = Flask(__name__, static_folder=os.path.join(BASE_DIR, "static"))
    app.config["DESKTOP"] = desktop

    @app.before_request
    def need_engine():
        # Appli bureau : pas encore connecté -> les API de données renvoient une erreur claire
        if request.path.startswith("/api/") and E() is None and request.endpoint in {
                "meta", "stream", "dtc", "sim_target", "dtc_clear", "log_start", "log_stop"}:
            return jsonify({"ok": False, "msg": "Pas connecté"}), 409

    @app.get("/")
    def index():
        if E() is None:
            return send_from_directory(app.static_folder, "start.html")
        return send_from_directory(app.static_folder, "index.html")

    @app.get("/api/meta")
    def meta():
        engine = E()
        with engine.lock:
            info = engine.src.info() if engine.src.connected() else {}
        return jsonify({"params": META, "supported": engine.src.supported(),
                        "source": engine.src.name, "info": info, "desktop": desktop})

    @app.get("/api/stream")
    def stream():
        engine = E()

        def gen():
            while engine.running:
                payload = {"ts": engine.ts, "values": engine.latest, "alerts": engine.alerts,
                           "rate": engine.rate, "logging": engine.logging, "error": engine.error}
                yield f"data: {json.dumps(payload)}\n\n"
                time.sleep(engine.interval)
        return Response(gen(), mimetype="text/event-stream",
                        headers={"Cache-Control": "no-cache"})

    @app.get("/api/dtc")
    def dtc():
        engine = E()
        with engine.lock:
            conf = engine.src.get_dtc()
            pend = [x for x in engine.src.get_pending() if x[0] not in {c for c, _ in conf}]
            try:
                freeze = engine.src.get_freeze()
            except Exception:
                freeze = None
        return jsonify({"confirmed": [c for c, _ in conf], "pending": [c for c, _ in pend],
                        "freeze": freeze})

    @app.post("/api/sim/target")
    def sim_target():
        engine = E()
        if hasattr(engine.src, "target"):
            engine.src.target = (request.json or {}).get("target")
        return jsonify({"ok": True})

    @app.post("/api/dtc/clear")
    def dtc_clear():
        engine = E()
        if request.json is None or request.json.get("confirm") is not True:
            return jsonify({"ok": False, "msg": "Confirmation requise"}), 400
        with engine.lock:
            ok = engine.src.clear_dtc()
        return jsonify({"ok": bool(ok)})

    @app.post("/api/log/start")
    def log_start():
        return jsonify({"file": E().start_log()})

    @app.post("/api/log/stop")
    def log_stop():
        return jsonify({"file": E().stop_log(), "dir": LOG_DIR})

    return app


def main():
    p = argparse.ArgumentParser(description="Prado OBD - tableau de bord moteur en temps réel")
    p.add_argument("--sim", action="store_true", help="mode simulation, sans voiture")
    p.add_argument("--port", help="port de l'adaptateur (ex. COM5 ou /dev/ttyUSB0)")
    p.add_argument("--baud", type=int, help="vitesse série (ex. 38400)")
    p.add_argument("--protocol", help="forcer le protocole OBD (ex. 3 = ISO 9141, 5 = KWP rapide)")
    p.add_argument("--interval", type=float, default=0.5, help="secondes entre deux lectures")
    p.add_argument("--web-port", type=int, default=5000)
    p.add_argument("--host", default="127.0.0.1", help="0.0.0.0 pour ouvrir le tableau de bord depuis l'iPhone (même Wi-Fi)")
    a = p.parse_args()

    if a.sim:
        src = SimSource()
    else:
        print("Connexion à l'adaptateur OBD-II... (contact mis, moteur de préférence en marche)")
        src = ObdSource(a.port, a.baud, a.protocol)
        if not src.connected():
            print("⚠ Pas de connexion. Vérifie le port (--port), le contact, et l'appairage Bluetooth.")
        else:
            print(f"✓ Connecté ({src.conn.protocol_name()}) - {len(src.supported())} paramètres disponibles")

    eng = Engine(src, a.interval)
    eng.start()
    print(f"Ouvre http://localhost:{a.web_port} dans ton navigateur (Ctrl+C pour quitter)")
    create_app(eng).run(host=a.host, port=a.web_port, threaded=True)


if __name__ == "__main__":
    main()
