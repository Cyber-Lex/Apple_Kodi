"""Barre de lecture façon YouTube, posée sur le lecteur natif de Kodi pendant une vidéo YouTube.
Masquée : aucun dessin ni minuteur. Affichée : une mise à jour toutes les 0,25 s.
Touches (comme l'app YouTube TV) :
  (v1.0 : deux rangées de boutons, suggestions, chapitres et passages SponsorBlock, comme SmartTube)
  barre masquée : OK = pause/lecture · ◀ ▶ = -10 s / +10 s · ▲ ▼ = afficher · Retour = quitter la vidéo
  barre affichée : ◀ ▶ sur la barre = se déplacer (appuis cumulés, accélère) · OK = pause/lecture · ▼ = boutons · Retour = masquer"""
import json, re, threading, time
import xbmc, xbmcgui
from . import actions, images, options, panneau, segments, yt
from .reseau import Erreur, journal

GAUCHE, DROITE, HAUT, BAS, OK, STOP = 1, 2, 3, 4, 7, 13
SOURIS = {100, 101, 103, 104, 105, 106, 107, 108, 109}
RETOUR = {9, 10, 92, 216, 247, 257, 275, 61467, 61448}
TOUCHES_LECTURE = {12, 68, 79, 229}
DELAI = 5
X0, LARG, Y_BARRE = 96, 1728, 872
NB_SEG, NB_CHAP = 12, 40
LECTURE = "plugin://plugin.video.youtube/play/?video_id={}"
FORMATS = (("normal", "Normal"), ("zoom", "Zoom"), ("widezoom", "Zoom large"), ("stretch16x9", "Étirer en 16:9"), ("stretch4x3", "Étirer en 4:3"), ("original", "Taille d'origine"))
def rpc(m, **p):
    try: return json.loads(xbmc.executeJSONRPC(json.dumps({"jsonrpc": "2.0", "id": 1, "method": m, "params": p}))).get("result")
    except ValueError: return None

def horaire(s):
    s = max(0, int(s)); return f"{s // 3600}:{s // 60 % 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60}:{s % 60:02d}"

