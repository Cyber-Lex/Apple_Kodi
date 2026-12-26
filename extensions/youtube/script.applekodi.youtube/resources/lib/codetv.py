"""Affiche le code « Associer avec un code TV » fourni par le récepteur de cast."""
import os, time
import xbmc, xbmcaddon, xbmcgui, xbmcvfs

def montrer():
    a = xbmcaddon.Addon("script.applekodi.youtube")
    if not a.getSettingBool("cast"):
        xbmcgui.Dialog().ok("Cast YouTube", "Le cast est désactivé dans les réglages d'Apple Kodi TV YouTube."); return
    if not os.path.exists("/usr/bin/python3"):
        xbmcgui.Dialog().ok("Cast YouTube", "Le cast n'est pas disponible sur cet appareil : il demande Linux ou macOS avec Python 3."); return
    d = os.path.join(xbmcvfs.translatePath(a.getAddonInfo("profile")), "cast")
    os.makedirs(d, exist_ok=True)
    fic = os.path.join(d, "code.txt")
    try: os.remove(fic)
    except OSError: pass
    open(os.path.join(d, "code-demande"), "w").close()
    p = xbmcgui.DialogProgress(); p.create("Associer un téléphone", "Préparation du code…")
    mon, debut, code = xbmc.Monitor(), time.time(), ""
    while not p.iscanceled() and not mon.waitForAbort(1) and time.time() - debut < 600:
        try: c = open(fic).read().strip()
        except OSError: c = ""
        if c and c != code:
            code = c; g = " ".join(c[i:i + 3] for i in range(0, len(c), 3))
            p.update(0, "Dans l'app YouTube de l'iPhone : ton avatar → Paramètres → Regarder sur la TV → Associer avec un code TV.[CR][CR]"
                        f"Code : [B]{g}[/B][CR]Le code change toutes les 5 minutes ; il s'actualise ici.")
        if not c and time.time() - debut > 20: p.update(0, "Le récepteur de cast ne répond pas. Réessaie dans un instant.")
    p.close()
