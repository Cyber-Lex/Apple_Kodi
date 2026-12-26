"""Écran « Quitter » : gros boutons ronds façon Apple TV, et durées toutes prêtes pour l'arrêt programmé.
Écrit xml/DialogButtonMenu.xml et media/tv/arret/*.png."""
import os, sys
from PIL import Image, ImageDraw
N = sys.argv[1]; M = N + "/media/tv/arret"; os.makedirs(M, exist_ok=True); Z = 4; BL = (255,) * 4
# ---------- images ----------
def disque(nom, a, trait):
    t = 192; im = Image.new("RGBA", (t * Z, t * Z), (255, 255, 255, 0)); d = ImageDraw.Draw(im); d.ellipse((4, 4, t * Z - 5, t * Z - 5), fill=(255, 255, 255, a))
    if trait: d.ellipse((4, 4, t * Z - 5, t * Z - 5), outline=(255, 255, 255, trait), width=6)
    im.resize((t, t), Image.LANCZOS).save(f"{M}/{nom}.png", optimize=True)
disque("rond", 36, 62); disque("rond-plein", 255, 0)
def icone(nom, f):
    im = Image.new("RGBA", (96 * Z, 96 * Z), (255, 255, 255, 0)); d = ImageDraw.Draw(im); e = 7
    def T(*p):
        p = [(x * Z, y * Z) for x, y in p]; d.line(p, fill=BL, width=e * Z, joint="curve")
        for x, y in p: d.ellipse((x - e * Z / 2, y - e * Z / 2, x + e * Z / 2, y + e * Z / 2), fill=BL)
    def A(x, y, r, a, b):
        import math
        d.arc(((x - r - e / 2) * Z, (y - r - e / 2) * Z, (x + r + e / 2) * Z, (y + r + e / 2) * Z), a, b, fill=BL, width=e * Z)
        if b - a < 360:
            for g in (a, b): u = x + r * math.cos(math.radians(g)); v = y + r * math.sin(math.radians(g)); d.ellipse(((u - e / 2) * Z, (v - e / 2) * Z, (u + e / 2) * Z, (v + e / 2) * Z), fill=BL)
    f(T, A, d); im.resize((96, 96), Image.LANCZOS).save(f"{M}/{nom}.png", optimize=True)
def lune(T, A, d): d.ellipse((14 * Z, 14 * Z, 82 * Z, 82 * Z), fill=BL); d.ellipse((34 * Z, 4 * Z, 94 * Z, 64 * Z), fill=(255, 255, 255, 0))
def tourne(T, A, d): A(48, 50, 31, -20, 270); d.polygon([(46 * Z, 4 * Z), (46 * Z, 34 * Z), (68 * Z, 19 * Z)], fill=BL)
icone("eteindre", lambda T, A, d: (A(48, 52, 31, -55, 235), T((48, 12), (48, 46))))
icone("veille", lune); icone("redemarrer", tourne)
icone("minuteur", lambda T, A, d: (A(48, 48, 35, 0, 360), T((48, 26), (48, 49), (63, 58))))
icone("annuler", lambda T, A, d: (T((24, 24), (72, 72)), T((72, 24), (24, 72))))
icone("quitter", lambda T, A, d: (T((50, 14), (20, 14), (20, 82), (50, 82)), T((42, 48), (82, 48)), T((66, 31), (82, 48), (66, 65))))
icone("profil", lambda T, A, d: (A(48, 32, 17, 0, 360), A(48, 88, 34, 195, 345)))
icone("verrou", lambda T, A, d: (d.rounded_rectangle((20 * Z, 42 * Z, 76 * Z, 84 * Z), 10 * Z, outline=BL, width=7 * Z), A(48, 38, 18, 180, 360)))
icone("allume", lambda T, A, d: (A(48, 48, 15, 0, 360), *[T(a, b) for a, b in (((48, 10), (48, 18)), ((48, 78), (48, 86)), ((10, 48), (18, 48)), ((78, 48), (86, 48)), ((21, 21), (27, 27)), ((69, 69), (75, 75)), ((75, 21), (69, 27)), ((27, 69), (21, 75)))]))
icone("autre", lambda T, A, d: [d.ellipse(((x - 7) * Z, 41 * Z, (x + 7) * Z, 55 * Z), fill=BL) for x in (22, 48, 74)])
# ---------- écran ----------
W, H, MAX = 248, 320, 7; FIN = ("SetProperty(ShutdownKodiContinue,true,home)", "Dialog.Close(shutdownmenu)")
def item(nom, detail, icone, actions, vis=None, nombre="", unite=""):
    return "<item>" + f"<label>{nom}</label><label2>{detail}</label2>" + (f"<icon>tv/arret/{icone}.png</icon>" if icone else "") + f'<property name="nombre">{nombre}</property><property name="unite">{unite}</property>' + "".join(f"<onclick>{a}</onclick>" for a in actions) + (f"<visible>{vis}</visible>" if vis else "") + "</item>"
