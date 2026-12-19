# Prado OBD — données moteur en temps réel

Tableau de bord OBD-II pour la Toyota Prado 2008 4.0 essence (1GR-FE, V6), sur PC Windows.
Auteur : Tidiany Alassane Diagana

## Application Windows (le plus simple)

L'appli s'ouvre dans sa propre fenêtre, sans navigateur, et sans installer Python.

1. Sur GitHub, onglet **Releases** → **Prado OBD – application Windows** → télécharge **`Prado OBD.exe`**.
2. Double-clique dessus. Au premier lancement, Windows peut afficher « Windows a protégé votre ordinateur » :
   clique sur **Informations complémentaires** → **Exécuter quand même** (l'appli n'est pas signée, c'est normal).
3. L'écran de démarrage propose :
   - **Simulation** : pour tout essayer sans voiture ;
   - **Voiture** : choisis le port COM de l'adaptateur (★ = port qui ressemble à un adaptateur OBD), puis
     **Se connecter**. Les options avancées permettent de forcer le protocole ou la vitesse.
4. Dans le tableau de bord : **⇦ Changer de mode** revient à l'écran de démarrage, **📁 Trajets** ouvre le dossier
   des enregistrements (`Documents\Prado OBD\trajets`).

L'appli utilise WebView2, déjà présent sur Windows 10 et 11 à jour.
Chaque modification du dossier `pc/` sur GitHub reconstruit automatiquement le `.exe` (onglet **Actions**).

Depuis les sources (avec Python) : `pip install -r requirements-app.txt`, puis double-clic sur `lancer_appli.bat`.

---

## Version navigateur (ancienne méthode)

### 1. Installation (une seule fois)

1. Installer Python 3.10 ou plus récent (https://www.python.org), en cochant **« Add Python to PATH »**.
2. Ouvrir un terminal dans ce dossier, puis :
   ```
   pip install -r requirements.txt
   ```

### 2. Tester sans voiture

Double-clic sur `lancer_simulation.bat` (ou `python prado_obd.py --sim`), puis ouvrir **http://localhost:5000**.
La simulation reproduit volontairement un mélange pauvre sur le banc 1 et deux codes défaut, pour voir les alertes.

### 3. Brancher sur la Prado

**Adaptateur recommandé** : un ELM327 de bonne qualité, en USB ou en Bluetooth classique, par exemple
**Vgate vLinker FS (USB)**, **vLinker MC+** ou **OBDLink SX / LX**. Évite les clones « ELM327 v1.5 » très bon marché :
ils posent souvent problème avec les protocoles anciens (ISO 9141 / KWP2000) qu'utilisent certaines Prado de 2008.

1. La prise OBD-II se trouve sous le tableau de bord, côté conducteur, au-dessus des pédales.
2. Brancher l'adaptateur, mettre le contact (ou démarrer le moteur).
3. Trouver le port :
   - **USB** : Gestionnaire de périphériques → *Ports (COM et LPT)* → ex. `COM3`.
   - **Bluetooth** : appairer l'adaptateur dans Windows (code souvent `1234` ou `0000`), puis
     Paramètres Bluetooth → *Plus d'options Bluetooth* → onglet **Ports COM** → port **Sortant** (ex. `COM5`).
4. Double-clic sur `lancer_voiture.bat` et taper le port, ou :
   ```
   python prado_obd.py --port COM5
   ```
5. Ouvrir **http://localhost:5000**.

Si la connexion échoue, essayer de forcer le protocole :
`--protocol 3` (ISO 9141-2), `--protocol 5` (KWP2000 rapide) ou `--protocol 6` (CAN 500k).
Ajouter `--baud 38400` pour certains adaptateurs Bluetooth.

## 4. Ce que fait l'application

| Bloc | Contenu |
|---|---|
| Jauges | Régime, vitesse, température moteur, tension batterie, charge |
| Diagnostic en direct | Alertes automatiques : surchauffe, charge alternateur, mélange pauvre/riche par banc, écart entre bancs, MAF faible au ralenti |
| Fuel trims | Corrections courte/longue des deux bancs du V6 |
| Sondes O2 | Courbe des 60 dernières secondes (amont/aval) + sondes A/F si présentes |
| Codes défaut | Lecture et effacement (avec confirmation) |
| Enregistrement | Bouton « Enregistrer le trajet » → fichier CSV dans `logs/`, ouvrable dans Excel |

Seuls les paramètres que la voiture fournit réellement sont affichés.

## 5. Lire les résultats pour un problème moteur

- **Correction totale (courte + longue) > +10 %** sur un banc : mélange pauvre → chercher une prise d'air
  (durites, joint de collecteur d'admission), MAF encrassé (nettoyant spécial MAF), pompe/filtre à essence.
- **Un seul banc en cause** : le problème est d'un côté du moteur (injecteur, prise d'air locale).
  Banc 1 = côté du cylindre n°1.
- **Les deux bancs pauvres** : plutôt cause commune (MAF, pression d'essence).
- **Tension < 13,2 V moteur tournant** : alternateur ou courroie.
- Toujours enregistrer un trajet (ralenti 2 min, puis 2 500 tr/min, puis route) avant de conclure.

## 6. Sécurité

- Ne regarde pas l'écran en conduisant : lance l'enregistrement, roule, puis analyse le CSV à l'arrêt,
  ou fais regarder un passager.
- Débrancher l'adaptateur quand la voiture reste garée longtemps (il consomme un peu la batterie).
- L'application ne modifie rien dans le calculateur, sauf l'effacement des codes défaut (sur confirmation).

## 7. Diagnostic avancé

- **Test moteur guidé** : moteur chaud, voiture à l'arrêt. 60 s de ralenti puis 30 s à 2 500 tr/min ; l'application compare les corrections et donne la cause probable.
- **Lire les codes** affiche les codes confirmés **et en attente**, en français, et les **données figées** au moment du défaut.
