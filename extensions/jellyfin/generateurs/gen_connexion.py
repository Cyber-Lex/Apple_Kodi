"""Génère script-applekodi-connexion.xml (1920x1080), son fond et ses icônes."""
import math, os, random, sys, xml.dom.minidom
from PIL import Image, ImageDraw
S = sys.argv[1]; M = S + "/media"
# ---------- images ----------
def fond():
    """Noir profond avec une lueur rouge très douce en haut ; tramé pour éviter les bandes."""
    random.seed(4); W, H = 480, 270; im = Image.new("RGB", (W, H)); px = im.load()
    for y in range(H):
        for x in range(W):
            a = math.exp(-(((x - 240) / 190) ** 2 + ((y + 30) / 120) ** 2)); b = math.exp(-(((x - 440) / 160) ** 2 + ((y - 290) / 120) ** 2))
            px[x, y] = tuple(int(v) for v in (10 + 74 * a + 10 * b, 10 + 6 * a + 12 * b, 12 + 12 * a + 26 * b))
    im = im.resize((1920, 1080), Image.BICUBIC); br = Image.effect_noise((1920, 1080), 5).convert("L")
    Image.merge("RGB", [Image.eval(c, lambda v: v) for c in (Image.blend(im, Image.merge("RGB", (br,) * 3), .012)).split()]).save(M + "/fond_connexion.jpg", quality=90)
