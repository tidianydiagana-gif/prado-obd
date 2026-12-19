# Prado OBD — données moteur en temps réel

Tableau de bord OBD-II pour la Toyota Prado 2008 3.0 D-4D diesel (1KD-FTV : 4 cylindres, common rail, turbo), sur PC Windows.
Auteur : Tidiany Alassane Diagana

## Application Windows (le plus simple)

L'appli s'ouvre dans sa propre fenêtre, sans navigateur, et sans installer Python.

1. Sur GitHub, onglet **Releases** → **Prado OBD – application Windows** → télécharge **`Prado.OBD.exe`**.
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
La simulation reproduit volontairement une vanne EGR encrassée et une fuite sur une durite de turbo, avec deux codes défaut, pour voir les alertes.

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
| Jauges | Régime, vitesse, température moteur, pression turbo, tension batterie, charge |
| Diagnostic en direct | Alertes : surchauffe, charge alternateur, turbo faible ou en surpression, pression de rampe basse, vanne EGR qui ne suit pas, air d'admission trop chaud |
| Turbo, injection et EGR | Pression turbo, pression de rampe (common rail), EGR commandée et écart EGR, débit d'air |
| 60 dernières secondes | Courbes de la pression de rampe, du turbo et du régime |
| Codes défaut | Lecture et effacement (avec confirmation), explications pour le 1KD-FTV |
| Enregistrement | Bouton « Enregistrer le trajet » → fichier CSV, ouvrable dans Excel |

Seuls les paramètres que la voiture fournit réellement sont affichés. Sur certaines Prado diesel de 2008,
le calculateur donne peu de données en OBD générique : pour le détail de l'injection (correction par
injecteur, débit de retour), il faut un outil compatible Toyota (Techstream).

## 5. Lire les résultats pour un problème moteur (1KD-FTV)

- **Ralenti** : ≈ 700–800 tr/min, stable (variation de moins de ± 15 tr/min). Un ralenti qui « galope »
  oriente vers un injecteur qui renvoie trop de gasoil, un joint d'injecteur qui fuit, ou de l'air dans le gasoil.
- **Pression de rampe** : ≈ 25–45 MPa au ralenti, jusqu'à 120–160 MPa en forte charge. Basse ou instable :
  filtre à gasoil (et décanteur d'eau), vanne SCV de la pompe haute pression, injecteurs.
- **Pression turbo** : ≈ 0 au ralenti, 0,8–1,2 bar en accélération franche. Trop faible : durite de turbo
  ou d'intercooler fendue (traces d'huile), ailettes du turbo (VNT) grippées, EGR restée ouverte.
- **Écart EGR** loin de 0 : vanne EGR et collecteur d'admission encrassés par la calamine, défaut très
  fréquent sur ce moteur.
- **Tension < 13,2 V moteur tournant** : alternateur ou courroie.
- Toujours enregistrer un trajet (ralenti 2 min, 2 500 tr/min à l'arrêt, puis accélérations sur route) avant de conclure.

## 6. Sécurité

- Ne regarde pas l'écran en conduisant : lance l'enregistrement, roule, puis analyse le CSV à l'arrêt,
  ou fais regarder un passager.
- Débrancher l'adaptateur quand la voiture reste garée longtemps (il consomme un peu la batterie).
- L'application ne modifie rien dans le calculateur, sauf l'effacement des codes défaut (sur confirmation).

## 7. Diagnostic avancé

- **Test moteur guidé** : moteur chaud (70 °C minimum), voiture à l'arrêt. 60 s de ralenti puis 30 s à 2 500 tr/min ; l'application juge la stabilité du ralenti, la pression de rampe, la vanne EGR et le débit d'air, et donne la cause probable.
- **Lire les codes** affiche les codes confirmés **et en attente**, en français, et les **données figées** au moment du défaut.