class Barre(xbmcgui.WindowXMLDialog):
    def preparer(self, lecteur):
        self.l = lecteur; self.mode = ""; self.fin = 0; self.cible = None; self.saut_a = 0; self.serie = 0; self.dernier = 0; self.arme = False
        self.reveil = threading.Event(); self.tic = None; self.verrou = threading.Lock(); self.ferme = False; self.prete = False; self.gel = False; self.sugg = []
        return self
    def p(self, k, v): self.setProperty(k, "" if v is None else str(v))
    def onInit(self):
        if self.prete: return
        self.fil, self.cache, self.point = self.getControl(21), self.getControl(23), self.getControl(22); self.prete = True
        self.p("mode", ""); self.viser(1)
        for i in [101 + k for k in range(NB_SEG)] + [121 + k for k in range(NB_CHAP)]: self.getControl(i).setVisible(False)
        self.actualiser()
        self.montrer(focus=31)                              # visible quelques secondes au lancement, comme SmartTube
    # --- lecteur ---
    def position(self):
        try: return self.l.getTime()
        except RuntimeError: return 0
    def duree(self):
        try: return self.l.getTotalTime() or 0
        except RuntimeError: return 0
    def en_pause(self): return xbmc.getCondVisibility("Player.Paused")
    # --- affichage ---
    def viser(self, c):
        for _ in range(8):
            try: self.setFocusId(c)
            except RuntimeError: pass
            if self.getFocusId() == c: return
            xbmc.sleep(25)
    def montrer(self, mode="tout", focus=20):
        avant = self.mode; self.mode = mode; self.fin = time.time() + (DELAI if mode == "tout" else 2.5); self.dessiner(); self.p("mode", mode)
        if mode == "tout" and avant != "tout": self.viser(focus)
        with self.verrou:
            if not self.tic: self.tic = threading.Thread(target=self.rythme, daemon=True); self.tic.start()
    def masquer(self):
        self.arme = False; self.p("quitter", ""); self.mode = ""; self.p("mode", ""); self.reveil.set(); self.viser(1)
    def dessiner(self):
        t = self.cible if self.cible is not None else self.position(); d = self.duree() or 1; f = max(0, min(1, t / d))
        self.p("temps", horaire(t)); self.p("duree", horaire(d)); self.p("pause", 1 if self.en_pause() else "")
        self.p("cherche", 1 if self.cible is not None else "")
        ch = [n for a, n in self.l.fiche.get("chapitres", []) if a <= t + .5]; self.p("chapitre", ch[-1] if ch else "")
        if self.prete:
            try: c = max(f, min(1, float(xbmc.getInfoLabel("Player.ProgressCache") or 0) / 100))
            except ValueError: c = f
            self.fil.setWidth(max(1, int(LARG * f))); self.cache.setWidth(max(1, int(LARG * c))); self.point.setPosition(X0 + int(LARG * f) - 13, Y_BARRE - 10)
    # --- fiche de la vidéo ---
    def actualiser(self):
        """Titre, états des boutons, suggestions ; rappelé quand la fiche arrive du réseau."""
        if not self.prete or self.ferme: return
        d, o = self.l.fiche, options.tout()
        self.p("titre", d.get("titre")); self.p("chaine", d.get("chaine"))
        self.p("infos", "  ·  ".join(x for x in (d.get("chaine"), d.get("abonnes"), d.get("vues"), d.get("date")) if x))
        self.p("n_jaime", d.get("likes")); n = d.get("dislikes"); self.p("n_jaimepas", "" if n is None else f"{n / 1000:.0f} k" if n >= 1000 else n)
        self.p("e_jaime", 1 if d.get("avis") == "LIKE" else ""); self.p("e_jaimepas", 1 if d.get("avis") == "DISLIKE" else "")
        self.p("e_abonner", 1 if d.get("abonne") else ""); self.p("e_repeter", 1 if o["repeter"] else ""); self.p("e_sponsor", 1 if o["sb"] else "")
        self.p("e_vitesse", 1 if abs(self.l.vitesse - 1) > .01 else ""); self.p("e_minuterie", 1 if self.l.minuterie else "")
        s = [x for x in d.get("suggestions", []) if x["type"] == "video"]
        if s and s != self.sugg:
            self.sugg = s; items = []
            for x in s:
                li = xbmcgui.ListItem(x.get("titre", "")); li.setProperties({"chaine": x.get("chaine", ""), "duree": x.get("duree", ""), "meta": " · ".join(v for v in (x.get("vues"), x.get("date")) if v)})
                images.demander(x.get("image", ""), lambda p, li=li: self.ferme or li.setArt({"thumb": p})); items.append(li)
            l = self.getControl(60); l.reset(); l.addItems(items); self.p("suites", 1)
        self.reperes()
    def reperes(self):
        d = self.duree()
        if d < 2: return
        segs = self.l.segments if options.lire("sb_couleurs") else []
        for i in range(NB_SEG):
            c = self.getControl(101 + i)
            if i < len(segs):
                a, b, cat = segs[i]; c.setPosition(X0 + int(LARG * a / d), Y_BARRE); c.setWidth(max(4, int(LARG * (min(b, d) - a) / d))); c.setColorDiffuse(segments.COULEUR.get(cat, "FF00D400")); c.setVisible(True)
            else: c.setVisible(False)
        ch = [a for a, _ in self.l.fiche.get("chapitres", []) if 0 < a < d]
        for i in range(NB_CHAP):
            c = self.getControl(121 + i)
            if i < len(ch): c.setPosition(X0 + int(LARG * ch[i] / d) - 2, Y_BARRE); c.setVisible(True)
            else: c.setVisible(False)
    def message(self, t):
        """Petit message en haut à droite, même barre masquée."""
        self.p("avis", t); n = self._avis = time.time()
        def effacer():
            time.sleep(2.5)
            if self._avis == n and not self.ferme: self.p("avis", "")
        threading.Thread(target=effacer, daemon=True).start()
    def flash(self, nom):
        """Grand pictogramme au centre, comme YouTube, qui s'efface seul."""
        self.p("flash", ""); self.p("flash", nom); n = time.time(); self.dernier = n
        def effacer():
            time.sleep(.7)
            if self.dernier == n and not self.ferme: self.p("flash", "")
        threading.Thread(target=effacer, daemon=True).start()
    def rythme(self):
        """N'existe que pendant l'affichage."""
        while not self.ferme:
            attente = .25 if self.cible is None else max(.05, self.saut_a - time.time())
            if self.reveil.wait(attente): self.reveil.clear()
            if self.ferme: break
            if self.cible is not None and time.time() >= self.saut_a:
                c = self.cible
                try: self.l.seekTime(c)
                except RuntimeError: pass
                time.sleep(.15); self.cible = None; self.serie = 0
            with self.verrou:
                if not self.mode and self.cible is None: self.tic = None; return
            if self.gel: self.fin = time.time() + DELAI
            if self.mode == "saut" and time.time() > self.fin and self.cible is None: self.masquer()
            elif self.mode == "tout" and time.time() > self.fin and not self.en_pause() and self.cible is None: self.masquer()
            elif self.mode: self.dessiner()
    def fermer(self):
        if not self.ferme:
            self.ferme = True; self.reveil.set()
            if not xbmc.Monitor().abortRequested(): self.close()
    # --- télécommande ---
    def sauter(self, sens):
        """Appuis répétés cumulés : 10 s, puis plus vite si on insiste (comme la barre YouTube)."""
        maintenant = time.time(); self.serie = self.serie + 1 if maintenant < self.saut_a + .3 else 1
        pas = 10 if self.serie < 6 else 30 if self.serie < 14 else 60
        d = self.duree() or 1e9; base = self.cible if self.cible is not None else self.position()
        self.cible = max(0, min(d - 2, base + sens * pas)); self.saut_a = maintenant + .6
        self.flash("avance" if sens > 0 else "recul"); self.montrer(self.mode or "saut"); self.reveil.set()
    def onFocus(self, c):
        """Souris : le bouton invisible 2 couvre l'image quand la barre est masquée ; seul un survol peut le sélectionner."""
        if self.ferme or not self.prete: return
        if c == 2: self.montrer(focus=31)
        elif self.mode == "tout": self.fin = time.time() + DELAI
    def basculer(self):
        pause = self.en_pause(); self.l.pause(); self.flash("lecture" if pause else "pause")
        if pause and self.mode == "tout": self.fin = time.time() + 2
        elif not pause: self.montrer()
    def onAction(self, a):
        k = a.getId(); f = self.getFocusId()
        if self.ferme or not self.prete: return
        if k in RETOUR:
            if f == 60: self.viser(31); self.fin = time.time() + DELAI; return
            if self.arme: self.fermer(); self.l.stop()
            elif self.mode == "tout" and not self.en_pause(): self.masquer()
            else: self.arme = True; self.p("quitter", 1); self.montrer()
            return
        if k in SOURIS:                                     # clic droit, molette : montrer la barre (les mouvements passent par onFocus)
            if self.mode != "tout": self.montrer()
            else: self.fin = time.time() + DELAI
            return
        if self.arme: self.arme = False; self.p("quitter", "")
        if k == STOP: self.fermer(); self.l.stop(); return
        if k in TOUCHES_LECTURE: self.flash("pause" if not self.en_pause() else "lecture"); self.montrer(); return
        if not self.mode or self.mode == "saut":
            if k in (GAUCHE, DROITE): self.sauter(1 if k == DROITE else -1)
            elif k in (HAUT, BAS): self.montrer()
            elif k == OK: self.basculer()
            return
        self.fin = time.time() + DELAI
        if f == 1 and k in (GAUCHE, DROITE, HAUT, BAS): self.viser(31); return          # la souris était sur l'image
        if f == 20 and k in (GAUCHE, DROITE): self.sauter(1 if k == DROITE else -1)
    def onClick(self, c):
        if self.ferme: return
        self.fin = time.time() + DELAI
        if c in (1, 2, 20, 31): self.basculer()
        elif c == 32: self.sauter(-1)
        elif c == 33: self.sauter(1)
        elif c == 34: xbmc.executebuiltin("Mute")
        elif c == 35: self.l.precedente()
        elif c == 36: self.l.suivante()
        elif c == 60:
            i = self.getControl(60).getSelectedPosition()
            if 0 <= i < len(self.sugg): self.l.jouer(self.sugg[i]["id"])
        elif c in self.BOUTONS:
            self.gel = True
            try: getattr(self, self.BOUTONS[c])()
            except Exception as e: journal(f"bouton {c} : {e!r}", xbmc.LOGERROR); self.message("Action impossible")
            finally:
                self.gel = False; self.fin = time.time() + DELAI
                if not self.ferme: self.actualiser()
    BOUTONS = {37: "b_repeter", 38: "b_vitesse", 39: "b_soustitres", 40: "b_qualite", 70: "b_audio", 71: "b_format", 72: "b_jaime", 73: "b_jaimepas", 74: "b_abonner",
               75: "b_chaine", 76: "b_enregistrer", 77: "b_description", 78: "b_commentaires", 79: "b_chapitres", 80: "b_sponsor", 81: "b_minuterie", 82: "b_recherche"}
    def b_repeter(self): self.message("Répétition activée" if options.basculer("repeter") else "Répétition désactivée")
    def b_vitesse(self):
        v = panneau.choisir("Vitesse de lecture", [(x, actions.nom_vitesse(x)) for x in actions.VITESSES] + [("chaine", "Mémoriser par chaîne", "Activé" if options.lire("vitesse_chaine") else "Désactivé")], self.l.vitesse)
        if v == "chaine": options.basculer("vitesse_chaine"); self.b_vitesse()
        elif v: self.l.regler_vitesse(v)
    def b_soustitres(self):
        n = self.l.getAvailableSubtitleStreams(); on = xbmc.getCondVisibility("VideoPlayer.SubtitlesEnabled"); pr = rpc("Player.GetProperties", playerid=1, properties=["currentsubtitle"]) or {}
        act = (pr.get("currentsubtitle") or {}).get("index", -1) if on else -1
        if not n: self.message("Pas de sous-titres pour cette vidéo"); return
        i = panneau.choisir("Sous-titres", [(-1, "Désactivés")] + [(k, x or f"Piste {k + 1}") for k, x in enumerate(n)], act)
        if i is None: return
        if i >= 0: self.l.setSubtitleStream(i)
        self.l.showSubtitles(i >= 0)
    def b_audio(self):
        pr = rpc("Player.GetProperties", playerid=1, properties=["audiostreams", "currentaudiostream"]) or {}
        i = panneau.choisir("Piste audio", [(x["index"], re.sub(r"\[/?B\]", "", x.get("name") or x.get("language") or "Piste").strip()) for x in pr.get("audiostreams", [])], (pr.get("currentaudiostream") or {}).get("index"))
        if i is not None: self.l.setAudioStream(i)
    def b_qualite(self):
        if actions.qualite_defaut(): self.l.relancer()
    def b_format(self):
        v = panneau.choisir("Format de l'image", FORMATS, (rpc("Player.GetViewMode") or {}).get("viewmode"))
        if v: rpc("Player.SetViewMode", viewmode=v)
    def _avis_video(self, sens, ok):
        d = self.l.fiche; nouv = "INDIFFERENT" if d.get("avis") == sens else sens
        if actions.faire(lambda: yt.avis(self.l.video, {"LIKE": "like", "DISLIKE": "dislike", "INDIFFERENT": "removelike"}[nouv]), ok if nouv != "INDIFFERENT" else "Avis retiré"): d["avis"] = nouv
    def b_jaime(self): self._avis_video("LIKE", "Vidéo aimée")
    def b_jaimepas(self): self._avis_video("DISLIKE", "Avis enregistré")
    def b_abonner(self):
        d = self.l.fiche; oui = not d.get("abonne")
        if d.get("chaine_id") and actions.faire(lambda: yt.abonner(d["chaine_id"], oui), f"Abonné à {d['chaine']}" if oui else f"Désabonné de {d['chaine']}"): d["abonne"] = oui
    def b_chaine(self):
        d = self.l.fiche
        if d.get("chaine_id"): self.l.aller({"browse": d["chaine_id"], "titre": d.get("chaine", "Chaîne")})
    def b_recherche(self): self.l.aller({"recherche": 1})
    def b_enregistrer(self): actions.enregistrer(self.l.video)
    def b_description(self): actions.description(self.l.fiche)
    def b_commentaires(self): actions.commentaires(self.l.fiche)
    def b_chapitres(self):
        ch = self.l.fiche.get("chapitres") or []
        if not ch: self.message("Pas de chapitres dans cette vidéo"); return
        t = self.position(); act = max((a for a, _ in ch if a <= t + .5), default=0)
        a = panneau.choisir("Chapitres", [(a, n, horaire(a)) for a, n in ch], act)
        if a is not None: self.l.seekTime(a)
    def b_sponsor(self): regler_sponsorblock(); self.l.recharger_segments()
    def b_minuterie(self):
        m = panneau.choisir("Minuterie de sommeil", [(0, "Désactivée")] + [(x, f"{x} minutes") for x in (15, 30, 45, 60, 90, 120)], 0 if not self.l.minuterie else -1)
        if m is not None: self.l.minuterie = time.time() + m * 60 if m else 0; self.message(f"Arrêt dans {m} minutes" if m else "Minuterie désactivée")