def visuel(i, foc):
    """Bouton rond ; avec le focus : blanc plein, icône noire, agrandi, libellé net."""
    def contenu(c):
        return (f'<control type="image"><left>82</left><top>74</top><width>84</width><height>84</height><texture colordiffuse="{c}">$INFO[ListItem.Icon]</texture><visible>String.IsEmpty(ListItem.Property(nombre))</visible></control>'
          + f'<control type="label"><left>40</left><top>64</top><width>168</width><height>72</height><align>center</align><aligny>center</aligny><font>tv_ecran</font><textcolor>{c}</textcolor><label>$INFO[ListItem.Property(nombre)]</label></control>'
          + f'<control type="label"><left>40</left><top>130</top><width>168</width><height>32</height><align>center</align><aligny>center</aligny><font>tv_second_fort</font><textcolor>{c}</textcolor><label>$INFO[ListItem.Property(unite)]</label></control>')
    rond = lambda t: f'<control type="image"><left>40</left><top>32</top><width>168</width><height>168</height><texture>tv/arret/{t}.png</texture></control>'
    s = '<control type="group">'
    if foc: s += '<include content="tv-focus-zoom"><param name="centre">124,116</param><param name="taux">114</param></include>'
    s += rond("rond") + contenu("tv_texte")
    if foc: s += '<control type="group"><include>tv-focus-fondu</include>' + rond("rond-plein") + contenu("tv_texte_sel") + '</control>'
    return s + f'</control><control type="label"><left>4</left><top>232</top><width>240</width><height>44</height><align>center</align><aligny>center</aligny><font>{"tv_libelle_fort" if foc else "tv_libelle"}</font><textcolor>{"tv_texte" if foc else "tv_texte2"}</textcolor><label>$INFO[ListItem.Label]</label></control>'
def liste(i, items, extra, actif):
    """Liste centrée selon le nombre de boutons réellement proposés ; hors écran et transparente quand elle n'est pas active."""
    centre = "".join(f'<animation effect="slide" start="0,0" end="{(MAX - n) * W // 2},0" time="0" condition="Integer.IsEqual(Container({i}).NumItems,{n})">Conditional</animation>' for n in range(1, MAX))
    return (f'<control type="group"><animation effect="slide" start="0,0" end="0,1400" time="0" condition="!{actif}">Conditional</animation><animation effect="fade" start="0" end="100" time="220" condition="{actif}">Conditional</animation>'
      f'<control type="list" id="{i}"><left>{(1920 - MAX * W) // 2}</left><top>392</top><width>{MAX * W}</width><height>{H}</height>{centre}<orientation>horizontal</orientation><scrolltime tween="cubic" easing="out">200</scrolltime><onup>{i}</onup><ondown>{i}</ondown>{extra}'
      f'<itemlayout width="{W}" height="{H}">{visuel(i, False)}</itemlayout><focusedlayout width="{W}" height="{H}">{visuel(i, True)}</focusedlayout><content>{"".join(items)}</content></control></control>')
