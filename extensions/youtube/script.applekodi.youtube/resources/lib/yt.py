"""Couche données : interface TV de YouTube (InnerTube, client TVHTML5) -> fiches simples.

Les écrans ne voient que des dicts : {"type": "video"|"playlist"|"chaine", "id", "titre",
"chaine", "vues", "date", "duree", "image", "prog", "chaine_id"}.
"""
import json, re
from . import compte
from .reseau import requete, Erreur

CLIENT = {"clientName": "TVHTML5", "clientVersion": "7.20251201.19.00", "hl": "fr", "gl": "FR"}
UA = "Mozilla/5.0 (SMART-TV; Linux; Tizen 6.0) AppleWebKit/538.1 (KHTML, like Gecko) Version/6.0 TV Safari/538.1"
PAGES = {"accueil": "FEwhat_to_watch", "abonnements": "FEsubscriptions", "historique": "FEhistory",
         "playlists": "FEmy_youtube", "plus_tard": "VLWL", "jaime": "VLLL"}

def appel(point, corps):
    corps = dict(corps, context={"client": CLIENT})
    for essai in (0, 1):
        jeton = compte.acces()
        h = {"Content-Type": "application/json", "User-Agent": UA, "Origin": "https://www.youtube.com"}
        if jeton: h["Authorization"] = "Bearer " + jeton
        try: return requete(f"https://www.youtube.com/youtubei/v1/{point}?prettyPrint=false", corps, h)
        except Erreur as e:
            if e.code in (401, 403) and not essai and compte.connecte(): compte.rafraichir("tv"); continue
            raise

# ---------- lecture des textes ----------
EMOJI = re.compile("[\U00010000-\U0010ffff\u2600-\u2604\u2607-\u27bf\u2b00-\u2bff\ufe0f\u200d\u20e3]+")      # absents de la police : rectangles vides à l'écran
def texte(o): return re.sub(r"  +", " ", EMOJI.sub("", _texte(o))).strip(" •")
def _texte(o):
    if not o: return ""
    if isinstance(o, str): return o
    if "content" in o: return o["content"]
    if "simpleText" in o: return o["simpleText"]
    if "runs" in o: return "".join(r.get("text", "") for r in o["runs"])
    return ""

def _cherche(o, cle):
    if isinstance(o, dict):
        if cle in o: return o[cle]
        for v in o.values():
            r = _cherche(v, cle)
            if r is not None: return r
    elif isinstance(o, list):
        for v in o:
            r = _cherche(v, cle)
            if r is not None: return r
    return None

def _image(o):
    srcs = _cherche(o, "sources") or _cherche(o, "thumbnails") or []
    srcs = [s for s in srcs if isinstance(s, dict) and s.get("url")]
    if not srcs: return ""
    s = max(srcs, key=lambda s: s.get("width", 0))
    u = s["url"]
    return "https:" + u if u.startswith("//") else u

def _vues_date(parts, it):
    for p in parts:
        t, lab = p.get("t", ""), p.get("l", "")
        if not t: continue
        if "vue" in lab or "vue" in t or p.get("icone") == "PLAY_ARROW_OUTLINED" or "spectateur" in lab:
            it["vues"] = t if any(m in t for m in ("vue", "regard", "spectat", "view", "watch")) else t + " vues"
        elif t.startswith("il y a") or lab.startswith("il y a") or "Diffusé" in t or "Mise en ligne" in t:
            it["date"] = lab if lab.startswith("il y a") else t
        elif not it.get("chaine"): it["chaine"] = t

def _cmd(o):
    """(type, cible) à partir d'une commande de sélection."""
    if not isinstance(o, dict): return None, None
    for k, v in o.items():
        if k == "reelWatchEndpoint": return "short", v.get("videoId")
        if k == "watchEndpoint": return "video", v.get("videoId")
        if k == "browseEndpoint":
            b = v.get("browseId", "")
            return ("chaine" if b.startswith("UC") else "playlist"), b
    for v in o.values():
        if isinstance(v, dict):
            r = _cmd(v)
            if r[0]: return r
    return None, None

