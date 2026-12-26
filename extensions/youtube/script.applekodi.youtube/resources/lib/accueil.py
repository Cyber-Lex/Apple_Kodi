"""Écran principal : menu à gauche ; accueil en rangées, autres pages en grille de miniatures 16:9."""
import re
import hashlib, json, os, threading, time
import xbmc, xbmcaddon, xbmcgui, xbmcvfs
from . import actions, compte, images, options, panneau, yt
from .reseau import Erreur, journal

ADDON = xbmcaddon.Addon("script.applekodi.youtube")
PROFIL = xbmcvfs.translatePath(ADDON.getAddonInfo("profile"))
SECTIONS = (("recherche", "Recherche"), ("accueil", "Accueil"), ("abonnements", "Abonnements"), ("historique", "Historique"), ("musique", "Musique"), ("jeux", "Jeux vidéo"),
            ("actus", "Actualités"), ("sport", "Sport"), ("direct", "En direct"), ("playlists", "Playlists"), ("plus_tard", "À regarder plus tard"), ("jaime", "Vidéos « J'aime »"))
FIXES = {"recherche", "accueil"}
def construire_menu():
    vis = options.lire("sections")
    m = [(c, n) for c, n in SECTIONS if c in FIXES or vis.get(c, True)]
    m += [("epingle:" + e["id"], e["titre"]) for e in options.lire("epingles")]
    return m + [("code_tv", "Associer un téléphone"), ("compte", "Changer de compte" if compte.connecte() else "Se connecter"), ("reglages", "Réglages")]
RAIL, GRILLE = 300, 500
RANGS_COMPTE = ((601, "historique", "Reprendre"), (602, "accueil", "Pour vous"), (603, "abonnements", "Abonnements"), (604, "musique", "Musique"), (605, "actus", "Actualités"))
RANGS_LIBRE = ((601, "musique", "Musique"), (602, "jeux", "Jeux vidéo"), (603, "actus", "Actualités"), (604, "sport", "Sport"), (605, "direct", "En direct"))
def filtrer(f):
    o = options.tout(); bl = o["chaines_bloquees"]
    return [x for x in f if x.get("chaine_id") not in bl and not (o["masquer_vues"] and x.get("prog", 0) >= 90) and not (o["masquer_direct"] and x.get("duree") == "EN DIRECT")]
LECTURE = "plugin://plugin.video.youtube/play/?video_id={}"      # seule ligne à adapter pour YouTube 8.0

def _cache(nom, d=None):
    p = os.path.join(PROFIL, "cache", hashlib.md5(nom.encode("utf8")).hexdigest() + ".json")
    if d is None:
        try:
            with open(p, encoding="utf8") as f: return json.load(f)
        except (OSError, ValueError): return None
    try:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p + ".tmp", "w", encoding="utf8") as f: json.dump(d, f, ensure_ascii=False)
        os.replace(p + ".tmp", p)
    except OSError as e: journal(f"cache : {e}")

