"""Panneau d'options à droite de l'écran : un seul composant pour tous les choix (qualité, vitesse, réglages, menu d'une vidéo...)."""
import xbmcaddon, xbmcgui
CHEMIN = xbmcaddon.Addon("script.applekodi.youtube").getAddonInfo("path")
RETOUR = {9, 10, 92, 216, 247, 257, 275, 61467, 61448}

def ligne(cle, nom, sous="", coche=None, action=None, couleur=""):
    """coche : None (rien), True ou False. action() : le panneau reste ouvert et se redessine ; si elle renvoie "fermer", il se ferme."""
    return {"cle": cle, "nom": nom, "sous": sous, "coche": coche, "action": action, "couleur": couleur}

class Panneau(xbmcgui.WindowXMLDialog):
    def preparer(self, titre, fabrique, actuel=None, contenu=None):
        self.titre, self.fabrique, self.actuel, self.contenu, self.resultat, self.lignes = titre, fabrique, actuel, contenu, None, []
        return self
    def onInit(self):
        self.setProperty("ptitre", self.titre)
        if self.contenu is not None:
            self.setProperty("pmode", "texte"); self.getControl(60).setText(self.contenu); self.setFocusId(61); return
        self.remplir(); self.setFocusId(50)
    def remplir(self, pos=None):
        l = self.getControl(50); self.lignes = self.fabrique(); items = []
        for x in self.lignes:
            li = xbmcgui.ListItem(x["nom"]); li.setProperties({"sous": x["sous"] or "", "coche": "" if x["coche"] is None else "1" if x["coche"] else "0", "couleur": x["couleur"]})
            items.append(li)
        l.reset(); l.addItems(items)
        if pos is None: pos = next((i for i, x in enumerate(self.lignes) if self.actuel is not None and x["cle"] == self.actuel), 0)
        if items: l.selectItem(min(pos, len(items) - 1))
    def onClick(self, c):
        if c != 50 or not self.lignes: return
        pos = self.getControl(50).getSelectedPosition(); x = self.lignes[pos]
        if x["action"]:
            if x["action"]() == "fermer": self.close()
            else: self.remplir(pos)
        else: self.resultat = x["cle"]; self.close()
    def onAction(self, a):
        if a.getId() in RETOUR or a.getId() == 13: self.close()
        elif a.getId() == 1 and self.contenu is None: self.close()      # gauche : referme, comme SmartTube

def _montrer(*a, **k):
    w = Panneau("script-vfyt-panneau.xml", CHEMIN, "Default", "1080i").preparer(*a, **k)
    w.doModal(); r = w.resultat; del w
    return r
def menu(titre, fabrique, actuel=None): return _montrer(titre, fabrique, actuel)
def choisir(titre, choix, actuel=None):
    """choix : [(cle, nom)] ou [(cle, nom, sous)]. Renvoie la clé choisie ou None."""
    return _montrer(titre, lambda: [ligne(c[0], c[1], c[2] if len(c) > 2 else "", c[0] == actuel if actuel is not None else None) for c in choix], actuel)
def lire_texte(titre, t): _montrer(titre, None, contenu=t or "Rien à afficher.")
def avis(m): xbmcgui.Dialog().notification("YouTube", m, time=2500, sound=False)