def _lockup(l):
    ct = l.get("contentType", ""); styl = json.dumps(l.get("styling", {}))
    typ, cible = _cmd((l.get("rendererContext") or {}).get("commandContext", {}))
    brut = json.dumps(l)
    if "SHORT" in ct or typ == "short" or "PORTRAIT" in styl or "reelWatchEndpoint" in brut or "reelPlayerOverlayRenderer" in brut: return None
    md = (l.get("metadata") or {}).get("lockupMetadataViewModel", {})
    it = {"titre": texte(md.get("title")), "image": _image(l.get("contentImage"))}
    parts = []
    for row in ((md.get("metadata") or {}).get("contentMetadataViewModel", {}).get("metadataRows") or []):
        for p in row.get("metadataParts") or []:
            parts.append({"t": texte(p.get("text")), "l": p.get("accessibilityLabel", ""), "icone": (p.get("leadingIcon") or {}).get("name")})
    _vues_date(parts, it)
    for b in _tous(l.get("contentImage"), "thumbnailBadgeViewModel"):
        t = b.get("text", "")
        if "LIVE" in b.get("badgeStyle", "") or t.upper() in ("EN DIRECT", "LIVE"): it["duree"] = "EN DIRECT"
        elif re.match(r"^\d+(:\d\d)+$", t): it["duree"] = t
        elif t and not it.get("compte"): it["compte"] = t      # ex. « 25 vidéos » sur une playlist
    pb = _cherche(l.get("contentImage"), "thumbnailOverlayProgressBarViewModel")
    if pb: it["prog"] = int(pb.get("startPercent", 0))
    if "PLAYLIST" in ct or "ALBUM" in ct or "PODCAST" in ct: it["type"] = "playlist"; it["id"] = cible if typ in ("playlist",) else "VL" + l.get("contentId", "")
    elif "CHANNEL" in ct: it["type"] = "chaine"; it["id"] = cible or l.get("contentId")
    else:
        if typ not in ("video", None): return None
        it["type"] = "video"; it["id"] = cible or l.get("contentId")
    ch = _chaine_id(l)
    if ch: it["chaine_id"] = ch
    return it if it.get("id") else None

def _tile(t):
    ct = t.get("contentType", "")
    typ, cible = _cmd(t.get("onSelectCommand", {}))
    if "SHORT" in ct or typ == "short": return None
    md = (t.get("metadata") or {}).get("tileMetadataRenderer", {})
    it = {"titre": texte(md.get("title")), "image": _image((t.get("header") or {}).get("tileHeaderRenderer", {}).get("thumbnail"))}
    parts = []
    for ln in md.get("lines") or []:
        for i in (ln.get("lineRenderer") or {}).get("items") or []:
            tx = (i.get("lineItemRenderer") or {}).get("text") or {}
            parts.append({"t": texte(tx), "l": ((tx.get("accessibility") or {}).get("accessibilityData") or {}).get("label", "")})
    _vues_date(parts, it)
    hdr = (t.get("header") or {}).get("tileHeaderRenderer", {})
    for o in hdr.get("thumbnailOverlays") or []:
        ts = o.get("thumbnailOverlayTimeStatusRenderer")
        if ts:
            s = texte(ts.get("text"))
            if ts.get("style") == "SHORTS": return None
            it["duree"] = "EN DIRECT" if ts.get("style") == "LIVE" else s
        rp = o.get("thumbnailOverlayResumePlaybackRenderer")
        if rp: it["prog"] = int(rp.get("percentDurationWatched", 0))
    if "PLAYLIST" in ct: it["type"] = "playlist"; it["id"] = cible if typ == "playlist" else "VL" + t.get("contentId", "")
    elif "CHANNEL" in ct: it["type"] = "chaine"; it["id"] = cible or t.get("contentId")
    else:
        if typ not in ("video", None): return None
        it["type"] = "video"; it["id"] = cible or t.get("contentId")
    ch = _chaine_id(t)
    if ch: it["chaine_id"] = ch
    return it if it.get("id") else None

def _chaine_id(o):
    s = json.dumps(o)
    m = re.search(r'"browseId":\s*"(UC[\w-]{22})"', s)
    return m.group(1) if m else None

