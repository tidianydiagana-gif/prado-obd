#!/usr/bin/env python3
"""
Prado OBD - lecture des données moteur en temps réel (OBD-II / ELM327)
Toyota Land Cruiser Prado 2008 3.0 D-4D diesel (1KD-FTV, 4 cylindres, common rail, turbo)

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
    ("rpm",       "RPM",                       "Régime moteur",             "tr/min"),
    ("speed",     "SPEED",                     "Vitesse",                   "km/h"),
    ("coolant",   "COOLANT_TEMP",              "Température liquide",       "°C"),
    ("load",      "ENGINE_LOAD",               "Charge moteur",             "%"),
    ("pedal",     "ACCELERATOR_POS_D",         "Pédale d'accélérateur",     "%"),
    ("throttle",  "THROTTLE_POS",              "Volet d'admission",         "%"),
    ("intake",    "INTAKE_TEMP",               "Température admission",     "°C"),
    ("maf",       "MAF",                       "Débit d'air (MAF)",         "g/s"),
    ("map",       "INTAKE_PRESSURE",           "Pression admission (abs.)", "kPa"),
    ("baro",      "BAROMETRIC_PRESSURE",       "Pression atmosphérique",    "kPa"),
    ("rail",      "FUEL_RAIL_PRESSURE_DIRECT", "Pression de rampe",         "MPa"),
    ("egr_cmd",   "COMMANDED_EGR",             "EGR commandée",             "%"),
    ("egr_err",   "EGR_ERROR",                 "Écart EGR (réel − consigne)", "%"),
    ("fuel_rate", "FUEL_RATE",                 "Consommation instantanée",  "L/h"),
    ("inj_timing","FUEL_INJECT_TIMING",        "Avance à l'injection",      "°"),
    ("oil",       "OIL_TEMP",                  "Température huile",         "°C"),
    ("voltage",   "ELM_VOLTAGE",               "Tension batterie",          "V"),
    ("runtime",   "RUN_TIME",                  "Temps depuis démarrage",    "s"),
]
# Valeurs calculées à partir des autres
DERIVED = [("boost", "Pression turbo", "bar")]
# Conversions d'unité après lecture (python-OBD donne la rampe en kPa)
SCALE = {"rail": 0.001}
META = {k: {"label": l, "unit": u} for k, _, l, u in PARAMS}
META.update({k: {"label": l, "unit": u} for k, l, u in DERIVED})
ALL_KEYS = [k for k, *_ in PARAMS] + [k for k, *_ in DERIVED]


def add_derived(v):
    """Pression turbo (bar relatif) = pression admission − pression atmosphérique."""
    if v.get("map") is not None:
        v["boost"] = round(max(0.0, (v["map"] - (v.get("baro") or 101.3)) / 100), 2)
    return v

# Données figées (mode 02, trame 00) : clé -> (PID, décodage des octets de données)
FREEZE_PIDS = {
    "rpm":      (0x0C, lambda b: (b[0] * 256 + b[1]) / 4),
    "speed":    (0x0D, lambda b: b[0]),
    "coolant":  (0x05, lambda b: b[0] - 40),
    "load":     (0x04, lambda b: b[0] * 100 / 255),
    "maf":      (0x10, lambda b: (b[0] * 256 + b[1]) / 100),
    "intake":   (0x0F, lambda b: b[0] - 40),
    "map":      (0x0B, lambda b: b[0]),
    "baro":     (0x33, lambda b: b[0]),
    "rail":     (0x23, lambda b: (b[0] * 256 + b[1]) * 10 / 1000),
    "egr_cmd":  (0x2C, lambda b: b[0] * 100 / 255),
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
    load = v.get("load") or 0
    c = v.get("coolant")
    if c is not None:
        if c >= 105:
            add("danger", f"Surchauffe : {c:.0f} °C. Arrête-toi et laisse refroidir (n'ouvre pas le radiateur à chaud).")
        elif c >= 100:
            add("warn", f"Température élevée : {c:.0f} °C (normal ≈ 80–95 °C).")
        elif running and c < 65 and (v.get("runtime") or 0) > 1200:
            add("warn", f"Moteur froid après 20 min ({c:.0f} °C) : thermostat resté ouvert ?")

    volt = v.get("voltage")
    if volt is not None:
        if running and volt < 13.2:
            add("warn", f"Charge faible : {volt:.1f} V moteur tournant (attendu 13,5–14,7 V). Vérifier alternateur/courroie.")
        elif running and volt > 15.0:
            add("danger", f"Surtension : {volt:.1f} V. Régulateur d'alternateur suspect.")
        elif not running and volt < 12.2:
            add("warn", f"Batterie faible : {volt:.1f} V moteur arrêté (un diesel demande une batterie en bon état).")

    boost = v.get("boost")
    if running and boost is not None:
        if boost > 1.6:
            add("danger", f"Surpression turbo : {boost:.2f} bar. Actionneur du turbo (VNT) bloqué ? Lève le pied.")
        elif load > 80 and rpm > 2200 and boost < 0.5:
            add("warn", f"Turbo faible en pleine charge : {boost:.2f} bar (≈ 0,8–1,2 bar attendu). "
                        "Durite de turbo ou d'intercooler fendue, ailettes du turbo grippées, EGR restée ouverte.")

    rail = v.get("rail")
    if running and rail is not None:
        if rpm < 1000 and load < 40 and rail < 22:
            add("warn", f"Pression de rampe basse au ralenti : {rail:.0f} MPa (≈ 25–45 attendu). "
                        "Filtre à gasoil, air dans le circuit, vanne SCV de la pompe, ou injecteur qui fuit.")
        elif load > 70 and rpm > 2000 and rail < 70:
            add("warn", f"Pression de rampe basse en charge : {rail:.0f} MPa. Filtre à gasoil colmaté ou pompe HP / SCV.")

    egr = v.get("egr_err")
    if running and egr is not None and abs(egr) > 25:
        add("warn", f"La vanne EGR ne suit pas la consigne (écart {egr:+.0f} %) : vanne EGR encrassée ou collée, "
                    "très fréquent sur 1KD-FTV.")

    intake = v.get("intake")
    if running and intake is not None and intake > 65 and load > 60:
        add("info", f"Air d'admission chaud en charge ({intake:.0f} °C) : intercooler encrassé (radiateur sur le capot) ?")

    if running and rpm is not None and rpm < 550:
        add("warn", "Ralenti très bas / instable (normal ≈ 700–800 tr/min).")
    if running and 0 < len(v) <= 5:
        add("info", "Le calculateur donne peu de données en OBD générique. Pour l'injection et le turbo en détail, "
                    "il faut un outil compatible Toyota (Techstream).")
    return alerts


# ---------------------------------------------------------------------------
# Source de données : simulation
# ---------------------------------------------------------------------------
class SimSource:
    """Prado 1KD-FTV simulée avec deux défauts : vanne EGR encrassée et fuite sur une durite de turbo."""
    name = "Simulation"

    def __init__(self):
        self.t0 = time.time()
        self.dtcs = [("P0299", "Turbocharger Underboost"),
                     ("P0401", "EGR Flow Insufficient Detected")]
        self.pending = [("P0101", "Mass Air Flow Circuit Range/Performance")]
        self.target = None  # "idle" | "2500" | None, piloté par le test guidé

    def connected(self):
        return True

    def supported(self):
        return [k for k in ALL_KEYS if k not in ("oil", "inj_timing")]

    def read(self):
        t = time.time() - self.t0
        drive = (math.sin(t / 20) + 1) / 2            # 0..1 : phases d'accélération
        r = random.uniform
        rpm = 740 + drive * 2400 + r(-20, 20)
        speed = max(0, drive * 110 + r(-2, 2))
        pedal = drive * 85
        if self.target:
            rpm = (740 if self.target == "idle" else 2500) + r(-10, 10)
            speed, pedal = 0, (0 if self.target == "idle" else 22)
        load = 18 + (pedal / 85) * 72 if not self.target else (18 if self.target == "idle" else 30)
        coolant = max(78, min(88, 30 + t * 0.6)) + r(-0.5, 0.5)
        x = (rpm - 740) / 2400                         # 0 au ralenti, 1 à 3 100 tr/min
        egr_cmd = max(0.0, 55 - 70 * (load - 18) / 72)  # EGR ouverte au ralenti, fermée en charge
        egr_err = 30 + r(-4, 4) if egr_cmd > 10 else r(-3, 3)   # vanne qui colle au ralenti
        boost = 0.03 + 0.42 * (load / 90) ** 2 + r(-0.02, 0.02)  # fuite : plafonne vers 0,5 bar
        rail = 32 + 95 * x * (0.4 + 0.6 * load / 90) + r(-1, 1)
        maf = 10 + 75 * x * (0.5 + 0.5 * load / 90) + r(-0.5, 0.5)
        return add_derived({
            "rpm": round(rpm), "speed": round(speed), "coolant": round(coolant, 1),
            "load": round(load, 1), "pedal": round(pedal, 1), "throttle": round(88 + r(-1, 1), 1),
            "intake": round(36 + 18 * load / 90 + r(-0.5, 0.5), 1), "maf": round(maf, 1),
            "map": round(101 + boost * 100), "baro": 101,
            "rail": round(rail, 1), "egr_cmd": round(egr_cmd, 1), "egr_err": round(egr_err, 1),
            "fuel_rate": round(0.9 + 14 * x * load / 90 + r(-0.05, 0.05), 2),
            "voltage": round(14.1 + r(-0.1, 0.1), 2), "runtime": int(t),
        })

    def get_dtc(self):
        return list(self.dtcs)

    def get_pending(self):
        return list(self.pending)

    def get_freeze(self):
        if not self.dtcs:
            return None
        return {"dtc": "P0299", "values": {"rpm": 2850, "speed": 72, "coolant": 87, "load": 92.0,
                "maf": 78.5, "intake": 52, "map": 148, "baro": 101, "boost": 0.47,
                "rail": 121.0, "egr_cmd": 0.0}}

    def clear_dtc(self):
        self.dtcs, self.pending = [], []
        return True

    def info(self):
        return {"protocol": "Simulation", "port": "-", "vin": "SIMULATION"}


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
        keys = list(self.cmds.keys())
        if "map" in keys:
            keys.append("boost")
        return keys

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
                val = self._num(r.value)
                if val is not None and key in SCALE:
                    val = round(val * SCALE[key], 2)
                out[key] = val
        return add_derived(out)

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
        return {"dtc": decode_dtc(b[0], b[1]), "values": add_derived(values)}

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
        self._writer = csv.DictWriter(self._fh, fieldnames=["time"] + ALL_KEYS,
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
