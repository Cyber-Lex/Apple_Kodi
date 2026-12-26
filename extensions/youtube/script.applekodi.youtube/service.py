"""Service de cast : lance le récepteur (processus séparé, python3 du système) quand Kodi démarre,
le relance s'il plante, l'arrête avec Kodi. Ne bloque jamais Kodi : tout se passe dans un processus à part."""
import os, signal, subprocess, threading, time
import xbmc, xbmcaddon, xbmcvfs

ID = "script.applekodi.youtube"
def journal(m, n=xbmc.LOGINFO): xbmc.log("[APPLEKODI-CAST] " + m, n)

PYTHON = "/usr/bin/python3"      # absent (Windows, Android…) : tout marche, sauf le cast

class Service(xbmc.Monitor):
    def __init__(self):
        super().__init__(); self.p = None; self.relances = []; self.change = True; self.barre_active = True
        from resources.lib.barre import Lecteur
        self.lecteur = Lecteur(lambda: self.barre_active)          # barre de lecture façon YouTube

    def onSettingsChanged(self): self.change = True

    def reglages(self):
        a = xbmcaddon.Addon(ID)
        try: self.barre_active = a.getSettingBool("barre")
        except Exception: self.barre_active = True
        return a.getSettingBool("cast"), (a.getSetting("cast_nom") or "Apple Kodi TV").strip()[:40], \
            xbmcvfs.translatePath(a.getAddonInfo("path")), xbmcvfs.translatePath(a.getAddonInfo("profile"))

    def lire(self, p):
        for l in p.stdout:
            l = l.rstrip()
            if l: journal(l, xbmc.LOGERROR if l.startswith("ERREUR") else xbmc.LOGINFO)

    def demarrer(self, nom, chemin, profil):
        env = dict(os.environ, VFYT_PROFIL=os.path.join(profil, "cast"), VFYT_NOM=nom, VFYT_PORT="8099", PYTHONIOENCODING="utf8")
        self.p = subprocess.Popen([PYTHON, "-I", os.path.join(chemin, "resources", "cast", "recepteur.py")],
                                  stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf8",
                                  errors="replace", env=env, start_new_session=True)
        threading.Thread(target=self.lire, args=(self.p,), daemon=True).start()
        journal(f"récepteur lancé (processus {self.p.pid})")

    def arreter(self):
        p, self.p = self.p, None
        if not p or p.poll() is not None: return
        try: os.killpg(p.pid, signal.SIGTERM)
        except OSError: pass
        try: p.wait(3)
        except subprocess.TimeoutExpired:
            try: os.killpg(p.pid, signal.SIGKILL)
            except OSError: pass
        journal("récepteur arrêté")

    def boucle(self):
        actif = False
        while not self.abortRequested():
            if self.change:
                self.change = False
                actif, nom, chemin, profil = self.reglages()
                self.arreter()
                if not actif: journal("cast désactivé dans les réglages")
                elif not os.path.exists(PYTHON): actif = False; journal(f"cast indisponible sur cet appareil : {PYTHON} absent", xbmc.LOGWARNING)
            if actif and (self.p is None or self.p.poll() is not None):
                if self.p is not None: journal(f"récepteur arrêté de lui-même (code {self.p.returncode})", xbmc.LOGWARNING); self.p = None
                maintenant = time.time(); self.relances = [t for t in self.relances if maintenant - t < 600]
                if len(self.relances) < 5:
                    attente = 2 ** len(self.relances)
                    if self.waitForAbort(attente): break
                    self.relances.append(time.time())
                    try: self.demarrer(nom, chemin, profil)
                    except OSError as e: journal(f"lancement impossible : {e}", xbmc.LOGERROR)
                elif self.relances and maintenant - self.relances[-1] > 300: self.relances = []
            if self.waitForAbort(2): break
        self.arreter()                                        # pas de close() sur la barre : Kodi la ferme lui-même à l'arrêt

if __name__ == "__main__":
    Service().boucle()
