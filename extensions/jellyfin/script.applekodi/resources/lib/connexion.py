"""Écran de connexion : serveur -> « Qui regarde ? » -> mot de passe, ou connexion rapide par code.
Le mot de passe n'est jamais enregistré : seul le jeton donné par Jellyfin l'est (session.json, lisible par toi seul)."""
import colorsys, threading, time, urllib.parse, zlib
import xbmc, xbmcaddon, xbmcgui
from . import reseau
from .api import CHEMIN, Api, Erreur, ecrire, journal, lire
RETOUR = {9, 10, 92, 216, 247, 257, 275, 61467, 61448}
SERVEURS, PROFILS = 50, 60
B_RAPIDE, B_SERVEUR, B_NOM, B_MDP, B_OEIL, B_OK, B_RAPIDE2, B_NOUVEAU, B_ANNULER = 61, 62, 70, 71, 72, 73, 74, 63, 80
CENTRE = {"serveur": SERVEURS, "profils": PROFILS, "mdp": B_MDP, "code": B_ANNULER}

def couleur(nom):
    r, v, b = colorsys.hls_to_rgb((zlib.crc32(nom.encode()) % 360) / 360, .42, .55); return "FF%02X%02X%02X" % (int(r * 255), int(v * 255), int(b * 255))
def lisible(base): return base.split("://", 1)[-1]

