# Prado OBD

Lecture des données moteur en temps réel (OBD-II / ELM327) pour la Toyota Prado 2008 4.0.
Auteur : Tidiany Alassane Diagana

- **Version iPhone** : `index.html` à la racine, publiée avec GitHub Pages, à ouvrir dans l'app Bluefy avec un adaptateur BLE.
- **Version PC (Windows)** : dossier [`pc/`](pc/), Python + navigateur.

Voir `pc/README.md` pour l'installation sur PC.

## iPhone

1. Installer **Bluefy** (App Store).
2. Ouvrir l'adresse GitHub Pages du dépôt dans Bluefy.
3. Brancher l'adaptateur BLE sur la prise OBD, mettre le contact, puis **Connecter l'adaptateur**.

Le bouton **Mode simulation** permet de tester sans voiture.

## Nouveautés

- **Test moteur guidé** : mesure les corrections carburant au ralenti puis à 2 500 tr/min et donne la cause la plus probable (prise d'air, manque d'essence, MAF, un seul banc…).
- **Codes en attente** (mode 07) en plus des codes confirmés, avec explication en français, causes fréquentes sur 1GR-FE et quoi vérifier en premier.
- **Données au moment du défaut** (freeze frame, mode 02) : régime, température, corrections… au moment où le code a été enregistré.

Le fichier `diag.js` contient ce module commun ; une copie identique est dans `pc/static/diag.js`.
