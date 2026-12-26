"""Client Jellyfin + API StreamFlix v1 (bibliothèque standard uniquement)."""
import http.client, json, os, shutil, socket, urllib.error, urllib.parse, urllib.request, uuid
import xbmc, xbmcaddon, xbmcvfs
ADDON = xbmcaddon.Addon("script.applekodi")
PROFIL = xbmcvfs.translatePath(ADDON.getAddonInfo("profile"))
CHEMIN = xbmcvfs.translatePath(ADDON.getAddonInfo("path"))

def journal(m, niveau=xbmc.LOGINFO): xbmc.log("[APPLEKODI] " + str(m), niveau)

class Erreur(Exception):
    def __init__(self, code, texte=""): super().__init__(f"{code} {texte}"); self.code = code

def lire(nom, defaut=None):
    try:
        with open(os.path.join(PROFIL, nom), encoding="utf8") as f: return json.load(f)
    except (OSError, ValueError): return defaut

def ecrire(nom, d):
    os.makedirs(PROFIL, exist_ok=True); p = os.path.join(PROFIL, nom)
    with os.fdopen(os.open(p + ".tmp", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf8") as f: json.dump(d, f, ensure_ascii=False)
    os.replace(p + ".tmp", p)

def effacer(nom):
    try: os.remove(os.path.join(PROFIL, nom))
    except OSError: pass

class _Redirection(urllib.request.HTTPRedirectHandler):
    """urllib renverrait le jeton à l'adresse de redirection : on ne suit que le même hôte, jamais de https vers http."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        a, b = urllib.parse.urlsplit(req.full_url), urllib.parse.urlsplit(newurl)
        if a.hostname != b.hostname or (a.scheme, b.scheme) == ("https", "http"): return None
        return super().redirect_request(req, fp, code, msg, headers, newurl)
OUVREUR = urllib.request.build_opener(_Redirection)

class Api:
    def __init__(self, base=None):
        s = lire("session.json", {}) or {}
        self.appareil = s.get("appareil") or uuid.uuid4().hex
        self.jeton, self.uid, self.nom = s.get("jeton", ""), s.get("uid", ""), s.get("nom", "")
        self.base = (base or xbmcaddon.Addon("script.applekodi").getSetting("serveur") or "").strip().rstrip("/")
        if self.base and "://" not in self.base: self.base = "http://" + self.base
        if s.get("serveur") and s["serveur"] != self.base: self.jeton = ""      # le jeton ne part jamais vers un autre serveur
    @property
    def pret(self): return bool(self.base and self.jeton and self.uid)
    def entete(self):
        h = f'MediaBrowser Client="Apple Kodi TV", Device="Kodi {socket.gethostname()}", DeviceId="{self.appareil}", Version="{ADDON.getAddonInfo("version")}"'
        return h + (f', Token="{self.jeton}"' if self.jeton else "")
    def appel(self, chemin, corps=None, methode=None, delai=20, **q):
        u = self.base + chemin
        if q: u += "?" + urllib.parse.urlencode({k: v for k, v in q.items() if v is not None})
        r = urllib.request.Request(u, data=None if corps is None else json.dumps(corps).encode(), method=methode or ("GET" if corps is None else "POST"),
                                   headers={"Authorization": self.entete(), "Content-Type": "application/json", "Accept": "application/json"})
        try:
            with OUVREUR.open(r, timeout=delai) as f: d = f.read()
        except urllib.error.HTTPError as e: raise Erreur(e.code, chemin)
        except (OSError, ValueError, http.client.HTTPException) as e: raise Erreur(0, f"{chemin} : {type(e).__name__}")
        try: return json.loads(d) if d else None
        except ValueError: return None
    def anonyme(self, chemin, **k):
        """Appel sans jeton : pour un serveur qu'on ne connaît pas encore."""
        j, self.jeton = self.jeton, ""
        try: return self.appel(chemin, **k)
        finally: self.jeton = j
    def sf(self, chemin, **q): return self.appel("/StreamFlix/Api/v1/" + chemin, **q)
    def _ouvrir(self, a):
        self.jeton, self.uid, self.nom = a["AccessToken"], a["User"]["Id"], a["User"]["Name"]
        ecrire("session.json", {"appareil": self.appareil, "jeton": self.jeton, "uid": self.uid, "nom": self.nom, "serveur": self.base})
        from . import rangees; rangees.effacer_caches(); rangees.actualiser()
    def connecter(self, nom, mdp): self.jeton = ""; self._ouvrir(self.appel("/Users/AuthenticateByName", {"Username": nom, "Pw": mdp}))
    def rapide(self): self.jeton = ""; return self.appel("/QuickConnect/Initiate", methode="POST", corps={})
    def rapide_fini(self, secret):
        if not (self.appel("/QuickConnect/Connect", secret=secret) or {}).get("Authenticated"): return False
        self._ouvrir(self.appel("/Users/AuthenticateWithQuickConnect", {"Secret": secret})); return True
    def deconnecter(self):
        if self.jeton:
            try: self.appel("/Sessions/Logout", methode="POST", corps={}, delai=5)
            except Erreur: pass
        self.jeton, self.uid, self.nom = "", "", ""; ecrire("session.json", {"appareil": self.appareil})
        for f in ("accueil.json",): effacer(f)
        from . import rangees; rangees.effacer_caches(); rangees.actualiser()
        shutil.rmtree(os.path.join(xbmcvfs.translatePath("special://temp/"), "applekodi"), ignore_errors=True)   # sous-titres de l'ancien compte
    def image(self, iid, genre, tag, idx=None, **q):
        q.update(tag=tag, quality=q.get("quality", 88)); return f"{self.base}/Items/{iid}/Images/{genre}{'' if idx is None else f'/{idx}'}?" + urllib.parse.urlencode(q)
    def affiche(self, i):
        t = (i.get("ImageTags") or {}).get("Primary")
        if i.get("Type") == "Episode" and i.get("SeriesPrimaryImageTag"): return self.image(i["SeriesId"], "Primary", i["SeriesPrimaryImageTag"], fillWidth=260, fillHeight=390)
        return self.image(i["Id"], "Primary", t, fillWidth=260, fillHeight=390) if t else ""
    def fond(self, i, large=1920):
        if i.get("BackdropImageTags"): return self.image(i["Id"], "Backdrop", i["BackdropImageTags"][0], 0, maxWidth=large)
        if i.get("ParentBackdropImageTags") and i.get("ParentBackdropItemId"): return self.image(i["ParentBackdropItemId"], "Backdrop", i["ParentBackdropImageTags"][0], 0, maxWidth=large)
        t = (i.get("ImageTags") or {}); return self.image(i["Id"], "Primary", t["Primary"], maxWidth=large) if t.get("Primary") and i.get("Type") == "Episode" else ""
    def logo(self, i):
        t = (i.get("ImageTags") or {}).get("Logo")
        if t: return self.image(i["Id"], "Logo", t, maxWidth=560, maxHeight=190)
        if i.get("ParentLogoImageTag"): return self.image(i.get("ParentLogoItemId") or i["SeriesId"], "Logo", i["ParentLogoImageTag"], maxWidth=560, maxHeight=190)
        return ""
