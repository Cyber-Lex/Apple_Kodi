"""Commandes à l'écran du lecteur : fenêtre transparente posée sur le lecteur natif.
Masquées, elles n'ont ni minuteur ni dessin ; affichées, une mise à jour par seconde."""
import threading, time
import xbmc, xbmcgui
GAUCHE, DROITE, HAUT, BAS, OK, STOP = 1, 2, 3, 4, 7, 13
RETOUR = {9, 10, 92, 216, 247, 257, 275, 61467, 61448}
TOUCHES_LECTURE = {12, 68, 79, 229}
DELAI = 4
QUALITES = [(120, "Originale"), (40, "40 Mbit/s"), (20, "20 Mbit/s"), (8, "8 Mbit/s")]

def horaire(s):
    s = max(0, int(s)); return f"{s // 3600}:{s // 60 % 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60}:{s % 60:02d}"

class Commandes(xbmcgui.WindowXMLDialog):
    def preparer(self, lecteur):
        self.l = lecteur; self.mode = ""; self.panneau = ""; self.choix = []; self.fin = 0; self.arme = False; self.cible = None; self.saut_a = 0
        self.reveil = threading.Event(); self.tic = None; self.verrou = threading.Lock(); self.ferme = False; self.segment = None; self.ecartes = set(); self.prete = False
        return self
    def p(self, k, v): self.setProperty(k, "" if v is None else str(v))
    def onInit(self):
        if self.prete: return
        i = self.l.item or {}; ep = i.get("Type") == "Episode"; d = int((i.get("RunTimeTicks") or 0) / 6e8)
        self.p("titre", i.get("SeriesName") if ep else i.get("Name"))
        infos = [f"S{i.get('ParentIndexNumber') or 1} E{i.get('IndexNumber') or 1}", i.get("Name")] if ep else [i.get("ProductionYear"), i.get("OfficialRating"), f"{d // 60}h {d % 60:02d}m" if d >= 60 else f"{d}m"]
        self.p("detail", " · ".join(str(x) for x in infos if x)); self.p("serie", 1 if ep else 0); self.p("a_suivre", 1 if self.l.suivant else ""); self.fil, self.point = self.getControl(21), self.getControl(22); self.prete = True
    # --- affichage ---
    def viser(self, c):
        for _ in range(8):
            try: self.setFocusId(c)
            except RuntimeError: pass
            if self.getFocusId() == c: return
            xbmc.sleep(25)
    def montrer(self, mode="tout", focus=31):
        avant = self.mode; self.mode = mode; self.fin = time.time() + (DELAI if mode == "tout" else 2); self.dessiner(); self.p("mode", mode)
        if mode == "tout" and avant != "tout": self.viser(focus)
        with self.verrou:
            if not self.tic: self.tic = threading.Thread(target=self.rythme, daemon=True); self.tic.start()
    def masquer(self):
        self.mode = ""; self.arme = False; self.p("quitter", ""); self.fermer_panneau(False); self.p("mode", ""); self.reveil.set(); self.repos()
    def repos(self):
        self.viser(60 if self.getProperty("carte") else 50 if self.getProperty("passer") else 1)
    def dessiner(self):
        t = self.cible if self.cible is not None else self.l.position(); d = self.l.duree() or 1; f = max(0, min(1, t / d))
        self.p("temps", horaire(t)); self.p("reste", "-" + horaire(d - t)); self.p("pause", 1 if self.l.en_pause else 0)
        if self.prete: self.fil.setWidth(max(1, int(1606 * f))); self.point.setPosition(152 + int(1606 * f), 953)
    def rythme(self):
        """N'existe que pendant l'affichage des commandes."""
        while not self.ferme:
            attente = 1 if self.cible is None else max(.05, self.saut_a - time.time())
            if self.reveil.wait(attente): self.reveil.clear()
            if self.ferme: break
            if self.cible is not None and time.time() >= self.saut_a: c = self.cible; self.cible = None; self.l.aller(c)
            with self.verrou:
                if not self.mode and self.cible is None: self.tic = None; return
            if self.mode == "saut" and time.time() > self.fin and self.cible is None: self.masquer()
            elif self.mode == "tout" and time.time() > self.fin and not self.l.en_pause and not self.panneau: self.masquer()
            elif self.mode and self.cible is None: self.dessiner()
    def fermer(self):
        if not self.ferme: self.ferme = True; self.reveil.set(); self.close()
    # --- repères (appelé par le relevé de position existant) ---
    def reperer(self, t):
        s = next((x for x in self.l.segments if x[1] <= t < x[2] - 1 and x[0] not in self.ecartes), None)
        if s is self.segment or not self.prete: return
        self.segment = s; suivant = s and s[0] == "credits" and self.l.suivant
        if suivant: self.p("suivant", f"S{self.l.suivant.get('ParentIndexNumber') or 1} E{self.l.suivant.get('IndexNumber') or 1} · {self.l.suivant['Name']}")
        self.p("carte", 1 if suivant else ""); self.p("passer", "" if suivant or not s else {"intro": "Passer l'intro", "recap": "Passer le résumé"}.get(s[0], "Passer le générique"))
        if not self.mode: self.repos()
        elif self.getFocusId() in (0, 50, 60, 61): self.viser(31)
    # --- panneaux ---
    def ouvrir_panneau(self, nom, titre, lignes):
        if not lignes: xbmcgui.Dialog().notification("Jellyfin", "Aucun choix disponible", xbmcgui.NOTIFICATION_INFO, 2000, False); return
        self.choix = [v for _, v, _ in lignes]; l = []
        for t, v, sel in lignes:
            x = xbmcgui.ListItem(t, offscreen=True); x.setProperty("choisi", "1" if sel else ""); l.append(x)
        c = self.getControl(71); c.reset(); c.addItems(l); self.panneau = nom; self.p("panneau", titre); self.viser(71); c.selectItem(next((k for k, x in enumerate(lignes) if x[2]), 0))
    def fermer_panneau(self, viser=True):
        if not self.panneau: return
        c = {"audio": 41, "sous": 42, "episodes": 43, "qualite": 45}[self.panneau]; self.panneau = ""; self.p("panneau", "")
        if viser: self.fin = time.time() + DELAI; self.viser(c)
    def valider(self):
        k = self.getControl(71).getSelectedPosition()
        if not 0 <= k < len(self.choix): return
        v, n = self.choix[k], self.panneau; self.masquer(); l = self.l
        f = {"audio": l.choisir_audio, "sous": l.choisir_sous, "qualite": l.choisir_debit, "episodes": l.lire}[n]
        threading.Thread(target=f, args=(v,), daemon=True).start()
    # --- télécommande ---
    def sauter(self, s):
        base = self.cible if self.cible is not None else self.l.position(); self.cible = max(0, min((self.l.duree() or 1e9) - 3, base + s)); self.saut_a = time.time() + .45      # appuis répétés : un seul saut
        self.montrer(self.mode or "saut"); self.reveil.set()
    def quitter(self): self.l.quitter()
    def onAction(self, a):
        k = a.getId(); f = self.getFocusId()
        if self.ferme or not self.prete: return
        if k in RETOUR:
            if self.panneau: self.fermer_panneau()
            elif self.arme: self.quitter()
            elif self.mode == "tout": self.masquer()
            elif self.getProperty("carte") or self.getProperty("passer"): self.ecarter()
            else: self.montrer("tout", 10); self.arme = True; self.p("quitter", 1)
            return
        if k != OK and self.arme: self.arme = False; self.p("quitter", "")
        if self.panneau: return
        if k in TOUCHES_LECTURE: self.montrer()
        elif k in (11, 117, 122): self.montrer("tout", 45)
        elif k in (GAUCHE, DROITE) and self.mode != "tout":
            if f not in (60, 61): self.sauter(30 if k == DROITE else -10)
        elif k in (GAUCHE, DROITE) and f == 20: self.sauter(30 if k == DROITE else -10)
        elif k in (HAUT, BAS) and self.mode != "tout": self.montrer()
        elif self.mode == "tout": self.fin = time.time() + DELAI
    def ecarter(self):
        if self.segment: self.ecartes.add(self.segment[0])
        self.segment = None; self.p("carte", ""); self.p("passer", "")
        if not self.mode: self.viser(1)
    def onClick(self, c):
        if self.ferme: return
        self.fin = time.time() + DELAI
        if c in (1, 31): self.l.pause()                         # la mise en pause affiche les commandes (onPlayBackPaused)
        elif c == 10: self.quitter()
        elif c == 32: self.sauter(-10)
        elif c == 33: self.sauter(30)
        elif c == 34: xbmc.executebuiltin("Mute")
        elif c == 41: self.ouvrir_panneau("audio", "Audio", self.l.liste_audio())
        elif c == 42: self.ouvrir_panneau("sous", "Sous-titres", self.l.liste_sous())
        elif c == 43: threading.Thread(target=lambda: self.ouvrir_panneau("episodes", "Épisodes", self.l.liste_episodes()), daemon=True).start()
        elif c == 45: self.ouvrir_panneau("qualite", "Qualité" + (" · convertie par le serveur" if self.l.converti else " · lecture directe"), [(t, v, v == self.l.debit) for v, t in QUALITES])
        elif c in (44, 60): threading.Thread(target=self.l.passer_au_suivant, daemon=True).start()
        elif c == 61: self.ecarter()
        elif c == 50 and self.segment:
            s = self.segment; self.ecarter()
            if s[2] >= (self.l.duree() or 1e9) - 8: self.l.terminer()
            else: self.l.aller(s[2])
        elif c == 71: self.valider()
