"""Rangées de l'accueil : reprend la logique de StreamFlix Web (GPL-3.0)."""
import calendar, colorsys, json, os, time
from concurrent.futures import ThreadPoolExecutor
from .api import Erreur, journal
CHAMPS = "Overview,Genres,DateCreated"
ORDRE = ["resume", "nextup", "personal", "because", "top10", "mylist", "acclaimed", "movies", "series", "gems", "collections", "watchagain"]
FAMILLE = {"G", "PG", "TV-G", "TV-Y", "TV-Y7", "TV-Y7-FV", "TV-PG", "U", "PG-8", "ALL", "FR-TP", "FR-U"}
MAXI = 14

def quand(s):
    try: return calendar.timegm(time.strptime((s or "")[:19], "%Y-%m-%dT%H:%M:%S"))
    except ValueError: return 0
recent = lambda i: 0 < time.time() - quand(i.get("DateCreated")) < 14 * 86400 if quand(i.get("DateCreated")) else False
note = lambda i: float(i.get("CommunityRating") or 0)
ud = lambda i: i.get("UserData") or {}
def duree(ticks):
    m = int((ticks or 0) / 6e8); return "" if m < 1 else (f"{m // 60}h {m % 60:02d}m" if m >= 60 else f"{m}m")
def reste(i):
    p = ud(i).get("PlaybackPositionTicks") or 0
    return duree((i.get("RunTimeTicks") or 0) - p) + " restantes" if p and i.get("RunTimeTicks") else ""
def uniques(l):
    v = set(); return [i for i in l if i and i.get("Id") and not (i["Id"] in v or v.add(i["Id"]))]

LARGEURS = json.load(open(os.path.join(os.path.dirname(__file__), "largeurs.json"), encoding="utf8"))       # Inter Regular 20
def couper(texte, largeur=625, lignes=3):
    """Coupe le synopsis à trois lignes avec des points de suspension, comme line-clamp."""
    l = lambda s: sum(LARGEURS.get(c, 11) for c in s); out, cours = [], ""; mots = " ".join((texte or "").split()).split(" ")
    for k, m in enumerate(mots):
        essai = (cours + " " + m).strip()
        if l(essai) <= largeur: cours = essai; continue
        if len(out) == lignes - 1:
            while l(cours + "…") > largeur and " " in cours: cours = cours.rsplit(" ", 1)[0]
            cours = cours.rstrip(" ,;:.") + "…"; break
        out.append(cours); cours = m
    return "[CR]".join(out + [cours])

