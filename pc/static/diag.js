/* =========================================================================
   Prado OBD — module de diagnostic commun (version iPhone et version PC)
   Toyota Land Cruiser Prado 2008 · 3.0 D-4D diesel (1KD-FTV)
   4 cylindres en ligne, injection common rail, turbo, vanne EGR
   Auteur : Tidiany Alassane Diagana
   ========================================================================= */
"use strict";
(function (global) {

/* ---------------- 1. Codes défaut en français ---------------- */
// [titre, causes fréquentes sur 1KD-FTV, à vérifier en premier]
const DTC_FR = {
  // Injection common rail
  P0087: ["Pression de rampe trop basse", "Filtre à gasoil colmaté, air dans le circuit, vanne SCV de la pompe HP, injecteur avec trop de retour, pompe HP usée.", "Filtre à gasoil (et purge), puis test de retour des injecteurs (leak-off)."],
  P0088: ["Pression de rampe trop haute", "Limiteur de pression de rampe, vanne SCV collée, capteur de pression de rampe.", "Connecteur et valeur du capteur de pression de rampe, puis SCV."],
  P0093: ["Fuite de gasoil détectée (grosse fuite)", "Fuite externe sur tuyau HP ou raccord, injecteur bloqué ouvert, limiteur de pression qui fuit.", "Chercher une fuite visible moteur tournant (prudence : pression très élevée, ne pas toucher)."],
  P0190: ["Capteur de pression de rampe : circuit", "Capteur ou connecteur sur la rampe, faisceau.", "Connecteur du capteur (oxydation), alimentation 5 V."],
  P0191: ["Capteur de pression de rampe : valeur incohérente", "Capteur défaillant, pression réellement anormale (filtre, SCV).", "Comparer la pression au ralenti (≈ 25–45 MPa) avec un autre relevé."],
  P0192: ["Capteur de pression de rampe : signal trop bas", "Connecteur, faisceau à la masse, capteur.", "Connecteur du capteur sur la rampe."],
  P0193: ["Capteur de pression de rampe : signal trop haut", "Connecteur débranché, fil coupé, capteur.", "Connecteur du capteur sur la rampe."],
  P0627: ["Commande de la pompe à gasoil (SCV) : circuit ouvert", "Vanne SCV de la pompe HP, connecteur, faisceau.", "Connecteur de la SCV sur la pompe HP, résistance de la bobine."],
  P0628: ["Commande de la pompe à gasoil (SCV) : signal bas", "Court-circuit à la masse du faisceau ou de la SCV.", "Faisceau entre calculateur et SCV."],
  P1229: ["Système de pompe à gasoil (Toyota)", "Vanne SCV collée (gasoil sale ou eau), pompe HP, filtre colmaté.", "Filtre à gasoil, eau dans le décanteur, puis SCV."],
  P1601: ["Correction des injecteurs (Toyota)", "Codes de correction des injecteurs (QR / 30 caractères) non enregistrés après changement d'injecteur ou de calculateur.", "Enregistrer les codes injecteurs avec l'outil Toyota (Techstream)."],
  P0200: ["Circuit des injecteurs", "Driver d'injecteurs (EDU), faisceau, injecteur.", "Connecteurs des injecteurs et de l'EDU."],
  P0201: ["Circuit injecteur cylindre 1", "Injecteur 1, connecteur, faisceau.", "Connecteur de l'injecteur 1."],
  P0202: ["Circuit injecteur cylindre 2", "Injecteur 2, connecteur, faisceau.", "Connecteur de l'injecteur 2."],
  P0203: ["Circuit injecteur cylindre 3", "Injecteur 3, connecteur, faisceau.", "Connecteur de l'injecteur 3."],
  P0204: ["Circuit injecteur cylindre 4", "Injecteur 4, connecteur, faisceau.", "Connecteur de l'injecteur 4."],
  // Turbo
  P0045: ["Commande de l'actionneur du turbo : circuit", "Actionneur de géométrie variable (VNT), connecteur, faisceau.", "Connecteur de l'actionneur du turbo."],
  P0046: ["Commande de l'actionneur du turbo : performance", "Ailettes du turbo (VNT) grippées par la calamine, actionneur.", "Mouvement de la tige de l'actionneur, calamine (souvent liée à l'EGR)."],
  P0234: ["Suralimentation trop élevée (overboost)", "Ailettes du turbo (VNT) bloquées fermées, actionneur, capteur de pression d'admission.", "Libre mouvement de l'actionneur VNT, capteur de pression."],
  P0299: ["Suralimentation insuffisante (underboost)", "Durite de turbo ou d'intercooler fendue / déboîtée, collier desserré, ailettes VNT grippées, EGR bloquée ouverte, turbo usé.", "Durites et colliers entre turbo, intercooler et admission (traces d'huile = fuite)."],
  P1251: ["Moteur de commande du turbo (Toyota)", "Actionneur électrique du turbo (VNT), connecteur, ailettes grippées.", "Connecteur et mouvement de l'actionneur."],
  // Air, admission, EGR
  P0100: ["Circuit du débitmètre d'air (MAF)", "MAF débranché, connecteur oxydé, faisceau.", "Connecteur du MAF."],
  P0101: ["Débitmètre d'air (MAF) : valeur incohérente", "MAF encrassé, fuite d'air après le MAF, EGR bloquée ouverte, filtre à air bouché.", "Filtre à air, nettoyage du MAF (nettoyant MAF uniquement), durites d'admission."],
  P0102: ["Débitmètre d'air (MAF) : signal trop bas", "Connecteur, MAF HS.", "Connecteur et état du MAF."],
  P0103: ["Débitmètre d'air (MAF) : signal trop haut", "Court-circuit, MAF HS.", "Faisceau du MAF."],
  P0105: ["Capteur de pression d'admission (MAP) : circuit", "Capteur, connecteur, durite à dépression du capteur.", "Connecteur et durite du capteur de pression."],
  P0106: ["Capteur de pression d'admission (MAP) : valeur incohérente", "Capteur encrassé, durite fendue, fuite de suralimentation.", "Durite du capteur, durites de turbo."],
  P0107: ["Capteur de pression d'admission : signal trop bas", "Connecteur, capteur.", "Connecteur du capteur de pression."],
  P0108: ["Capteur de pression d'admission : signal trop haut", "Connecteur, capteur, overboost réel.", "Connecteur, puis actionneur du turbo."],
  P0110: ["Circuit de la sonde de température d'admission", "Sonde (souvent dans le MAF), connecteur.", "Connecteur du MAF / de la sonde."],
  P0400: ["Système EGR : débit incorrect", "Vanne EGR encrassée ou collée (très fréquent sur 1KD), collecteur d'admission bouché par la calamine.", "Démonter et nettoyer la vanne EGR et l'entrée du collecteur."],
  P0401: ["Système EGR : débit insuffisant", "Vanne EGR ou conduit EGR bouché par la calamine, refroidisseur EGR encrassé.", "Nettoyage de la vanne EGR et des conduits."],
  P0403: ["Circuit de commande de la vanne EGR", "Moteur de la vanne EGR, connecteur, faisceau.", "Connecteur de la vanne EGR."],
  P0404: ["Vanne EGR : plage de fonctionnement", "Vanne EGR collée par la calamine, capteur de position de la vanne.", "Nettoyage de la vanne EGR."],
  P0405: ["Capteur de position de la vanne EGR : signal bas", "Capteur de la vanne EGR, connecteur.", "Connecteur de la vanne EGR."],
  P0406: ["Capteur de position de la vanne EGR : signal haut", "Capteur de la vanne EGR, connecteur.", "Connecteur de la vanne EGR."],
  P0488: ["Volet d'admission diesel : plage de fonctionnement", "Volet d'admission (diesel throttle) encrassé ou bloqué, moteur du volet.", "Nettoyage du volet d'admission (souvent avec l'EGR)."],
  P2228: ["Capteur de pression atmosphérique : signal bas", "Capteur intégré au calculateur.", "Revérifier après effacement ; sinon calculateur."],
  P2229: ["Capteur de pression atmosphérique : signal haut", "Capteur intégré au calculateur.", "Revérifier après effacement ; sinon calculateur."],
  // Températures, capteurs moteur
  P0115: ["Circuit de la sonde de température moteur", "Sonde, connecteur, faisceau.", "Connecteur de la sonde."],
  P0116: ["Sonde de température moteur : valeur incohérente", "Sonde défaillante, thermostat bloqué ouvert.", "Vérifier que le moteur atteint 80–90 °C."],
  P0117: ["Sonde de température moteur : signal trop bas", "Sonde ou faisceau à la masse.", "Connecteur et sonde."],
  P0118: ["Sonde de température moteur : signal trop haut", "Connecteur débranché, fil coupé.", "Connecteur de la sonde."],
  P0128: ["Thermostat : température trop basse", "Thermostat bloqué ouvert.", "Le moteur reste sous 75 °C en roulant ? → thermostat."],
  P0180: ["Sonde de température du gasoil : circuit", "Sonde sur la pompe HP, connecteur.", "Connecteur de la sonde de température gasoil."],
  P0335: ["Capteur de position du vilebrequin", "Capteur, connecteur, faisceau, couronne de cible.", "Connecteur et état du capteur."],
  P0340: ["Capteur d'arbre à cames", "Capteur, connecteur, faisceau.", "Connecteur et état du capteur."],
  P0120: ["Capteur de position du volet d'admission", "Volet d'admission diesel, connecteur.", "Connecteur du volet d'admission."],
  P2120: ["Capteur de position de la pédale d'accélérateur", "Pédale (capteur intégré), connecteur.", "Connecteur de la pédale."],
  P2121: ["Capteur de pédale d'accélérateur : plage", "Capteur de pédale usé.", "Connecteur, puis pédale complète."],
  P2125: ["Capteur de pédale d'accélérateur (piste 2)", "Pédale, connecteur.", "Connecteur de la pédale."],
  P2138: ["Corrélation des deux pistes de la pédale", "Pédale d'accélérateur usée, connecteur.", "Connecteur, puis pédale complète."],
  // Démarrage, préchauffage, électricité
  P0380: ["Circuit de préchauffage (bougies)", "Relais de préchauffage, fusible, bougie de préchauffage HS.", "Fusible et relais de préchauffage, résistance des bougies."],
  P0382: ["Circuit de préchauffage B", "Relais ou faisceau de préchauffage.", "Relais et fusible de préchauffage."],
  P0560: ["Tension du système", "Batterie, alternateur, masses.", "Tension batterie moteur arrêté et tournant."],
  P0562: ["Tension du système trop basse", "Alternateur, courroie, batterie usée.", "Tension moteur tournant (13,5–14,7 V attendu)."],
  P0563: ["Tension du système trop haute", "Régulateur d'alternateur.", "Tension moteur tournant."],
  P0617: ["Circuit du démarreur : signal haut", "Relais de démarreur, contacteur.", "Relais de démarreur."],
  P0606: ["Calculateur moteur (ECU) : défaut interne", "Calculateur, alimentation, masses.", "Masses moteur et batterie, puis calculateur."],
  // Vitesse, boîte
  P0500: ["Capteur de vitesse du véhicule", "Capteur de vitesse, connecteur, ABS.", "Le compteur de vitesse fonctionne-t-il ?"],
  P0705: ["Capteur de position du levier de vitesse", "Contacteur de position (boîte auto), réglage.", "Réglage du contacteur, connecteur."],
  P0710: ["Sonde de température de la boîte", "Sonde ou faisceau.", "Connecteur sur la boîte."],
  P0741: ["Embrayage de convertisseur de couple", "Électrovanne, huile de boîte usée.", "Niveau et état de l'huile de boîte."],
  P0300: ["Ratés de combustion aléatoires / plusieurs cylindres", "Injecteurs (débit de retour trop élevé), joint d'injecteur qui fuit (souffle), air dans le gasoil, compression faible.", "Test de retour des injecteurs (leak-off), puis joints d'injecteurs."],
};

function dtcInfo(code) {
  code = (code || "").toUpperCase();
  if (DTC_FR[code]) { const [t, c, v] = DTC_FR[code]; return { titre: t, causes: c, verifier: v, connu: true }; }
  const m = code.match(/^P030([1-4])$/);
  if (m) {
    const cyl = +m[1];
    return { titre: `Ratés de combustion cylindre ${cyl}`, connu: true,
      causes: `Injecteur ${cyl} (débit de retour trop élevé ou pulvérisation), joint de l'injecteur ${cyl} qui laisse passer les gaz, compression faible.`,
      verifier: `Test de retour (leak-off) : l'injecteur ${cyl} renvoie-t-il plus de gasoil que les autres ? Puis bruit de souffle / calamine autour de l'injecteur.` };
  }
  const fam = { P: "Moteur / boîte", C: "Châssis (ABS…)", B: "Carrosserie (airbag, clim…)", U: "Réseau de communication" }[code[0]] || "Inconnu";
  return { titre: `Code ${code} (${fam})`, causes: "Pas encore dans le dictionnaire de l'application.",
    verifier: `Chercher « ${code} Prado 1KD-FTV » sur internet.`, connu: false };
}

function dtcHtml(code, badge) {
  const i = dtcInfo(code);
  return `<div class="dtcfr"><div class="dtch"><b>${code}</b>${badge ? `<span class="badge">${badge}</span>` : ""}<span>${i.titre}</span></div>
    <div class="dtcd"><u>Causes fréquentes</u> : ${i.causes}<br><u>À vérifier en premier</u> : ${i.verifier}</div></div>`;
}

/* ---------------- 2. Données figées au moment du défaut (freeze frame) ---------------- */
const FREEZE_KEYS = ["rpm", "speed", "coolant", "load", "maf", "intake", "map", "boost", "rail", "egr_cmd"];

function freezeHtml(ff, META) {
  if (!ff || !ff.dtc) return '<small>Aucune donnée figée enregistrée par le calculateur.</small>';
  const v = Object.assign({}, ff.values || {});
  if (v.map != null && v.boost == null) v.boost = Math.max(0, (v.map - (v.baro ?? 101.3)) / 100);
  const f = k => v[k] == null ? null : (Math.abs(v[k]) >= 100 ? Math.round(v[k]) : (+v[k]).toFixed(k === "boost" ? 2 : 1));
  const rows = FREEZE_KEYS.filter(k => v[k] != null)
    .map(k => `<div class="tile"><div class="l">${META[k]?.l || META[k]?.label || k}</div><div class="v">${f(k)}<span class="u">${META[k]?.u || META[k]?.unit || ""}</span></div></div>`).join("");
  // Lecture rapide
  const notes = [];
  if (v.rpm != null) notes.push(v.rpm < 1000 ? "au ralenti" : v.rpm < 2000 ? "à bas régime" : v.rpm < 3000 ? "à régime moyen" : "à régime élevé");
  if (v.load != null) notes.push(v.load > 70 ? "en forte charge" : v.load < 25 ? "en faible charge" : "en charge moyenne");
  if (v.coolant != null) notes.push(v.coolant < 70 ? "moteur froid" : "moteur chaud");
  if (v.boost != null && v.load > 70 && v.rpm > 2000) notes.push(`turbo à ${v.boost.toFixed(2)} bar${v.boost < 0.6 ? " (faible pour une forte charge)" : ""}`);
  if (v.rail != null) notes.push(`pression de rampe ${Math.round(v.rail)} MPa`);
  return `<div class="ffh">Code qui a déclenché l'enregistrement : <b>${ff.dtc}</b> — ${dtcInfo(ff.dtc).titre}</div>
    ${notes.length ? `<div class="ffn">Le défaut est apparu ${notes.join(", ")}.</div>` : ""}
    <div class="grid">${rows}</div>`;
}

/* ---------------- 3. Test moteur guidé (diesel) ---------------- */
// Ralenti puis 2 500 tr/min à vide : stabilité du ralenti, pression de rampe, EGR, débit d'air.
const IDLE_S = 60, HOLD_S = 30, WARM_C = 70;

class GuidedTest {
  // opts : { el, onSimTarget(target|null) }
  constructor(opts) { this.el = opts.el; this.onSimTarget = opts.onSimTarget || (() => {}); this.reset(); this.draw(); }
  reset() { this.t0 = null; this.phase = "idle0"; this.samples = { idle: [], hold: [] }; this.t = 0; this.msg = ""; this.result = null; }
  start() { this.reset(); this.phase = "warm"; this.onSimTarget("idle"); this.draw(); }
  cancel() { this.reset(); this.onSimTarget(null); this.draw(); }

  tick(v) {
    if (["idle0", "done"].includes(this.phase)) return;
    const rpm = v.rpm, pedal = v.pedal ?? 0;
    if (rpm == null) { this.msg = "Pas de régime moteur reçu : vérifie la connexion."; return this.draw(); }
    if (rpm < 300) { this.msg = "Démarre le moteur."; return this.draw(); }
    if (this.phase === "warm") {
      if (v.coolant != null && v.coolant < WARM_C) { this.msg = `Moteur trop froid (${v.coolant.toFixed(0)} °C). Laisse chauffer jusqu'à ${WARM_C} °C minimum, ou roule 10 à 15 min.`; return this.draw(); }
      this.phase = "idle"; this.t = 0; this.t0 = null;
    }
    const now = Date.now();
    if (this.phase === "idle") {
      if (rpm > 1100 || pedal > 25) { this.msg = "Ne touche pas l'accélérateur : laisse au ralenti."; this.t = 0; this.t0 = null; this.samples.idle = []; return this.draw(); }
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
      this.el.innerHTML = `<small>Le test mesure la stabilité du ralenti, la pression de rampe, la vanne EGR et le débit d'air, au ralenti puis à 2 500 tr/min, et en déduit la cause la plus probable.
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

function vals(arr, k) { return arr.map(v => v[k]).filter(x => x != null); }
function avg(arr, k) { const a = vals(arr, k); return a.length ? a.reduce((s, x) => s + x, 0) / a.length : null; }
function sd(arr, k) {
  const a = vals(arr, k); if (a.length < 3) return null;
  const m = a.reduce((s, x) => s + x, 0) / a.length;
  return Math.sqrt(a.reduce((s, x) => s + (x - m) ** 2, 0) / a.length);
}

function verdict(S) {
  const n = (x, d = 0) => x == null ? "–" : x.toFixed(d);
  const rpmI = avg(S.idle, "rpm"), rpmSd = sd(S.idle, "rpm");
  const railI = avg(S.idle, "rail"), railSd = sd(S.idle, "rail"), railH = avg(S.hold, "rail");
  const egrI = avg(S.idle, "egr_err"), egrH = avg(S.hold, "egr_err");
  const mafI = avg(S.idle, "maf"), mafH = avg(S.hold, "maf");

  const rows = [["Régime moyen", n(rpmI) + (rpmSd != null ? ` (± ${n(rpmSd)})` : ""), n(avg(S.hold, "rpm"))]];
  if (railI != null) rows.push(["Pression de rampe", `${n(railI)} MPa${railSd != null ? ` (± ${n(railSd, 1)})` : ""}`, railH == null ? "–" : `${n(railH)} MPa`]);
  if (egrI != null) rows.push(["Écart EGR (réel − consigne)", `${egrI > 0 ? "+" : ""}${n(egrI)} %`, egrH == null ? "–" : `${egrH > 0 ? "+" : ""}${n(egrH)} %`]);
  if (mafI != null) rows.push(["Débit d'air (MAF)", `${n(mafI, 1)} g/s`, mafH == null ? "–" : `${n(mafH, 1)} g/s`]);

  const V = [], add = (level, t, d) => V.push({ level, t, d });

  if (rpmSd != null && rpmSd > 25)
    add("warn", "Ralenti instable", `Le régime varie de ± ${n(rpmSd)} tr/min (normal : moins de ± 15). Causes fréquentes sur 1KD : injecteur avec trop de retour, joint d'injecteur qui fuit, air dans le gasoil, filtre à gasoil colmaté.
      À faire : test de retour des injecteurs (leak-off), et purge du circuit après changement du filtre.`);

  if (railI == null) {
    add("info", "Pression de rampe non disponible", "Le calculateur ne donne pas la pression de rampe en OBD générique : le test se limite au régime et à l'EGR. Un outil compatible Toyota (Techstream) affiche les données détaillées d'injection.");
  } else {
    if (railI < 22)
      add("warn", "Pression de rampe basse au ralenti", `${n(railI)} MPa pour ≈ 25–45 MPa attendus. Filtre à gasoil colmaté, air dans le circuit, vanne SCV de la pompe HP, ou injecteur qui renvoie trop de gasoil.`);
    if (railSd != null && railSd > 3)
      add("warn", "Pression de rampe instable", `Elle varie de ± ${n(railSd, 1)} MPa au ralenti. Souvent la vanne SCV (gasoil sale ou eau), un filtre colmaté ou de l'air dans le circuit. Vide le décanteur d'eau du filtre.`);
    if (railH != null && railH < railI + 10)
      add("warn", "La pression ne monte pas avec le régime", `${n(railI)} → ${n(railH)} MPa entre ralenti et 2 500 tr/min. Pompe HP ou SCV qui n'arrivent pas à suivre, ou fuite interne d'un injecteur.`);
  }

  for (const [ph, e] of [["au ralenti", egrI], ["à 2 500 tr/min", egrH]])
    if (e != null && Math.abs(e) > 20) {
      add("warn", `La vanne EGR ne suit pas la consigne ${ph}`, `Écart moyen ${e > 0 ? "+" : ""}${n(e)} %. Sur le 1KD-FTV, c'est presque toujours la vanne EGR et l'entrée du collecteur d'admission encrassées par la calamine : démontage et nettoyage.`);
      break;
    }

  if (mafI != null && mafH != null && mafH < mafI * 1.5)
    add("info", "Débit d'air qui augmente peu", `${n(mafI, 1)} → ${n(mafH, 1)} g/s. Filtre à air bouché, MAF encrassé, ou EGR qui reste ouverte. Contrôle d'abord le filtre à air.`);

  if (!V.some(x => x.level === "warn"))
    add("info", "Injection et EGR normales à vide", "Rien d'anormal au ralenti et à 2 500 tr/min. Le turbo, lui, se juge en charge : lance un enregistrement pendant une accélération franche en 2e/3e (sur route sûre). En forte charge, attends ≈ 0,8 à 1,2 bar de pression turbo.");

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
