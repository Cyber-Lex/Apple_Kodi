"""Connexion Google partagée avec l'addon YouTube (plugin.video.youtube).

Les identifiants des clients « YouTube TV » et « YouTube VR » sont lus dans l'addon
YouTube lui-même : rien n'est copié ici. Les jetons sont rangés dans son fichier
access_manager.json (emplacements tv=0, user=1, vr=2, dev=3), pour que la lecture
passe par la même connexion.
"""
import base64, importlib.util, json, os, threading, time
import xbmcaddon, xbmcvfs
from .reseau import requete, Erreur, journal

YT = "plugin.video.youtube"
FICHIER = xbmcvfs.translatePath(f"special://profile/addon_data/{YT}/access_manager.json")
CODE_URL = "https://accounts.google.com/o/oauth2/device/code"
JETON_URL = "https://www.googleapis.com/oauth2/v4/token"
PLACE = {"tv": 0, "vr": 2}
_verrou = threading.Lock()

def clients():
    p = os.path.join(xbmcvfs.translatePath(xbmcaddon.Addon(YT).getAddonInfo("path")), "resources/lib/youtube_plugin/__init__.py")
    spec = importlib.util.spec_from_file_location("vfyt_cles", p); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    r = {}
    for nom, k in (("tv", "youtube-tv"), ("vr", "youtube-vr")):
        d = {c: base64.b64decode(v).decode() for c, v in m.key_sets[k].items() if v}
        cid = d["client_id"]
        if not cid.endswith(".apps.googleusercontent.com"): cid += ".apps.googleusercontent.com"
        r[nom] = (cid, d["client_secret"])
    return r

def _lire():
    try:
        with open(FICHIER, encoding="utf8") as f: return json.load(f)
    except (OSError, ValueError): return {}

def _utilisateur(d):
    am = d.setdefault("access_manager", {}); u = am.setdefault("users", {})
    return u.setdefault(str(am.get("current_user", 0)), {"name": "Default"})

def _ecrire(d):
    os.makedirs(os.path.dirname(FICHIER), exist_ok=True)
    with os.fdopen(os.open(FICHIER + ".vfyt", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf8") as f: json.dump(d, f, indent=4, sort_keys=True)
    os.replace(FICHIER + ".vfyt", FICHIER)

def _parts(v):
    p = (v or "").split("|") if isinstance(v, str) else []
    return (p + ["", "", "", ""])[:4]

def jetons():
    u = _utilisateur(_lire())
    return _parts(u.get("access_token")), _parts(u.get("refresh_token"))

def connecte():
    a, r = jetons(); return bool(r[0])

def acces():
    return jetons()[0][0]

def rafraichir(nom="tv"):
    with _verrou:
        cid, sec = clients()[nom]; i = PLACE[nom]
        d = _lire(); u = _utilisateur(d); a, r = _parts(u.get("access_token")), _parts(u.get("refresh_token"))
        if not r[i]: raise Erreur(401, "pas de connexion")
        j = requete(JETON_URL, {"client_id": cid, "client_secret": sec, "refresh_token": r[i], "grant_type": "refresh_token"})
        a[i] = j["access_token"]; u["access_token"] = "|".join(a); _ecrire(d)
        return a[i]

def demander_code(nom):
    cid, _ = clients()[nom]
    return requete(CODE_URL, {"client_id": cid, "scope": "https://www.googleapis.com/auth/youtube"})

def attendre_jeton(nom, code):
    """None tant que l'utilisateur n'a pas validé ; dict du jeton sinon ; Erreur si refus ou expiration."""
    cid, sec = clients()[nom]
    try: return requete(JETON_URL, {"client_id": cid, "client_secret": sec, "code": code, "grant_type": "http://oauth.net/grant_type/device/1.0"})
    except Erreur as e:
        try: err = json.loads(e.texte).get("error")
        except ValueError: err = None
        if err in ("authorization_pending", "slow_down"): return None
        raise Erreur(e.code, err or e.texte)

def enregistrer(nouveaux):
    """nouveaux = {"tv": jeton, "vr": jeton}. Remplace la connexion précédente (y compris user)."""
    with _verrou:
        d = _lire(); u = _utilisateur(d); a, r = ["", "", "", ""], ["", "", "", ""]
        for nom, j in nouveaux.items(): a[PLACE[nom]] = j.get("access_token", ""); r[PLACE[nom]] = j.get("refresh_token", "")
        u["access_token"] = "|".join(a); u["refresh_token"] = "|".join(r)
        u["token_expires"] = time.time() + min(int(j.get("expires_in", 3600)) for j in nouveaux.values()) - 60
        _ecrire(d); journal("connexion enregistrée : " + ", ".join(f"{k} {'présent' if v.get('refresh_token') else 'absent'}" for k, v in nouveaux.items()))

def etat():
    a, r = jetons()
    return {n: ("présent" if r[i] else "absent") for n, i in (("tv", 0), ("user", 1), ("vr", 2))}