class Catalogue:
    def __init__(self, api): self.api = api; self.d = {}
    def _items(self, **q): return (self.api.appel("/Items", userId=self.api.uid, recursive="true", enableTotalRecordCount="false", **q) or {}).get("Items") or []
    def _repli(self):
        """Serveur sans API StreamFlix : mêmes données par l'API Jellyfin."""
        c = CHAMPS + ",RemoteTrailers"; t = dict(sortBy="DateCreated", sortOrder="Descending", fields=c)
        return {"hub": {"allMovies": self._items(includeItemTypes="Movie", limit=400, **t), "allSeries": self._items(includeItemTypes="Series", limit=400, **t),
                "resumeItems": (self.api.appel("/UserItems/Resume", userId=self.api.uid, limit=18, mediaTypes="Video", fields=c) or {}).get("Items") or [],
                "nextUpItems": (self.api.appel("/Shows/NextUp", userId=self.api.uid, limit=18, fields=c) or {}).get("Items") or [],
                "favoriteItems": self._items(includeItemTypes="Movie,Series", filters="IsFavorite", fields=c), "collectionsItems": self._items(includeItemTypes="BoxSet", fields=c)}}
    def charger(self):
        def essai(f, defaut):
            def g():
                try: return f()
                except Erreur as e:
                    if e.code == 401: raise
                    journal(f"indisponible : {e}"); return defaut
            return g
        a = self.api
        with ThreadPoolExecutor(6) as ex:
            f = {k: ex.submit(essai(v, w)) for k, v, w in (
                ("boot", lambda: a.sf("Discovery/Bootstrap"), None), ("hero", lambda: a.sf("Discovery/Hero"), None), ("top", lambda: a.sf("Discovery/Top10", type="all"), None),
                ("moi", lambda: a.sf("Profiles/Me"), None), ("cap", lambda: a.sf("Auth/Config"), None),
                ("flou", lambda: self._items(includeItemTypes="Movie,Series", enableImageTypes="Backdrop", limit=1000, enableUserData="false"), []),
                ("vus", lambda: self._items(includeItemTypes="Movie,Episode", filters="IsPlayed", sortBy="DatePlayed", sortOrder="Descending", limit=30, fields=CHAMPS), []),
                ("revoir", lambda: self._items(includeItemTypes="Movie,Series", filters="IsPlayed", sortBy="DatePlayed", sortOrder="Descending", limit=18, fields=CHAMPS), []))}
            r = {k: v.result() for k, v in f.items()}
        hub = (r["boot"] or self._repli())["hub"]
        d = {k: uniques(hub.get(k) or []) for k in ("allMovies", "allSeries", "resumeItems", "nextUpItems", "favoriteItems", "collectionsItems")}
        tous = uniques(d["allMovies"] + d["allSeries"])
        d["top"] = [x["item"] for x in (r["top"] or {}).get("items") or []] or sorted(tous, key=note, reverse=True)[:10]
        d["heros"] = (r["hero"] or {}).get("items") or sorted(tous, key=lambda i: quand(i.get("DateCreated")), reverse=True)[:8]
        d["rotation"] = int((r["hero"] or {}).get("rotationSeconds") or 9)
        d["mode_top"] = (r["top"] or {}).get("selectionMode") or "most_played"
        p = (r["moi"] or {}).get("profile") or {}; c = r["cap"] or {}
        d["profil"] = {"nom": p.get("name") or a.nom, "emoji": p.get("avatarEmoji") or "", "couleur": p.get("avatarColorHex") or "#E50914", "marque": c.get("brandName") or "JELLYFIN"}
        d["prefs"] = p.get("preferences") or {}
        d["flou"] = {i["Id"]: next(iter(((i.get("ImageBlurHashes") or {}).get("Backdrop") or {}).values()), "") for i in r["flou"]}
        d["revoir"] = r["revoir"] if len(r["revoir"]) >= 3 else []
        self._personnel(d, r["vus"], r["revoir"], tous); self.d = d; return d
    def _personnel(self, d, vus, revoir, tous):
        actifs = [i for i in d["resumeItems"] if (ud(i).get("PlayedPercentage") or 0) >= 8 or (ud(i).get("PlaybackPositionTicks") or 0) >= 2.4e9]
        graines, exclus, par_id = [], set(), {i["Id"]: i for i in tous}
        def graine(i):
            ep = i.get("Type") == "Episode"; g = (i.get("SeriesId") if ep else None) or i["Id"]
            if g in exclus: return
            exclus.add(g); graines.append({"id": g, "nom": (i.get("SeriesName") if ep else None) or i["Name"], "genres": i.get("Genres") or par_id.get(g, {}).get("Genres") or [], "type": "Series" if ep else i.get("Type")})
        for i in sorted(vus[:4] + actifs[:4], key=lambda i: quand(ud(i).get("LastPlayedDate")), reverse=True) + vus + actifs: graine(i)
        if len(graines) < 2:
            for i in d["favoriteItems"]: graine(i)
        exclus |= {i["Id"] for i in revoir}; graines = graines[:3]; poids = {}
        for l, p in ((vus, 1), (actifs, 2), (revoir, 2), (d["favoriteItems"], 2)):
            for i in l:
                for g in i.get("Genres") or []: poids[g] = poids.get(g, 0) + p
        libre = lambda i: i["Id"] not in exclus and not ud(i).get("Played")
        def proches(g):
            try: l = (self.api.appel(f"/Items/{g['id']}/Similar", userId=self.api.uid, limit=24, fields=CHAMPS) or {}).get("Items") or []
            except Erreur: l = []
            l = [i for i in l if libre(i)]
            if len(l) < 6:
                gs = {x.lower() for x in g["genres"]}; com = lambda i: len(gs & {x.lower() for x in i.get("Genres") or []})
                l = uniques(l + sorted((i for i in tous if libre(i) and com(i)), key=lambda i: com(i) * 3 + (.6 if i.get("Type") == g["type"] else 0) + min(10, note(i) or 6.5) * .35, reverse=True)[:18])
            return l
        def choix():
            if not poids: return []
            try: return self._items(includeItemTypes="Movie,Series", genres=max(poids, key=poids.get), filters="IsUnplayed", sortBy="CommunityRating", sortOrder="Descending", limit=24, fields=CHAMPS)
            except Erreur: return []
        with ThreadPoolExecutor(4) as ex: c = ex.submit(choix); ps = list(ex.map(proches, graines)); c = c.result()
        pris, d["parce"] = set(), []
        for g, l in zip(graines, ps):
            l = [i for i in l if i["Id"] not in pris][:18]; pris |= {i["Id"] for i in l}
            if len(l) >= 3: d["parce"].append((g["nom"], l))
        d["parce"] = d["parce"][:2]; d["choix"] = c[:18] if len(c) >= 4 else []
    # --- pages : liste de (type, titre, éléments) ---
    def _genres(self, l):
        s = {}
        for i in l:
            for g in i.get("Genres") or []: s.setdefault(g, []).append(i)
        return [("affiche", g, s[g][:20]) for g in sorted(s, key=lambda g: -len(s[g]))[:6] if len(s[g]) >= 2 or len(s) <= 3]
    def _futes(self, l, film):
        r, parnote = [], sorted(l, key=note, reverse=True)
        def aj(t, x):
            if len(x) >= 6: r.append(("affiche", t, x[:24]))
        aj("Acclamés par la critique" if film else "Séries acclamées par la critique", [i for i in parnote if note(i) >= 7.5])
        if film:
            aj("Moins de 90 minutes", [i for i in parnote if 0 < (i.get("RunTimeTicks") or 0) <= 95 * 6e8]); dec = {}
            for i in parnote:
                y = i.get("ProductionYear") or 0; k = 1900 if y < 1970 else y // 10 * 10
                if y and k < time.gmtime().tm_year // 10 * 10: dec.setdefault(k, []).append(i)
            for k in sorted(sorted((k for k in dec if len(dec[k]) >= 6), key=lambda k: -len(dec[k]))[:2]): aj("Les classiques" if k == 1900 else f"Le meilleur des années {k if k >= 2000 else str(k)[2:]}", dec[k])
            aj("Soirée en famille", [i for i in parnote if str(i.get("OfficialRating") or "").upper() in FAMILLE])
        return r
    def page(self, nom):
        d = self.d; films, series = d["allMovies"], d["allSeries"]; tous = uniques(films + series); n = d["profil"]["nom"]; m = d["profil"]["marque"]
        tt = {"community_rating": "Top 10 les mieux notés", "recently_added": "Top 10 récents"}.get(d["mode_top"], f"Top 10 sur {m} aujourd'hui")
        neufs = sorted(tous, key=lambda i: quand(i.get("DateCreated")), reverse=True); top = ("top", tt, d["top"])
        if nom == "films": r = [("affiche", "Nouveaux films", films[:18])] + self._futes(films, True) + self._genres(films)
        elif nom == "series": r = [("large", "À suivre", d["nextUpItems"]), ("affiche", "Nouvelles séries", series[:18])] + self._futes(series, False) + self._genres(series)
        elif nom == "nouveautes": r = [("affiche", "Ajoutés ces 7 derniers jours", [i for i in neufs if time.time() - quand(i.get("DateCreated")) < 7 * 86400][:24]), top, ("affiche", "Nouveaux films", films[:18]), ("affiche", "Nouvelles séries", series[:18])]
        elif nom == "collections": r = [("affiche", "Collections", d["collectionsItems"][:60])]
        elif nom == "top10": r = [top, ("affiche", "Films du Top 10", [i for i in d["top"] if i["Type"] == "Movie"]), ("affiche", "Séries du Top 10", [i for i in d["top"] if i["Type"] == "Series"])]
        elif nom == "liste":
            f = d["favoriteItems"]; r = [("affiche", "Ma liste", f[:60])] + (self._genres(f) if len(f) > 6 else [])
        else:
            par = [("affiche", f"Parce que vous avez regardé [B]{t}[/B]", l) for t, l in d["parce"]]
            vieux = [i for i in tous if not ud(i).get("Played") and note(i) >= 7 and time.time() - quand(i.get("DateCreated")) > 60 * 86400]
            b = {"resume": [("large", f"Reprendre avec {n}", d["resumeItems"])], "nextup": [("large", "À suivre", d["nextUpItems"])], "personal": [("affiche", f"Sélection pour {n}", d["choix"])],
                 "because": par[:1], "top10": [top], "mylist": [("affiche", "Ma liste", d["favoriteItems"][:24])], "acclaimed": [("affiche", "Acclamés par la critique", sorted((i for i in tous if note(i) >= 7.5), key=note, reverse=True)[:24])],
                 "movies": [("affiche", "Nouveaux films", films[:18])] + par[1:], "series": [("affiche", "Nouvelles séries", series[:18])], "gems": [("affiche", "Pépites cachées", sorted(vieux, key=note, reverse=True)[:24] if len(vieux) >= 6 else [])],
                 "collections": [("affiche", "Collections", d["collectionsItems"][:24])], "watchagain": [("affiche", "À revoir", d["revoir"])]}
            p = d["prefs"]; o = [x for x in p.get("homeRowOrder") or [] if x in b]; cache = set(p.get("homeHiddenRows") or p.get("hiddenHomeRows") or [])
            r = [x for k in o + [k for k in ORDRE if k not in o] if k not in cache for x in b[k]]
        return [x for x in r if x[2]][:MAXI]
    def rang(self, i): return next((k + 1 for k, t in enumerate(self.d["top"]) if t["Id"] == i.get("Id")), 0)
    def teinte(self, i):
        """80 % de #141414 + 20 % de la couleur de l'image (composante continue du BlurHash)."""
        h = self.d["flou"].get(i.get("SeriesId") or i.get("Id")) or ""; C = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz#$%*+,-.:;=?@[]^_{|}~"
        if len(h) < 6: return "FF141414"
        v = 0
        for c in h[2:6]: v = v * 83 + max(0, C.find(c))
        t, _, s = colorsys.rgb_to_hls(*(((v >> k) & 255) / 255 for k in (16, 8, 0)))        # même réglage que sampleAmbientColor()
        return "FF%02X%02X%02X" % tuple(round(20 * .8 + c * 255 * .2) for c in colorsys.hls_to_rgb(t, .3, min(.72, max(s, .38 if s > .22 else .08))))
