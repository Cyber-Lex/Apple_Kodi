"""Options façon SmartTube, dans un petit fichier JSON relu à la volée (partagé entre l'écran et le service)."""
import json, os, threading
import xbmcaddon, xbmcvfs

FICHIER = os.path.join(xbmcvfs.translatePath(xbmcaddon.Addon("script.applekodi.youtube").getAddonInfo("profile")), "options.json")
DEFAUT = {"suite_auto": True, "repeter": False, "vitesse": 1.0, "vitesse_chaine": False, "vitesses": {}, "qualite": 4,
          "sb": True, "sb_cat": ["sponsor", "selfpromo", "interaction"], "sb_avis": True, "sb_couleurs": True, "dislikes": True,
          "masquer_vues": False, "masquer_direct": False, "chaines_bloquees": {}, "epingles": [], "sections": {},
          "recherches": [], "garder_recherches": True, "page_depart": "accueil"}
_v = threading.Lock(); _cache = {"t": None, "d": dict(DEFAUT)}

def tout():
    with _v:
        try: t = os.stat(FICHIER).st_mtime_ns
        except OSError: t = 0
        if t != _cache["t"]:
            try:
                with open(FICHIER, encoding="utf8") as f: d = json.load(f)
            except (OSError, ValueError): d = {}
            _cache["t"] = t; _cache["d"] = {**json.loads(json.dumps(DEFAUT)), **d}
        return _cache["d"]
def lire(k): return tout().get(k, DEFAUT.get(k))
def ecrire(k, v):
    d = dict(tout()); d[k] = v
    with _v:
        os.makedirs(os.path.dirname(FICHIER), exist_ok=True)
        with open(FICHIER + ".tmp", "w", encoding="utf8") as f: json.dump(d, f, ensure_ascii=False, indent=1)
        os.replace(FICHIER + ".tmp", FICHIER); _cache["t"] = None
def basculer(k): ecrire(k, not lire(k)); return lire(k)