def _tous(o, cle, acc=None):
    acc = [] if acc is None else acc
    if isinstance(o, dict):
        for k, v in o.items():
            if k == cle: acc.append(v)
            else: _tous(v, cle, acc)
    elif isinstance(o, list):
        for v in o: _tous(v, cle, acc)
    return acc

def _parcours(o, sortie, suites):
    """Parcours dans l'ordre du document : fiches, jetons de suite ; ignore les étagères Shorts."""
    if isinstance(o, list):
        for v in o: _parcours(v, sortie, suites)
        return
    if not isinstance(o, dict): return
    for k, v in o.items():
        if k == "lockupViewModel": it = _lockup(v); it and sortie.append(it)
        elif k == "tileRenderer": it = _tile(v); it and sortie.append(it)
        elif k in ("reelShelfRenderer", "reelItemRenderer", "shortsLockupViewModel", "searchBarRenderer", "tvSecondaryNavRenderer"): continue
        elif k in ("shelfRenderer", "richShelfRenderer", "gridShelfViewModel"):
            titre = texte(v.get("title")) or texte(_cherche(v.get("headerRenderer") or v.get("header") or {}, "title"))
            if "short" in titre.lower(): continue
            _parcours(v, sortie, suites)
        elif k == "nextContinuationData": suites.append(v.get("continuation"))
        elif k == "continuationCommand": suites.append(v.get("token"))
        elif isinstance(v, (dict, list)): _parcours(v, sortie, suites)

def _fiches(j):
    sortie, suites = [], []
    _parcours(j, sortie, suites)
    vus, res = set(), []
    for it in sortie:
        if it["id"] in vus: continue
        vus.add(it["id"]); res.append(it)
    return res, (suites[-1] if suites else None)

def page(nom=None, browse=None, params=None, suite=None):
    if suite: j = appel("browse", {"continuation": suite})
    else:
        b = {"browseId": browse or PAGES[nom]}
        if params: b["params"] = params
        j = appel("browse", b)
    return _fiches(j) + (_message(j),)

def chercher(q, suite=None):
    j = appel("search", {"continuation": suite} if suite else {"query": q})
    return _fiches(j) + (_message(j),)

def _message(j):
    """Texte affiché par YouTube quand une page est vide (ex. historique désactivé)."""
    for k in ("overlayMessageRenderer", "messageRenderer", "backgroundPromoRenderer", "feedNudgeRenderer", "genericPromoRenderer"):
        v = _cherche(j, k)
        if v:
            t = texte(v.get("title")) or texte(v.get("text")) or texte(v.get("subtitle"))
            if t: return t
    return ""

def abonnements_chaines():
    """Onglets de la page Abonnements TV : [(nom, avatar, browseId, params)]."""
    j = appel("browse", {"browseId": "FEsubscriptions"})
    res = []
    for tab in _tous(j, "tabRenderer"):
        t = texte(tab.get("title")); e = _cherche(tab.get("endpoint") or {}, "browseEndpoint") or {}
        res.append({"type": "chaine", "titre": t, "image": _image(tab.get("thumbnail")), "id": e.get("browseId", ""), "params": e.get("params")})
    return res, j

def ajouter_plus_tard(video_id):
    appel("browse/edit_playlist", {"playlistId": "WL", "actions": [{"action": "ACTION_ADD_VIDEO", "addedVideoId": video_id}]})

# ---------- v1.0 : sections, fiche vidéo, actions ----------
PAGES.update({"musique": "FEtopics_music", "jeux": "FEtopics_gaming", "actus": "FEtopics_news", "sport": "FEtopics_sports", "direct": "FEtopics_live"})
PERSO = {"abonnements", "chaines", "historique", "playlists", "plus_tard", "jaime"}      # demandent un compte

def _jeton(o):
    for k in ("nextContinuationData", "reloadContinuationData"):
        v = _cherche(o, k)
        if v: return v.get("continuation")
    return (_cherche(o, "continuationCommand") or {}).get("token")

