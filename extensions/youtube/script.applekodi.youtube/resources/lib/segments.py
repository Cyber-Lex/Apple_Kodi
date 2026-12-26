"""Passages à sauter, fournis par la base publique SponsorBlock (sponsor.ajay.app, licence CC BY-NC-SA 4.0).
Seuls les 4 premiers caractères de l'empreinte de la vidéo sont envoyés : le service ne sait pas laquelle est regardée."""
import hashlib, json, urllib.parse
from .reseau import requete, Erreur, journal

CATEGORIES = (("sponsor", "Sponsor", "FF00D400", "Sponsor sauté"), ("selfpromo", "Autopromotion", "FFFFFF00", "Autopromotion sautée"),
              ("interaction", "Rappel d'abonnement", "FFCC00FF", "Rappel d'abonnement sauté"), ("intro", "Intro", "FF00FFFF", "Intro sautée"),
              ("outro", "Générique de fin", "FF0202ED", "Générique sauté"), ("preview", "Récapitulatif", "FF008FD6", "Récapitulatif sauté"),
              ("music_offtopic", "Hors musique (clips)", "FFFF9900", "Passage hors musique sauté"), ("filler", "Digression", "FF7300FF", "Digression sautée"))
COULEUR = {c: k for c, _, k, _ in CATEGORIES}; AVIS = {c: a for c, _, _, a in CATEGORIES}

def charger(video, cats):
    if not cats: return []
    h = hashlib.sha256(video.encode()).hexdigest()[:4]
    q = urllib.parse.urlencode({"categories": json.dumps(list(cats)), "actionTypes": '["skip"]'})
    try: r = requete(f"https://sponsor.ajay.app/api/skipSegments/{h}?{q}", delai=8)
    except Erreur as e:
        if e.code != 404: journal(f"SponsorBlock : {e.code}")
        return []
    res = [(float(s["segment"][0]), float(s["segment"][1]), s["category"]) for x in r or [] if x.get("videoID") == video for s in x.get("segments", [])]
    return sorted(s for s in res if s[1] - s[0] > .8)

def dislikes(video):
    try: return int(requete(f"https://returnyoutubedislikeapi.com/votes?videoId={video}", delai=6).get("dislikes") or 0)
    except (Erreur, ValueError, AttributeError): return None