class Connexion(xbmcgui.WindowXMLDialog):
    def preparer(self, api):
        self.api = api; self.resultat = None; self.ferme = False; self.lance = False; self.gen = 0; self.etape = ""; self.serveur = None; self.liste = []; self.gens = []
        self.nom = ""; self.mdp = ""; self.visible = False; self.fixe = False; self.rapide = False; self.occupe = False; self.du_code = "profils"
        return self
    def p(self, k, v): self.setProperty(k, "" if v is None else str(v))
    def onInit(self):
        if self.lance: return
        self.lance = True; threading.Thread(target=self.veille, daemon=True).start()
        if self.api.base: self.travail(lambda: self.joindre(self.api.base, True), "Connexion au serveur…")
        else: self.aller("serveur"); self.chercher()
    def veille(self):
        """Signale que l'application est ouverte : un second lancement ramène cet écran au lieu d'en ouvrir un autre."""
        m, w = xbmc.Monitor(), xbmcgui.Window(10000)
        while not self.ferme:
            w.setProperty("applekodi.ouvert", str(time.time()))
            if m.waitForAbort(1): self.fermer(); return
    def fermer(self):
        if not self.ferme: self.ferme = True; self.gen += 1; self.close()
    # --- navigation ---
    def aller(self, etape, focus=None):
        self.gen += 1; self.etape = etape; self.p("erreur", ""); self.p("attente", ""); self.occupe = False; self.p("etape", etape); self.viser(focus or CENTRE[etape])
    def viser(self, c):
        """Le contrôle n'est visible qu'à l'image suivante : on insiste jusqu'à ce que la sélection tienne."""
        self.visee = n = object(); g = self.gen                # une nouvelle demande annule la précédente
        def f():
            tenu = 0
            for _ in range(40):
                if self.ferme or g != self.gen or self.visee is not n: return
                try:
                    if self.getFocusId() == c: tenu += 1
                    else: tenu = 0; self.setFocusId(c)
                except RuntimeError: pass
                if tenu > 3: return
                xbmc.sleep(40)
        threading.Thread(target=f, daemon=True).start()
    def erreur(self, t): self.p("attente", ""); self.p("erreur", t)
    def travail(self, f, texte):
        """Tâche réseau hors du fil de la télécommande ; une seule à la fois."""
        if self.occupe: return
        self.occupe = True; self.p("erreur", ""); self.p("attente", texte)
        def g():
            try: f()
            except Erreur as e: journal(f"connexion : {e}", xbmc.LOGERROR); self.erreur(self.expliquer(e))
            except RuntimeError: pass
            except Exception as e: journal(f"connexion : {e!r}", xbmc.LOGERROR); self.erreur("Une erreur inattendue est survenue.")
            finally:
                self.occupe = False
                if not self.ferme: self.p("attente", "")
        threading.Thread(target=g, daemon=True).start()
    def expliquer(self, e):
        if e.code == 401: return "Nom d'utilisateur ou mot de passe incorrect."
        if e.code == 403: return "Ce compte est désactivé ou n'a pas le droit de se connecter d'ici."
        if e.code == 0: return "Le serveur ne répond pas. Vérifie qu'il est allumé et sur le même réseau."
        return f"Le serveur a refusé la demande (erreur {e.code})."
    # --- 1. serveur ---
    def chercher(self):
        g = self.gen; self.liste = []; connus = lire("serveurs.json", []) or []
        for s in connus: self.liste.append(dict(s, etat="Déjà utilisé"))
        self.montrer_serveurs(); self.p("recherche", 1)
        def f():
            try:
                for s in reseau.decouvrir(6, lambda: self.ferme or g != self.gen):
                    if self.ferme or g != self.gen: return
                    k = next((x for x in self.liste if x["base"] == s["base"]), None)      # pas par « id » : il est public, un faux serveur prendrait la place du vrai
                    if k: k.update(s, etat="Disponible")
                    else: self.liste.append(dict(s, etat="Disponible"))
                    self.montrer_serveurs()
            except (RuntimeError, OSError) as e: journal(f"recherche de serveurs : {e!r}")
            finally:
                if not self.ferme: self.p("recherche", "")
        threading.Thread(target=f, daemon=True).start()
    def montrer_serveurs(self):
        c = self.getControl(SERVEURS); n = c.getSelectedPosition(); t = c.size(); l = []
        for s in self.liste:
            x = xbmcgui.ListItem(s["nom"], offscreen=True); x.setProperties({"sous": lisible(s["base"]), "etat": s.get("etat", ""), "icone": "ic_serveur.png"}); l.append(x)
        x = xbmcgui.ListItem("Saisir l'adresse", offscreen=True); x.setProperties({"sous": "Par exemple 192.168.1.20 ou jellyfin.maison.fr", "icone": "ic_clavier.png"}); l.append(x)
        c.reset(); c.addItems(l); c.selectItem(0 if t < 2 else len(l) - 1 if n == t - 1 else max(0, n))      # premier serveur trouvé : sélectionné d'office
        if self.etape == "serveur" and not self.occupe: self.viser(SERVEURS)
    def saisir(self):
        u = xbmcgui.Dialog().input("Adresse du serveur Jellyfin", self.derniere if hasattr(self, "derniere") else "")
        if not u.strip(): return
        self.derniere = u.strip(); self.travail(lambda: self.joindre(self.derniere), f"Recherche de {self.derniere}…")
    def joindre(self, adresse, demarrage=False):
        s = reseau.reconnaitre(adresse) if "://" in adresse else None
        s = s or reseau.trouver(adresse)
        if self.ferme: return
        if not s:
            if demarrage: self.aller("serveur"); self.chercher()
            self.erreur(f"Aucun serveur Jellyfin à l'adresse {lisible(adresse)}. Vérifie l'adresse et que le serveur est allumé."); return
        self.serveur = s; self.api = Api(s["base"]); connus = [x for x in lire("serveurs.json", []) or [] if x["base"] != s["base"] and x.get("id") != s["id"]]
        ecrire("serveurs.json", ([{k: s[k] for k in ("base", "nom", "id")}] + connus)[:6])
        try: gens = self.api.anonyme("/Users/Public", delai=8) or []
        except Erreur: gens = []
        try: self.rapide = self.api.anonyme("/QuickConnect/Enabled", delai=6) is True
        except Erreur: self.rapide = False
        hote = urllib.parse.urlsplit(s["base"]).hostname or ""
        self.p("serveur", s["nom"]); self.p("adresse", lisible(s["base"])); self.p("rapide", 1 if self.rapide else ""); self.p("clair", 1 if s["base"].startswith("http://") and not reseau.locale(hote) else "")
        self.montrer_gens(gens); self.aller("profils")
    # --- 2. qui regarde ? ---
    def montrer_gens(self, gens):
        self.gens = gens; l = []; dernier = xbmcaddon.Addon("script.applekodi").getSetting("utilisateur")
        for u in gens:
            n = u.get("Name") or "?"; x = xbmcgui.ListItem(n, offscreen=True); t = u.get("PrimaryImageTag"); x.setProperties({"lettre": n[:1].upper(), "couleur": couleur(n), "verrou": "1" if u.get("HasPassword", True) else ""})
            if t: x.setArt({"thumb": f"{self.api.base}/UserImage?" + urllib.parse.urlencode({"userId": u["Id"], "tag": t})})
            l.append(x)
        x = xbmcgui.ListItem("Autre compte", offscreen=True); x.setProperties({"autre": "1"}); l.append(x)
        c = self.getControl(PROFILS); c.reset(); c.addItems(l); n = min(len(l), 6); c.setWidth(n * 260); c.setPosition(960 - n * 130, 400)
        c.selectItem(next((k for k, u in enumerate(gens) if u.get("Name") == dernier), 0))
    def choisir(self, k):
        if 0 <= k < len(self.gens):
            u = self.gens[k]; self.nom = u.get("Name") or ""; self.fixe = True
            if not u.get("HasPassword", True): self.mdp = ""; self.valider(True); return
        else: self.nom = ""; self.fixe = False
        self.formulaire()
    # --- 3. mot de passe ---
    def formulaire(self):
        self.mdp = ""; self.visible = False; self.champs(); self.aller("mdp", B_MDP if self.fixe else B_NOM); (self.taper_mdp if self.fixe else self.taper_nom)()
    def champs(self):
        self.p("nom", self.nom); self.p("lettre", self.nom[:1].upper()); self.p("couleur", couleur(self.nom)); self.p("fixe", 1 if self.fixe else ""); self.p("oeil", 1 if self.visible else "")
        self.p("mdp", (self.mdp if self.visible else "•" * min(len(self.mdp), 24)).replace("[", "[ ") if self.mdp else "")
    def taper_nom(self):
        n = xbmcgui.Dialog().input("Nom d'utilisateur", self.nom).strip()
        if not n: return
        self.nom = n; self.champs(); self.viser(B_MDP); self.taper_mdp()
    def taper_mdp(self):
        k = xbmc.Keyboard("", f"Mot de passe de {self.nom}" if self.nom else "Mot de passe", not self.visible); k.doModal()
        if not k.isConfirmed(): return
        self.mdp = k.getText(); self.champs()
        if self.nom: self.viser(B_OK); self.valider()
    def valider(self, direct=False):
        if not self.nom: self.erreur("Indique d'abord ton nom d'utilisateur."); self.viser(B_NOM); return
        def f():
            try: self.api.connecter(self.nom, self.mdp)
            except Erreur as e:
                if direct and e.code == 401: self.formulaire_apres(); return
                if e.code == 401: self.mdp = ""; self.champs(); self.viser(B_MDP)
                raise
            self.reussi()
        self.travail(f, "Connexion…")
    def formulaire_apres(self): self.mdp = ""; self.visible = False; self.champs(); self.aller("mdp", B_MDP)
    def reussi(self):
        a = xbmcaddon.Addon("script.applekodi"); a.setSetting("serveur", self.api.base); a.setSetting("utilisateur", self.api.nom); self.mdp = ""; self.resultat = self.api; self.fermer()
    # --- 4. connexion rapide ---
    def code(self):
        self.du_code = self.etape
        def f():
            try: q = self.api.rapide()
            except Erreur as e:
                if e.code in (401, 403, 404): self.erreur("La connexion rapide est désactivée sur ce serveur."); return
                raise
            c = str(q["Code"]); self.p("code", " ".join((c[:3], c[3:])) if len(c) == 6 else c); self.aller("code"); g = self.gen; m = xbmc.Monitor(); fin = time.time() + 300; rates = 0
            while not self.ferme and g == self.gen and time.time() < fin:
                if m.waitForAbort(2): return
                if self.ferme or g != self.gen: return
                try: ok = self.api.rapide_fini(q["Secret"]); rates = 0
                except Erreur as e:
                    if e.code in (0, 500, 502, 503) and rates < 4: rates += 1; continue
                    if e.code == 404: break
                    raise
                if ok and not self.ferme and g == self.gen: self.reussi(); return
            if not self.ferme and g == self.gen: self.aller(self.du_code); self.erreur("Le code a expiré. Demande-en un nouveau.")
        self.travail(f, "Demande d'un code…")
    # --- télécommande ---
    def onAction(self, a):
        if a.getId() not in RETOUR: return
        if self.etape == "code": self.aller(self.du_code, B_RAPIDE if self.du_code == "profils" else B_RAPIDE2)
        elif self.etape == "mdp": self.mdp = ""; self.aller("profils")
        elif self.etape == "serveur" and self.serveur: self.aller("profils")
        else: self.fermer()
    def onClick(self, c):
        if self.ferme: return
        if c == B_ANNULER: self.aller(self.du_code, B_RAPIDE if self.du_code == "profils" else B_RAPIDE2); return
        if self.occupe: return
        if c == SERVEURS:
            k = self.getControl(SERVEURS).getSelectedPosition()
            if 0 <= k < len(self.liste): b = self.liste[k]; self.travail(lambda: self.joindre(b["base"]), f"Connexion à {b['nom']}…")
            else: self.saisir()
        elif c == B_NOUVEAU: self.chercher()
        elif c == PROFILS: self.choisir(self.getControl(PROFILS).getSelectedPosition())
        elif c in (B_RAPIDE, B_RAPIDE2): self.code()
        elif c == B_SERVEUR: self.aller("serveur"); self.chercher()
        elif c == B_NOM: self.taper_nom()
        elif c == B_MDP: self.taper_mdp()
        elif c == B_OEIL: self.visible = not self.visible; self.champs()
        elif c == B_OK: self.valider()

def connexion(api=None):
    """Renvoie un Api connecté, ou None si l'utilisateur renonce."""
    f = Connexion("script-applekodi-connexion.xml", CHEMIN, "Default", "1080i").preparer(api or Api())
    f.doModal(); f.ferme = True; r = f.resultat; del f
    return r
