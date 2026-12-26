"""Paramètres façon Apple TV, pensés pour la lisibilité : accueil, catégories, infos système, habillage, profils, journal, et page Accessibilité.
À lancer après restyle / correctifs / sans_jellycon. Usage : python3 parametres.py <dossier du thème>"""
import math, os, re, sys
from PIL import Image, ImageDraw
R = sys.argv[1]; X = R + "/xml/"; M = R + "/media/tv/reglage"; os.makedirs(M, exist_ok=True); Z = 4; BL = (255,) * 4
def lire(f): return open(X + f, encoding="utf8").read()
def ecrire(f, s): open(X + f, "w", encoding="utf8").write(s)
# ---------------------------------------------------------------- images
def plaque(nom, t, r, rgba, trait=None):
    im = Image.new("RGBA", (t * Z, t * Z), rgba[:3] + (0,)); d = ImageDraw.Draw(im); d.rounded_rectangle((0, 0, t * Z - 1, t * Z - 1), r * Z, fill=rgba, outline=trait, width=Z if trait else 0); im.resize((t, t), Image.LANCZOS).save(f"{M}/{nom}.png", optimize=True)
plaque("ligne", 48, 16, BL); plaque("panneau", 80, 32, BL)
def inter(nom, actif, piste, trait=None):
    """Interrupteur 88x48 : la position du rond ET un signe (barre / rond) donnent l'état, pas seulement la couleur."""
    im = Image.new("RGBA", (88 * Z, 48 * Z), piste[:3] + (0,)); d = ImageDraw.Draw(im); d.rounded_rectangle((0, 0, 88 * Z - 1, 48 * Z - 1), 24 * Z, fill=piste, outline=trait, width=3 * Z if trait else 0)
    x = 64 if actif else 24; d.ellipse(((x - 19) * Z, 5 * Z, (x + 19) * Z, 43 * Z), fill=BL)
    if actif: d.rounded_rectangle((24 * Z, 15 * Z, 28 * Z, 33 * Z), 2 * Z, fill=BL)
    else: d.ellipse((56 * Z, 16 * Z, 72 * Z, 32 * Z), outline=BL, width=3 * Z)
    im.resize((88, 48), Image.LANCZOS).save(f"{M}/{nom}.png", optimize=True)