def texte(y, h, police, couleur, t, vis=None): return f'<control type="label"><left>160</left><top>{y}</top><width>1600</width><height>{h}</height><align>center</align><aligny>center</aligny><font>{police}</font><textcolor>{couleur}</textcolor><label>{t}</label>' + (f"<visible>{vis}</visible>" if vis else "") + "</control>"
D = "Control.HasFocus(9100)"; AL = "System.HasAlarm(shutdowntimer)"
menu = [
 item("Éteindre", "Arrêter complètement l'appareil", "eteindre", FIN + ("Powerdown()",), "System.CanPowerDown"),
 item("Veille", "Mettre en pause, pour repartir plus vite", "veille", FIN + ("Suspend()",), "System.CanSuspend"),
 item("Hiberner", "Enregistrer la session, puis éteindre", "veille", FIN + ("Hibernate()",), "System.CanHibernate"),
 item("Redémarrer", "Éteindre puis rallumer l'appareil", "redemarrer", FIN + ("Reset()",), "System.CanReboot"),
 item("Minuteur", "Éteindre tout seul plus tard", "minuteur", ("SetFocus(9100,0,absolute)",), f"!{AL} + System.CanPowerDown"),
 item("Annuler l'arrêt", "L'appareil restera allumé", "annuler", ("CancelAlarm(shutdowntimer)", "Dialog.Close(shutdownmenu)"), AL),
 item("Quitter Kodi", "Fermer Kodi et laisser l'appareil allumé", "quitter", FIN + ("Quit()",)),
 item("Profil", "Changer de profil Kodi", "profil", ("Dialog.Close(shutdownmenu)", "System.LogOff"), "[System.HasLoginScreen | Integer.IsGreater(System.ProfileCount,1)] + System.Loggedon"),
 item("Verrouillage", "$VAR[MasterModeLabel]", "verrou", ("Dialog.Close(shutdownmenu)", "mastermode"), "System.HasLocks"),
 item("Rester allumé", "Suspendre l'extinction automatique", "allume", ("InhibitIdleShutdown(true)", "Dialog.Close(shutdownmenu)"), "System.HasShutdown + !System.IsInhibit"),
 item("Arrêt auto", "Rétablir l'extinction automatique", "minuteur", ("InhibitIdleShutdown(false)", "Dialog.Close(shutdownmenu)"), "System.HasShutdown + System.IsInhibit")]
def duree(nom, n, u, minutes): return item(nom, "", "", (f"AlarmClock(shutdowntimer,Powerdown(),{minutes})", "Dialog.Close(shutdownmenu)"), None, f"$NUMBER[{n}]" if isinstance(n, int) else n, u)
durees = [duree("30 minutes", 30, "min", 30), duree("1 heure", 1, "h", 60), duree("1 h 30", "1:30", "h", 90), duree("2 heures", 2, "h", 120), duree("3 heures", 3, "h", 180),
 item("Autre durée", "", "autre", ("Dialog.Close(shutdownmenu)", "AlarmClock(shutdowntimer,Powerdown())"))]
x = ('<?xml version="1.0" encoding="UTF-8"?>\n<!-- Généré par quitter.py -->\n<window>\n<defaultcontrol always="true">9000</defaultcontrol>\n'
 '<onload>SetFocus(9000,0,absolute)</onload>\n<onunload condition="!String.IsEqual(Window(home).Property(ShutdownKodiContinue),true)">ClearProperty(ShutdownKodi,home)</onunload>\n<controls>\n'
 '<control type="image"><left>0</left><top>0</top><width>1920</width><height>1080</height><texture colordiffuse="tv_reg_fond">tv/fond-defaut.jpg</texture><aspectratio>scale</aspectratio><animation effect="fade" start="0" end="100" time="250">WindowOpen</animation><animation effect="fade" start="100" end="0" time="180">WindowClose</animation></control>\n'
 '<control type="button" id="998"><left>0</left><top>0</top><width>1920</width><height>1080</height><texturefocus/><texturenofocus/><label/><onclick>Dialog.Close(shutdownmenu)</onclick><onup>9000</onup><ondown>9000</ondown><onleft>9000</onleft><onright>9000</onright></control>\n'
 '<control type="group"><include>tv-ouverture</include><include>tv-heure</include>\n'
 + texte(244, 80, "tv_ecran", "tv_texte", "Que veux-tu faire ?", "!" + D) + texte(244, 80, "tv_ecran", "tv_texte", "Éteindre dans combien de temps ?", D) + "\n"
 + liste(9000, menu, "", "!" + D.join(("[", "]"))) + "\n" + liste(9100, durees, "<onback>9000</onback>", D) + "\n"
 + texte(744, 44, "tv_libelle", "tv_texte2", "$INFO[Container(9000).ListItem.Label2]", "!" + D) + texte(744, 44, "tv_libelle", "tv_texte2", "Retour pour revenir au menu", D) + "\n"
 + texte(820, 40, "tv_second_fort", "tv_texte", "Arrêt programmé dans $INFO[System.AlarmPos]", AL) + "\n</control>\n</controls>\n</window>\n")
open(N + "/xml/DialogButtonMenu.xml", "w", encoding="utf8").write(x); print("écran Quitter ok")
