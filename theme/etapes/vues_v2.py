"""Vues vidéo v2 : grille d'affiches (52) et mur + fiche (58) façon tvOS. Remplace les gabarits d'éléments, garde navigation et identifiants.
Usage : python3 vues_v2.py <dossier du thème>  (après restyle.py)"""
import re, sys
D = sys.argv[1] + "/xml/"
AFF = "$EXP[isContentSets] | $EXP[isContentMovies] | $EXP[isContentTvshows] | $EXP[isContentSeasons]"
def lire(f): return open(D+f, encoding="utf8").read()
def ecrire(f, s): open(D+f, "w", encoding="utf8").write(s)
def img(x, y, w, h, tex, extra="", attrs=""):
    return f'<control type="image"><left>{x}</left><top>{y}</top><width>{w}</width><height>{h}</height><texture{attrs}>{tex}</texture>{extra}</control>'
def element(x, y, w, h, aspect):
    t = f"{w}x{h}"
    return "\n\t\t\t\t".join([
        img(x, y, w, h, "$VAR[IconPoster]", f"<aspectratio>{aspect}</aspectratio><fadetime>150</fadetime>", f' diffuse="tv/masque-{t}.png" background="true"'),
        img(x, y, w, h, f"tv/lisere-{t}.png"),
        img(x+w-46, y+10, 36, 36, "$VAR[TVEtatVu]"),
        f'<control type="progress"><left>{x+16}</left><top>{y+h-22}</top><width>{w-32}</width><height>6</height><texturebg border="3">tv/barre-fond.png</texturebg><midtexture border="3">tv/barre-plein.png</midtexture><info>ListItem.PercentPlayed</info><visible>ListItem.IsResumable + Integer.IsGreater(ListItem.PercentPlayed,0)</visible></control>'])
def gabarits(lp, hp, x, y, w, h, cond, aspect="scale", titre=True, taux=108):
    c = f' condition="{cond}"'; e = element(x, y, w, h, aspect)
    lab = f'<control type="label"><left>{x-24}</left><top>{y+h+22}</top><width>{w+48}</width><height>36</height><align>center</align><aligny>center</aligny><font>tv_second_fort</font><textcolor>tv_texte</textcolor><shadowcolor>80000000</shadowcolor><label>$INFO[ListItem.Label]</label><scroll>true</scroll><include>tv-focus-fondu</include></control>' if titre else ""
    return f'''<itemlayout height="{hp}" width="{lp}"{c}>
				{e}
			</itemlayout>
			<focusedlayout height="{hp}" width="{lp}"{c}>
				<control type="group">
					<include content="tv-focus-zoom"><param name="centre" value="{x+w//2},{y+h//2}"/><param name="taux" value="{taux}"/></include>
					<include content="tv-ombre-focus"><param name="gauche" value="{x-88}"/><param name="haut" value="{y-88}"/><param name="largeur" value="{w+176}"/><param name="hauteur" value="{h+176}"/></include>
					{e}
					<control type="image"><left>{x}</left><top>{y}</top><width>{w}</width><height>{h}</height><texture>tv/eclat-{w}x{h}.png</texture><include>tv-focus-fondu</include></control>
				</control>
				{lab}
			</focusedlayout>
			'''
def panneau(f, cid, boite, corps):
    s = lire(f); a = s.index(f'<control type="panel" id="{cid}">'); b = s.index("<itemlayout", a); c = s.rindex("</focusedlayout>", a, s.index("</control>\n\t\t<", s.index("<focusedlayout", b)) if cid == 52 else s.index('<control type="group">\n\t\t\t<visible>Control.IsVisible(58)', a)) + len("</focusedlayout>")
    tete = s[a:b]
    for k, v in boite.items(): tete = re.sub(rf"<{k}>[^<]*</{k}>", f"<{k}>{v}</{k}>", tete, count=1)
    tete = tete.replace("<pagecontrol>", '<scrolltime tween="cubic" easing="out">280</scrolltime>\n\t\t\t<pagecontrol>', 1)
    ecrire(f, s[:a] + tete + corps + s[c:])
# 52 : 6 affiches par ligne, titre sous l'affiche sélectionnée ; le reste (dossiers, genres...) en vignettes carrées
panneau("View-52Icon.xml", 52, {"left": 56, "width": 1780},
        gabarits(296, 440, 40, 24, 232, 348, AFF) + gabarits(296, 320, 40, 24, 232, 232, f"![{AFF}]", "keep"))
# 58 : fiche à gauche, 4 affiches par ligne à droite
panneau("View-58Wall.xml", 58, {"left": 812, "top": 150, "width": 1000, "height": 930},
        gabarits(244, 344, 32, 24, 196, 294, AFF, titre=False) + gabarits(244, 244, 32, 24, 196, 196, f"![{AFF}]", "keep", titre=False))
s = lire("View-58Wall.xml"); i = s.index("<visible>Control.IsVisible(58)</visible>")
t = s[i:]
t = t.replace("<left>36</left>", "<left>96</left>").replace("<width>740</width>", "<width>640</width>").replace("<width>750</width>", "<width>640</width>")
t = t.replace('<left>362</left>\n\t\t\t\t\t<top>371</top>', '<left>422</left>\n\t\t\t\t\t<top>371</top>').replace("<width>377</width>", "<width>560</width>")
t = t.replace("<font>apptv18</font>", "<font>tv_second_fort</font><textcolor>tv_texte</textcolor>").replace("<font>apptv22</font>", "<font>tv_second_fort</font><textcolor>tv_texte_doux</textcolor>").replace("<font>apptv20</font>\n\t\t\t\t\t<label>$VAR[VideoPlot]", "<font>tv_second</font><textcolor>tv_texte_doux</textcolor>\n\t\t\t\t\t<label>$VAR[VideoPlot]")
t = t.replace("<font>apptv30</font>", "<font>tv_ecran</font>")
ecrire("View-58Wall.xml", s[:i] + t)
# Durées lisibles en français, repère « vu » discret
v = lire("Includes_Variables.xml")
v = re.sub(r'<variable name="ListitemDuration">.*?</variable>', '''<variable name="ListitemDuration">
		<value condition="Integer.IsLess(ListItem.Duration(mins),60) + Integer.IsGreater(ListItem.Duration(mins),0)">$INFO[ListItem.Duration(mins),, min]</value>
		<value condition="Integer.IsGreater(ListItem.Duration(mins),59)">$INFO[ListItem.Duration(h),, h ]$INFO[ListItem.Duration(mm)]</value>
	</variable>
	<variable name="TVEtatVu">
		<value condition="Integer.IsGreater(ListItem.PlayCount,0) + !ListItem.IsResumable + !ListItem.IsParentFolder">tv/vu.png</value>
	</variable>''', v, count=1, flags=re.S)
ecrire("Includes_Variables.xml", v)
print("vues v2 ok")