def regler_sponsorblock():
    def lignes():
        o = options.tout(); L = panneau.ligne
        def cat(c):
            def f(): v = list(options.lire("sb_cat")); v.remove(c) if c in v else v.append(c); options.ecrire("sb_cat", v)
            return f
        return ([L("sb", "Sauter automatiquement", "Base publique SponsorBlock", o["sb"], lambda: options.basculer("sb") and None),
                 L("sb_avis", "Afficher un message à chaque saut", "", o["sb_avis"], lambda: options.basculer("sb_avis") and None),
                 L("sb_couleurs", "Colorer les passages sur la barre", "", o["sb_couleurs"], lambda: options.basculer("sb_couleurs") and None)]
                + [L(c, n, "", c in o["sb_cat"], cat(c), k) for c, n, k, _ in segments.CATEGORIES])
    panneau.menu("SponsorBlock", lignes)

class Lecteur(xbmc.Player):
    """Suit les vidéos YouTube : ouvre la barre, charge la fiche, saute les passages, enchaîne à la fin."""
    def __init__(self, actif):
        super().__init__(); self.actif = actif; self.barre = None; self.v = threading.Lock()
        self.video = ""; self.fiche = {}; self.segments = []; self.vitesse = 1.0; self.minuterie = 0; self.reprise = None; self.parcours = []; self.tour = 0
        self.acc = xbmcgui.Window(10000)
    @staticmethod
    def adresse(): return xbmc.getInfoLabel("Player.Filenameandpath")
    @classmethod
    def youtube(cls):
        f = cls.adresse(); return "plugin.video.youtube" in f or "/youtube/manifest" in f
    @classmethod
    def identifiant(cls):
        m = re.search(r"(?:video_id=|file=)([\w-]{11})", cls.adresse()); return m.group(1) if m else ""
    # --- enchaînement ---
    def jouer(self, v, a=0):
        self.reprise = (v, a) if a > 3 else None; self.acc.setProperty("vfyt.lance", v); xbmc.executebuiltin(f"PlayMedia({LECTURE.format(v)},noresume)")
    def relancer(self):
        try: t = self.getTime()
        except RuntimeError: t = 0
        self.jouer(self.video, t)
    def suivante(self):
        v = self.fiche.get("suivante")
        if v: self.jouer(v)
        elif self.barre: self.barre.message("Pas de vidéo suivante")
    def precedente(self):
        if len(self.parcours) > 1: self.parcours.pop(); self.jouer(self.parcours.pop())
        else: self.seekTime(0)
    def aller(self, vers):
        """Quitte la vidéo et ouvre une page de l'écran YouTube."""
        self.acc.setProperty("vfyt.aller", json.dumps(vers)); ouvert = self.acc.getProperty("vfyt.ouvert")
        if self.barre: self.barre.fermer()
        self.stop()
        if not ouvert: xbmc.executebuiltin("RunScript(script.applekodi.youtube)")
    # --- vitesse ---
    def regler_vitesse(self, v, memoriser=True):
        self.vitesse = v
        if memoriser:
            c = self.fiche.get("chaine_id")
            if options.lire("vitesse_chaine") and c: d = dict(options.lire("vitesses")); d[c] = v; options.ecrire("vitesses", d)
            else: options.ecrire("vitesse", v)
        if not xbmc.getCondVisibility("Player.TempoEnabled"):
            if abs(v - 1) < .01: return
            r = rpc("Settings.GetSettingValue", setting="videoplayer.usedisplayasclock") or {}
            if not r.get("value"):                            # Kodi n'accepte la vitesse que si la lecture suit l'horloge de l'écran
                rpc("Settings.SetSettingValue", setting="videoplayer.usedisplayasclock", value=True); self.relancer()
            return
        rpc("Player.SetTempo", playerid=1, tempo=float(v))
        xbmc.sleep(250)
        try: reel = float(xbmc.getInfoLabel("Player.PlaySpeed") or 1)
        except ValueError: return
        if abs(reel - v) > .03 and self.barre: self.barre.message(f"Vitesse limitée à {actions.nom_vitesse(reel)} par Kodi"); self.vitesse = reel
    # --- début, suivi, fin ---
    def onAVStarted(self):
        if not self.youtube(): self.video = ""; return
        v = self.identifiant(); self.tour += 1
        if v != self.video: self.fiche, self.segments = {"titre": xbmc.getInfoLabel("VideoPlayer.Title")}, []
        self.video = v
        if v and self.parcours[-1:] != [v]: self.parcours = (self.parcours + [v])[-30:]
        if self.reprise and self.reprise[0] == v: t = self.reprise[1]; self.seekTime(t)
        self.reprise = None
        if v: threading.Thread(target=self.suivre, args=(v, self.tour), daemon=True).start()
        if self.actif(): threading.Thread(target=self.ouvrir, daemon=True).start()
    def recharger_segments(self):
        v = self.video; s = segments.charger(v, options.lire("sb_cat")) if options.lire("sb") else []
        if v == self.video: self.segments = s
        if self.barre: self.barre.reperes()
    def suivre(self, v, tour):
        def fiche():
            try: d = yt.details(v)
            except Erreur as e: journal(f"fiche : {e.code}"); return
            if options.lire("dislikes"): d["dislikes"] = segments.dislikes(v)
            if tour != self.tour: return
            self.fiche = d; vit = options.lire("vitesses").get(d.get("chaine_id")) if options.lire("vitesse_chaine") else None
            if vit and abs(vit - self.vitesse) > .01: self.regler_vitesse(vit, False)
            if self.barre: self.barre.actualiser()
        if not self.fiche.get("id"): threading.Thread(target=fiche, daemon=True).start()
        self.vitesse = 1.0; base = options.lire("vitesse")
        if abs(base - 1) > .01: self.regler_vitesse(base, False)
        self.recharger_segments(); mon = xbmc.Monitor(); avant = 0; laisses = set()
        while tour == self.tour and not mon.waitForAbort(.4):
            try: t = self.getTime()
            except RuntimeError: return
            if self.minuterie and time.time() > self.minuterie: self.minuterie = 0; self.stop(); return
            for s in self.segments:
                if s in laisses: continue
                if t < avant - 2 and s[0] <= t < s[1]: laisses.add(s); continue       # retour en arrière volontaire : on laisse regarder
                if s[0] <= t < s[1] - .6:
                    try: self.seekTime(s[1])
                    except RuntimeError: return
                    if self.barre and options.lire("sb_avis"): self.barre.message(segments.AVIS.get(s[2], "Passage sauté"))
                    xbmc.sleep(700); t = s[1]; break
            avant = t
    def ouvrir(self):
        with self.v:
            if self.barre and not self.barre.ferme: self.barre.actualiser(); self.barre.montrer(focus=31); return
            for _ in range(80):
                if xbmc.getCondVisibility("Window.IsActive(fullscreenvideo)"): break
                xbmc.sleep(50)
            else: return
            b = Barre("script-applekodi-lecteur.xml", panneau.CHEMIN, "Default", "1080i").preparer(self); self.barre = b      # même nom que la surcouche Apple Kodi TV : le thème masque sa propre barre
        try: b.doModal()
        except Exception as e: xbmc.log(f"[APPLEKODI-YT] barre indisponible : {e}", xbmc.LOGERROR)
        b.ferme = True
        if self.barre is b: self.barre = None
        del b
    def onPlayBackPaused(self):
        b = self.barre
        if b and not b.ferme: b.montrer()
    def onPlayBackResumed(self):
        b = self.barre
        if b and not b.ferme and b.mode == "tout": b.fin = time.time() + 2
    def finir(self):
        self.tour += 1; b = self.barre
        if b: b.fermer()
    def onPlayBackStopped(self): self.finir()
    def onPlayBackError(self): self.finir()
    def onPlayBackEnded(self):
        v, suiv, ici = self.video, self.fiche.get("suivante"), self.acc.getProperty("vfyt.lance") == self.video   # pas pendant un cast : le téléphone gère sa file
        self.finir()
        if not v or not ici: return
        if options.lire("repeter"): self.jouer(v)
        elif options.lire("suite_auto") and suiv: self.jouer(suiv)