VERT, GRIS = (36, 138, 61, 255), (99, 99, 104, 255); inter("oui", True, VERT); inter("non", False, GRIS); inter("oui-inactif", True, (36, 138, 61, 110)); inter("non-inactif", False, (99, 99, 104, 110))
def chevron(nom, haut, plein):
    im = Image.new("RGBA", (48 * Z, 48 * Z), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if plein: d.ellipse((2 * Z, 2 * Z, 46 * Z, 46 * Z), fill=(28, 28, 30, 255))
    c = BL if plein else (142, 142, 147, 255); y = (29, 19) if haut else (19, 29); d.line([(14 * Z, y[0] * Z), (24 * Z, y[1] * Z), (34 * Z, y[0] * Z)], fill=c, width=5 * Z, joint="curve"); im.resize((48, 48), Image.LANCZOS).save(f"{M}/{nom}.png", optimize=True)
for n, h in (("plus", 1), ("moins", 0)): chevron(n, h, 0); chevron(n + "-focus", h, 1)
im = Image.new("RGBA", (32 * Z, 32 * Z), (142, 142, 147, 0)); ImageDraw.Draw(im).line([(11 * Z, 6 * Z), (21 * Z, 16 * Z), (11 * Z, 26 * Z)], fill=BL, width=4 * Z, joint="curve"); im.resize((32, 32), Image.LANCZOS).save(M + "/suite.png")
im = Image.new("RGBA", (64, 32), (142, 142, 147, 0)); ImageDraw.Draw(im).rounded_rectangle((0, 12, 63, 19), 4, fill=(142, 142, 147, 255)); im.save(M + "/curseur-fond.png")
for n, c in (("curseur", BL), ("curseur-focus", (28, 28, 30, 255))):
    im = Image.new("RGBA", (32 * Z, 32 * Z), c[:3] + (0,)); ImageDraw.Draw(im).ellipse((2 * Z, 2 * Z, 30 * Z, 30 * Z), fill=c, outline=(142, 142, 147, 255), width=2 * Z); im.resize((32, 32), Image.LANCZOS).save(f"{M}/{n}.png")
def icone(nom, c1, c2, f):
    """Carré arrondi en dégradé + pictogramme blanc, en deux tailles."""
    t = 96 * Z; fd = Image.new("RGBA", (t, t)); d = ImageDraw.Draw(fd)
    for y in range(t): d.line((0, y, t, y), fill=tuple(int(a + (b - a) * y / t) for a, b in zip(c1, c2)) + (255,))
    ms = Image.new("L", (t, t), 0); ImageDraw.Draw(ms).rounded_rectangle((0, 0, t - 1, t - 1), 22 * Z, fill=255); gl = Image.new("RGBA", (t, t), (255, 255, 255, 0)); d = ImageDraw.Draw(gl); e = 5
    def T(*p, e=e):
        p = [(x * Z, y * Z) for x, y in p]; d.line(p, fill=BL, width=e * Z, joint="curve")
        for x, y in p: d.ellipse((x - e * Z / 2, y - e * Z / 2, x + e * Z / 2, y + e * Z / 2), fill=BL)
    def A(x, y, r, a=0, b=360, e=e): d.arc(((x - r) * Z, (y - r) * Z, (x + r) * Z, (y + r) * Z), a, b, fill=BL, width=e * Z)
    def D(x, y, r, c=BL): d.ellipse(((x - r) * Z, (y - r) * Z, (x + r) * Z, (y + r) * Z), fill=c)
    def B(a, b, c, g, r=6, e=e, p=False): d.rounded_rectangle((a * Z, b * Z, c * Z, g * Z), r * Z, outline=None if p else BL, width=0 if p else e * Z, fill=BL if p else None)
    def P(*p): d.polygon([(x * Z, y * Z) for x, y in p], fill=BL)
    f(T, A, D, B, P); fd.alpha_composite(gl); fd.putalpha(ms); fd.resize((232, 232), Image.LANCZOS).save(f"{M}/{nom}.png", optimize=True); fd.resize((48, 48), Image.LANCZOS).save(f"{M}/{nom}-p.png", optimize=True)
def roue(T, A, D, B, P):
    for k in range(8): a = k * math.pi / 4; T((48 + 20 * math.cos(a), 48 + 20 * math.sin(a)), (48 + 28 * math.cos(a), 48 + 28 * math.sin(a)), e=10)
    D(48, 48, 22); D(48, 48, 9, (110, 110, 116, 255))
bleu, violet, rouge, gris, vert, orange, rose, cyan = ((64, 156, 255), (10, 96, 230)), ((175, 120, 255), (112, 60, 214)), ((255, 105, 97), (214, 40, 50)), ((150, 150, 156), (92, 92, 98)), ((76, 205, 108), (28, 140, 62)), ((255, 178, 64), (230, 110, 10)), ((255, 110, 160), (214, 36, 100)), ((90, 205, 235), (14, 128, 170))
icone("accessibilite", *bleu, lambda T, A, D, B, P: (A(48, 48, 32), D(48, 32, 5), T((32, 42), (48, 45), (64, 42)), T((48, 45), (48, 54), (40, 70)), T((48, 54), (56, 70))))
icone("lecteur", *rouge, lambda T, A, D, B, P: P((36, 26), (36, 70), (72, 48)))
icone("medias", *orange, lambda T, A, D, B, P: (B(20, 32, 76, 74), T((28, 24), (68, 24)), P((42, 43), (42, 63), (59, 53))))
icone("tv", *violet, lambda T, A, D, B, P: (B(18, 32, 78, 72), T((36, 20), (48, 31), (60, 20))))
icone("services", *vert, lambda T, A, D, B, P: (D(48, 68, 5), A(48, 68, 20, 225, 315), A(48, 68, 34, 225, 315), A(48, 68, 48, 225, 315)))
icone("jeux", *rose, lambda T, A, D, B, P: (B(16, 32, 80, 66, 17), T((32, 42), (32, 56)), T((25, 49), (39, 49)), D(60, 54, 4), D(68, 44, 4)))
icone("interface", *cyan, lambda T, A, D, B, P: (B(18, 24, 78, 72), T((20, 38), (76, 38)), T((40, 40), (40, 70))))
icone("habillage", *rose, lambda T, A, D, B, P: (T((66, 24), (46, 50), e=9), A(38, 60, 12), D(38, 60, 10)))
icone("profils", *bleu, lambda T, A, D, B, P: (D(48, 36, 13), [A(48, 80, r, 195, 345) for r in (26,)], B(24, 56, 72, 76, 10, p=True)))
icone("systeme", *gris, roue)
icone("infos", *cyan, lambda T, A, D, B, P: (A(48, 48, 31), D(48, 33, 4), T((48, 46), (48, 64), e=7)))
icone("journal", *orange, lambda T, A, D, B, P: (B(26, 18, 70, 78), T((37, 34), (59, 34)), T((37, 47), (59, 47)), T((37, 60), (50, 60))))
# ---------------------------------------------------------------- couleurs, polices
COUL = {"tv_reg_fond": "FF8C8C8C", "tv_reg_panneau": "14FFFFFF", "tv_reg_ligne": "1AFFFFFF", "tv_reg_courant": "40FFFFFF", "tv_reg_aide": "CCFFFFFF", "tv_reg_groupe": "B3FFFFFF", "tv_reg_inactif": "80FFFFFF"}
c = R + "/colors/Defaults.xml"; t = open(c, encoding="utf8").read(); t = t.replace("</colors>", "".join(f'\t<color name="{k}">{v}</color>\n' for k, v in COUL.items()) + "</colors>"); t = re.sub(r'(<color name="disabled-text">)\w+', r"\g<1>80FFFFFF", t); open(c, "w", encoding="utf8").write(t)
noms = set(re.findall(r'<color name="([^"]+)"', t))
CONTRASTE = {"tv_reg_fond": "FF000000", "tv_reg_panneau": "FF000000", "tv_reg_ligne": "FF2C2C2E", "tv_reg_courant": "FF636366", "tv_reg_aide": "FFFFFFFF", "tv_reg_groupe": "FFFFFFFF", "tv_reg_inactif": "FFAEAEB2", "disabled-text": "FFAEAEB2", "info-text": "FFFFFFFF",
 "rss-title-text": "FFFFFFFF", "tv_texte2": "FFF2F2F7", "tv_texte3": "FFC7C7CC", "tv_texte_doux": "FFFFFFFF", "tv_selection": "FFFFFFFF", "tv_texte_sel": "FF000000", "LowBgnVisibity": "0DFFFFFF", "MedBgnVisibity": "1AFFFFFF", "HighBgnVisibity": "26FFFFFF"}
open(R + "/colors/Contraste.xml", "w", encoding="utf8").write('<?xml version="1.0" encoding="UTF-8"?>\n<colors>\n' + "".join(f'\t<color name="{k}">{v}</color>\n' for k, v in CONTRASTE.items() if k in noms) + "</colors>\n")
POL = {"tv_reg_titre": ("SemiBold", 52), "tv_reg": ("Medium", 30), "tv_reg_fort": ("SemiBold", 30), "tv_reg_info": ("Regular", 26), "tv_reg_groupe": ("SemiBold", 25)}
f = lire("Font.xml").replace("</fontset>", "".join(f"<font><name>{n}</name><filename>Inter-{g}.ttf</filename><size>{z}</size></font>" for n, (g, z) in POL.items()) + "\n\t</fontset>")
d = re.search(r'<fontset id="Default".*?</fontset>', f, re.S).group(0); d = re.sub(r'<fontset id="Default"[^>]*>', '<fontset id="Grand texte" unicode="true">', d)
def grossir(m):
    if "<name>vf_" in m.group(0): return m.group(0)      # écrans d'Apple Kodi TV / YouTube : mise en page au pixel, inchangés
    return re.sub(r"<size>(\d+)</size>", lambda z: f"<size>{round(int(z.group(1)) * (1.18 if int(z.group(1)) <= 36 else 1.08))}</size>", m.group(0))
ecrire("Font.xml", f.replace("</fonts>", "\t" + re.sub(r"<font>.*?</font>", grossir, d, flags=re.S) + "\n</fonts>"))
# ---------------------------------------------------------------- gabarits
FOC = '<texturefocus border="16">tv/reglage/ligne.png</texturefocus><texturenofocus border="16" colordiffuse="{}">tv/reglage/ligne.png</texturenofocus>'
TEXTE = '<font>tv_reg</font><textcolor>tv_texte</textcolor><focusedcolor>tv_texte_sel</focusedcolor><disabledcolor>tv_reg_inactif</disabledcolor><shadowcolor>00000000</shadowcolor><textoffsetx>28</textoffsetx><aligny>center</aligny>'
LIGNE = FOC.format("tv_reg_ligne") + TEXTE
RADIO = "".join(f"<textureradio{a}>tv/reglage/{b}.png</textureradio{a}>" for a, b in (("onfocus", "oui"), ("onnofocus", "oui"), ("offfocus", "non"), ("offnofocus", "non"), ("ondisabled", "oui-inactif"), ("offdisabled", "non-inactif")))
def inter_xml(w, h): return RADIO + f"<radiowidth>88</radiowidth><radioheight>48</radioheight><radioposx>{w - 112}</radioposx><radioposy>{(h - 48) // 2}</radioposy>"
W, H, PAS = 1232, 68, 76                                        # lignes de réglage
SPIN = "".join(f"<texture{a}>tv/reglage/{b}.png</texture{a}>" for a, b in (("up", "plus"), ("down", "moins"), ("upfocus", "plus-focus"), ("downfocus", "moins-focus"), ("updisabled", "plus"), ("downdisabled", "moins")))
CURS = "<texturesliderbar>tv/reglage/curseur-fond.png</texturesliderbar><textureslidernib>tv/reglage/curseur.png</textureslidernib><textureslidernibfocus>tv/reglage/curseur-focus.png</textureslidernibfocus>"
def img(x, y, w, h, t, col=None, vis=None, bord=None, extra=""): return f'<control type="image"><left>{x}</left><top>{y}</top><width>{w}</width><height>{h}</height><texture' + (f' border="{bord}"' if bord else "") + (f' colordiffuse="{col}"' if col else "") + f">{t}</texture>" + (f"<visible>{vis}</visible>" if vis else "") + extra + "</control>"
def lab(x, y, w, h, t, pol="tv_reg", col="tv_texte", al="left", vis=None, extra=""): return f'<control type="label"><left>{x}</left><top>{y}</top><width>{w}</width><height>{h}</height><font>{pol}</font><textcolor>{col}</textcolor><shadowcolor>00000000</shadowcolor><align>{al}</align><aligny>center</aligny><label>{t}</label>' + (f"<visible>{vis}</visible>" if vis else "") + extra + "</control>"
FOND = img(0, 0, 1920, 1080, "tv/noir.png") + img(0, 0, 1920, 1080, "tv/fond-defaut.jpg", "tv_reg_fond", extra="<aspectratio>scale</aspectratio>")
ENTREE = '<include>tv-ouverture</include>'
def entete(icone, titre, idt=None): return img(96, 64, 72, 72, f"tv/reglage/{icone}.png") + f'<control type="label"{f" id=\"{idt}\"" if idt else ""}><left>196</left><top>64</top><width>1300</width><height>72</height><aligny>center</aligny><font>tv_reg_titre</font><textcolor>tv_texte</textcolor><label>{titre}</label></control>' + "<include>tv-heure</include>"
PANNEAU = img(72, 160, 480, 840, "tv/reglage/panneau.png", "tv_reg_panneau", bord=32)
def aide(contenu, idt=None, vis=None): return f'<control type="textbox"{f" id=\"{idt}\"" if idt else ""}><left>620</left><top>888</top><width>1176</width><height>106</height><font>tv_reg_info</font><textcolor>tv_reg_aide</textcolor><align>left</align><autoscroll delay="4000" time="3000" repeat="6000">true</autoscroll>' + (f"<label>{contenu}</label>" if contenu else "") + (f"<visible>{vis}</visible>" if vis else "") + "</control>"
def defil(i, haut=184, h=684, vis=None, x=1844): return f'<control type="scrollbar" id="{i}"><left>{x}</left><top>{haut}</top><width>8</width><height>{h}</height><orientation>vertical</orientation><showonepage>false</showonepage>' + (f"<visible>{vis}</visible>" if vis else "") + "</control>"
def rangee_liste(i, w, foc, contenu, h=H):
    """Ligne de liste ; contenu(couleur principale, couleur secondaire)."""
    s = img(0, 0, w, h, "tv/reglage/ligne.png", "tv_reg_ligne", bord=16)
    if not foc: return s + contenu("tv_texte", "tv_texte2")
    F = f"Control.HasFocus({i})"
    return s + img(0, 0, w, h, "tv/reglage/ligne.png", "tv_reg_courant", bord=16, vis="!" + F) + img(0, 0, w, h, "tv/reglage/ligne.png", "FFFFFFFF", bord=16, vis=F) + f'<control type="group"><visible>{F}</visible>{contenu("tv_texte_sel", "B31C1C1E")}</control><control type="group"><visible>!{F}</visible>{contenu("tv_texte", "tv_texte2")}</control>'
# ---------------------------------------------------------------- 1. accueil des Paramètres
MENU = [("Accessibilité", "accessibilite", "1170", "Texte plus grand, contraste élevé, sous-titres et son."),
 ("$LOCALIZE[14200]", "lecteur", "playersettings", "Lecture des vidéos, de la musique et des sous-titres."), ("$LOCALIZE[14211]", "medias", "mediasettings", "Tes dossiers et la médiathèque de Kodi."),
 ("$LOCALIZE[14204]", "tv", "pvrsettings", "Télévision en direct, guide et enregistrements."), ("$LOCALIZE[14036]", "services", "servicesettings", "Nom de l'appareil, télécommande réseau, AirPlay et météo."),
 ("$LOCALIZE[15016]", "jeux", "gamesettings", "Sauvegardes et manettes."), ("$LOCALIZE[14206]", "interface", "interfacesettings", "Langue, région, écran de veille et démarrage."),
 ("$LOCALIZE[166]", "habillage", "skinsettings", "Options du thème Apple Kodi TV."), ("$LOCALIZE[13200]", "profils", "profiles", "Les personnes qui utilisent Kodi."),
 ("$LOCALIZE[13000]", "systeme", "systemsettings", "Image, son, Internet, énergie et extensions."), ("$LOCALIZE[138]", "infos", "systeminfo", "Version, mémoire, réseau et matériel."),
 ("$LOCALIZE[10050]", "journal", "eventlog", "Ce qui s'est passé récemment dans Kodi.")]
def cont(c1, c2): return img(20, 10, 48, 48, "$INFO[ListItem.Property(petite)]") + lab(92, 0, 780, H, "$INFO[ListItem.Label]", col=c1) + img(950, 18, 32, 32, "tv/reglage/suite.png", c2)
items = "".join(f'<item><label>{n}</label><label2>{d}</label2><icon>tv/reglage/{i}.png</icon><property name="petite">tv/reglage/{i}-p.png</property><onclick>ActivateWindow({w})</onclick></item>' for n, i, w, d in MENU)
G = lambda x: f"$INFO[Container(8999).ListItem{x}]"
def volet(icone, titre, texte): return img(300, 300, 232, 232, icone) + lab(96, 572, 640, 72, titre, "tv_reg_titre", al="center") + f'<control type="textbox"><left>116</left><top>656</top><width>600</width><height>120</height><font>tv_reg_info</font><textcolor>tv_reg_aide</textcolor><align>center</align><label>{texte}</label></control>'
ecrire("Settings.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<!-- Généré par parametres.py -->\n<window>\n<onunload condition="String.IsEmpty(Skin.String(certification-locale))">Skin.SetString(certification-locale,USA)</onunload>\n<defaultcontrol>8999</defaultcontrol>\n<visible>Window.IsTopMost(settings)</visible>\n<controls>\n' + FOND
 + f'<control type="group">{ENTREE}' + lab(96, 64, 640, 60, "$LOCALIZE[5]", "tv_rangee", "tv_texte2") + volet(G(".Icon"), G(".Label"), G(".Label2"))
 + f'<control type="list" id="8999"><left>816</left><top>88</top><width>1008</width><height>912</height><onup>8999</onup><ondown>8999</ondown><scrolltime tween="cubic" easing="out">200</scrolltime><itemlayout height="{PAS}">{rangee_liste(8999, 1008, False, cont)}</itemlayout><focusedlayout height="{PAS}">{rangee_liste(8999, 1008, True, cont)}</focusedlayout><content>{items}</content></control></control>\n</controls>\n</window>\n')
# ---------------------------------------------------------------- 2. pages de réglages de Kodi
FEN = [(w, i) for _, i, w, _ in MENU if w in ("playersettings", "mediasettings", "pvrsettings", "servicesettings", "gamesettings", "interfacesettings", "systemsettings")]
CAT = FOC.format("00FFFFFF") + TEXTE
ecrire("SettingsCategory.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<!-- Généré par parametres.py -->\n<window>\n<defaultcontrol>3</defaultcontrol>\n<controls>\n' + FOND + PANNEAU + entete("$VAR[TVRegIcone]", "", 2).replace("tv/reglage/$VAR[TVRegIcone].png", "$VAR[TVRegIcone]")
 + f'\n<control type="grouplist" id="3"><left>96</left><top>184</top><width>432</width><height>684</height><itemgap>8</itemgap><onup>20</onup><ondown>20</ondown><onleft>3</onleft><onright>5</onright></control>'
 + f'\n<control type="button" id="20"><left>96</left><top>908</top><width>432</width><height>{H}</height>{LIGNE}<label>$LOCALIZE[10037]</label><align>right</align><onup>3</onup><ondown>3</ondown><onleft>20</onleft><onright>5</onright><onclick>SettingsLevelChange</onclick></control>' + lab(124, 908, 160, H, "Niveau", "tv_reg_info", "$VAR[TVRegNiveau]")
 + f'\n<control type="grouplist" id="5"><left>592</left><top>184</top><width>{W}</width><height>684</height><itemgap>8</itemgap><onup>5</onup><ondown>5</ondown><onleft>3</onleft><onright>5</onright><pagecontrol>23</pagecontrol></control>' + defil(23) + aide("", 6)
 + f'\n<control type="button" id="7"><height>{H}</height>{LIGNE}</control><control type="radiobutton" id="8"><height>{H}</height>{LIGNE}{inter_xml(W, H)}</control><control type="spincontrolex" id="9"><height>{H}</height>{LIGNE}{SPIN}<spinwidth>48</spinwidth><spinheight>48</spinheight></control>'
 + f'<control type="button" id="10"><width>432</width><height>{H}</height>{CAT}</control><control type="sliderex" id="13"><height>{H}</height>{LIGNE}{CURS}<sliderwidth>320</sliderwidth><sliderheight>32</sliderheight></control>'
 + f'<control type="label" id="14"><height>52</height><font>tv_reg_groupe</font><textcolor>tv_reg_groupe</textcolor><shadowcolor>00000000</shadowcolor><textoffsetx>28</textoffsetx><aligny>center</aligny></control><control type="colorbutton" id="15"><height>{H}</height>{LIGNE}</control>\n</controls>\n</window>\n')
# ---------------------------------------------------------------- 3. infos système
boutons = "".join(f'<control type="button" id="{i}"><width>432</width><height>{H}</height>{CAT}<label>$LOCALIZE[{l}]</label>' + (f"<visible>{v}</visible>" if v else "") + "</control>" for i, l, v in ((95, 128, 0), (94, 13277, 0), (96, 13279, 0), (97, 13280, 0), (98, 13281, 0), (99, 19191, "System.HasPVRAddon"), (93, 166, 0), (100, 12389, 0), (101, 12396, 0)))
def info(idt, t=""): return f'<control type="group"><width>{W}</width><height>60</height>' + (f"<visible>!String.IsEmpty(Control.GetLabel({idt}))</visible>" if idt else "") + img(0, 0, W, 60, "tv/reglage/ligne.png", "tv_reg_ligne", bord=16) + f'<control type="label"{f" id=\"{idt}\"" if idt else ""}><left>28</left><top>0</top><width>{W - 56}</width><height>60</height><font>tv_reg_info</font><textcolor>tv_texte</textcolor><shadowcolor>00000000</shadowcolor><aligny>center</aligny><scroll>true</scroll><label>{t}</label></control></control>'
pile = lambda vis, c: f'\n<control type="grouplist"><left>592</left><top>184</top><width>{W}</width><height>816</height><itemgap>8</itemgap><visible>{vis}</visible>{c}</control>'
ecrire("SettingsSystemInfo.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<!-- Généré par parametres.py -->\n<window>\n<defaultcontrol always="true">9000</defaultcontrol>\n<visible>Window.IsTopMost(systeminfo)</visible>\n<controls>\n' + FOND + PANNEAU + entete("infos", "$LOCALIZE[138]")
 + f'\n<control type="grouplist" id="9000"><left>96</left><top>184</top><width>432</width><height>760</height><itemgap>8</itemgap><onleft>9000</onleft><onright>60</onright><onup>9000</onup><ondown>9000</ondown>{boutons}</control>'
 + f'\n<control type="textbox" id="30"><left>620</left><top>184</top><width>1176</width><height>816</height><pagecontrol>60</pagecontrol><font>tv_reg_info</font><textcolor>tv_texte</textcolor><visible>Control.HasFocus(100) | Control.HasFocus(60)</visible></control>'
 + f'\n<control type="scrollbar" id="60"><left>1844</left><top>184</top><width>8</width><height>816</height><onleft>9000</onleft><onright>60</onright><orientation>vertical</orientation><showonepage>false</showonepage><visible>Control.IsVisible(30)</visible></control>'
 + pile("!Control.HasFocus(100) + !Control.HasFocus(60) + !Control.HasFocus(101) + !Control.HasFocus(93)", "".join(info(i) for i in range(2, 14)))
 + pile("Control.HasFocus(93)", info(0, "Apple Kodi TV $INFO[System.AddonVersion(skin.applekodi.tv)]") + info(0, "$LOCALIZE[22030] : $INFO[Skin.Font]") + info(0, "Couleurs : $INFO[Skin.CurrentColourTheme]") + info(0, "$LOCALIZE[31565] $INFO[System.ScreenMode]") + info(0, "$INFO[System.BuildVersion,$LOCALIZE[144] ,]"))
 + f'\n<control type="group" id="102"><left>592</left><top>184</top><control type="textbox"><width>{W}</width><height>110</height><label>$LOCALIZE[12397]</label><font>tv_reg_info</font><align>center</align></control><control type="multiimage" id="103"><top>120</top><width>{W}</width><height>560</height><imagepath>special://xbmc/media/qr/kodilove/</imagepath><aspectratio>keep</aspectratio><timeperimage>5000</timeperimage><fadetime>1000</fadetime><randomize>false</randomize></control><control type="label"><top>700</top><width>{W}</width><height>60</height><label>$LOCALIZE[12398]</label><font>tv_reg_info</font><align>center</align></control></control>\n</controls>\n</window>\n')
# ---------------------------------------------------------------- 4. habillage
s = lire("SkinSettings.xml"); s = re.sub(r"<include>backgroundsimple</include>.*?<content>", lambda m: FOND + PANNEAU + entete("habillage", "$LOCALIZE[166]")
 + f'<control type="list" id="999"><left>96</left><top>184</top><width>432</width><height>760</height><onleft>999</onleft><onright>998</onright><onup>999</onup><ondown>999</ondown><scrolltime tween="cubic" easing="out">200</scrolltime><itemlayout height="{PAS}">{lab(28, 0, 380, H, "$INFO[ListItem.Label]")}</itemlayout><focusedlayout height="{PAS}">{rangee_liste(999, 432, True, lambda a, b: lab(28, 0, 380, H, "$INFO[ListItem.Label]", col=a)).replace(img(0, 0, 432, H, "tv/reglage/ligne.png", "tv_reg_ligne", bord=16), "", 1)}</focusedlayout><content>', s, count=1, flags=re.S)
s = re.sub(r'<include content="page-offscreen-vertical">.*?</include>', "", s, flags=re.S)
s = re.sub(r'<control type="image"><!-- Skin Logo -->.*?</control>', lambda m: lab(0, 0, 10, 10, "").replace("<left>0</left><top>0</top><width>10</width><height>10</height>", f"<left>620</left><top>184</top><width>1176</width><height>{H}</height>").replace("<label></label>", "<label>Appuie sur OK pour choisir les applications de l'accueil.</label>").replace("tv_reg<", "tv_reg_info<"), s, flags=re.S)
s = re.sub(r'<control type="scrollbar" id="1223">.*?</control>', defil(1223), s, flags=re.S)
s = re.sub(r'<control type="textbox"><!-- Settings description area -->.*?</control>\s*<control type="group">\s*<include content="page-indicator">.*?</include>\s*</control>', lambda m: aide("$VAR[SkinSettingHelp]", vis="ControlGroup(998).HasFocus()"), s, flags=re.S)
s = re.sub(r'<onright>999</onright>', "<onleft>999</onleft>", s); s = s.replace("<textoffsetx>27</textoffsetx>", "<textoffsetx>28</textoffsetx>")
def libelle(m):
    i = re.search(r'type="togglebutton" id="(\d+)"', m.group(0)).group(1)
    return re.sub(r'(<control type="label">\s*)<include>settings-submenu-common</include>', rf'\1<include>settings-submenu-size</include><font>tv_reg</font><shadowcolor>00000000</shadowcolor><aligny>center</aligny><textcolor>$VAR[TVRegAddon{i}]</textcolor>', m.group(0))
s, n = re.subn(r'<control type="group" id="7(?!00)\d\d">(?:(?!<control type="group").)*', libelle, s, flags=re.S); assert n >= 5, n
TRAD = {31880: "Masquer le menu d'options des écrans", 31884: "Afficher la barre alphabétique", 31890: "Boutons pour souris et écran tactile", 31898: "Paroles simplifiées", 31901: "Classification par âge", 31896: "Pays de la classification", 31851: "Image ou vidéo de démarrage", 31556: "Thème", 31805: "Médiathèque"}
for k, v in TRAD.items(): s = s.replace(f"<label>$LOCALIZE[{k}] </label>", f"<label>{v}</label>").replace(f"<label>- $LOCALIZE[{k}] </label>", f"<label>{v}</label>").replace(f"<label>$LOCALIZE[{k}]</label>", f"<label>{v}</label>")
s = s.replace("<label>$LOCALIZE[31556] $LOCALIZE[24001]</label>", "<label>$LOCALIZE[24001]</label>"); ecrire("SkinSettings.xml", s)
i = lire("Includes.xml")
def inc(nom, corps):
    global i
    i, n = re.subn(rf'<include name="{nom}">.*?</include>(?=\s*<(?:include name|variable|/includes))', lambda m: f'<include name="{nom}">{corps}</include>', i, count=1, flags=re.S); assert n == 1, nom
inc("settings-submenu-size", f"<width>{W}</width><height>{H}</height>")
inc("settings-submenu-common", f"<include>settings-submenu-size</include>{LIGNE}<alttexturefocus border=\"16\">tv/reglage/ligne.png</alttexturefocus><alttexturenofocus border=\"16\" colordiffuse=\"tv_reg_ligne\">tv/reglage/ligne.png</alttexturenofocus>")
inc("settings-submenu-radio", f"<include>settings-submenu-size</include>{LIGNE}{inter_xml(W, H)}")
inc("skinsettings-list", f"<left>592</left><top>184</top><width>{W}</width><height>684</height><itemgap>8</itemgap><onleft>999</onleft><onright>noop</onright><pagecontrol>1223</pagecontrol>")
i = i.replace('<include file="Includes_TV.xml" />', '<include file="Includes_TV.xml" />\n\t<include file="Includes_TV_Reglages.xml" />'); ecrire("Includes.xml", i)
ecrire("Includes_TV_Reglages.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<!-- Généré par parametres.py -->\n<includes>\n<variable name="TVRegIcone">' + "".join(f'<value condition="Window.IsActive({w})">tv/reglage/{ic}.png</value>' for w, ic in FEN) + "<value>tv/reglage/systeme.png</value></variable>\n"
 + "".join(f'<variable name="TVRegAddon{k}"><value condition="Control.HasFocus({k})">tv_texte_sel</value><value>tv_texte</value></variable>\n' for k in range(703, 720, 2))
 + '<variable name="TVRegNiveau"><value condition="Control.HasFocus(20)">tv_texte_sel</value><value>tv_reg_aide</value></variable>\n<variable name="TVRegSousTitres"><value condition="String.IsEmpty(Skin.String(tv_st_taille))">…</value><value>$INFO[Skin.String(tv_st_taille)]</value></variable>\n</includes>\n')
# ---------------------------------------------------------------- 5. profils
s = lire("SettingsProfile.xml"); s = s.replace("<include>backgroundsimple</include>", FOND, 1)
s = re.sub(r'<control type="label"><!-- Screen heading -->.*?</control>', lambda m: lab(96, 64, 640, 60, "$LOCALIZE[5]", "tv_rangee", "tv_texte2"), s, count=1, flags=re.S)
cp = lambda a, b: img(16, 10, 64, 64, "tv/arret/rond-plein.png", "FF636366") + img(16, 10, 64, 64, "$INFO[ListItem.Icon]").replace("<texture>", '<texture fallback="DefaultUser.png" diffuse="tv/arret/rond-plein.png">') + lab(104, 0, 800, 84, "$INFO[ListItem.Label]", col=a)
s = re.sub(r'<control type="list" id="2">.*?</focusedlayout>\s*</control>', lambda m: f'<control type="list" id="2"><left>816</left><top>184</top><width>1008</width><height>736</height><onleft condition="Skin.HasSetting(lock-screensettings)">noop</onleft><onleft condition="!Skin.HasSetting(lock-screensettings)">9000</onleft><onup>2</onup><ondown>2</ondown><pagecontrol>23</pagecontrol><itemlayout height="92">{rangee_liste(2, 1008, False, cp, 84)}</itemlayout><focusedlayout height="92">{rangee_liste(2, 1008, True, cp, 84)}</focusedlayout></control>', s, count=1, flags=re.S)
s = re.sub(r'<control type="scrollbar" id="23">.*?</control>', defil(23, 184, 736), s, count=1, flags=re.S)
s = re.sub(r'<control type="image">\s*<left>297</left>.*?</control>', lambda m: img(300, 260, 232, 232, "tv/arret/rond-plein.png", "FF3A3A3C") + img(300, 260, 232, 232, "$INFO[Container(2).ListItem.Icon]").replace("<texture>", '<texture fallback="DefaultUser.png" diffuse="tv/arret/rond-plein.png">') + lab(96, 532, 640, 72, "$LOCALIZE[13200]", "tv_reg_titre", al="center"), s, count=1, flags=re.S)
s = re.sub(r'<control type="fadelabel" id="3">.*?</control>', lambda m: '<control type="fadelabel" id="3"><left>96</left><top>616</top><width>640</width><height>44</height><label>$LOCALIZE[13204] $INFO[System.ProfileName]</label><font>tv_reg_info</font><textcolor>tv_reg_aide</textcolor><align>center</align></control>', s, flags=re.S)
s = re.sub(r'<control type="label"><!-- Profile to auto login -->.*?</control>', lambda m: lab(96, 664, 640, 44, "", "tv_reg_info", "tv_reg_aide", "center", "!System.HasLoginScreen + !String.IsEmpty(System.ProfileAutoLogin)").replace("<label></label>", "<label>Au démarrage : $INFO[System.ProfileAutoLogin]</label>") + lab(96, 900, 640, 44, "Gauche : options des profils", "tv_second", "tv_texte2", "center", "!Skin.HasSetting(lock-screensettings)"), s, flags=re.S)
POINTS = r'<control type="group">\s*<include content="page-indicator">.*?</include>\s*</control>'; s = re.sub(POINTS, "", s, flags=re.S); ecrire("SettingsProfile.xml", s)
# ---------------------------------------------------------------- 6. journal
s = lire("EventLog.xml"); s = s.replace("<include>backgroundsimple</include>", FOND, 1); s = re.sub(r'<include content="screen-name">.*?</include>', lambda m: entete("journal", "$LOCALIZE[14111]"), s, count=1, flags=re.S)
ce = lambda a, b: img(20, 18, 64, 64, "$INFO[ListItem.Icon]", extra="<aspectratio>keep</aspectratio>") + lab(112, 10, 1200, 44, "$INFO[ListItem.Label]", "tv_reg_fort", a) + lab(1330, 10, 366, 44, "$INFO[ListItem.Label2]", "tv_second", b, "right") + lab(112, 50, 1560, 40, "$INFO[ListItem.Property(Event.Description)]", "tv_reg_info", b)
s = re.sub(r'<control type="list" id="570">.*?</focusedlayout>\s*</control>', lambda m: f'<control type="list" id="570"><left>96</left><top>184</top><width>1728</width><height>816</height><onleft>9000</onleft><onright>570</onright><onup>570</onup><ondown>570</ondown><pagecontrol>1270</pagecontrol><scrolltime>200</scrolltime><itemlayout width="1728" height="108">{rangee_liste(570, 1728, False, ce, 100)}</itemlayout><focusedlayout width="1728" height="108">{rangee_liste(570, 1728, True, ce, 100)}</focusedlayout></control>', s, count=1, flags=re.S)
s = re.sub(r'<control type="scrollbar" id="1270">.*?</control>', defil(1270, 184, 816), s, count=1, flags=re.S); s = re.sub(POINTS, "", s, flags=re.S); ecrire("EventLog.xml", s)
# ---------------------------------------------------------------- 7. accessibilité
ACT = lambda *a: "RunScript(special://skin/scripts/acces.py," + ",".join(a) + ")"
def grp(t, i): return f'<control type="label" id="{i}"><width>1008</width><height>44</height><font>tv_reg_groupe</font><textcolor>tv_reg_groupe</textcolor><shadowcolor>00000000</shadowcolor><textoffsetx>28</textoffsetx><aligny>center</aligny><label>{t}</label></control>'
def ligne(i, t, sel, clic): return f'<control type="radiobutton" id="{i}"><width>1008</width><height>{H}</height>{LIGNE}{inter_xml(1008, H)}<label>{t}</label><selected>{sel}</selected><onclick>{clic}</onclick></control>'
GB = lambda k: f"System.GetBool({k})"
corps = (grp("Affichage", 21) + ligne(11, "Texte plus grand", "String.IsEqual(Skin.Font,Grand texte)", ACT("texte")) + ligne(12, "Contraste élevé", "String.IsEqual(Skin.CurrentColourTheme,Contraste)", ACT("contraste")) + ligne(13, "Réduire les animations", "Skin.HasSetting(tv_sans_animation)", "Skin.ToggleSetting(tv_sans_animation)")
 + grp("Sous-titres", 22) + f'<control type="button" id="14"><width>1008</width><height>{H}</height>{LIGNE}<label>Taille des sous-titres</label><label2>$VAR[TVRegSousTitres]</label2><onclick>{ACT("taille")}</onclick></control>' + ligne(15, "Fond noir derrière les sous-titres", "Skin.HasSetting(tv_st_fond)", ACT("fond")) + ligne(16, "Sous-titres pour malentendants", GB("accessibility.subhearing"), ACT("bascule", "accessibility.subhearing"))
 + grp("Son", 23) + ligne(17, "Audiodescription", GB("accessibility.audiovisual"), ACT("bascule", "accessibility.audiovisual")) + ligne(18, "Son pour malentendants", GB("accessibility.audiohearing"), ACT("bascule", "accessibility.audiohearing")) + ligne(19, "Sons de navigation", "Skin.HasSetting(tv_sons)", ACT("sons")))
AIDE = {11: "Agrandit les textes des menus. Les écrans de Jellyfin et de YouTube gardent leur taille.", 12: "Fond noir et textes blancs, sans transparence, pour mieux distinguer les lignes.", 13: "Les fenêtres s'ouvrent sans effet de zoom.", 14: "Appuie sur OK pour changer : normale, grande ou très grande.", 15: "Rend les sous-titres lisibles sur une image claire.",
 16: "Choisit en priorité les sous-titres qui décrivent aussi les sons, quand la vidéo en propose.", 17: "Choisit en priorité la piste qui raconte ce qui se passe à l'image, quand la vidéo en propose.", 18: "Choisit en priorité la piste aux dialogues renforcés, quand la vidéo en propose.", 19: "Un petit son confirme chaque déplacement et chaque choix."}
aides = "".join(f'<control type="textbox"><left>116</left><top>656</top><width>600</width><height>200</height><font>tv_reg_info</font><textcolor>tv_reg_aide</textcolor><align>center</align><label>{v}</label><visible>Control.HasFocus({k})</visible></control>' for k, v in AIDE.items())
ecrire("Custom_TV_Accessibilite.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<!-- Généré par parametres.py -->\n<window id="1170">\n<defaultcontrol>11</defaultcontrol>\n<onload>' + ACT("etat") + '</onload>\n<controls>\n' + FOND + f'<control type="group">{ENTREE}' + lab(96, 64, 640, 60, "$LOCALIZE[5]", "tv_rangee", "tv_texte2") + img(300, 300, 232, 232, "tv/reglage/accessibilite.png") + lab(96, 572, 640, 72, "Accessibilité", "tv_reg_titre", al="center") + aides
 + f'<control type="grouplist" id="10"><left>816</left><top>88</top><width>1008</width><height>912</height><itemgap>8</itemgap><onup>10</onup><ondown>10</ondown><onleft>noop</onleft><onright>noop</onright>{corps}</control></control>\n</controls>\n</window>\n')
os.makedirs(R + "/scripts", exist_ok=True); open(R + "/scripts/acces.py", "w", encoding="utf8").write('''"""Page Accessibilité du thème : applique les réglages de Kodi qu'un thème ne peut pas changer seul."""
import json, sys
import xbmc
def rpc(m, **p): return json.loads(xbmc.executeJSONRPC(json.dumps({"jsonrpc": "2.0", "id": 1, "method": m, "params": p}))).get("result")
def lire(k): return (rpc("Settings.GetSettingValue", setting=k) or {}).get("value")
def mettre(k, v):
    if rpc("Settings.SetSettingValue", setting=k, value=v) is not True: xbmc.log(f"[APPLEKODI TV] réglage refusé : {k}={v}", xbmc.LOGWARNING)
def drapeau(nom, oui): xbmc.executebuiltin(f"Skin.SetBool({nom})" if oui else f"Skin.Reset({nom})")
TAILLES = ((42, "Normale"), (56, "Grande"), (72, "Très grande"))
def etat():
    n = lire("subtitles.fontsize") or 42; xbmc.executebuiltin(f"Skin.SetString(tv_st_taille,{min(TAILLES, key=lambda t: abs(t[0] - n))[1]})")
    drapeau("tv_st_fond", lire("subtitles.backgroundtype") in (2, 3)); drapeau("tv_sons", lire("audiooutput.guisoundmode") != 0)
a = sys.argv[1:] or ["etat"]
if a[0] == "texte": mettre("lookandfeel.font", "Default" if lire("lookandfeel.font") == "Grand texte" else "Grand texte")
elif a[0] == "contraste": mettre("lookandfeel.skincolors", "SKINDEFAULT" if lire("lookandfeel.skincolors") == "Contraste" else "Contraste")
elif a[0] == "bascule": mettre(a[1], not lire(a[1]))
elif a[0] == "taille":
    n = lire("subtitles.fontsize") or 42; mettre("subtitles.fontsize", next((t for t, _ in TAILLES if t > n), TAILLES[0][0]))
elif a[0] == "fond": mettre("subtitles.backgroundtype", 0 if lire("subtitles.backgroundtype") in (2, 3) else 3)
elif a[0] == "sons": mettre("audiooutput.guisoundmode", 1 if lire("audiooutput.guisoundmode") == 0 else 0)
etat()
''')
# ---------------------------------------------------------------- 8. partout : interrupteurs, élément en cours lisible, animations réduites
d = lire("Defaults.xml"); a, b = d.index('<default type="radiobutton">'), 0; b = d.index("</default>", a)
d = d[:a] + re.sub(r"<radiowidth\s*/>\s*<radioheight\s*/>", "<radiowidth>77</radiowidth><radioheight>42</radioheight>" + RADIO, d[a:b]) + d[b:]; assert RADIO in d; ecrire("Defaults.xml", d)
n = 0
for f in os.listdir(X):
    if not f.endswith(".xml") or f in ("Includes_TV_Couleurs.xml",): continue
    s0 = s = lire(f)
    def ctl(m):
        v = re.search(r"<textcolor>(\$VAR\[TVTxt_[^\]]+\])</textcolor>", m.group(0)); return re.sub(r"<selectedcolor>[^<]*</selectedcolor>", f"<selectedcolor>{v.group(1)}</selectedcolor>", m.group(0)) if v else m.group(0)
    s = re.sub(r'<control type="(?:label|fadelabel|textbox)"[^>]*>(?:(?!</control>).)*</control>', ctl, s, flags=re.S)
    if s != s0: ecrire(f, s); n += 1
t = lire("Includes_TV.xml"); a = t.index('<include name="tv-ouverture">'); b = t.index("</include>", a); t = t[:a] + t[a:b].replace('reversible="false"', 'reversible="false" condition="!Skin.HasSetting(tv_sans_animation)"') + t[b:]; ecrire("Includes_TV.xml", t)
# Pavé numérique : voile opaque derrière, comme le clavier
ecrire("DialogNumeric.xml", lire("DialogNumeric.xml").replace("<controls>", "<controls>" + img(0, 0, 1920, 1080, "tv/noir.png", "EB000000"), 1))
p = lire("Includes_DialogSelect.xml").replace("$VAR[SelectDialogNumObjects]", ""); k = p.index('<include name="DefaultDialogSelectLayout">') + len('<include name="DefaultDialogSelectLayout">')
ecrire("Includes_DialogSelect.xml", p[:k] + img(0, 0, 1920, 1080, "tv/noir.png", "CC000000") + p[k:])
# Interrupteurs alignés à droite par Kodi partout ailleurs (les anciennes positions étaient prévues pour « Oui / Non »)
for f in os.listdir(X):
    if f.endswith(".xml") and f not in ("SettingsCategory.xml", "Includes.xml", "Custom_TV_Accessibilite.xml"):
        q = lire(f); q2 = re.sub(r"\s*<radioposx>\d+</radioposx>", "", q)
        if q2 != q: ecrire(f, q2)
# ---------------------------------------------------------------- 9. réglages d'une extension : même page que les Paramètres
def pied(i, l, y, h, b): return f'<control type="button" id="{i}"><left>96</left><top>{y}</top><width>432</width><height>{H}</height>{LIGNE}<label>$LOCALIZE[{l}]</label><onup>{h}</onup><ondown>{b}</ondown><onleft>{i}</onleft><onright>5</onright></control>'
TAILLE = f"<width>{W}</width><height>{H}</height>"
ecrire("DialogAddonSettings.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<!-- Généré par parametres.py -->\n<window>\n<defaultcontrol always="true">3</defaultcontrol>\n<controls>\n' + FOND + PANNEAU + entete("systeme", "", 2)
 + '\n<control type="grouplist" id="3"><left>96</left><top>184</top><width>432</width><height>532</height><itemgap>8</itemgap><onup>30</onup><ondown>28</ondown><onleft>3</onleft><onright>5</onright></control>' + pied(28, 186, 764, 3, 29) + pied(29, 222, 840, 28, 30) + pied(30, 409, 916, 29, 3)
 + f'\n<control type="grouplist" id="5"><left>592</left><top>184</top><width>{W}</width><height>684</height><itemgap>8</itemgap><onup>5</onup><ondown>28</ondown><onleft>3</onleft><onright>5</onright><pagecontrol>60</pagecontrol></control>' + defil(60) + aide("", 6)
 + f'\n<control type="button" id="7">{TAILLE}{LIGNE}</control><control type="radiobutton" id="8">{TAILLE}{LIGNE}{inter_xml(W, H)}</control><control type="spincontrolex" id="9">{TAILLE}{LIGNE}{SPIN}<spinwidth>48</spinwidth><spinheight>48</spinheight></control><control type="button" id="10"><width>432</width><height>{H}</height>{CAT}</control>'
 + f'<control type="image" id="11"><width>{W}</width><height>4</height><texture>tv/reglage/vide.png</texture></control><control type="edit" id="12">{TAILLE}{LIGNE}</control><control type="sliderex" id="13">{TAILLE}{LIGNE}{CURS}<sliderwidth>320</sliderwidth><sliderheight>32</sliderheight></control>'
 + f'<control type="label" id="14"><width>{W}</width><height>52</height><font>tv_reg_groupe</font><textcolor>tv_reg_groupe</textcolor><shadowcolor>00000000</shadowcolor><textoffsetx>28</textoffsetx><aligny>center</aligny></control>\n</controls>\n</window>\n')
Image.new("RGBA", (8, 8), (0, 0, 0, 0)).save(M + "/vide.png")
print("paramètres ok ;", n, "fenêtres : élément en cours rendu lisible")
