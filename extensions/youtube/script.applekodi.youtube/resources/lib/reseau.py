"""HTTPS en IPv4 (le Pi n'a pas d'IPv6 routable), connexions réutilisées."""
import http.client, json, socket, ssl, threading, urllib.parse
import xbmc

CTX = ssl.create_default_context()
_local = threading.local()

def journal(m, niveau=xbmc.LOGINFO): xbmc.log("[APPLEKODI-YT] " + str(m), niveau)

class Erreur(Exception):
    def __init__(self, code, texte=""): super().__init__(f"{code} {texte[:200]}"); self.code = code; self.texte = texte

class _Cnx(http.client.HTTPSConnection):
    def connect(self):
        ip = socket.getaddrinfo(self.host, self.port, socket.AF_INET, socket.SOCK_STREAM)[0][4][0]
        s = socket.create_connection((ip, self.port), self.timeout)
        self.sock = CTX.wrap_socket(s, server_hostname=self.host)

def _cnx(hote, delai):
    d = _local.__dict__.setdefault("c", {})
    c = d.get(hote)
    if c is None: c = d[hote] = _Cnx(hote, 443, timeout=delai)
    c.timeout = delai
    return c

def requete(url, donnees=None, entetes=None, methode=None, delai=15, brut=False):
    u = urllib.parse.urlsplit(url); chemin = u.path + ("?" + u.query if u.query else "")
    h = {"Accept-Encoding": "identity", "Connection": "keep-alive"}; h.update(entetes or {})
    corps = None
    if isinstance(donnees, dict) and h.get("Content-Type", "").startswith("application/json"): corps = json.dumps(donnees).encode()
    elif isinstance(donnees, dict): corps = urllib.parse.urlencode(donnees).encode(); h.setdefault("Content-Type", "application/x-www-form-urlencoded")
    elif donnees is not None: corps = donnees
    for essai in (0, 1):
        c = _cnx(u.hostname, delai)
        try:
            c.request(methode or ("POST" if corps is not None else "GET"), chemin, body=corps, headers=h)
            r = c.getresponse(); b = r.read()
            break
        except (http.client.HTTPException, OSError):
            c.close(); _local.c.pop(u.hostname, None)
            if essai: raise Erreur(0, "réseau")
    if brut:
        if r.status != 200: raise Erreur(r.status)
        return b
    t = b.decode("utf8", "replace")
    try: j = json.loads(t) if t else {}
    except ValueError: j = None
    if r.status >= 400: raise Erreur(r.status, t)
    return j
