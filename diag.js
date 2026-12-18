/* =========================================================================
   Prado OBD — module de diagnostic commun (version iPhone et version PC)
   Toyota Land Cruiser Prado 2008 4.0 essence (1GR-FE, V6)
   Banc 1 = cylindres 1-3-5 · Banc 2 = cylindres 2-4-6
   Auteur : Tidiany Alassane Diagana
   ========================================================================= */
"use strict";
(function (global) {

/* ---------------- 1. Codes défaut en français ---------------- */
// [titre, causes fréquentes sur 1GR-FE, à vérifier en premier]
const DTC_FR = {
  P0010: ["Circuit de l'actionneur VVT admission, banc 1", "Électrovanne VVT (OCV) débranchée ou en court-circuit, faisceau.", "Connecteur et résistance de l'OCV banc 1 (≈ 6,9–7,9 Ω à 20 °C)."],
  P0011: ["Calage arbre à cames admission trop avancé, banc 1", "OCV VVT collée, filtre de l'OCV bouché, huile sale ou niveau bas.", "Niveau et état de l'huile, puis le filtre de l'OCV."],
  P0012: ["Calage arbre à cames admission trop retardé, banc 1", "OCV VVT collée, huile sale, chaîne de distribution détendue.", "Niveau et état de l'huile, OCV banc 1."],
  P0014: ["Calage arbre à cames échappement, banc 1", "OCV échappement, huile sale.", "Huile, OCV échappement banc 1."],
  P0016: ["Corrélation vilebrequin / arbre à cames, banc 1", "Chaîne de distribution allongée ou décalée, capteur d'arbre à cames.", "Bruit de chaîne au démarrage, capteur d'arbre à cames banc 1."],
  P0018: ["Corrélation vilebrequin / arbre à cames, banc 2", "Chaîne de distribution allongée ou décalée, capteur d'arbre à cames.", "Bruit de chaîne au démarrage, capteur d'arbre à cames banc 2."],
  P0020: ["Circuit de l'actionneur VVT admission, banc 2", "OCV VVT banc 2 ou faisceau.", "Connecteur et résistance de l'OCV banc 2."],
  P0021: ["Calage arbre à cames admission trop avancé, banc 2", "OCV VVT banc 2 collée, huile sale.", "Huile, filtre de l'OCV banc 2."],
  P0022: ["Calage arbre à cames admission trop retardé, banc 2", "OCV VVT banc 2 collée, huile sale, chaîne.", "Huile, OCV banc 2."],
  P0100: ["Circuit du débitmètre d'air (MAF)", "MAF débranché, connecteur oxydé, capteur HS.", "Connecteur du MAF, puis le MAF lui-même."],
  P0101: ["Débitmètre d'air (MAF) : valeur incohérente", "MAF encrassé, prise d'air après le MAF, filtre à air très sale.", "Nettoyer le MAF (spray spécial MAF), vérifier la durite d'admission."],
  P0102: ["Débitmètre d'air (MAF) : signal trop bas", "Connecteur, fil coupé, MAF HS.", "Connecteur et alimentation du MAF."],
  P0103: ["Débitmètre d'air (MAF) : signal trop haut", "Court-circuit, MAF HS.", "Faisceau et MAF."],
  P0110: ["Circuit de la sonde de température d'admission", "Sonde intégrée au MAF, connecteur.", "Connecteur du MAF."],
  P0115: ["Circuit de la sonde de température moteur", "Sonde de liquide de refroidissement ou connecteur.", "Connecteur de la sonde, comparer avec la température réelle."],
  P0116: ["Sonde de température moteur : valeur incohérente", "Sonde qui dérive, thermostat.", "Comparer la température affichée avec un thermomètre."],
  P0117: ["Sonde de température moteur : signal trop bas", "Court-circuit sonde ou faisceau.", "Sonde et faisceau."],
  P0118: ["Sonde de température moteur : signal trop haut", "Sonde débranchée, fil coupé.", "Connecteur de la sonde."],
  P0120: ["Circuit du capteur de position du papillon", "Boîtier papillon motorisé, connecteur.", "Connecteur du boîtier papillon."],
  P0121: ["Capteur de position du papillon : valeur incohérente", "Boîtier papillon encrassé ou usé.", "Nettoyer le boîtier papillon."],
  P0125: ["Température moteur insuffisante pour la régulation", "Thermostat resté ouvert, sonde de température.", "Le moteur atteint-il 85–95 °C après 15 min ?"],
  P0128: ["Thermostat : température trop basse", "Thermostat bloqué ouvert (très fréquent).", "Température après 15 min de route : si < 80 °C, remplacer le thermostat."],
  P0130: ["Circuit sonde O2 banc 1 capteur 1", "Sonde amont, faisceau.", "Connecteur de la sonde amont banc 1."],
  P0136: ["Circuit sonde O2 banc 1 capteur 2 (aval)", "Sonde aval, faisceau.", "Connecteur de la sonde aval banc 1."],
  P0137: ["Sonde O2 aval banc 1 : tension trop basse", "Fuite d'échappement, sonde HS.", "Fuite d'échappement près de la sonde."],
  P0138: ["Sonde O2 aval banc 1 : tension trop haute", "Sonde HS, mélange riche.", "Sonde aval banc 1."],
  P0141: ["Chauffage sonde O2 aval banc 1", "Résistance de chauffage coupée, fusible.", "Fusible et résistance de la sonde."],
  P0156: ["Circuit sonde O2 banc 2 capteur 2 (aval)", "Sonde aval, faisceau.", "Connecteur de la sonde aval banc 2."],
  P0157: ["Sonde O2 aval banc 2 : tension trop basse", "Fuite d'échappement, sonde HS.", "Fuite d'échappement près de la sonde."],
  P0158: ["Sonde O2 aval banc 2 : tension trop haute", "Sonde HS, mélange riche.", "Sonde aval banc 2."],
  P0161: ["Chauffage sonde O2 aval banc 2", "Résistance de chauffage coupée, fusible.", "Fusible et résistance de la sonde."],
  P0171: ["Mélange trop pauvre, banc 1 (cylindres 1-3-5)", "Prise d'air (durite PCV, joint de collecteur d'admission, durite de frein), MAF encrassé, injecteur banc 1 encrassé, pression d'essence faible.", "Faire le test guidé : si le pauvre disparaît à 2 500 tr/min → prise d'air."],
  P0172: ["Mélange trop riche, banc 1 (cylindres 1-3-5)", "Injecteur qui fuit, pression d'essence trop haute, sonde A/F, filtre à air bouché.", "Filtre à air, puis test guidé."],
  P0174: ["Mélange trop pauvre, banc 2 (cylindres 2-4-6)", "Prise d'air, MAF encrassé, injecteur banc 2, pression d'essence faible.", "Faire le test guidé. Si P0171 + P0174 ensemble → cause commune (MAF, essence)."],
  P0175: ["Mélange trop riche, banc 2 (cylindres 2-4-6)", "Injecteur qui fuit, pression d'essence trop haute, sonde A/F.", "Filtre à air, puis test guidé."],
  P0300: ["Ratés d'allumage aléatoires / plusieurs cylindres", "Bougies usées, bobine, prise d'air, essence de mauvaise qualité, mélange pauvre.", "Bougies (état, écartement), puis chercher un éventuel code P0171/P0174."],
  P0325: ["Circuit du capteur de cliquetis, banc 1", "Capteur de cliquetis ou faisceau (sous le collecteur d'admission).", "Faisceau du capteur de cliquetis."],
  P0330: ["Circuit du capteur de cliquetis, banc 2", "Capteur de cliquetis ou faisceau.", "Faisceau du capteur de cliquetis."],
  P0335: ["Capteur de position du vilebrequin", "Capteur, connecteur, couronne.", "Connecteur du capteur vilebrequin."],
  P0340: ["Capteur d'arbre à cames, banc 1", "Capteur, connecteur, distribution.", "Connecteur du capteur."],
  P0345: ["Capteur d'arbre à cames, banc 2", "Capteur, connecteur, distribution.", "Connecteur du capteur."],
  P0351: ["Bobine d'allumage cylindre 1", "Bobine HS, connecteur.", "Échanger la bobine 1 avec une autre et voir si le code suit."],
  P0352: ["Bobine d'allumage cylindre 2", "Bobine HS, connecteur.", "Échanger la bobine 2 avec une autre et voir si le code suit."],
  P0353: ["Bobine d'allumage cylindre 3", "Bobine HS, connecteur.", "Échanger la bobine 3 avec une autre et voir si le code suit."],
  P0354: ["Bobine d'allumage cylindre 4", "Bobine HS, connecteur.", "Échanger la bobine 4 avec une autre et voir si le code suit."],
  P0355: ["Bobine d'allumage cylindre 5", "Bobine HS, connecteur.", "Échanger la bobine 5 avec une autre et voir si le code suit."],
  P0356: ["Bobine d'allumage cylindre 6", "Bobine HS, connecteur.", "Échanger la bobine 6 avec une autre et voir si le code suit."],
  P0420: ["Efficacité du catalyseur insuffisante, banc 1", "Catalyseur usé, sonde aval, fuite d'échappement. Souvent conséquence de ratés passés.", "Sonde aval banc 1 : si elle oscille comme l'amont, le catalyseur est usé."],
  P0430: ["Efficacité du catalyseur insuffisante, banc 2", "Catalyseur usé, sonde aval, fuite d'échappement.", "Sonde aval banc 2 : si elle oscille comme l'amont, le catalyseur est usé."],
  P0440: ["Système EVAP (vapeurs d'essence)", "Bouchon de réservoir mal fermé, durite EVAP.", "Bouchon du réservoir (serrer jusqu'au clic)."],
  P0441: ["Débit de purge EVAP incorrect", "Électrovanne de purge, durites.", "Électrovanne de purge du canister."],
  P0442: ["Petite fuite EVAP", "Bouchon de réservoir, joint, durite fissurée.", "Bouchon du réservoir."],
  P0446: ["Mise à l'air EVAP", "Vanne de mise à l'air du canister.", "Vanne et durites du canister."],
  P0455: ["Grosse fuite EVAP", "Bouchon absent ou mal serré, durite débranchée.", "Bouchon du réservoir."],
  P0500: ["Capteur de vitesse du véhicule", "Capteur de vitesse, faisceau, ABS.", "Le compteur de vitesse fonctionne-t-il ?"],
  P0505: ["Régulation du ralenti", "Boîtier papillon encrassé, prise d'air.", "Nettoyer le boîtier papillon."],
  P0506: ["Ralenti trop bas", "Boîtier papillon encrassé.", "Nettoyer le boîtier papillon."],
  P0507: ["Ralenti trop haut", "Prise d'air, boîtier papillon.", "Prise d'air (bruit de sifflement), boîtier papillon."],
  P0560: ["Tension du système", "Batterie, alternateur, masse.", "Tension batterie moteur tournant (13,5–14,7 V)."],
  P0562: ["Tension du système trop basse", "Alternateur, courroie, batterie.", "Tension moteur tournant, courroie d'accessoires."],
  P0563: ["Tension du système trop haute", "Régulateur d'alternateur.", "Tension moteur tournant (> 15 V = anormal)."],
  P0705: ["Capteur de position du levier de vitesse", "Contacteur de position (boîte automatique).", "Contacteur de position sur la boîte."],
  P0710: ["Sonde de température de la boîte", "Sonde ou faisceau de la boîte automatique.", "Faisceau de la boîte."],
  P0741: ["Embrayage de convertisseur de couple", "Électrovanne de pontage, huile de boîte usée.", "Niveau et état de l'huile de boîte."],
  P0750: ["Électrovanne de passage de vitesse A", "Électrovanne de la boîte automatique.", "Faisceau et huile de boîte."],
  P0770: ["Électrovanne de passage de vitesse E", "Électrovanne de la boîte automatique.", "Faisceau et huile de boîte."],
  P1349: ["Système VVT (Toyota)", "OCV VVT, huile sale, filtre de l'OCV.", "Vidange, puis OCV."],
  P2102: ["Moteur du papillon : signal bas", "Boîtier papillon motorisé, connecteur, fusible ETCS.", "Fusible ETCS et connecteur du papillon."],
  P2103: ["Moteur du papillon : signal haut", "Boîtier papillon motorisé.", "Boîtier papillon."],
  P2111: ["Papillon bloqué ouvert", "Boîtier papillon encrassé ou HS.", "Nettoyer le boîtier papillon."],
  P2112: ["Papillon bloqué fermé", "Boîtier papillon encrassé ou HS.", "Nettoyer le boîtier papillon."],
  P2118: ["Courant du moteur de papillon", "Boîtier papillon, faisceau.", "Boîtier papillon et faisceau."],
  P2119: ["Boîtier papillon : plage de fonctionnement", "Boîtier papillon encrassé ou usé.", "Nettoyer le boîtier papillon."],
  P2135: ["Corrélation des capteurs de papillon / pédale", "Boîtier papillon, capteur de pédale, connecteur.", "Connecteurs du papillon et de la pédale."],
  P2195: ["Sonde A/F banc 1 : bloquée en pauvre", "Prise d'air, sonde A/F en fin de vie, pression d'essence.", "Corrections carburant (test guidé), puis la sonde."],
  P2196: ["Sonde A/F banc 1 : bloquée en riche", "Sonde A/F, injecteur qui fuit.", "Sonde A/F banc 1."],
  P2197: ["Sonde A/F banc 2 : bloquée en pauvre", "Prise d'air, sonde A/F en fin de vie, pression d'essence.", "Corrections carburant (test guidé), puis la sonde."],
  P2198: ["Sonde A/F banc 2 : bloquée en riche", "Sonde A/F, injecteur qui fuit.", "Sonde A/F banc 2."],
  P2238: ["Circuit de la sonde A/F banc 1", "Sonde A/F ou faisceau.", "Connecteur de la sonde A/F banc 1."],
  P2241: ["Circuit de la sonde A/F banc 1", "Sonde A/F ou faisceau.", "Connecteur de la sonde A/F banc 1."],
  P2251: ["Circuit de masse de la sonde A/F banc 1", "Sonde A/F ou faisceau.", "Connecteur de la sonde A/F banc 1."],
  P2254: ["Circuit de masse de la sonde A/F banc 2", "Sonde A/F ou faisceau.", "Connecteur de la sonde A/F banc 2."],
};

function dtcInfo(code) {
  code = (code || "").toUpperCase();
  if (DTC_FR[code]) { const [t, c, v] = DTC_FR[code]; return { titre: t, causes: c, verifier: v, connu: true }; }
  const m = code.match(/^P030([1-6])$/);
  if (m) {
    const cyl = +m[1], banc = cyl % 2 ? 1 : 2;
    return { titre: `Ratés d'allumage cylindre ${cyl} (banc ${banc})`, connu: true,
      causes: "Bougie usée, bobine du cylindre, injecteur encrassé, compression faible.",
      verifier: `Échanger la bobine ${cyl} avec un autre cylindre : si le raté change de cylindre → bobine. Sinon bougie, puis injecteur.` };
  }
  const fam = { P: "Moteur / boîte", C: "Châssis (ABS…)", B: "Carrosserie (airbag, clim…)", U: "Réseau de communication" }[code[0]] || "Inconnu";
  return { titre: `Code ${code} (${fam})`, causes: "Pas encore dans le dictionnaire de l'application.",
    verifier: `Chercher « ${code} Prado 1GR-FE » sur internet.`, connu: false };
}

function dtcHtml(code, badge) {
  const i = dtcInfo(code);
  return `<div class="dtcfr"><div class="dtch"><b>${code}</b>${badge ? `<span class="badge">${badge}</span>` : ""}<span>${i.titre}</span></div>
    <div class="dtcd"><u>Causes fréquentes</u> : ${i.causes}<br><u>À vérifier en premier</u> : ${i.verifier}</div></div>`;
}

/* ---------------- 2. Données figées au moment du défaut (freeze frame) ---------------- */
const FREEZE_KEYS = ["rpm", "speed", "coolant", "load", "throttle", "maf", "intake", "timing", "stft1", "ltft1", "stft2", "ltft2"];

function freezeHtml(ff, META) {
  if (!ff || !ff.dtc) return '<small>Aucune donnée figée enregistrée par le calculateur.</small>';
  const v = ff.values || {};
  const f = k => v[k] == null ? null : (Math.abs(v[k]) >= 100 ? Math.round(v[k]) : (+v[k]).toFixed(1));
  const rows = FREEZE_KEYS.filter(k => v[k] != null)
    .map(k => `<div class="tile"><div class="l">${META[k]?.l || META[k]?.label || k}</div><div class="v">${f(k)}<span class="u">${META[k]?.u || META[k]?.unit || ""}</span></div></div>`).join("");
  // Lecture rapide
  const notes = [];
  if (v.rpm != null) notes.push(v.rpm < 1000 ? "au ralenti" : v.rpm < 2000 ? "à bas régime" : v.rpm < 3500 ? "à régime moyen" : "à régime élevé");
  if (v.coolant != null) notes.push(v.coolant < 70 ? "moteur froid" : "moteur chaud");
  for (const b of ["1", "2"]) {
    const t = (v["stft" + b] ?? 0) + (v["ltft" + b] ?? 0);
    if (v["ltft" + b] != null && Math.abs(t) > 10) notes.push(`banc ${b} ${t > 0 ? "pauvre" : "riche"} (${t > 0 ? "+" : ""}${t.toFixed(0)} %)`);
  }
  return `<div class="ffh">Code qui a déclenché l'enregistrement : <b>${ff.dtc}</b> — ${dtcInfo(ff.dtc).titre}</div>
    ${notes.length ? `<div class="ffn">Le défaut est apparu ${notes.join(", ")}.</div>` : ""}
    <div class="grid">${rows}</div>`;
}

/* ---------------- 3. Test moteur guidé ---------------- */
const IDLE_S = 60, HOLD_S = 30;

class GuidedTest {
  // opts : { el, onSimTarget(target|null) }
  constructor(opts) { this.el = opts.el; this.onSimTarget = opts.onSimTarget || (() => {}); this.reset(); this.draw(); }
  reset() { this.t0 = null; this.phase = "idle0"; this.samples = { idle: [], hold: [] }; this.t = 0; this.msg = ""; this.result = null; }
  start() { this.reset(); this.phase = "warm"; this.onSimTarget("idle"); this.draw(); }
  cancel() { this.reset(); this.onSimTarget(null); this.draw(); }

  tick(v) {
    if (["idle0", "done"].includes(this.phase)) return;
    const rpm = v.rpm, thr = v.throttle ?? 0;
    if (rpm == null) { this.msg = "Pas de régime moteur reçu : vérifie la connexion."; return this.draw(); }
    if (rpm < 300) { this.msg = "Démarre le moteur."; return this.draw(); }
    if (this.phase === "warm") {
      if (v.coolant != null && v.coolant < 75) { this.msg = `Moteur trop froid (${v.coolant.toFixed(0)} °C). Laisse chauffer jusqu'à 75 °C minimum, ou roule 10 min.`; return this.draw(); }
      this.phase = "idle"; this.t = 0; this.t0 = null;
    }
    const now = Date.now();
    if (this.phase === "idle") {
      if (rpm > 1000 || thr > 35) { this.msg = "Ne touche pas l'accélérateur : laisse au ralenti."; this.t = 0; this.t0 = null; this.samples.idle = []; return this.draw(); }
      if (!this.t0) this.t0 = now; this.t = (now - this.t0) / 1000;
      this.samples.idle.push(v); this.msg = "Ralenti : ne touche à rien, clim et phares éteints.";
      if (this.t >= IDLE_S) { this.phase = "hold"; this.t = 0; this.t0 = null; this.onSimTarget("2500"); }
      return this.draw();
    }
    if (this.phase === "hold") {
      if (rpm < 2200 || rpm > 2800) { this.msg = `Monte et maintiens 2 500 tr/min (actuellement ${Math.round(rpm)}).`; this.t = 0; this.t0 = null; this.samples.hold = []; return this.draw(); }
      if (!this.t0) this.t0 = now; this.t = (now - this.t0) / 1000;
      this.samples.hold.push(v); this.msg = "Bien : maintiens 2 500 tr/min, à l'arrêt, au point mort / P.";
      if (this.t >= HOLD_S) { this.phase = "done"; this.onSimTarget(null); this.result = verdict(this.samples); }
      return this.draw();
    }
  }

  draw() {
    const steps = [["warm", "Moteur chaud"], ["idle", `Ralenti ${IDLE_S} s`], ["hold", `2 500 tr/min ${HOLD_S} s`], ["done", "Verdict"]];
    const order = steps.map(s => s[0]), cur = order.indexOf(this.phase);
    if (this.phase === "idle0") {
      this.el.innerHTML = `<small>Le test mesure les corrections carburant au ralenti puis à 2 500 tr/min, et en déduit la cause la plus probable.
        Voiture à l'arrêt, frein à main serré, en P ou au point mort, moteur chaud.</small>
        <div class="btns" style="margin-top:8px"><button class="pri" data-gt="start">Démarrer le test</button></div>`;
    } else if (this.phase !== "done") {
      const dur = this.phase === "idle" ? IDLE_S : this.phase === "hold" ? HOLD_S : 1;
      const p = this.phase === "warm" ? 0 : Math.min(100, this.t / dur * 100);
      this.el.innerHTML = `<div class="gtsteps">${steps.map((s, i) => `<span class="${i < cur ? "ok" : i === cur ? "cur" : ""}">${i < cur ? "✓ " : ""}${s[1]}</span>`).join("")}</div>
        <div class="gtmsg">${this.msg || "…"}</div>
        <div class="bar gtbar"><div class="f" style="left:0;width:${p}%;background:#4ea1ff"></div></div>
        <div class="btns" style="margin-top:8px"><button data-gt="cancel">Annuler</button></div>`;
    } else {
      const r = this.result;
      this.el.innerHTML = `<table class="gtt"><tr><th></th><th>Ralenti</th><th>2 500 tr/min</th></tr>
        ${r.rows.map(x => `<tr><td>${x[0]}</td><td>${x[1]}</td><td>${x[2]}</td></tr>`).join("")}</table>
        ${r.verdicts.map(x => `<div class="al ${x.level}"><b>${x.t}</b><br>${x.d}</div>`).join("")}
        <small>Résultat indicatif : à confirmer par une vérification physique avant de changer une pièce.</small>
        <div class="btns" style="margin-top:8px"><button data-gt="start">Refaire le test</button></div>`;
    }
    this.el.querySelectorAll("[data-gt]").forEach(b => b.onclick = () => this[b.dataset.gt]());
  }
}

function avg(arr, k) { const a = arr.map(v => v[k]).filter(x => x != null); return a.length ? a.reduce((s, x) => s + x, 0) / a.length : null; }
function verdict(S) {
  const tot = (ph, b) => { const s = avg(S[ph], "stft" + b), l = avg(S[ph], "ltft" + b); return s == null || l == null ? null : s + l; };
  const fmt = x => x == null ? "–" : (x > 0 ? "+" : "") + x.toFixed(1) + " %";
  const b1i = tot("idle", 1), b1h = tot("hold", 1), b2i = tot("idle", 2), b2h = tot("hold", 2);
  const mafI = avg(S.idle, "maf"), mafH = avg(S.hold, "maf");
  const rows = [["Correction totale B1", fmt(b1i), fmt(b1h)]];
  if (b2i != null) rows.push(["Correction totale B2", fmt(b2i), fmt(b2h)]);
  if (mafI != null) rows.push(["Débit d'air (MAF)", mafI.toFixed(1) + " g/s", mafH == null ? "–" : mafH.toFixed(1) + " g/s"]);
  const V = [], add = (level, t, d) => V.push({ level, t, d });

  const banks = [[1, b1i, b1h], [2, b2i, b2h]].filter(b => b[1] != null);
  if (!banks.length) { add("warn", "Pas de corrections carburant disponibles", "La voiture ne renvoie pas les fuel trims : test impossible."); return { rows, verdicts: V }; }
  const lean = banks.filter(b => b[1] > 10 || b[2] > 10), rich = banks.filter(b => b[1] < -10 || b[2] < -10);

  if (!lean.length && !rich.length) {
    add("info", "Mélange correct sur les deux bancs",
      "L'essence et l'air sont bien dosés. Si le moteur a un problème (ratés, à-coups), cherche plutôt côté allumage : bougies et bobines (codes P030x), ou capteurs.");
  }
  for (const [b, i, h] of lean) {
    const cyl = b === 1 ? "1-3-5" : "2-4-6";
    if (h != null && i - h >= 6) add("warn", `Banc ${b} pauvre au ralenti, presque normal à 2 500 tr/min → prise d'air probable`,
      `Une fuite d'air pèse beaucoup au ralenti (peu d'air aspiré) et presque plus en montant dans les tours. Cherche un sifflement, vérifie la durite PCV, les durites de dépression et le joint du collecteur d'admission côté cylindres ${cyl}.`);
    else if (h != null && h >= i - 2) add("warn", `Banc ${b} pauvre aussi à 2 500 tr/min → manque d'essence ou MAF qui sous-estime l'air`,
      (mafI != null && mafI < 2.5 ? `Le MAF au ralenti est bas (${mafI.toFixed(1)} g/s pour ≈ 3–5 attendus) : nettoie d'abord le MAF. ` : "") +
      "Sinon : filtre à essence, pompe à essence, régulateur de pression, injecteurs encrassés.");
    else add("warn", `Banc ${b} pauvre`, "Prise d'air ou injecteurs encrassés : vérifie les durites d'admission et la durite PCV.");
  }
  for (const [b] of rich) add("warn", `Banc ${b} trop riche`, "Injecteur qui fuit, pression d'essence trop haute, filtre à air bouché ou sonde A/F défaillante.");
  if (lean.length === 1 && banks.length === 2 && !rich.length)
    add("info", `Un seul banc touché (banc ${lean[0][0]})`, "La cause est locale à ce côté du V6 (prise d'air ou injecteur de ce banc), pas le MAF ni la pompe, qui touchent les deux bancs.");
  if (lean.length === 2) add("info", "Les deux bancs sont pauvres", "Cause commune aux 6 cylindres : MAF, pression d'essence, ou prise d'air centrale (durite PCV, durite de frein).");

  return { rows, verdicts: V };
}

const DIAG_CSS = `
  .dtcfr{padding:8px 0;border-bottom:1px solid var(--line)}
  .dtch{display:flex;gap:8px;align-items:baseline;flex-wrap:wrap}
  .dtch b{color:var(--warn);min-width:52px}
  .badge{font-size:11px;padding:1px 7px;border-radius:99px;background:#15243a;color:var(--acc)}
  .dtcd{font-size:13px;color:var(--mut);margin-top:4px} .dtcd u{text-decoration:none;color:var(--txt)}
  .ffh{margin-bottom:4px} .ffn{color:var(--warn);margin-bottom:8px;font-size:14px}
  .gtsteps{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:8px}
  .gtsteps span{font-size:12px;padding:3px 8px;border-radius:99px;background:var(--line);color:var(--mut)}
  .gtsteps span.ok{background:#173a2b;color:var(--ok)} .gtsteps span.cur{background:#15243a;color:var(--acc)}
  .gtmsg{font-size:15px;margin-bottom:8px} .gtbar{height:10px}
  .gtt{width:100%;border-collapse:collapse;margin-bottom:8px;font-size:14px}
  .gtt th,.gtt td{padding:5px;text-align:right;border-bottom:1px solid var(--line)} .gtt th:first-child,.gtt td:first-child{text-align:left}
`;
const st = document.createElement("style"); st.textContent = DIAG_CSS; document.head.appendChild(st);

global.PradoDiag = { DTC_FR, dtcInfo, dtcHtml, freezeHtml, FREEZE_KEYS, GuidedTest, verdict };
})(window);
