# Prado OBD

Lecture des données moteur en temps réel (OBD-II / ELM327) pour la Toyota Prado 2008 3.0 D-4D diesel (1KD-FTV).
Auteur : Tidiany Alassane Diagana

- **Version iPhone** : `index.html` à la racine, publiée avec GitHub Pages, à ouvrir dans l'app Bluefy avec un adaptateur BLE.
- **Version PC (Windows)** : application `Prado.OBD.exe` dans l'onglet **Releases** (sources dans [`pc/`](pc/)).

Voir `pc/README.md` pour l'installation sur PC.

## iPhone

1. Installer **Bluefy** (App Store).
2. Ouvrir l'adresse GitHub Pages du dépôt dans Bluefy.
3. Brancher l'adaptateur BLE sur la prise OBD, mettre le contact, puis **Connecter l'adaptateur**.

Le bouton **Mode simulation** permet de tester sans voiture.

## Ce que l'appli surveille (diesel 1KD-FTV)

- **Turbo** (pression d'admission − pression atmosphérique), **pression de rampe** common rail, **vanne EGR** (consigne et écart), débit d'air, températures, batterie.
- **Test moteur guidé** : ralenti puis 2 500 tr/min à l'arrêt ; juge la stabilité du ralenti, la pression de rampe, l'EGR et le débit d'air.
- **Codes défaut** confirmés et en attente, expliqués en français pour le 1KD-FTV (injection, turbo, EGR, préchauffage…), avec les **données au moment du défaut**.

Le fichier `diag.js` contient ce module commun ; une copie identique est dans `pc/static/diag.js`.
