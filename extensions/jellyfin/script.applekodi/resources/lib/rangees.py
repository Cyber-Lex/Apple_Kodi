"""Rangées de l'accueil de Kodi : plugin://script.applekodi/?rangee=reprendre|suite|ajouts|films|episodes
Même connexion que l'application. Serveur éteint : on montre la dernière liste connue."""
import re, urllib.parse
import xbmc, xbmcgui, xbmcplugin
from .api import Api, Erreur, ecrire, effacer, journal, lire
from .catalogue import ud, uniques

CHAMPS = "Overview,Genres,DateCreated"
NOMS = (("reprendre", "À reprendre"), ("suite", "Prochains épisodes"), ("ajouts", "Ajouts récents"), ("films", "Films récents"), ("episodes", "Épisodes récents"))

def chercher(api, nom, n=20):
    def items(types, **q): return (api.appel("/Items", delai=6, userId=api.uid, recursive="true", enableTotalRecordCount="false", includeItemTypes=types, sortBy="DateCreated", sortOrder="Descending", limit=n, fields=CHAMPS, **q) or {}).get("Items") or []
    if nom == "reprendre": return (api.appel("/UserItems/Resume", delai=6, userId=api.uid, limit=n, mediaTypes="Video", fields=CHAMPS) or {}).get("Items") or []
    if nom == "suite": return (api.appel("/Shows/NextUp", delai=6, userId=api.uid, limit=n, fields=CHAMPS) or {}).get("Items") or []
    return items({"films": "Movie", "episodes": "Episode"}.get(nom, "Movie,Series"))

def liste(api, nom):
    f = f"rangee-{nom}.json"; qui = [api.base, api.uid]
    try: l = uniques(chercher(api, nom)); ecrire(f, {"qui": qui, "l": l}); return l
    except Erreur as e:
        journal(f"rangée {nom} : {e}")
        if e.code == 401: return []
        c = lire(f) or {}; return c["l"] if c.get("qui") == qui else []

def carte(api, i):
    ep = i.get("Type") == "Episode"; li = xbmcgui.ListItem(i["Name"], offscreen=True); t = li.getVideoInfoTag(); u = ud(i)
    t.setTitle(i["Name"]); t.setPlot(i.get("Overview") or ""); t.setYear(int(i.get("ProductionYear") or 0)); t.setGenres((i.get("Genres") or [])[:2]); t.setRating(round(float(i.get("CommunityRating") or 0), 1))
    total = (i.get("RunTimeTicks") or 0) / 1e7; pos = (u.get("PlaybackPositionTicks") or 0) / 1e7
    if i.get("Type") != "Series" and total: t.setDuration(int(total))
    if pos and total: li.setProperty("pct", str(max(1, min(100, round(100 * pos / total)))))      # pas de setResumePoint : Kodi ouvrirait son propre menu « Reprendre »
    if u.get("Played"): t.setPlaycount(1)
    fond = api.fond(i, 1920); petit = api.fond(i, 640); logo = api.logo(i); art = {"fanart": fond, "poster": api.affiche(i), "clearlogo": logo, "icon": "DefaultVideo.png"}
    if ep:
        t.setMediaType("episode"); t.setTvShowTitle(i.get("SeriesName") or ""); t.setSeason(int(i.get("ParentIndexNumber") or 0)); t.setEpisode(int(i.get("IndexNumber") or 0))
        im = (i.get("ImageTags") or {}).get("Primary"); art.update({"thumb": api.image(i["Id"], "Primary", im, maxWidth=640) if im else petit, "tvshow.fanart": fond, "tvshow.clearlogo": logo})
    else: t.setMediaType("tvshow" if i.get("Type") == "Series" else "movie"); art["thumb"] = petit or art["poster"]
    li.setArt({k: v for k, v in art.items() if v}); li.setProperty("IsPlayable", "false"); return li

def lancer(argv):
    base, h, q = argv[0], int(argv[1]), dict(urllib.parse.parse_qsl(argv[2].lstrip("?")))
    if re.fullmatch(r"accueil|[0-9a-fA-F-]{32,36}", q.get("ouvrir", "")): xbmc.executebuiltin(f"RunScript(script.applekodi,ouvrir,{q['ouvrir']})"); return
    nom = q.get("rangee")
    if not nom:                                           # ouvert depuis « Extensions vidéo »
        xbmcplugin.addDirectoryItem(h, base + "?ouvrir=accueil", xbmcgui.ListItem("Ouvrir Jellyfin"), False)
        for k, n in NOMS: xbmcplugin.addDirectoryItem(h, base + "?rangee=" + k, xbmcgui.ListItem(n), True)
        xbmcplugin.endOfDirectory(h); return
    api = Api(); l = liste(api, nom) if api.pret else []
    xbmcplugin.setContent(h, "episodes" if nom in ("suite", "episodes") else "movies")
    xbmcplugin.addDirectoryItems(h, [(f"{base}?ouvrir={i['Id']}", carte(api, i), False) for i in l], len(l))
    xbmcplugin.endOfDirectory(h, cacheToDisc=False)

def effacer_caches():
    for k, _ in NOMS: effacer(f"rangee-{k}.json")
def actualiser():
    """L'adresse des rangées contient cette valeur : la changer les fait relire."""
    import time; xbmcgui.Window(10000).setProperty("applekodi.maj", str(int(time.time())))
