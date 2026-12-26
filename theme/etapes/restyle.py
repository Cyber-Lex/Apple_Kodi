"""Applique le style Apple Kodi TV à toutes les fenêtres d'AppTV restantes (remplacements centralisés, idempotent).
Usage : python3 restyle.py <dossier du thème>"""
import re, sys, os, glob
R = sys.argv[1]; X = os.path.join(R, "xml")
EXCLUS = {"Home.xml", "Includes_TV.xml", "Includes_TV_Accueil.xml", "Includes_TV_Couleurs.xml", "Font.xml", "DialogSeekBar.xml"}
def tex(t, ancien, nouveau, bord=None):
    """Remplace une texture (toute balise) ; impose la bordure si donnée."""
    def r(m):
        balise, attrs = m.group(1), m.group(2) or ""
        if bord is not None:
            attrs = re.sub(r'\sborder="[^"]*"', "", attrs) + f' border="{bord}"'
        return f"<{balise}{attrs}>{nouveau}</{balise}>"
    return re.sub(r"<(\w+)(\s[^>]*)?>" + re.escape(ancien) + r"</\1>", r, t)
SUBS = [("button-menu-background.png", "tv/verre-dense.png", "48"),
        ("button-default-focus.png", "tv/selection.png", "24"),
        ("separator.png", "tv/separateur.png", None),
        ("progress-background.png", "tv/barre-fond.png", "4"),
        ("progress-bar-focus.png", "tv/barre-plein.png", "4"),
        ("progress-bar.png", "tv/barre-plein.png", "4"),
        ("scrollbar_background.png", "tv/defil-fond.png", "4"),
        ("scrollbar_bar.png", "tv/defil-curseur.png", "4"),
        ("scrollbar_bar_focus.png", "tv/defil-curseur-focus.png", "4"),
        ("busy.png", "tv/anneau.png", None),
        ("progress-marker-focus.png", "tv/curseur.png", None),
        ("key-special-nofocus.png", "tv/touche.png", "24"),
        ("key-special-focus.png", "tv/selection.png", "24"),
        ("key-standard-nofocus.png", "tv/touche.png", "24"),
        ("key-standard-focus.png", "tv/selection.png", "24"),
        ("volume-mute.png", "tv/vol-muet.png", None)]
CONTENEURS = r'<control type="(?:list|panel|wraplist|fixedlist)" id="(\d+)"'
VARIABLES = {}
INCLUDES_TEXTE_SOMBRE = {"CustomHorzFocusitem", "HorzHomeFocusItem"}
def couleur_var(cid, orig):
    nom = "TVTxt_%s_%s" % (cid, re.sub(r"\W", "", orig))
    VARIABLES[nom] = (cid, orig); return "$VAR[%s]" % nom
def blocs(t):
    """Découpe en blocs <include name=...> (ou fichier entier pour une fenêtre)."""
    m = list(re.finditer(r'<include name="[^"]+">.*?\n\t</include>', t, flags=re.S))
    return [(x.start(), x.end()) for x in m] if m else [(0, len(t))]
def focus_sombre(t):
    for a, b in reversed(blocs(t)):
        bloc = t[a:b]
        if "tv/selection.png" not in bloc: continue
        nb = []; pos = 0
        for c in re.finditer(r'(<control type="(?:list|panel|wraplist|fixedlist)" id="(\d+)".*?)(<focusedlayout[^>]*>.*?</focusedlayout>)', bloc, flags=re.S):
            cid = c.group(2); fl = c.group(3)
            def lab(mm):
                ctl = mm.group(0)
                if "TVTxt_" in ctl: return ctl
                ctl = ctl.replace("<focusedcolor>tv_texte_sel</focusedcolor>", "")
                m2 = re.search(r"<textcolor>([^<$]+)</textcolor>", ctl)
                orig = m2.group(1).strip() if m2 else "button-text"
                if m2: return ctl.replace(m2.group(0), "<textcolor>%s</textcolor>" % couleur_var(cid, orig), 1)
                return re.sub(r"(<control type=\"\w+\"[^>]*>)", r"\1<textcolor>%s</textcolor>" % couleur_var(cid, orig).replace("\\","\\\\"), ctl, count=1)
            fl2 = re.sub(r'<control type="(?:label|fadelabel|textbox)"[^>]*>.*?</control>', lab, fl, flags=re.S)
            def img(mm):
                ctl = mm.group(0)
                if "tvatt" in ctl: return ctl
                return ctl.replace("</control>", '\t<animation effect="fade" start="100" end="18" time="150" condition="!Control.HasFocus(%s)">Conditional</animation><!--tvatt-->\n\t\t\t\t\t</control>' % cid, 1)
            fl2 = re.sub(r'<control type="image"[^>]*>(?:(?!</control>).)*tv/selection\.png(?:(?!</control>).)*</control>', img, fl2, flags=re.S)
            nb.append(bloc[pos:c.start(3)]); nb.append(fl2); pos = c.end(3)
        nb.append(bloc[pos:]); bloc = "".join(nb)
        for nom in INCLUDES_TEXTE_SOMBRE:
            if '<include name="%s">' % nom in bloc:
                bloc = re.sub(r'(<control type="label"[^>]*>)(?![^<]*<textcolor>)', r'\1<textcolor>tv_texte_sel</textcolor>', bloc)
        t = t[:a] + bloc + t[b:]
    return t
