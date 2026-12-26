<div align="center">
  <img src="docs/banniere.png" alt="Apple Kodi TV">
</div>

<h1 align="center">Apple Kodi TV</h1>

<div align="center">

![Kodi 21 Omega](https://img.shields.io/badge/Kodi-21%20Omega-17B2E7?style=for-the-badge&logo=kodi&logoColor=white)
![Plateformes](https://img.shields.io/badge/Windows%20%7C%20macOS%20%7C%20Linux%20%7C%20Android-555?style=for-the-badge)
![Python 3](https://img.shields.io/badge/Python-3-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Licence](https://img.shields.io/badge/Licence-GPL--3.0%20%2F%20Apache--2.0-blue?style=for-the-badge)

</div>

<p align="center"><i>Un thème et deux applications pour transformer Kodi en box TV de salon, sur tous vos appareils.</i></p>

> **Ce que contient ce dépôt :** un thème Kodi, une application Jellyfin et une application YouTube. Il ne contient aucun film, aucune série et aucun compte : il faut votre propre serveur Jellyfin.

---

## Aperçu

<table>
  <tr>
    <td width="50%" align="center"><img src="docs/captures/accueil.jpg" alt="Accueil"><br>Accueil</td>
    <td width="50%" align="center"><img src="docs/captures/jellyfin.jpg" alt="Application Jellyfin"><br>Application Jellyfin</td>
  </tr>
  <tr>
    <td width="50%" align="center"><img src="docs/captures/jellyfin-top10.jpg" alt="Top 10 de Jellyfin"><br>Top 10 de Jellyfin</td>
    <td width="50%" align="center"><img src="docs/captures/youtube.jpg" alt="Application YouTube"><br>Application YouTube</td>
  </tr>
  <tr>
    <td width="50%" align="center"><img src="docs/captures/parametres.jpg" alt="Paramètres"><br>Paramètres</td>
    <td width="50%" align="center"><img src="docs/captures/quitter.jpg" alt="Écran Quitter"><br>Écran Quitter</td>
  </tr>
</table>

<sub>Captures faites dans Kodi 21.2, avec le serveur de démonstration de Jellyfin et les films libres de Blender Studio.</sub>

---

## Sommaire

- [Le projet](#le-projet)
- [Prérequis](#prérequis)
- [Installation](#installation)
- [Première utilisation](#première-utilisation)
- [Mettre à jour](#mettre-à-jour)
- [Développement](#développement)
- [Organisation des dossiers](#organisation-des-dossiers)
- [Vie privée](#vie-privée)
- [Licences et crédits](#licences-et-crédits)

---

## Le projet

| Module | Identifiant Kodi | Rôle |
|--------|------------------|------|
| **Thème Apple Kodi TV** | `skin.applekodi.tv` | Habillage de Kodi inspiré de tvOS, dérivé d'[AppTV](https://github.com/wyrm65/skin.apptv) |
| **Jellyfin** | `script.applekodi` | Interface native pour un serveur Jellyfin, sans navigateur intégré |
| **YouTube** | `script.applekodi.youtube` | Interface YouTube pour télévision, inspirée de SmartTube |

### Thème

- Accueil avec vitrine plein écran, barre d'applications et rangées Jellyfin (à reprendre, prochains épisodes, ajouts récents).
- Lecteur, réglages, clavier, dialogues et vues vidéo redessinés.
- Écran « Quitter » avec arrêt programmé, et page Accessibilité.

### Jellyfin

- Recherche automatique du serveur sur le réseau, connexion par mot de passe ou Quick Connect.
- Bannière, Top 10, reprise de lecture, favoris, collections, choix de la saison et de l'épisode.
- Lecture par le lecteur de Kodi, avec position synchronisée sur le serveur.
- Choix de la piste audio, des sous-titres et du débit.
- Conversion de l'AV1 par le serveur, utile sur un appareil sans décodeur AV1.

### YouTube

- Sections, abonnements, historique, playlists, chapitres et commentaires. Pas de Shorts.
- Connexion par QR code.
- Vitesse de lecture, qualité, passages sponsorisés sautés avec SponsorBlock.
- Bouton Cast : la télévision reçoit les vidéos envoyées depuis l'application YouTube du téléphone (Linux et macOS).

### Fonctionnement

```mermaid
flowchart LR
    T[Thème Apple Kodi TV] --> J[script.applekodi]
    T --> Y[script.applekodi.youtube]
    J --> S[(Serveur Jellyfin)]
    Y --> A[plugin.video.youtube]
    P[Téléphone, bouton Cast] --> Y
    J --> K[Lecteur de Kodi]
    A --> K
```

---

## Prérequis

### Sur l'appareil relié à la télévision

| Élément | Détail |
|---------|--------|
| Kodi | **21 (Omega)**, sur Windows, macOS, Linux, LibreELEC ou Android / Android TV |
| Addon YouTube | `plugin.video.youtube` 7.0 ou plus, depuis le dépôt officiel de Kodi |
| HD sur YouTube | L'addon InputStream Adaptive. Sous Debian et Ubuntu : `sudo apt install kodi-inputstream-adaptive` |
| Bouton Cast | Linux ou macOS, avec `/usr/bin/python3`. Ailleurs, tout le reste fonctionne sans lui |

Le **dossier de Kodi**, cité plus bas, dépend du système :

| Système | Dossier de Kodi |
|---------|-----------------|
| Windows | `%APPDATA%\Kodi` |
| macOS | `~/Library/Application Support/Kodi` |
| Linux, LibreELEC | `~/.kodi` |
| Android | `Android/data/org.xbmc.kodi/files/.kodi` |

Le thème dépend aussi de `script.skinvariables`, `script.favourites`, `resource.uisounds.apptv` et `resource.images.classificationicons.colour`, tous présents dans le dépôt officiel de Kodi.

### Côté serveur

- Un serveur **Jellyfin** accessible depuis l'appareil.
- Facultatif : le plugin [StreamFlix](https://github.com/streamflix-dev/jellyfin-streamflix). Il fournit la bannière, le Top 10, les profils et les repères d'intro et de générique. Sans lui, l'application compose l'accueil avec l'API standard de Jellyfin.

### Pour construire le projet

La construction se fait sur un ordinateur **Windows, macOS ou Linux**, avec Python 3.12 ou plus :

```bash
python -m pip install pillow numpy
```

Selon le système, la commande s'appelle `python`, `python3` (macOS, Linux) ou `py` (Windows).

---

## Installation

### 1. Construire les paquets

Le dépôt ne contient que les sources modifiées d'AppTV. Téléchargez d'abord `skin.apptv.zip` depuis la [version v1.8.0Alpha3](https://github.com/wyrm65/skin.apptv/releases/tag/v1.8.0Alpha3), placez-le dans le dossier du projet, puis :

```bash
python construire.py skin.apptv.zip
```

Les trois zips à installer arrivent dans `dist/`.

### 2. Installer dans Kodi

1. Installez l'addon **YouTube** depuis le dépôt officiel, et configurez-le.
2. Dans **Paramètres → Système → Extensions**, autorisez les **sources inconnues**.
3. Copiez les trois zips de `dist/` sur l'appareil : clé USB, partage réseau ou téléchargement.
4. Dans **Extensions → Installer depuis un fichier zip**, installez dans cet ordre :
   1. `script.applekodi-….zip`
   2. `script.applekodi.youtube-….zip`
   3. `skin.applekodi.tv-….zip`
5. Acceptez le changement de thème.

### 3. Ajouter les deux tuiles à l'accueil

Arrêtez Kodi, puis ajoutez ces lignes entre `<settings>` et `</settings>` dans `userdata/addon_data/skin.applekodi.tv/settings.xml`, dans le [dossier de Kodi](#sur-lappareil-relié-à-la-télévision) :

```xml
<setting id="home-movie" type="bool">true</setting>
<setting id="CustomMovies.1.Label" type="string">Jellyfin</setting>
<setting id="CustomMovies.1.Icon" type="string">special://home/addons/script.applekodi/resources/tuile.png</setting>
<setting id="CustomMovies.1.Path" type="string">RunScript(script.applekodi)</setting>
<setting id="CustomMovies.2.Label" type="string">YouTube</setting>
<setting id="CustomMovies.2.Icon" type="string">special://home/addons/script.applekodi.youtube/resources/icon.png</setting>
<setting id="CustomMovies.2.Path" type="string">RunScript(script.applekodi.youtube)</setting>
```

Si un de ces réglages existe déjà, remplacez-le. Kodi doit rester arrêté pendant la modification, sinon il réécrit le fichier en quittant.

### 4. Facultatif : vitesse 2x sur YouTube

Copiez `extensions/youtube/userdata/advancedsettings.xml` dans le sous-dossier `userdata` du dossier de Kodi. Si le fichier existe déjà, ajoutez-y seulement la ligne `<maxtempo>`.

---

## Première utilisation

**Jellyfin.** Ouvrez la tuile, choisissez le serveur trouvé ou saisissez son adresse (`192.168.1.20`, `jellyfin.maison.fr`), puis connectez-vous.

**YouTube.** L'application s'ouvre sans compte. Pour vous connecter, choisissez **Se connecter** et scannez le QR code.

**Cast (Linux et macOS).** Le téléphone et la télévision doivent être sur le même réseau. Le nom affiché se change dans les réglages de l'addon. Si la télévision n'apparaît pas, utilisez **Associer un téléphone**, qui donne un code TV.

---

## Mettre à jour

La méthode est la même sur tous les appareils où Kodi est installé :

1. Récupérez la nouvelle version du projet et relancez `python construire.py skin.apptv.zip`.
2. Copiez les trois zips de `dist/` sur l'appareil.
3. Dans Kodi, ouvrez **Extensions → Installer depuis un fichier zip** et installez-les dans le même ordre que la première fois, par-dessus l'ancienne version.
4. Redémarrez Kodi.

La connexion Jellyfin, le compte YouTube et les réglages sont conservés. Pour revenir en arrière, réinstallez les zips précédents : gardez-en une copie avant de reconstruire.

---

## Développement

Les écrans XML et une partie des images sont **générés** : modifiez les générateurs, pas les fichiers produits.

| Pour modifier | Fichier |
|---------------|---------|
| Le thème | `theme/etapes/*.py`, `theme/sources/` |
| Les écrans Jellyfin | `extensions/jellyfin/generateurs/` |
| Les écrans YouTube | `extensions/youtube/generateurs/` |
| Le code des applications | `extensions/*/script.*/resources/lib/` |
| Le logo de l'application Jellyfin | `extensions/jellyfin/generateurs/gen_marque.py`, à lancer à part |

Relancez ensuite `python construire.py`. Sans `skin.apptv.zip`, il reconstruit tout sauf le zip du thème.

---

## Organisation des dossiers

```text
.
├── construire.py               Construit les zips dans dist/
├── extensions/
│   ├── jellyfin/               Application Jellyfin
│   │   ├── generateurs/        Scripts qui écrivent les écrans et images
│   │   └── script.applekodi/   L'addon Kodi
│   └── youtube/                Application YouTube
│       ├── correctif_youtube.py
│       ├── generateurs/
│       ├── script.applekodi.youtube/
│       └── userdata/           Réglage avancé de Kodi (vitesse 2x)
├── theme/
│   ├── etapes/                 Transformations appliquées à AppTV
│   └── sources/                AppTV modifié, fenêtres refaites, images
└── docs/                       Images du README
```

---

## Vie privée

- Les jetons de connexion restent sur l'appareil, dans `userdata/addon_data/`, dans le dossier de Kodi. Ne publiez jamais ce dossier.
- L'application YouTube interroge deux services tiers, désactivables dans ses réglages : SponsorBlock, qui ne reçoit que les 4 premiers caractères de l'empreinte de la vidéo, et Return YouTube Dislike, qui reçoit l'identifiant de la vidéo.

---

## Licences et crédits

| Partie | Licence |
|--------|---------|
| `extensions/` et scripts du projet | [GPL-3.0](LICENSE) |
| Thème dérivé d'[AppTV](https://github.com/wyrm65/skin.apptv), par Wyrm | [Apache 2.0](theme/sources/apptv/LICENSE.txt) |
| Police [Inter](https://rsms.me/inter/) | [OFL](extensions/jellyfin/script.applekodi/resources/fonts/OFL-Inter.txt) |
| Police InterCJKSC ([Spoqa Han Sans](https://github.com/spoqa/spoqa-han-sans) + Inter), reprise d'AppTV | [OFL](theme/sources/apptv/fonts/OFL-InterCJKSC.txt) |
| Avatars : [Noto Emoji](https://github.com/googlefonts/noto-emoji), par Google | [Apache 2.0](https://github.com/googlefonts/noto-emoji/blob/main/LICENSE) |
| [Segno](https://github.com/heuer/segno) (QR codes) | [BSD](extensions/youtube/script.applekodi.youtube/resources/lib/segno/LICENSE) |

