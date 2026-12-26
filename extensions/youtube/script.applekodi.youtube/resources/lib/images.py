"""Miniatures téléchargées en IPv4 dans un cache local (le curl de Kodi échoue sur les serveurs Google)."""
import hashlib, os, queue, threading, time
import xbmcvfs
from .reseau import requete, Erreur, journal

DOSSIER = xbmcvfs.translatePath("special://temp/vfyt")
_file = queue.LifoQueue()        # les dernières demandées (écran visible) passent d'abord
_ouvriers = []

def chemin(url):
    return os.path.join(DOSSIER, hashlib.md5(url.encode()).hexdigest() + ".jpg")

def deja(url):
    p = chemin(url); return p if url and os.path.exists(p) else ""

def _travail():
    while True:
        url, rappel = _file.get()
        p = chemin(url)
        try:
            if not os.path.exists(p):
                b = requete(url, brut=True, delai=10)
                with open(p + f".{threading.get_ident()}.tmp", "wb") as f: f.write(b)
                os.replace(p + f".{threading.get_ident()}.tmp", p)
            rappel(p)
        except (Erreur, OSError) as e: journal(f"miniature : {e}")
        except RuntimeError: pass         # fenêtre fermée entre-temps

def demander(url, rappel):
    if not url: return
    p = deja(url)
    if p: rappel(p); return
    if not _ouvriers:
        os.makedirs(DOSSIER, exist_ok=True)
        for _ in range(4):
            t = threading.Thread(target=_travail, daemon=True); t.start(); _ouvriers.append(t)
    _file.put((url, rappel))

def vider_file():
    try:
        while True: _file.get_nowait()
    except queue.Empty: pass

def menage(jours=10):
    try:
        limite = time.time() - jours * 86400
        for n in os.listdir(DOSSIER):
            p = os.path.join(DOSSIER, n)
            if os.path.getmtime(p) < limite: os.remove(p)
    except OSError: pass
