"""Choix de la saison et de l'épisode d'une série."""
import threading, time
from concurrent.futures import ThreadPoolExecutor
import xbmc, xbmcgui
from .api import Erreur, journal
from .catalogue import couper, duree, reste, ud
RETOUR = {9, 10, 92, 216, 247, 257, 275, 61467, 61448}
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
def date(s):
    try: return f"{int(s[8:10])} {MOIS[int(s[5:7]) - 1]} {s[:4]}"
    except (TypeError, ValueError, IndexError): return ""

class Episodes(xbmcgui.WindowXMLDialog):
    def preparer(self, api, serie, viser=None):
        self.api, self.serie, self.viser = api, serie, viser
        self.saisons, self.par, self.liste, self.s, self.choix, self.lance, self.attendu = [], {}, [], -1, None, False, None
        return self
    def p(self, k, v): self.setProperty(k, "" if v is None else str(v))
    def onInit(self):
        if self.lance: return
        self.lance = True; i = self.serie
        self.p("fond", self.api.fond(i)); self.p("logo", self.api.logo(i)); self.p("titre", i["Name"]); self.p("attente", 1)
        threading.Thread(target=self.charger, daemon=True).start()
    def charger(self):
        try: self._charger()
        except RuntimeError: pass                                            # fenêtre fermée avant la fin du chargement
    def _charger(self):
        a, i = self.api, self.serie; t = time.time()
        try:
            with ThreadPoolExecutor(4) as x:
                f = [x.submit(a.appel, f"/Items/{i['Id']}", userId=a.uid), x.submit(a.appel, f"/Shows/{i['Id']}/Seasons", userId=a.uid),
                     x.submit(a.appel, f"/Shows/{i['Id']}/Episodes", userId=a.uid, fields="Overview,PremiereDate"),
                     x.submit(a.appel, "/Shows/NextUp", userId=a.uid, seriesId=i["Id"], limit=1, enableResumable="true")]
                serie, sa, ep = f[0].result(), f[1].result() or {}, f[2].result() or {}
                try: nu = ((f[3].result() or {}).get("Items") or [None])[0]
                except Erreur: nu = None
        except Erreur as e:
            journal(f"série indisponible : {e}", xbmc.LOGERROR); xbmcgui.Dialog().notification("Jellyfin", "Série indisponible", xbmcgui.NOTIFICATION_ERROR); self.close(); return
        eps = [e for e in ep.get("Items") or [] if e.get("LocationType") != "Virtual"]
        for e in eps: self.par.setdefault(e.get("SeasonId"), []).append(e)
        self.saisons = sorted((s for s in sa.get("Items") or [] if s["Id"] in self.par), key=lambda s: (s.get("IndexNumber") or 0) == 0 and 999 or s.get("IndexNumber") or 0)
        if not self.saisons: xbmcgui.Dialog().notification("Jellyfin", "Aucun épisode disponible", xbmcgui.NOTIFICATION_WARNING); self.close(); return
        n = len(self.saisons); m = [str(serie.get("ProductionYear") or ""), serie.get("OfficialRating") or "", f"{n} saison{'s' if n > 1 else ''}", f"{len(eps)} épisode{'s' if len(eps) > 1 else ''}"]
        self.p("meta", "  ·  ".join(x for x in m if x)); self.p("resume", couper(serie.get("Overview"), 1150, 2)); self.p("plusieurs", 1 if n > 1 else 0)
        self.p("saison_unique", self.saisons[0].get("Name") or "Saison 1")
        c = next((e for e in eps if e["Id"] == self.viser), None)
        if nu and (not c or ud(c).get("Played")): c = nu
        k = next((j for j, s in enumerate(self.saisons) if c and s["Id"] == c.get("SeasonId")), 0)
        l = self.getControl(300); l.reset(); l.addItems([xbmcgui.ListItem(s.get("Name") or f"Saison {s.get('IndexNumber')}", offscreen=True) for s in self.saisons])
        self.montrer(k, c and c["Id"]); l.selectItem(k); self.p("attente", 0); self.setFocusId(400); journal(f"épisodes affichés en {time.time()-t:.2f} s")
    def montrer(self, k, viser=None):
        self.s = k; self.liste = self.par[self.saisons[k]["Id"]]; s = self.getControl(300)
        for j in range(s.size()): s.getListItem(j).setProperty("choisi", "1" if j == k else "")
        c = self.getControl(400); c.reset(); c.addItems([self.carte(e) for e in self.liste])
        c.selectItem(next((j for j, e in enumerate(self.liste) if e["Id"] == viser), 0))
    def carte(self, e):
        u = ud(e); li = xbmcgui.ListItem(e["Name"], duree(e.get("RunTimeTicks")), offscreen=True); a = self.api
        t = (e.get("ImageTags") or {}).get("Primary"); li.setArt({"thumb": a.image(e["Id"], "Primary", t, maxWidth=400) if t else a.fond(self.serie, 480)})
        pct = int(u.get("PlayedPercentage") or 0) if u.get("PlaybackPositionTicks") else 0
        li.setProperties({"num": str(e.get("IndexNumber") or ""), "vu": "1" if u.get("Played") else "", "pct": str(max(5, min(100, round(pct / 5) * 5))) if pct else "",
            "info": "Vu" if u.get("Played") else (reste(e) or date(e.get("PremiereDate"))), "resume": couper(e.get("Overview"), 1280, 2)})
        return li
    def onAction(self, a):
        k = a.getId()
        if k in RETOUR: self.close(); return
        if self.getFocusId() == 300 and k in (1, 2):
            j = self.getControl(300).getSelectedPosition()
            if j != self.s and j >= 0: self.attendu = j; threading.Timer(.25, self.changer, (j,)).start()   # défilement rapide : une seule mise à jour
    def changer(self, j):
        try:
            if self.attendu == j and j != self.s: self.montrer(j)
        except RuntimeError: pass
    def onClick(self, c):
        if c == 300:
            j = self.getControl(300).getSelectedPosition()
            if j != self.s: self.montrer(j)
            self.setFocusId(400)
        elif c == 400:
            j = self.getControl(400).getSelectedPosition()
            if 0 <= j < len(self.liste): self.choix = self.liste[j]; self.close()
