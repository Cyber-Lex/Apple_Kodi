"""Trouver et reconnaître un serveur Jellyfin."""
import ipaddress, json, re, socket, time, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from .api import Api, Erreur

def locale(hote):
    """Adresse de la maison (ou nom sans point) : le port 8096 en clair y est la norme."""
    try: a = ipaddress.ip_address(hote.strip("[]")); return a.is_private or a.is_loopback or a.is_link_local
    except ValueError: return "." not in hote or hote.lower().endswith((".local", ".lan", ".home", ".home.arpa", ".internal", ".fritz.box"))

def candidats(saisie):
    """« 192.168.1.20 », « maison.fr », « http://x:8096/web/index.html »… -> adresses à essayer, dans l'ordre de préférence."""
    s = re.sub(r"\s+", "", saisie or ""); m = re.match(r"(?i)^(https?)(?::/*|/+)(.*)$", s); proto = m.group(1).lower() if m else ""; s = m.group(2) if m else s
    s = re.split(r"[?#]", s)[0]; s = re.sub(r"(?i)/web(/.*)?$", "", s).rstrip("/")
    if not s or s.startswith("/"): return []
    try: u = urllib.parse.urlsplit("//" + s); hote, port = u.hostname or "", u.port
    except ValueError: return []
    if not hote or not re.fullmatch(r"[\w.:%-]+", hote): return []
    h = f"[{hote}]" if ":" in hote else hote; c = u.path; f = lambda p, n=None: f"{p}://{h}{f':{n}' if n else ''}{c}"
    if port: return [f(proto, port)] if proto else ([f("https", port), f("http", port)] if port in (443, 8920) else [f("http", port), f("https", port)])
    if proto == "http" and not locale(hote): return [f("https"), f("http"), f("http", 8096)]      # une redirection ferait perdre l'envoi du mot de passe : https d'abord
    if proto: return [f(proto), f(proto, 8096 if proto == "http" else 8920)]
    return [f("http", 8096), f("https"), f("http"), f("https", 8920)] if locale(hote) else [f("https"), f("https", 8920), f("http", 8096), f("http")]

def reconnaitre(base, delai=6):
    """Renvoie {base, nom, version} si un Jellyfin répond, sinon None."""
    try: i = Api(base).anonyme("/System/Info/Public", delai=delai)
    except Erreur: return None
    if not isinstance(i, dict) or not i.get("Id") or "jellyfin" not in str(i.get("ProductName") or "jellyfin").lower(): return None
    return {"base": base, "nom": str(i.get("ServerName") or "Jellyfin"), "version": str(i.get("Version") or ""), "id": i["Id"]}

def trouver(saisie):
    """Essaie toutes les écritures possibles en même temps, garde la première dans l'ordre de préférence."""
    l = candidats(saisie)
    if not l: return None
    with ThreadPoolExecutor(len(l)) as ex: return next((r for r in ex.map(reconnaitre, l) if r), None)

def decouvrir(duree=2.5, arret=lambda: False):
    """Annonce officielle de Jellyfin sur le réseau local (UDP 7359) : donne les serveurs un par un."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1); s.settimeout(.25); vus = set(); fin = time.time() + duree; envoi = 0
    with s:
        while time.time() < fin and not arret():
            if time.time() > envoi:
                envoi = time.time() + 1
                for a in ("255.255.255.255", "127.0.0.1"):
                    try: s.sendto(b"Who is JellyfinServer?", (a, 7359))
                    except OSError: pass
            try: d, qui = s.recvfrom(4096)
            except OSError: continue
            try: i = json.loads(d.decode("utf8")); adr = str(i["Address"]).rstrip("/"); cle = i.get("Id") or adr
            except (ValueError, KeyError, TypeError, UnicodeDecodeError): continue
            if cle in vus or len(vus) > 12 or not re.match(r"https?://", adr): continue
            vus.add(cle); port = urllib.parse.urlsplit(adr).port or 8096
            r = reconnaitre(adr, 3) or reconnaitre(f"http://{qui[0]}:{port}", 3)        # l'adresse annoncée est parfois fausse (Docker) : on tente l'expéditeur
            if r: yield r
