import time
import re, xbmcgui
from . import accueil, police
from .api import Api
from .connexion import connexion
D = xbmcgui.Dialog(); N = "Jellyfin"
def lancer(args):
    if args[:1] == ["police"]: D.notification(N, "Police installée" if police.installer() else "Ce thème n'est pas modifiable"); return
    if args[:1] == ["deconnexion"]: Api().deconnecter(); D.notification(N, "Déconnecté"); return
    if args[:1] == ["connexion"]:
        if connexion(): D.notification(N, "Connecté")
        return
    w = xbmcgui.Window(10000)
    if args[:1] == ["ouvrir"] and re.fullmatch(r"[0-9a-fA-F-]{32,36}", (args[1:] or [""])[0]): w.setProperty("applekodi.element", args[1])
    else: w.clearProperty("applekodi.element")
    try:
        if time.time() - float(w.getProperty("applekodi.ouvert") or 0) < 4:              # déjà ouvert : on ramène sa fenêtre
            w.setProperty("applekodi.montrer", "1"); return
    except ValueError: pass
    w.setProperty("applekodi.ouvert", str(time.time()))
    try:
        api = Api()
        while True:
            if not api.pret: api = connexion()
            if not api or not accueil.ouvrir(api): break
            api = Api(); api.jeton = ""                                         # session expirée ou changement d'utilisateur : nouvel objet, ancien jeton abandonné
    finally: w.clearProperty("applekodi.ouvert"); w.clearProperty("applekodi.element")