fond(); Z = 4; BL = (255,) * 4
def ic(nom, f):
    im = Image.new("RGBA", (96 * Z, 96 * Z), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    def T(*p, e=6):
        p = [(x * Z, y * Z) for x, y in p]; d.line(p, fill=BL, width=e * Z, joint="curve")
        for x, y in p: d.ellipse((x - e * Z / 2, y - e * Z / 2, x + e * Z / 2, y + e * Z / 2), fill=BL)
    R = lambda a, b, c, g, r=10, e=6: d.rounded_rectangle((a * Z, b * Z, c * Z, g * Z), r * Z, outline=BL, width=e * Z)
    D = lambda x, y, r: d.ellipse(((x - r) * Z, (y - r) * Z, (x + r) * Z, (y + r) * Z), fill=BL)
    C = lambda x, y, r, e=6: d.ellipse(((x - r) * Z, (y - r) * Z, (x + r) * Z, (y + r) * Z), outline=BL, width=e * Z)
    A = lambda x, y, r, a, b, e=6: d.arc(((x - r) * Z, (y - r) * Z, (x + r) * Z, (y + r) * Z), a, b, fill=BL, width=e * Z)
    f(T, R, D, C, A); im.resize((96, 96), Image.LANCZOS).save(f"{M}/ic_{nom}.png", optimize=True)
def oeil(T, R, D, C, A): A(48, 72, 44, 213, 327); A(48, 24, 44, 33, 147); C(48, 48, 12)
ic("serveur", lambda T, R, D, C, A: (R(12, 16, 84, 44), R(12, 52, 84, 80), D(28, 30, 4), D(28, 66, 4), T((44, 30), (70, 30), e=5), T((44, 66), (70, 66), e=5)))
ic("clavier", lambda T, R, D, C, A: (R(8, 24, 88, 72), *[D(x, 40, 4) for x in (24, 36, 48, 60, 72)], T((32, 58), (64, 58))))
ic("oeil", oeil); ic("oeil_barre", lambda *a: (oeil(*a), a[0]((20, 78), (76, 18))))
ic("cadenas", lambda T, R, D, C, A: (R(20, 42, 76, 84), A(48, 40, 17, 180, 360), D(48, 62, 6)))
ic("personne", lambda T, R, D, C, A: (C(48, 32, 16), A(48, 86, 32, 190, 350)))
ic("eclair", lambda T, R, D, C, A: T((54, 10), (24, 54), (46, 54), (40, 86), (72, 40), (50, 40), (54, 10)))
# ---------- écran ----------
L = []; l = L.append; P = lambda n: f"$INFO[Window.Property({n})]"; E = lambda n: f"String.IsEqual(Window.Property(etape),{n})"; V = lambda n: f"!String.IsEmpty(Window.Property({n}))"; NV = lambda n: f"String.IsEmpty(Window.Property({n}))"
GRIS, DOUX = "99FFFFFF", "B3FFFFFF"
def img(x, y, w, h, t, col=None, vis=None, border=None, diff=None, extra=""):
    at = (f' border="{border}"' if border else "") + (f' diffuse="{diff}.png"' if diff else "") + (' background="true"' if "Art(" in t else "")
    return f'<control type="image"><left>{x}</left><top>{y}</top><width>{w}</width><height>{h}</height>' + (f"<visible>{vis}</visible>" if vis else "") + f'<texture{at}>{t}</texture>' + (f"<colordiffuse>{col}</colordiffuse>" if col else "") + extra + "</control>"
def lab(x, y, w, h, t, f, col="FFFFFFFF", al="left", vis=None, extra=""):
    return f'<control type="label"><left>{x}</left><top>{y}</top><width>{w}</width><height>{h}</height>' + (f"<visible>{vis}</visible>" if vis else "") + f'<font>{f}</font><textcolor>{col}</textcolor><align>{al}</align><aligny>center</aligny><label>{t}</label>{extra}</control>'
def nav(**k): return "".join(f"<on{a}>{b}</on{a}>" for a, b in k.items())
def bouton(i, x, y, w, t, n, icone=None, vis=None, plein=False):
    """Bouton 72 px : translucide au repos, blanc plein avec le focus."""
    F = f"Control.HasFocus({i})"; dx = 60 if icone else 0
    s = f'<control type="group"><left>{x}</left><top>{y}</top><width>{w}</width><height>72</height>' + (f"<visible>{vis}</visible>" if vis else "")
    s += f'<control type="group"><animation effect="zoom" start="100" end="104" center="{w // 2},36" time="160" tween="cubic" easing="out" condition="{F}">Conditional</animation>'
    s += f'<control type="button" id="{i}"><width>{w}</width><height>72</height><label></label><texturefocus border="12" colordiffuse="FFFFFFFF">rond12.png</texturefocus><texturenofocus border="12" colordiffuse="{"FFE50914" if plein else "24FFFFFF"}">rond12.png</texturenofocus>{n}</control>'
    for c, v in (("FF141414", F), ("FFFFFFFF", "!" + F)):
        if icone: s += img(26, 20, 32, 32, f"ic_{icone}.png", c, v)
        s += lab(dx + (8 if icone else 0), 0, w - dx - (16 if icone else 0), 72, t, "vf_cx_fort", c, "center" if not icone else "center", v)
    return s + "</control></control>"
def champ(i, y, icone, valeur, vide, n, vis=None, w=760):
    F = f"Control.HasFocus({i})"; s = f'<control type="group"><left>580</left><top>{y}</top><width>{w}</width><height>84</height>' + (f"<visible>{vis}</visible>" if vis else "")
    s += f'<control type="button" id="{i}"><width>{w}</width><height>84</height><label></label><texturefocus border="12" colordiffuse="FFFFFFFF">rond12.png</texturefocus><texturenofocus border="12" colordiffuse="24FFFFFF">rond12.png</texturenofocus>{n}</control>'
    for c, g, v in (("FF141414", "8C141414", F), ("FFFFFFFF", GRIS, "!" + F)):
        s += img(28, 26, 32, 32, f"ic_{icone}.png", c, v) + lab(80, 0, w - 100, 84, P(valeur), "vf_cx_fort", c, vis=f"{v} + {V(valeur)}") + lab(80, 0, w - 100, 84, vide, "vf_cx_texte", g, vis=f"{v} + {NV(valeur)}")
    return s + "</control>"
def etape(n, c):
    return f'<control type="group"><visible>{E(n)}</visible><animation type="Visible"><effect type="fade" start="0" end="100" time="260"/><effect type="slide" start="0,24" end="0,0" time="260" tween="cubic" easing="out"/></animation><animation effect="fade" start="100" end="0" time="120">Hidden</animation>{c}</control>'
def titre(t, s, y=170): return lab(160, y, 1600, 76, t, "vf_cx_titre", al="center") + lab(160, y + 84, 1600, 44, s, "vf_cx_texte", DOUX, "center")
l('<?xml version="1.0" encoding="UTF-8"?>\n<window type="dialog"><defaultcontrol always="true">1</defaultcontrol><animation effect="fade" start="0" end="100" time="250">WindowOpen</animation><animation effect="fade" start="100" end="0" time="180">WindowClose</animation><controls>')
l('<control type="button" id="1"><left>-9</left><top>-9</top><width>2</width><height>2</height><label></label><texturefocus>-</texturefocus><texturenofocus>-</texturenofocus></control>')
l(img(0, 0, 1920, 1080, "blanc.png", "FF000000") + img(0, 0, 1920, 1080, "fond_connexion.jpg") + lab(80, 56, 600, 44, "JELLYFIN", "vf_cx_fort", "FFE50914"))
l(lab(1240, 56, 600, 44, P("serveur"), "vf_cx_petit", DOUX, "right", vis=f"{V('serveur')} + !{E('serveur')}"))
# 1. serveur
def ligne(foc):
    F = f"Control.HasFocus(50)"; s = img(8, 6, 944, 100, "rond12.png", "1FFFFFFF", border=12)
    if foc: s += img(8, 6, 944, 100, "rond12.png", "FFFFFFFF", F, 12)
    for c, g, v in ((("FF141414", "A6141414", F), ("FFFFFFFF", GRIS, "!" + F)) if foc else (("FFFFFFFF", GRIS, None),)):
        s += img(40, 36, 40, 40, "$INFO[ListItem.Property(icone)]", c, v) + lab(112, 16, 560, 42, "$INFO[ListItem.Label]", "vf_cx_fort", c, vis=v) + lab(112, 56, 640, 36, "$INFO[ListItem.Property(sous)]", "vf_cx_petit", g, vis=v) + lab(680, 6, 240, 100, "$INFO[ListItem.Property(etat)]", "vf_cx_petit", g, "right", v)
    return s
l(etape("serveur", titre("Ton serveur Jellyfin", "Choisis un serveur trouvé sur ton réseau, ou saisis son adresse.")
  + f'<control type="list" id="50"><left>480</left><top>340</top><width>960</width><height>448</height><orientation>vertical</orientation><scrolltime tween="cubic" easing="out">200</scrolltime>{nav(down=63, up=50)}<itemlayout width="960" height="112">{ligne(False)}</itemlayout><focusedlayout width="960" height="112">{ligne(True)}</focusedlayout></control>'
  + bouton(63, 760, 850, 400, "Chercher à nouveau", nav(up=50), vis=NV("recherche"))
  + f'<control type="group"><visible>{V("recherche")}</visible>' + img(736, 870, 32, 32, "attente.png", extra='<animation effect="rotate" start="0" end="360" center="auto" time="900" loop="true" condition="true">Conditional</animation>') + lab(784, 864, 500, 44, "Recherche sur ton réseau…", "vf_cx_petit", DOUX) + '</control>'))
# 2. profils
def tete(foc):
    z = 'center="130,110" time="180" tween="cubic" easing="out"'; s = '<control type="group">'
    if foc: s += f'<animation effect="zoom" start="100" end="112" {z}>Focus</animation><animation effect="zoom" start="112" end="100" {z}>Unfocus</animation>' + img(34, 14, 192, 192, "disque.png", "FFFFFFFF", "Control.HasFocus(60)")
    s += img(42, 22, 176, 176, "disque.png", "$INFO[ListItem.Property(couleur)]", "String.IsEmpty(ListItem.Property(autre))") + lab(42, 22, 176, 176, "$INFO[ListItem.Property(lettre)]", "vf_cx_lettre", al="center")
    s += img(42, 22, 176, 176, "$INFO[ListItem.Art(thumb)]", diff="disque", extra='<aspectratio>scale</aspectratio>') + img(42, 22, 176, 176, "disque.png", "FF2C2C2E", "!String.IsEmpty(ListItem.Property(autre))") + img(94, 74, 72, 72, "ic_plus.png", "FFFFFFFF", "!String.IsEmpty(ListItem.Property(autre))") + '</control>'
    return s + lab(10, 232, 240, 40, "$INFO[ListItem.Label]", "vf_cx_fort" if foc else "vf_cx_texte", "FFFFFFFF" if foc else DOUX, "center") + img(118, 276, 24, 24, "ic_cadenas.png", "66FFFFFF", "!String.IsEmpty(ListItem.Property(verrou))")
l(etape("profils", titre("Qui regarde ?", P("serveur") + "  ·  " + P("adresse"))
  + f'<control type="list" id="60"><left>180</left><top>400</top><width>1560</width><height>320</height><orientation>horizontal</orientation><scrolltime tween="cubic" easing="out">220</scrolltime><ondown condition="{V("rapide")}">61</ondown><ondown condition="{NV("rapide")}">62</ondown><itemlayout width="260" height="320">{tete(False)}</itemlayout><focusedlayout width="260" height="320">{tete(True)}</focusedlayout></control>'
  + bouton(61, 540, 800, 400, "Connexion rapide", nav(up=60, right=62, left=61), "eclair", V("rapide")) + f'<control type="group"><animation effect="slide" end="-220,0" time="0" condition="{NV("rapide")}">Conditional</animation>' + bouton(62, 980, 800, 400, "Changer de serveur", nav(up=60, left=61, right=62), "serveur") + "</control>"))
# 3. mot de passe
haut = img(890, 130, 140, 140, "disque.png", P("couleur"), V("fixe")) + lab(890, 130, 140, 140, P("lettre"), "vf_cx_lettre", al="center", vis=V("fixe"))
l(etape("mdp", haut + lab(160, 290, 1600, 70, P("nom"), "vf_cx_titre", al="center", vis=V("fixe")) + lab(160, 190, 1600, 76, "Connecte-toi", "vf_cx_titre", al="center", vis=NV("fixe")) + lab(160, 272, 1600, 44, "Avec ton compte Jellyfin", "vf_cx_texte", DOUX, "center", NV("fixe"))
  + champ(70, 400, "personne", "nom", "Nom d'utilisateur", nav(down=71), NV("fixe")) + champ(71, 504, "cadenas", "mdp", "Mot de passe", nav(up=70, down=73, right=72), w=660)
  + '<control type="group"><left>1256</left><top>504</top><control type="button" id="72"><width>84</width><height>84</height><label></label><texturefocus border="12" colordiffuse="FFFFFFFF">rond12.png</texturefocus><texturenofocus border="12" colordiffuse="24FFFFFF">rond12.png</texturenofocus>' + nav(left=71, up=70, down=73) + '</control>'
  + "".join(img(24, 24, 36, 36, f"ic_{n}.png", c, f"{v} + {o}") for c, v in (("FF141414", "Control.HasFocus(72)"), ("FFFFFFFF", "!Control.HasFocus(72)")) for n, o in (("oeil", NV("oeil")), ("oeil_barre", V("oeil")))) + '</control>'
  + bouton(73, 580, 628, 760, "Se connecter", nav(up=71, down=74), plein=True) + bouton(74, 580, 724, 760, "Utiliser un code à la place", nav(up=73), "eclair", V("rapide"))
  + lab(260, 960, 1400, 40, "Connexion non chiffrée : évite de t'en servir hors de chez toi.", "vf_cx_petit", "CCFFB74D", "center", V("clair") + " + " + NV("erreur"))))
# 4. code
l(etape("code", titre("Connexion rapide", "Sur ton téléphone ou ton ordinateur déjà connecté à Jellyfin :")
  + img(560, 360, 800, 220, "rond12.png", "1FFFFFFF", border=12) + lab(560, 360, 800, 220, P("code"), "vf_cx_code", al="center")
  + lab(160, 616, 1600, 44, "1.  Ouvre ton profil, puis « Connexion rapide »", "vf_cx_texte", al="center") + lab(160, 664, 1600, 44, "2.  Saisis ce code et valide", "vf_cx_texte", al="center")
  + img(756, 752, 32, 32, "attente.png", extra='<animation effect="rotate" start="0" end="360" center="auto" time="900" loop="true" condition="true">Conditional</animation>') + lab(804, 746, 500, 44, "En attente de ta validation…", "vf_cx_petit", DOUX)
  + bouton(80, 800, 850, 320, "Annuler", "")))
# messages communs
l(f'<control type="group"><visible>{V("attente")} + !{E("code")}</visible><animation effect="fade" start="0" end="100" time="150" delay="150">Visible</animation>' + img(0, 120, 1920, 960, "blanc.png", "B3000000", "!String.IsEmpty(Window.Property(etape))") + img(928, 480, 64, 64, "attente.png", extra='<animation effect="rotate" start="0" end="360" center="auto" time="900" loop="true" condition="true">Conditional</animation>') + lab(260, 568, 1400, 44, P("attente"), "vf_cx_texte", al="center") + '</control>')
l(f'<control type="group"><visible>{V("erreur")} + {NV("attente")}</visible><animation type="Visible"><effect type="fade" start="0" end="100" time="200"/><effect type="slide" start="0,20" end="0,0" time="200" tween="cubic" easing="out"/></animation>' + img(260, 956, 1400, 72, "rond12.png", "F23A1214", border=12) + lab(290, 956, 1340, 72, P("erreur"), "vf_cx_petit", "FFFFB4AB", "center") + '</control>')
l('</controls></window>')
x = "".join(L); x = x.replace("&", "&amp;") if "&amp;" not in x and "&" in x else x; xml.dom.minidom.parseString(x.encode()); os.makedirs(S + "/1080i", exist_ok=True); open(S + "/1080i/script-applekodi-connexion.xml", "w", encoding="utf8").write(x); print("écran de connexion ok")