class Accueil(xbmcgui.WindowXML):
    def onInit(self):
        if getattr(self, "pret", False):          # retour d'une vidéo ou d'un dialogue
            self.setFocusId(self.cible()); return
        self.pret, self.vif, self.gen, self.fiches, self.suite, self.plus = True, True, 0, [], None, False
        self.pile, self.vue, self.focus, self.recherche, self.vers_grille = [], None, RAIL, "", False
        self.rail, self.grille = self.getControl(RAIL), self.getControl(GRILLE)
        self.RANGS = RANGS_COMPTE if compte.connecte() else RANGS_LIBRE
        self.rangs = {i: [] for i, _, _ in self.RANGS}; self.lrangs = {i: self.getControl(i) for i, _, _ in self.RANGS}
        for i, _, nom in self.RANGS: self.p(f"rang{i}", nom)
        self.remplir_menu()
        dep = options.lire("page_depart"); cles = [m[0] for m in self.menus]; self.choix_rail = cles.index(dep) if dep in cles else cles.index("accueil")
        self.rail.selectItem(self.choix_rail)
        self.ouvrir_menu(self.choix_rail)
        self.setFocusId(RAIL)
        threading.Thread(target=self.horloge, daemon=True).start()

    def remplir_menu(self):
        self.menus = construire_menu(); items = []
        for cle, nom in self.menus:
            li = xbmcgui.ListItem(nom); li.setProperty("cle", cle); li.setArt({"icon": "ic_epingle.png" if cle.startswith("epingle:") else f"ic_{cle}.png"}); items.append(li)
        self.rail.reset(); self.rail.addItems(items)

    def ouvrir_menu(self, pos):
        cle, nom = self.menus[pos]; self.choix_rail = pos; self.pile = []; self.vers_grille = False
        if cle.startswith("epingle:"): self.ouvrir({"browse": cle[8:], "titre": nom, "page": cle})
        else: self.ouvrir({"page": cle, "titre": nom})

    def p(self, k, v): self.setProperty(k, str(v))

    # ---------- chargement des pages ----------
    def ouvrir(self, vue, empiler=False):
        if empiler and self.vue: self.pile.append(self.vue)
        if empiler: self.vers_grille = True            # chaîne ou playlist ouverte : la sélection va sur ses vidéos, pas dans le menu
        self.vue = vue; self.gen += 1; g = self.gen
        self.p("titre", vue["titre"]); self.p("page", vue.get("page", "")); self.p("message", "")
        if vue.get("page") == "accueil" and "q" not in vue: return self.ouvrir_accueil(g)
        if vue.get("page") in yt.PERSO and not compte.connecte():
            self.remplir([], "Connecte-toi pour voir cette page : menu de gauche, « Se connecter ».", None); self.p("charge", ""); return
        cle = ("q_" + vue["q"]) if "q" in vue else (vue.get("browse") or vue.get("page"))
        c = _cache(cle)
        if c: self.remplir(c["fiches"], c.get("message", ""), None)
        else: self.remplir([], "", None)
        self.p("charge", 1)
        threading.Thread(target=self.charger, args=(vue, g, cle), daemon=True).start()

    def charger(self, vue, g, cle):
        try:
            if "q" in vue: f, s, m = yt.chercher(vue["q"])
            elif "browse" in vue: f, s, m = yt.page(browse=vue["browse"], params=vue.get("params"))
            else: f, s, m = yt.page(vue["page"])
        except Erreur as e:
            journal(f"page {cle} : {e.code}", xbmc.LOGERROR)
            if g == self.gen: self.p("charge", ""); self.p("message", "YouTube ne répond pas. Réessaie dans un instant." if not self.fiches else "")
            return
        if g != self.gen or not self.vif: return
        f = filtrer(f); _cache(cle, {"fiches": f, "message": m})
        if [x["id"] for x in f] != [x["id"] for x in self.fiches] or not self.grille.size(): self.remplir(f, m, s)
        else: self.suite = s; self.p("message", "" if f else m)
        self.p("charge", "")
        if self.vers_grille and f: self.vers_grille = False; self.viser_grille()

    def ouvrir_accueil(self, g):
        self.remplir([], "", None); self.p("vide", ""); self.p("charge", 1)
        for i, cle, nom in self.RANGS:
            c = _cache(cle); self.remplir_rang(i, (c or {}).get("fiches", []))
        reste = [len(self.RANGS)]; msg = {}
        def tache(i, cle):
            try:
                f, _, m = yt.page(cle); msg[cle] = m; f = filtrer(f)
                if g == self.gen and self.vif:
                    _cache(cle, {"fiches": f, "message": m})
                    if [x["id"] for x in f] != [x["id"] for x in self.rangs[i]]: self.remplir_rang(i, f)
            except Erreur as e: journal(f"rangée {cle} : {e.code}", xbmc.LOGERROR)
            finally:
                reste[0] -= 1
                if not reste[0] and g == self.gen:
                    self.p("charge", "")
                    vide = not any(self.rangs.values())
                    self.p("vide", 1 if vide else ""); self.p("message", (msg.get("accueil") or "YouTube ne propose rien pour l'instant.") if vide else "")
                    if self.getFocusId() not in (RAIL,) and self.getFocusId() != self.cible(): self.setFocusId(self.cible())
        for i, cle, _ in self.RANGS: threading.Thread(target=tache, args=(i, cle), daemon=True).start()

    def remplir_rang(self, i, fiches):
        self.rangs[i] = list(fiches)[:30]; l = self.lrangs[i]
        l.reset()
        if fiches: l.addItems([self.item(x) for x in self.rangs[i]])

    def cible(self, apres=None, sens=1):
        """Contrôle qui doit recevoir le focus en quittant le menu (ou en changeant de rangée)."""
        if self.getProperty("page") == "accueil":
            ids = [i for i, _, _ in self.RANGS if self.rangs[i]]
            if not ids: return RAIL
            if apres is None: return ids[0]
            suiv = [i for i in ids if (i > apres if sens > 0 else i < apres)]
            return (suiv[0] if sens > 0 else suiv[-1]) if suiv else apres
        return GRILLE if self.grille.size() else RAIL

    def item(self, x):
        li = xbmcgui.ListItem(x.get("titre", ""))
        meta = " · ".join(v for v in (x.get("vues"), x.get("date")) if v)
        if x.get("type") == "playlist": meta = x.get("compte", "") or "Playlist"
        if x.get("type") == "chaine": meta = "Chaîne"
        d = x.get("duree", "")
        li.setProperties({"chaine": x.get("chaine", ""), "meta": meta, "duree": d, "type": x.get("type", ""),
                          "dl": "L" if d == "EN DIRECT" else str(min(8, max(4, len(d)))) if d else "",
                          "prog": str(min(10, max(1, round(x["prog"] / 10)))) if x.get("prog") else ""})
        loc = images.deja(x.get("image", ""))                        # téléchargées en IPv4 : le curl de Kodi échoue sur i.ytimg.com
        if loc: li.setArt({"thumb": loc})
        else: images.demander(x.get("image", ""), lambda p, li=li, g=self.gen: g == self.gen and li.setArt({"thumb": p}))
        return li

    def remplir(self, fiches, message, suite):
        images.vider_file()
        self.fiches, self.suite = list(fiches), suite
        if fiches and self.getFocusId() == GRILLE: self.vers_grille = True      # vider la grille lui fait perdre la sélection : on la redonne
        self.grille.reset()
        if fiches: self.grille.addItems([self.item(x) for x in fiches])
        self.p("message", "" if fiches else message)
        self.p("vide", "" if fiches else 1)
        if not fiches and self.getFocusId() == GRILLE and not self.vers_grille: self.setFocusId(RAIL)
        elif fiches and self.vers_grille: self.vers_grille = False; self.viser_grille()

    def viser_grille(self):
        """La grille ne devient visible qu'à l'image suivante : Kodi ignore la sélection demandée avant, donc on insiste."""
        g = self.gen
        def tache():
            tenu = 0
            for _ in range(40):
                if g != self.gen or not self.vif: return
                try:
                    if self.getFocusId() == GRILLE: tenu += 1
                    else: tenu = 0; self.setFocusId(GRILLE)
                except RuntimeError: pass
                if tenu >= 6: return                       # tient depuis 0,3 s : c'est acquis
                xbmc.sleep(50)
        threading.Thread(target=tache, daemon=True).start()

    def charger_plus(self):
        s, g, vue = self.suite, self.gen, self.vue
        if not s or self.plus: return
        self.plus = True; self.suite = None
        def tache():
            try:
                f, s2, _ = yt.chercher(None, suite=s) if "q" in vue else yt.page(suite=s)
                if g != self.gen: return
                vus = {x["id"] for x in self.fiches}; f = filtrer(x for x in f if x["id"] not in vus)
                self.fiches += f; self.grille.addItems([self.item(x) for x in f]); self.suite = s2
            except Erreur as e: journal(f"suite : {e.code}")
            finally: self.plus = False
        threading.Thread(target=tache, daemon=True).start()

    # ---------- boucle de fond ----------
    def horloge(self):
        mon, acc, n, vu, depuis = xbmc.Monitor(), xbmcgui.Window(10000), 0, 0, 0
        while self.vif and not mon.waitForAbort(.12):
            n += 1
            try:
                if n % 8 == 0: acc.setProperty("vfyt.ouvert", str(time.time()))
                if n % 3 == 0 and acc.getProperty("vfyt.montrer"):
                    acc.clearProperty("vfyt.montrer")
                    if xbmc.Player().isPlayingVideo(): xbmc.executebuiltin("ActivateWindow(fullscreenvideo)")
                    else: self.show()
                if n % 3 == 0 and acc.getProperty("vfyt.aller") and not xbmc.Player().isPlayingVideo():      # demandé par le lecteur : ouvrir une chaîne ou la recherche
                    vers = json.loads(acc.getProperty("vfyt.aller")); acc.clearProperty("vfyt.aller")
                    if "browse" in vers: self.vers_grille = True; self.ouvrir(vers, empiler=True)
                    else: threading.Thread(target=self.chercher, daemon=True).start()
                if xbmc.Player().isPlayingVideo(): continue
                f = self.getFocusId()
                if f == RAIL:
                    pos = self.rail.getSelectedPosition()
                    if pos != vu: vu, depuis = pos, time.time()
                    elif pos != self.choix_rail and time.time() - depuis > .35:
                        cle = self.menus[pos][0]
                        if cle in yt.PAGES or cle.startswith("epingle:"): self.ouvrir_menu(pos)
                elif f == GRILLE and self.suite and self.grille.getSelectedPosition() >= self.grille.size() - 8: self.charger_plus()
            except RuntimeError: return
        if self.vif:
            self.vif = False
            if not mon.abortRequested(): self.close()      # à l'arrêt de Kodi, close() bloquerait (Kodi ferme lui-même la fenêtre)

    # ---------- télécommande ----------
    def onClick(self, c):
        if c == RAIL:
            pos = self.rail.getSelectedPosition(); cle = self.menus[pos][0]
            if cle == "recherche": self.chercher()
            elif cle == "compte": self.changer = True; self.vif = False; self.close()
            elif cle == "reglages": self.reglages()
            elif cle == "code_tv":
                from . import codetv; codetv.montrer()
            else:
                if pos != self.choix_rail or self.pile: self.ouvrir_menu(pos)
                if self.cible() != RAIL: self.setFocusId(self.cible())
        elif c == GRILLE or c in self.rangs:
            x = self.selection()
            if not x: return
            if x["type"] == "video": self.lire(x)
            else: self.ouvrir({"browse": x["id"], "titre": x.get("titre") or "", "params": x.get("params")}, empiler=True)

    def selection(self):
        f = self.getFocusId()
        try:
            if f in self.rangs: return self.rangs[f][self.lrangs[f].getSelectedPosition()]
            return self.fiches[self.grille.getSelectedPosition()]
        except (IndexError, TypeError): return None

    def lire(self, x):
        xbmcgui.Window(10000).setProperty("vfyt.lance", x["id"]); xbmc.executebuiltin(f"PlayMedia({LECTURE.format(x['id'])})")

    def chercher(self):
        h = options.lire("recherches") if options.lire("garder_recherches") else []; q = None
        if h:
            q = panneau.choisir("Recherche", [("", "Nouvelle recherche…")] + [(x, x) for x in h])
            if q is None: return
        q = q or xbmcgui.Dialog().input("Rechercher sur YouTube", self.recherche)
        if not q: return
        if options.lire("garder_recherches"): options.ecrire("recherches", ([q] + [x for x in options.lire("recherches") if x != q])[:15])
        self.recherche = q; self.choix_rail = [m[0] for m in self.menus].index("recherche"); self.pile = []
        self.vers_grille = True
        self.ouvrir({"q": q, "titre": f"Résultats pour « {q} »", "page": "recherche"})

    def menu(self):
        x = self.selection()
        if not x: return
        L, cid, ch, eps = panneau.ligne, x.get("chaine_id") or (x["id"] if x["type"] == "chaine" else ""), x.get("chaine") or x.get("titre", ""), options.lire("epingles")
        v = x["type"] == "video"; cible = x["id"] if not v else cid; epingle = any(e["id"] == cible for e in eps)
        def lignes():
            r = []
            if v: r += [L("lire", "Lire"), L("plus_tard", "Enregistrer dans « À regarder plus tard »"), L("enregistrer", "Enregistrer dans une playlist…")]
            if v or cid and x["type"] != "chaine": r.append(L("chaine", "Ouvrir la chaîne", ch))
            if v or cid: r += [L("abonner", "S'abonner", ch), L("desabonner", "Se désabonner", ch)]
            if v or cible: r.append(L("epingler", "Détacher du menu" if epingle else "Épingler au menu", (x.get("titre") if not v else ch) or ""))
            if v: r += [L("description", "Description"), L("commentaires", "Commentaires"), L("partager", "Partager par QR code")]
            if v and self.getProperty("page") in ("plus_tard", "jaime"): r.append(L("retirer", "Retirer de cette liste"))
            if v or cid: r.append(L("bloquer", "Ne plus afficher cette chaîne", ch))
            return r
        k = panneau.menu(x.get("titre", ""), lignes)
        if not cid and k in ("chaine", "abonner", "desabonner", "bloquer") or k == "epingler" and not cible:      # identifiant absent de la vignette : on le demande à YouTube
            try: d = yt.details(x["id"])
            except Erreur: d = {}
            cid = d.get("chaine_id"); ch = d.get("chaine") or ch; cible = cible or cid; epingle = any(e["id"] == cible for e in eps)
            if not cid: panneau.avis("Chaîne introuvable"); return
        if k == "lire": self.lire(x)
        elif k == "plus_tard": actions.plus_tard(x["id"])
        elif k == "enregistrer": actions.enregistrer(x["id"])
        elif k == "chaine": self.ouvrir({"browse": cid, "titre": re.sub(r"\s+et\s+\d+\s+autre.*$", "", ch) or "Chaîne"}, empiler=True)
        elif k == "abonner": actions.faire(lambda: yt.abonner(cid), f"Abonné à {ch}")
        elif k == "desabonner": actions.faire(lambda: yt.abonner(cid, False), f"Désabonné de {ch}")
        elif k == "epingler":
            options.ecrire("epingles", [e for e in eps if e["id"] != cible] if epingle else eps + [{"id": cible, "titre": (x.get("titre") if not v else ch) or "Chaîne"}]); self.refaire_menu()
        elif k in ("description", "commentaires"):
            try: d = yt.details(x["id"])
            except Erreur: panneau.avis("YouTube ne répond pas"); return
            getattr(actions, k)(d)
        elif k == "partager": actions.partager(x["id"])
        elif k == "retirer":
            if self.getProperty("page") == "jaime": ok = actions.faire(lambda: yt.avis(x["id"], "removelike"), "Vidéo retirée")
            else: ok = actions.faire(lambda: yt.retirer_playlist("WL", x["id"]), "Vidéo retirée")
            if ok: self.ouvrir(self.vue)
        elif k == "bloquer":
            options.ecrire("chaines_bloquees", {**options.lire("chaines_bloquees"), cid: ch}); panneau.avis(f"{ch} n'apparaîtra plus"); self.ouvrir(self.vue)

    def refaire_menu(self):
        cle = self.menus[self.choix_rail][0]; self.remplir_menu(); cles = [m[0] for m in self.menus]
        self.choix_rail = cles.index(cle) if cle in cles else cles.index("accueil"); self.rail.selectItem(self.choix_rail)

    def reglages(self):
        """Réglages rangés comme dans SmartTube : une rubrique ouvre un sous-panneau."""
        from .barre import regler_sponsorblock
        L, O = panneau.ligne, options
        def inter(k, nom, sous=""): return L(k, nom, sous, O.lire(k), lambda: O.basculer(k) and None)
        def interface():
            def sec(c):
                def f(): d = dict(O.lire("sections")); d[c] = not d.get(c, True); O.ecrire("sections", d)
                return f
            def depart():
                k = panneau.choisir("Page de démarrage", [(c, n) for c, n in SECTIONS if c != "recherche"], O.lire("page_depart"))
                if k: O.ecrire("page_depart", k)
            panneau.menu("Interface", lambda: [L("dep", "Page de démarrage", dict(SECTIONS).get(O.lire("page_depart"), ""), None, depart)] + [L(c, n, "", O.lire("sections").get(c, True), sec(c)) for c, n in SECTIONS if c not in FIXES])
            self.refaire_menu()
        def lecteur():
            def vit():
                v = panneau.choisir("Vitesse par défaut", [(x, actions.nom_vitesse(x)) for x in actions.VITESSES], O.lire("vitesse"))
                if v: O.ecrire("vitesse", v)
            panneau.menu("Lecteur", lambda: [L("q", "Qualité vidéo maximale", dict(actions.QUALITES).get(O.lire("qualite"), ""), None, lambda: actions.qualite_defaut() and None),
                L("v", "Vitesse par défaut", actions.nom_vitesse(O.lire("vitesse")), None, vit), inter("vitesse_chaine", "Mémoriser la vitesse par chaîne"), inter("suite_auto", "Enchaîner la vidéo suivante"),
                inter("repeter", "Répéter la vidéo"), inter("dislikes", "Afficher les « Je n'aime pas »", "Estimation de returnyoutubedislike.com")])
        def filtres():
            def bl():
                def lever(c):
                    def f(): O.ecrire("chaines_bloquees", {a: b for a, b in O.lire("chaines_bloquees").items() if a != c})
                    return f
                if not O.lire("chaines_bloquees"): panneau.avis("Aucune chaîne masquée"); return
                panneau.menu("Chaînes masquées", lambda: [L(c, n or c, "OK pour réafficher", None, lever(c)) for c, n in O.lire("chaines_bloquees").items()])
            panneau.menu("Filtres", lambda: [inter("masquer_vues", "Masquer les vidéos déjà vues"), inter("masquer_direct", "Masquer les directs"), L("bl", "Chaînes masquées", str(len(O.lire("chaines_bloquees"))), None, bl)])
        def recherche():
            panneau.menu("Recherche", lambda: [inter("garder_recherches", "Mémoriser les recherches"), L("eff", "Effacer les recherches mémorisées", f"{len(O.lire('recherches'))} enregistrée(s)", None, lambda: O.ecrire("recherches", []))])
        panneau.menu("Réglages", lambda: [L("i", "Interface", "Sections du menu, page de démarrage", None, interface), L("l", "Lecteur", "Qualité, vitesse, enchaînement", None, lecteur),
            L("s", "SponsorBlock", "Activé" if O.lire("sb") else "Désactivé", None, regler_sponsorblock), L("f", "Filtres", "Vidéos vues, directs, chaînes masquées", None, filtres),
            L("r", "Recherche", "", None, recherche), L("c", "Cast depuis un téléphone", "Nom affiché, activation", None, ADDON.openSettings)])
        if self.vue: self.ouvrir(self.vue)

    def onAction(self, a):
        k = a.getId()
        if k in (xbmcgui.ACTION_NAV_BACK, xbmcgui.ACTION_PREVIOUS_MENU):
            if self.pile:
                v = self.pile.pop(); self.vue = None; self.vers_grille = v.get("page") != "accueil"; self.ouvrir(v); return
            if self.getFocusId() != RAIL: self.setFocusId(RAIL); return
            self.vif = False; self.close()
        elif k in (xbmcgui.ACTION_CONTEXT_MENU, 117) and self.getFocusId() != RAIL: self.menu()
        elif k == xbmcgui.ACTION_MOVE_RIGHT and self.getFocusId() == RAIL and self.cible() != RAIL: self.setFocusId(self.cible())
        elif k in (xbmcgui.ACTION_MOVE_DOWN, xbmcgui.ACTION_MOVE_UP) and self.getFocusId() in self.rangs:
            f = self.getFocusId(); n = self.cible(f, 1 if k == xbmcgui.ACTION_MOVE_DOWN else -1)
            if n != f: self.setFocusId(n)

def ouvrir(chemin):
    images.menage()
    w = Accueil("script-vfyt-accueil.xml", chemin, "Default", "1080i")
    w.changer = False
    w.doModal(); w.vif = False; changer = w.changer; del w
    return changer
