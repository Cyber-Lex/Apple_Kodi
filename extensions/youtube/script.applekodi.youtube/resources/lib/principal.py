import os, time
import xbmcaddon, xbmcgui, xbmcvfs
from . import accueil, connexion

ADDON = xbmcaddon.Addon("script.applekodi.youtube")
CHEMIN = xbmcvfs.translatePath(ADDON.getAddonInfo("path"))
PROFIL = xbmcvfs.translatePath(ADDON.getAddonInfo("profile"))
MARQUE = os.path.join(PROFIL, "connecte-par-applekodi")     # aucune donnée dedans : seulement la date

def lancer(args):
    if args[:1] == ["code"]:
        from . import codetv; codetv.montrer(); return
    w = xbmcgui.Window(10000)
    try:
        if time.time() - float(w.getProperty("vfyt.ouvert") or 0) < 4:      # déjà ouvert : on le ramène
            w.setProperty("vfyt.montrer", "1"); return
    except ValueError: pass
    w.setProperty("vfyt.ouvert", str(time.time()))
    try:
        forcer = args[:1] == ["connexion"]          # sans compte : l'accueil s'ouvre quand même, comme SmartTube
        while True:
            if forcer:
                if connexion.ouvrir(CHEMIN):
                    os.makedirs(PROFIL, exist_ok=True)
                    with open(MARQUE, "w") as m: m.write(time.strftime("%Y-%m-%d %H:%M"))
            if not accueil.ouvrir(CHEMIN): break
            forcer = True
    finally: w.clearProperty("vfyt.ouvert")
