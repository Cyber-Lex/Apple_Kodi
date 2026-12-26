"""Fenêtre d'accueil."""
import os, random, threading, time
import xbmc, xbmcgui
from .api import ADDON, CHEMIN, Erreur, ecrire, journal, lire
from . import rangees
from .catalogue import Catalogue, couper, duree, note, recent, reste, ud
from .lecture import Lecteur
ONGLETS = {101: "accueil", 102: "series", 103: "nouveautes", 104: "films", 105: "collections", 106: "top10", 107: "liste"}
BASE = {"affiche": 1100, "large": 1200, "top": 1300}
RETOUR = {9, 10, 92, 216, 247, 257, 275, 61467, 61448}
GENRE = {"Series": "S É R I E", "BoxSet": "C O L L E C T I O N", "Episode": "S É R I E"}

class Accueil(xbmcgui.WindowXML):
    def preparer(self, api):
        self.api, self.cat, self.lecteur = api, Catalogue(api), Lecteur(api, self.apres_lecture)
        self.lignes, self.heros, self.h, self.page, self.vif = [], [], 0, "accueil", True
        self.courant, self.attendu, self.focus, self.depuis, self.pret, self.relire = None, None, 0, time.time(), False, False
        self.verrou = threading.RLock(); self.serie = None; self.tourne = ADDON.getSettingBool("rotation"); self.listes = {}; self.retour = (0, 0); self.avance = -1; self.expire = False
        return self
    def onInit(self):
        if self.pret or getattr(self, "lance", False):                     # retour du lecteur vidéo
            f, n = self.retour; c = self.liste(f) if f >= 1100 else None
            if c: self.p("rang", f % 100 + 1); xbmc.sleep(60); self.setFocus(c); c.selectItem(n)
            s, self.serie = self.serie, None
            if s and not self.lecteur.isPlayingVideo(): threading.Thread(target=self.ouvrir_serie, args=(s, self.lecteur.dernier), daemon=True).start()   # retour à la liste des épisodes
            return
        self.lance = True; self.p("avance", 0); self.p("rang", 0); self.p("page", "accueil"); self.p("attente", 1)
        threading.Thread(target=self.charger, daemon=True).start(); threading.Thread(target=self.horloge, daemon=True).start()
    def p(self, k, v): self.setProperty(k, "" if v is None else str(v))
    # --- données ---
    def charger(self):
        t = time.time(); c = lire("accueil.json")
        if c and c.get("uid") == self.api.uid and not self.pret:
            self.cat.d = c["d"]; self.afficher(); journal(f"accueil depuis le cache en {time.time()-t:.2f} s")
        try:
            t = time.time(); d = self.cat.charger(); journal(f"données reçues en {time.time()-t:.2f} s")
            ecrire("accueil.json", {"uid": self.api.uid, "d": d}); self.afficher(garder=True)
        except Erreur as e:
            journal(f"chargement impossible : {e}", xbmc.LOGERROR)
            if not self.vif: return
            self.p("attente", 0)
            if e.code == 401: self.expire = True; self.vif = False; self.close()
            elif self.pret: xbmcgui.Dialog().notification("Jellyfin", "Serveur injoignable", xbmcgui.NOTIFICATION_ERROR)
            else: self.echec()
        except RuntimeError: pass                                            # fenêtre fermée pendant le chargement
        except Exception:
            import traceback; journal(traceback.format_exc(), xbmc.LOGERROR); self.p("attente", 0)
            if self.vif and not self.pret: self.echec()
    def echec(self):
        """Rien à afficher (pas de cache) : on propose de réessayer plutôt qu'un écran vide."""
        self.p("message", "Impossible de joindre le serveur Jellyfin.")
        if xbmcgui.Dialog().yesno("Jellyfin", f"Impossible de joindre le serveur Jellyfin.[CR]{self.api.base}", "Quitter", "Réessayer"):
            self.p("message", ""); self.p("attente", 1); threading.Thread(target=self.charger, daemon=True).start()
        else: self.vif = False; self.close()
    def afficher(self, garder=False):
        with self.verrou:
            d, pr = self.cat.d, self.cat.d["profil"]; code = "%x" % ord(pr["emoji"][0]) if pr["emoji"] else ""
            av = os.path.join(CHEMIN, "resources/skins/Default/media/avatars", code + ".png")
            self.p("marque", pr["marque"]); self.p("initiale", pr["marque"][:1]); self.p("profil", pr["nom"]); self.p("profil_couleur", "FF" + pr["couleur"].lstrip("#").upper())
            self.p("profil_lettre", pr["nom"][:1].upper()); self.p("profil_avatar", av if code and os.path.exists(av) else ""); self.p("avec_collections", 1 if d["collectionsItems"] else 0)
            self.ouvrir_page(self.page, garder); self.p("attente", 0); self.pret = True
            self.p("message", "" if self.lignes or self.heros else "Aucun film ni série dans ta bibliothèque Jellyfin.")
    def ouvrir_page(self, nom, garder=False):
        with self.verrou:
            d = self.cat.d; nouv = self.cat.page(nom); self.page = nom; self.p("page", nom)
            sig = lambda l: [(t, n, [(i["Id"], ud(i).get("Played"), ud(i).get("PlayedPercentage")) for i in x]) for t, n, x in l]
            if not (garder and sig(nouv) == sig(self.lignes)):
                f = self.focus if garder else 0; pos = self.liste(f).getSelectedPosition() if f >= 1100 and self.liste(f) else 0
                self.lignes = nouv
                for j, (t, titre, l) in enumerate(nouv):
                    self.p(f"type.{j}", t); self.p(f"titre.{j}", titre); c = self.liste(BASE[t] + j); c.reset(); c.addItems([self.carte(i, t, k) for k, i in enumerate(l)])
                self.p("nb_rangs", len(nouv)); ids = [BASE[t] + j for j, (t, _, _) in enumerate(nouv)]
                for k, i in enumerate(ids):
                    c = self.liste(i); c.controlUp(self.liste(ids[k-1]) if k else self.getControl(201)); c.controlDown(self.liste(ids[k+1]) if k + 1 < len(ids) else c)
                for b in (201, 202, 203, 211, 212): self.getControl(b).controlDown(self.liste(ids[0]) if ids else self.getControl(b))
                if f >= 1100 and ids:
                    j = min(f % 100, len(ids) - 1); c = self.liste(ids[j]); self.p("rang", j + 1); xbmc.sleep(60); self.setFocus(c); c.selectItem(min(pos, max(0, c.size() - 1)))
            hs = {"films": [i for i in d["heros"] if i["Type"] == "Movie"], "series": [i for i in d["heros"] if i["Type"] == "Series"] or d["allSeries"][:8], "top10": d["top"][:8], "liste": d["favoriteItems"][:8], "collections": d["collectionsItems"][:8]}.get(nom) or d["heros"]
            hs = hs or d["allMovies"][:8]
            if [i["Id"] for i in hs] != [i["Id"] for i in self.heros] or not garder: self.heros = hs; self.p("nb_heros", len(hs)); self.montrer_heros(0)
    def liste(self, i):
        if i not in self.listes:
            try: self.listes[i] = self.getControl(i)
            except RuntimeError: return None
        return self.listes[i]
    def carte(self, i, t, k):
        ep = i.get("Type") == "Episode"; large = t == "large"
        li = xbmcgui.ListItem(i.get("SeriesName") if ep else i["Name"], offscreen=True)
        li.setLabel2(f"S{i.get('ParentIndexNumber') or 1} E{i.get('IndexNumber') or 1} · {i['Name']}" if ep else reste(i) or str(i.get("ProductionYear") or ""))
        li.setArt({"thumb": self.api.fond(i, 480)} if large else {"poster": self.api.affiche(i)}); p = {}
        if large: pct = int(ud(i).get("PlayedPercentage") or 0); p["pct"] = str(max(5, min(100, round(pct / 5) * 5))) if pct else ""
        else:
            r = self.cat.rang(i); p["vu"] = "1" if ud(i).get("Played") else ""
            if t == "top": p["rang"] = str(k + 1); r = k + 1
            if r: p["rang_badge"] = f"#{r}"
            elif recent(i): p["badge"] = "NEW"
        li.setProperties({a: b for a, b in p.items() if b}); return li
    # --- bannière ---
    def montrer(self, i):
        if not i: return
        g = [x for x in i.get("Genres") or []][:3]; r = self.cat.rang(i); self.courant = i; reprise = (ud(i).get("PlaybackPositionTicks") or 0) > 0
        v = {"teinte": self.cat.teinte(i), "fond": self.api.fond(i), "logo": self.api.logo(i), "titre": i.get("SeriesName") or i["Name"], "genre_type": GENRE.get(i.get("Type"), "F I L M"),
             "pastille": f"TOP 10 · N° {r} aujourd'hui" if r else ("Ajouté récemment" if recent(i) else ""), "note": f"{note(i):.1f}" if note(i) else "", "annee": i.get("ProductionYear") or "", "age": i.get("OfficialRating") or "",
             "duree": duree(i.get("RunTimeTicks")) if i.get("Type") != "Series" else "", "genres": "  •  ".join(g), "resume": couper(i.get("Overview")), "bouton": "Reprendre" if reprise else "Lecture", "favori": 1 if ud(i).get("IsFavorite") else 0}
        for k, x in v.items(): self.p(k, x)
    def montrer_heros(self, n):
        if not self.heros: return
        self.h = n % len(self.heros); self.p("heros", self.h); self.depuis = time.time(); self.montrer(self.heros[self.h])
    def horloge(self):
        mon, accueil, n = xbmc.Monitor(), xbmcgui.Window(10000), 0
        while self.vif and not mon.waitForAbort(.12):
            n += 1
            if n % 8 == 0: accueil.setProperty("applekodi.ouvert", str(time.time()))
            if n % 3 == 0 and accueil.getProperty("applekodi.montrer"):
                accueil.clearProperty("applekodi.montrer")
                if self.lecteur.isPlayingVideo() and self.lecteur.item: xbmc.executebuiltin("ActivateWindow(fullscreenvideo)")
                else: self.show()
            if n % 3 == 0 and self.pret and accueil.getProperty("applekodi.element"):
                iid = accueil.getProperty("applekodi.element"); accueil.clearProperty("applekodi.element"); threading.Thread(target=self.demande, args=(iid,), daemon=True).start()
            try:
                if not self.pret or self.lecteur.isPlayingVideo(): self.depuis = time.time(); continue
                if self.attendu and time.time() >= self.attendu[0]: i = self.attendu[1]; self.attendu = None; self.montrer(i)
                if self.focus < 1100 and len(self.heros) > 1 and self.tourne:
                    e = time.time() - self.depuis; d = self.cat.d["rotation"]
                    if e >= d: self.montrer_heros(self.h + 1); e = 0
                    a = min(31, int(e * 31 / d))
                    if a != self.avance: self.avance = a; self.p("avance", a)       # image fixe : un contrôle « progress » ferait redessiner à 60 i/s
                if self.relire: self.relire = False; threading.Thread(target=self.charger, daemon=True).start()
            except RuntimeError: return
        if self.vif: self.vif = False; self.force = True; self.close()      # arrêt de Kodi ou du script
    # --- télécommande ---
    def element(self):
        if self.focus < 1100: return None
        try: j = self.focus % 100; return self.lignes[j][2][max(0, self.liste(self.focus).getSelectedPosition())]
        except (IndexError, AttributeError): return None
    def prevoir(self):
        i = self.element()
        if i and i is not self.courant: self.attendu = (time.time() + .22, i)
    def onFocus(self, c):
        avant, self.focus = self.focus, c
        if c >= 1100: self.p("rang", c % 100 + 1); self.prevoir()
        elif avant >= 1100: self.attendu = None; self.p("rang", 0); self.montrer_heros(self.h)
        if 101 <= c <= 113 or 201 <= c <= 212: self.p("rang", 0)
    def onAction(self, a):
        k = a.getId()
        if k in RETOUR:
            if self.focus >= 1100:
                self.p("rang", 0); xbmc.sleep(40); self.setFocusId(201)
            elif self.page != "accueil": self.ouvrir_page("accueil"); self.setFocusId(201)
            else: self.vif = False; self.close()
        elif k in (1, 2, 3, 4, 5, 6) and self.focus >= 1100: self.prevoir()
        elif k == 79 and self.focus >= 1100: self.jouer(self.element())
    def onClick(self, c):
        if c in ONGLETS: self.ouvrir_page(ONGLETS[c])
        elif c >= 1100: self.jouer(self.element())
        elif c == 201: self.jouer(self.courant)
        elif c == 203: threading.Thread(target=self.favori, daemon=True).start()     # réseau : jamais sur le fil de la télécommande
        elif c == 211: self.montrer_heros(self.h - 1)
        elif c == 212: self.montrer_heros(self.h + 1)
        elif c == 111:
            l = [i for i in self.cat.d["allMovies"] + self.cat.d["allSeries"] if not ud(i).get("Played")]
            if l: self.depuis = time.time() + 20; self.montrer(random.choice(l)); self.setFocusId(201)
        elif c == 202 and self.courant and self.courant.get("Type") == "Series": self.ouvrir_serie(self.courant)
        elif c == 202: self.bientot("La page de détail")
        elif c == 112: self.bientot("La recherche")
        elif c == 113: self.compte()
    def compte(self):
        """Bouton profil : changer d'utilisateur ou se déconnecter."""
        n = self.api.nom or "?"
        c = xbmcgui.Dialog().contextmenu([f"Changer d'utilisateur (connecté : {n})", "Se déconnecter", "Annuler"])
        if c not in (0, 1): return
        if self.lecteur.a_nous(): self.lecteur.stop()
        self.api.deconnecter(); self.cat.d = {}; self.lignes = []; self.heros = []
        xbmcgui.Dialog().notification("Jellyfin", "Déconnecté", os.path.join(CHEMIN, "resources/icon.png"), 2500)
        self.expire = c == 0; self.vif = False; self.close()               # 0 : la boucle de principal.py redemande la connexion
    def bientot(self, q): xbmcgui.Dialog().notification("Jellyfin", q + " arrive à une prochaine étape", os.path.join(CHEMIN, "resources/icon.png"), 3000)
    def favori(self):
        i = self.courant
        if not i: return
        u = i.setdefault("UserData", {}); v = not u.get("IsFavorite")
        try: self.api.appel(f"/UserFavoriteItems/{i['Id']}", methode="POST" if v else "DELETE", userId=self.api.uid)
        except Erreur as e: journal(e, xbmc.LOGERROR); xbmcgui.Dialog().notification("Jellyfin", "Ma liste : modification impossible", xbmcgui.NOTIFICATION_ERROR, 3000); return
        u["IsFavorite"] = v; self.p("favori", 1 if v else 0); self.relire = True
    def jouer(self, i):
        self.retour = (self.focus, self.liste(self.focus).getSelectedPosition() if self.focus >= 1100 else 0)
        if i and i.get("Type") == "Series": self.ouvrir_serie(i)
        elif i: threading.Thread(target=self.lecteur.lire, args=(i,), daemon=True).start()
    def ouvrir_serie(self, i, viser=None):
        from .episodes import Episodes
        e = Episodes("script-applekodi-episodes.xml", CHEMIN, "Default", "1080i").preparer(self.api, i, viser); e.doModal(); c = e.choix; del e
        if c: self.serie = i; threading.Thread(target=self.lecteur.lire, args=(c,), daemon=True).start()
    def apres_lecture(self): self.relire = True; rangees.actualiser()
    def demande(self, iid):
        """Élément choisi sur l'accueil de Kodi."""
        try: i = self.api.appel(f"/Items/{iid}", userId=self.api.uid)
        except Erreur as e: journal(f"élément demandé : {e}", xbmc.LOGERROR); i = None
        if i and self.vif: self.jouer(i)
        elif self.vif: xbmcgui.Dialog().notification("Jellyfin", "Contenu indisponible", xbmcgui.NOTIFICATION_ERROR)

def ouvrir(api):
    f = Accueil("script-applekodi-accueil.xml", CHEMIN, "Default", "1080i").preparer(api)
    f.doModal(); f.vif = False
    if f.lecteur.item:                                                  # sortie de l'app : la vidéo ne continue jamais seule
        if f.lecteur.a_nous(): f.lecteur.stop()
        f.lecteur.finir()
    return f.expire
