"""Écran de connexion : QR code + code court, comme l'appli YouTube d'une TV."""
import os, threading, time
import xbmc, xbmcgui, xbmcvfs
from . import compte, segno
from .reseau import Erreur, journal

QR = xbmcvfs.translatePath("special://temp/vfyt-qr")
ETAPES = (("tv", "YouTube TV"), ("vr", "lecture des vidéos"))

class Connexion(xbmcgui.WindowXML):
    def onInit(self):
        self.vif = True; self.ok = False
        self.setFocusId(10)
        threading.Thread(target=self.deroule, daemon=True).start()
        threading.Thread(target=self.battement, daemon=True).start()

    def battement(self):
        mon, acc = xbmc.Monitor(), xbmcgui.Window(10000)
        while self.vif and not mon.waitForAbort(1): acc.setProperty("vfyt.ouvert", str(time.time()))

    def p(self, k, v): self.setProperty(k, str(v))

    def qr(self, texte):
        os.makedirs(QR, exist_ok=True)
        for n in os.listdir(QR): os.remove(os.path.join(QR, n))
        f = os.path.join(QR, f"qr-{int(time.time() * 1000)}.png")
        segno.make(texte, error="m").save(f, scale=12, border=2, dark="#000000", light="#ffffff")
        return f

    def deroule(self):
        mon, jetons = xbmc.Monitor(), {}
        try:
            for n, (nom, quoi) in enumerate(ETAPES, 1):
                self.p("etape", f"Étape {n} sur {len(ETAPES)}"); self.p("quoi", quoi)
                while self.vif and nom not in jetons:
                    self.p("statut", "Préparation du code…"); self.p("code", ""); self.p("qr", "")
                    d = compte.demander_code(nom)
                    url = d.get("verification_url") or d.get("verification_uri") or "https://www.google.com/device"
                    court = url.replace("https://", "").replace("www.", "")
                    self.p("adresse", court); self.p("code", d["user_code"])
                    self.p("qr", self.qr(f"{url}?user_code={d['user_code']}"))
                    self.p("statut", "En attente de ta validation sur le téléphone…")
                    fin, pas = time.time() + int(d.get("expires_in", 1800)) - 5, max(3, int(d.get("interval", 5)))
                    while self.vif and time.time() < fin:
                        if mon.waitForAbort(pas): self.vif = False; break
                        j = compte.attendre_jeton(nom, d["device_code"])
                        if j: jetons[nom] = j; break
            if self.vif and len(jetons) == len(ETAPES):
                compte.enregistrer(jetons); self.ok = True
                self.p("statut", "Connecté !"); mon.waitForAbort(.8)
        except Erreur as e:
            journal(f"connexion : {e.code}", xbmc.LOGERROR)
            self.p("statut", "Connexion refusée ou expirée. Appuie sur Retour puis réessaie." if e.code else "Pas de réseau. Appuie sur Retour puis réessaie.")
            return
        if self.vif: self.vif = False; self.close()

    def onAction(self, a):
        if a.getId() in (xbmcgui.ACTION_NAV_BACK, xbmcgui.ACTION_PREVIOUS_MENU, xbmcgui.ACTION_STOP):
            self.vif = False; self.close()

def ouvrir(chemin):
    w = Connexion("script-vfyt-connexion.xml", chemin, "Default", "1080i")
    w.doModal(); ok = w.ok; del w
    return ok