def details(video):
    """Tout ce que le lecteur affiche : titre, chaîne, J'aime, abonnement, description, chapitres, suggestions, vidéo suivante."""
    j = appel("next", {"videoId": video}); d = {"id": video}
    m = _cherche(j, "videoMetadataRenderer") or {}; h = _cherche(j, "videoDescriptionHeaderRenderer") or {}
    o = (m.get("owner") or {}).get("videoOwnerRenderer") or {}
    b = _cherche(o, "subscribeButtonRenderer") or {}; l = _cherche(j, "likeButtonRenderer") or {}
    d["titre"] = texte(m.get("title")); d["chaine"] = texte(o.get("title")); d["avatar"] = _image(o.get("thumbnail"))
    d["chaine_id"] = b.get("channelId") or (_cherche(o.get("navigationEndpoint") or {}, "browseEndpoint") or {}).get("browseId", "")
    d["abonne"] = bool(b.get("subscribed")); d["abonnes"] = texte(o.get("subscriberCountText"))
    d["avis"] = l.get("likeStatus", "INDIFFERENT"); d["likes"] = texte(l.get("likeCountText"))
    d["vues"] = texte(h.get("views")); d["date"] = texte(h.get("publishDate"))
    d["description"] = texte((_cherche(j, "expandableVideoDescriptionBodyRenderer") or {}).get("descriptionBodyText")) or texte(m.get("description"))
    d["chapitres"] = []
    for ml in _tous(j.get("frameworkUpdates") or {}, "markersList"):
        if ml.get("markerType") == "MARKER_TYPE_CHAPTERS" and not d["chapitres"]:
            d["chapitres"] = [(int(x.get("startMillis", 0)) / 1000, texte(x.get("title"))) for x in ml.get("markers") or []]
    if not d["chapitres"]:                                    # à défaut : minutages écrits dans la description
        c = [(sum(int(n) * 60 ** i for i, n in enumerate(reversed(t.split(":")))), x.strip(" -–—:|")) for t, x in re.findall(r"^\W*(\d{1,2}(?::\d\d){1,2})\W*\s+(.+)$", d["description"], re.M)]
        if len(c) >= 3 and c[0][0] == 0: d["chapitres"] = c
    d["suggestions"] = [x for x in _fiches(_cherche(j, "pivot") or {})[0] if x["id"] != video]
    d["suivante"] = (_cherche(_cherche(j, "autoplay") or {}, "watchEndpoint") or {}).get("videoId") or next((x["id"] for x in d["suggestions"] if x["type"] == "video"), None)
    d["commentaires"] = next((_jeton(p.get("content")) for p in _tous(j, "engagementPanelSectionListRenderer") if p.get("panelIdentifier") == "comment-item-section"), None)
    return d

def commentaires(jeton):
    j = appel("next", {"continuation": jeton}); res = []
    for c in _tous(j, "commentRenderer"):
        res.append((texte(c.get("authorText")), texte(c.get("publishedTimeText")), texte(c.get("contentText")), texte(c.get("voteCount"))))
    for c in _tous(j.get("frameworkUpdates") or {}, "commentEntityPayload"):
        p = c.get("properties") or {}; res.append(((c.get("author") or {}).get("displayName", ""), p.get("publishedTime", ""), texte(p.get("content")), (c.get("toolbar") or {}).get("likeCountNotliked", "")))
    return res

def avis(video, sens):
    """sens : 'like', 'dislike' ou 'removelike'."""
    appel("like/" + sens, {"target": {"videoId": video}})
def abonner(chaine, oui=True):
    appel("subscription/" + ("subscribe" if oui else "unsubscribe"), {"channelIds": [chaine]})
def retirer_playlist(liste, video):
    appel("browse/edit_playlist", {"playlistId": liste, "actions": [{"action": "ACTION_REMOVE_VIDEO_BY_VIDEO_ID", "removedVideoId": video}]})
def ajouter_playlist(liste, video):
    appel("browse/edit_playlist", {"playlistId": liste[2:] if liste.startswith("VL") else liste, "actions": [{"action": "ACTION_ADD_VIDEO", "addedVideoId": video}]})

