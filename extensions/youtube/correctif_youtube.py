#!/usr/bin/env python3
"""Correctif pour plugin.video.youtube 7.4.4 : la vidéo s'arrêtait au bout d'une minute.
YouTube refuse (403) la suite des flux du client « android_vr » ; on ne s'en sert plus pour l'image et le son,
il reste utilisé pour l'historique. Voir les tickets 1481 et 1483 du projet. Peut être relancé sans risque.
À lancer sur l'appareil où Kodi est installé (Windows, macOS, Linux), Kodi fermé.
Usage : python correctif_youtube.py            (annuler : --annuler)"""
import os, re, shutil, sys
KODI = ("~/.kodi", "~/.var/app/tv.kodi.Kodi/data", "~/Library/Application Support/Kodi", "$APPDATA/Kodi", "$LOCALAPPDATA/Packages/XBMCFoundation.Kodi_4n2hpmxwrvr6p/LocalCache/Roaming/Kodi")
K = next((k for k in (os.path.expandvars(os.path.expanduser(x)) for x in KODI) if os.path.isdir(k + "/addons/plugin.video.youtube")), None)
if not K: sys.exit("addon YouTube introuvable : installe-le d'abord dans Kodi")
D = K + "/addons/plugin.video.youtube"; S = K + "/userdata/addon_data/script.applekodi.youtube/request_client-origine.py"
F = D + "/resources/lib/youtube_plugin/youtube/client/request_client.py"
v = re.search(r'id="plugin.video.youtube".*?version="([^"]+)"', open(D + "/addon.xml", encoding="utf8").read(), re.S).group(1)
if not v.startswith("7.4.4"): sys.exit(f"version {v} : correctif prévu pour 7.4.4, rien n'est modifié")
if "--annuler" in sys.argv: shutil.copy2(S, F); sys.exit("fichier d'origine remis")
s = open(F, encoding="utf8").read(); m = re.search(r"\n        'android_vr': \{\n(.*?)\n        \},", s, re.S)
if not m: sys.exit("bloc android_vr introuvable, rien n'est modifié")
if "'_use_adaptive'" in m.group(1): sys.exit("déjà corrigé (ou réglé autrement) : " + re.search(r"'_use_adaptive'.*", m.group(1)).group(0))
os.makedirs(os.path.dirname(S), exist_ok=True); shutil.copy2(F, S)
a = m.start(1); s = s[:a] + "            '_use_adaptive': False,\n" + s[a:]; compile(s, F, "exec")
open(F, "w", encoding="utf8").write(s); print("corrigé ; original :", S)
