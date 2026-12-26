"""Actions communes au lecteur et à l'écran principal (J'aime, abonnement, playlists, description, commentaires, partage)."""
import os, time
import xbmcaddon, xbmcgui, xbmcvfs
from . import compte, options, panneau, yt
from .reseau import Erreur

QUALITES = ((0, "240p"), (1, "360p"), (2, "480p"), (3, "720p"), (4, "1080p"), (5, "1440p"), (6, "2160p (4K)"), (7, "4320p (8K)"))
VITESSES = (.75, .8, .9, 1.0, 1.1, 1.25, 1.35, 1.5, 1.75, 2.0)
def nom_vitesse(v): return "Normale" if abs(v - 1) < .01 else f"{v:g}×".replace(".", ",")

def faire(f, ok):
    """Exécute une action sur le compte et prévient l'utilisateur. Renvoie True si elle a abouti."""
    if not compte.connecte(): panneau.avis("Connecte-toi d'abord : menu de gauche, « Se connecter »"); return False
    try: f(); panneau.avis(ok); return True
    except Erreur: panneau.avis("YouTube a refusé l'action. Réessaie dans un instant."); return False
def plus_tard(v): return faire(lambda: yt.ajouter_plus_tard(v), "Ajoutée à « À regarder plus tard »")
def enregistrer(v):
    if not compte.connecte(): return faire(None, "")
    try: pl = [x for x in yt.page("playlists")[0] if x["type"] == "playlist"]
    except Erreur: panneau.avis("Playlists indisponibles"); return
    r = panneau.choisir("Enregistrer dans…", [("WL", "À regarder plus tard")] + [(x["id"], x["titre"], x.get("compte", "")) for x in pl if x["id"] not in ("VLWL", "VLLL")])
    if r: faire(lambda: yt.ajouter_playlist(r, v), "Vidéo enregistrée")
def description(d):
    t = "\n".join(x for x in (f"[B]{d.get('titre', '')}[/B]", " · ".join(y for y in (d.get("chaine"), d.get("vues"), d.get("date")) if y), "", d.get("description", "")) if x is not None)
    panneau.lire_texte("Description", t)
def commentaires(d):
    if not d.get("commentaires"): panneau.avis("Commentaires désactivés ou indisponibles"); return
    try: c = yt.commentaires(d["commentaires"])
    except Erreur: panneau.avis("Commentaires indisponibles"); return
    panneau.lire_texte("Commentaires", "\n\n".join(f"[B]{a}[/B]  [COLOR 99FFFFFF]{q}{'  ·  ♥ ' + str(n) if n else ''}[/COLOR]\n{t}" for a, q, t, n in c))
def qualite_defaut():
    q = panneau.choisir("Qualité vidéo maximale", QUALITES, options.lire("qualite"))
    if q is None: return False
    options.ecrire("qualite", q); a = xbmcaddon.Addon("plugin.video.youtube")
    a.setSettingBool("kodion.mpd.videos", True); a.setSettingBool("kodion.video.quality.isa", True); a.setSettingInt("kodion.mpd.quality.selection", q)
    return True
def partager(v):
    from . import segno
    d = xbmcvfs.translatePath("special://temp/vfyt-qr"); os.makedirs(d, exist_ok=True); f = os.path.join(d, f"partage-{int(time.time())}.png")
    segno.make("https://youtu.be/" + v, error="m").save(f, scale=14, border=3, dark="#000000", light="#ffffff")
    xbmcgui.Dialog().ok("Partager", f"Adresse de la vidéo :[CR][B]youtu.be/{v}[/B]") if not os.path.exists(f) else __import__("xbmc").executebuiltin(f"ShowPicture({f})")