n = 0
for f in sorted(glob.glob(os.path.join(X, "*.xml"))):
    if os.path.basename(f) in EXCLUS: continue
    t0 = t = open(f, encoding="utf8").read()
    for a, b, bord in SUBS: t = tex(t, a, b, bord)
    t = focus_sombre(t)
    t = re.sub(r"(?<![/\w])(osd-btn-|button-info-)", r"tv/btn/\1", t)
    t = t.replace(">OverlayUnwatched.png<", ">tv/point.png<")
    t = t.replace("<include>zoom-openclose</include>", "<include>tv-ouverture</include>")
    if t != t0: open(f, "w", encoding="utf8").write(t); n += 1
# Commandes par défaut : texte sombre sur la sélection blanche
d = os.path.join(X, "Defaults.xml"); t = open(d, encoding="utf8").read()
for typ in ("button", "togglebutton", "radiobutton", "spincontrolex", "edit", "colorbutton", "selectbutton"):
    t = re.sub(r'(<default type="%s">)(?![^<]*<focusedcolor>)' % typ, r'\1\n\t\t<focusedcolor>tv_texte_sel</focusedcolor>', t)
t = t.replace("<scrolltime>", "<scrolltime tween=\"cubic\" easing=\"out\">") if "<scrolltime>" in t else t
open(d, "w", encoding="utf8").write(t)
# Couleurs : plus aucun accent bleu, gris tvOS
c = os.path.join(R, "colors/Defaults.xml"); t = open(c, encoding="utf8").read()
for nom, val in {"info-text": "A6FFFFFF", "rss-title-text": "A6FFFFFF", "listselected-text": "FFFFFFFF", "disabled-text": "4DFFFFFF",
                 "mask-background": "B3000000", "ScrollBarColor": "FFFFFFFF", "ProgressBarColor": "FFFFFFFF", "CacheBarColor": "66FFFFFF",
                 "keyboard-focus-text": "FF1C1C1E", "LowBgnVisibity": "40FFFFFF", "MedBgnVisibity": "59FFFFFF", "HighBgnVisibity": "73FFFFFF", "keyboard-special-focus-text": "FF1C1C1E"}.items():
    t = re.sub(r'(<color name="%s">)[0-9A-Fa-f]{8}(</color>)' % re.escape(nom), r"\g<1>%s\2" % val, t)
open(c, "w", encoding="utf8").write(t)
# Fond par défaut des fenêtres : dégradé sombre Apple Kodi TV
v = os.path.join(X, "Includes_Variables.xml"); t = open(v, encoding="utf8").read()
t = t.replace("special://skin/extras/wallpaper.jpg", "special://skin/media/tv/fond-defaut.jpg")
open(v, "w", encoding="utf8").write(t)
var = ['<?xml version="1.0" encoding="UTF-8"?>', "<!-- Apple Kodi TV : couleurs de texte des listes (sombre sur la sélection blanche quand la liste a le focus). Généré par restyle.py -->", "<includes>"]
for nom, (cid, orig) in sorted(VARIABLES.items()):
    var.append('\t<variable name="%s"><value condition="Control.HasFocus(%s)">tv_texte_sel</value><value>%s</value></variable>' % (nom, cid, orig))
var.append("</includes>")
open(os.path.join(X, "Includes_TV_Couleurs.xml"), "w", encoding="utf8").write("\n".join(var) + "\n")
inc = os.path.join(X, "Includes.xml"); ti = open(inc, encoding="utf8").read()
if "Includes_TV_Couleurs.xml" not in ti: open(inc, "w", encoding="utf8").write(ti.replace('<include file="Includes_TV.xml" />', '<include file="Includes_TV.xml" />\n\t<include file="Includes_TV_Couleurs.xml" />'))
# Boutons des dialogues : pilule grise au repos
for f, ids in (("DialogConfirm.xml", "10 11 12"), ("Includes_DialogSelect.xml", "5 7 8")):
    pf = os.path.join(X, f); tf = open(pf, encoding="utf8").read()
    for i in ids.split():
        tf = re.sub(r'(<control type="button" id="%s">(?:<!--[^>]*-->)?)(?!<texturenofocus)' % i, r'\1<texturenofocus border="24">tv/selection-repos.png</texturenofocus>', tf)
    open(pf, "w", encoding="utf8").write(tf)
# Écran Paramètres : grande icône à gauche
ps = os.path.join(X, "Settings.xml"); ts = open(ps, encoding="utf8").read()
if "grand-reglages" not in ts:
    ts = re.sub(r"(<include>backgroundsimple</include>)" if "<include>backgroundsimple</include>" in ts else r"(<controls>)", r'\1\n\t\t<control type="image"><left>300</left><top>310</top><width>420</width><height>420</height><texture>tv/grand-reglages.png</texture><visible>Window.IsActive(settings)</visible></control>', ts, count=1)
    open(ps, "w", encoding="utf8").write(ts)
pi_ = os.path.join(X, "Includes.xml"); ti_ = open(pi_, encoding="utf8").read()
ti_ = ti_.replace("<textcolor>disabled-text</textcolor>\n\t\t<focusedcolor>button-text</focusedcolor>", "<textcolor>tv_texte2</textcolor>\n\t\t<focusedcolor>tv_texte_sel</focusedcolor>")
open(pi_, "w", encoding="utf8").write(ti_)
k = os.path.join(X, "DialogKeyboard.xml"); tk = open(k, encoding="utf8").read()
if "tvvoile" not in tk:
    tk = tk.replace("<controls>", '<controls>\n\t\t<control type="image"><!--tvvoile--><left>0</left><top>0</top><width>1920</width><height>1080</height><texture colordiffuse="EB000000">tv/noir.png</texture></control>', 1)
    open(k, "w", encoding="utf8").write(tk)
print("restyle :", n, "fichiers modifiés,", len(VARIABLES), "couleurs de liste")
