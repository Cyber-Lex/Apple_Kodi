"""Génère l'accueil Apple Kodi TV (Includes_TV_Accueil.xml + Home.xml) à partir des items d'origine d'AppTV,
en gardant leurs actions et conditions à l'identique (seuls l'ordre et l'icône changent)."""
import re, sys, os
R = sys.argv[1]; X = os.path.join(R, "xml")
src = open(os.path.join(sys.argv[2], "xml/Includes_IconHome.xml"), encoding="utf8").read()
i = src.index('id="9000"'); c = src[src.index("<content>", i)+9:src.index("</content>", i)]
items = re.findall(r"(<item>(?:<!--\s*(.*?)\s*-->)?.*?</item>)", c, flags=re.S)
def lab(b): m = re.search(r"<label>(.*?)</label>", b); return m.group(1) if m else ""
par = {}
for b, com in items:
    k = com or lab(b); par.setdefault(k, b)
ICONES = {"Videos":"app-videos","Favourites":"app-favoris","Search":"app-recherche","Music":"app-musique",
          "Addons menu":"app-addons","System menu":"app-reglages","Quit":"app-extinction"}
FONDS = {"Videos":"videos","Favourites":"favoris","Search":"neutre","Music":"musique","Addons menu":"addons","System menu":"neutre","Quit":"neutre"}
DEMO = os.environ.get("TV_SOURCE")                       # TV_SOURCE : contenu de démonstration (VM)
MAJ = "&amp;maj=$INFO[Window(Home).Property(applekodi.maj)]"      # change après une lecture ou une connexion : la rangée est relue
def rangee(nom, demo): return DEMO + demo if DEMO else f"plugin://script.applekodi/?rangee={nom}{MAJ}"
def prop(b, n, v): return b.replace("</item>", f"\t<property name=\"{n}\">{v}</property>\n\t\t\t\t</item>")
def icone(b, n): return re.sub(r"<thumb>.*?</thumb>", f"<thumb>special://skin/media/tv/{n}.png</thumb>", b, count=1)
ordre = ["$INFO[Skin.String(CustomMovies.1.Label)]","$INFO[Skin.String(CustomMovies.2.Label)]","Videos","Favourites","Search","Music","Addons menu","System menu","Quit"]
sortie = []
for k in ordre:
    b = par[k]
    if k in ICONES: b = prop(icone(b, ICONES[k]), "tvfond", f"tv/fond-{FONDS[k]}.jpg")
    if "CustomMovies.1" in k or "CustomMovies.2" in k:
        n = k[k.index("CustomMovies"):k.index("CustomMovies")+14]
        b = b.replace("</item>", f"\t<property name=\"tvchemin\">$INFO[Skin.String({n}.Path)]</property>\n\t\t\t\t</item>")
        b = re.sub(r"<thumb>.*?</thumb>", f"<thumb>$VAR[TVTuile{n[-1]}]</thumb>", b, count=1)
    sortie.append(b)
for b, com in items:
    k = com or lab(b)
    if k not in ordre and par.get(k) is b: sortie.append(b)
CONTENU = "\n\t\t\t\t".join(s.replace("\n\t\t\t\t", "\n\t\t\t\t\t") for s in sortie)

def vitrine():
    L = {9100: "Container(9100).ListItem", 9120: "Container(9120).ListItem", 9110: "Container(9110).ListItem"}
    P = "Container(9110).ListItemAbsolute(0)"
    def var(nom, f, tete=(), fin=()):
        v = [*tete]
        for i, x in L.items(): v += [(f"Control.HasFocus({i})" + (" + " + c if c else ""), val) for c, val in f(x, i)]
        v += [("$EXP[TVAppApplekodi]" + (" + " + c if c else ""), val) for c, val in f(P, 0)] + [*fin]
        return f'\t<variable name="{nom}">\n' + "".join(f'\t\t<value condition="{c}">{val}</value>\n' if c else f"\t\t<value>{val}</value>\n" for c, val in v) + "\t</variable>\n"
    def infos(x, i):
        film = f"$INFO[{x}.Year]$INFO[{x}.Genre,  ·  ,]$INFO[{x}.Duration(mins),  ·  , min]$INFO[{x}.Rating,  ·  ★ ,]"
        if i == 9120: return [("", f"$INFO[{x}.Season,Saison ,]$INFO[{x}.Episode,  ·  Épisode ,]$INFO[{x}.Title,  ·  ,]")]
        return [("", film)]
    return (var("TVVitrine", lambda x, i: ([(f"!String.IsEmpty({x}.Art(tvshow.fanart))", f"$INFO[{x}.Art(tvshow.fanart)]")] if i == 9120 else []) + [(f"!String.IsEmpty({x}.Art(fanart))", f"$INFO[{x}.Art(fanart)]")],
                fin=[("$EXP[TVAppYoutube]", "tv/fond-youtube.jpg"), ("$EXP[TVAppApplekodi]", "tv/fond-applekodi.jpg"),
                     ("!String.IsEmpty(Container(9000).ListItem.Property(tvfond))", "$INFO[Container(9000).ListItem.Property(tvfond)]"), ("", "tv/fond-defaut.jpg")])
          + var("TVVitrineLogo", lambda x, i: ([(f"!String.IsEmpty({x}.Art(tvshow.clearlogo))", f"$INFO[{x}.Art(tvshow.clearlogo)]")] if i == 9120 else []) + [("", f"$INFO[{x}.Art(clearlogo)]")])
          + var("TVVitrineTitre", lambda x, i: [(f"!String.IsEmpty({x}.TVShowTitle)", f"$INFO[{x}.TVShowTitle]")]*(i == 9120) + [("", f"$INFO[{x}.Label]")])
          + var("TVVitrineSousTitre", infos)
          + var("TVVitrineResume", lambda x, i: [("", f"$INFO[{x}.Plot]")]))
VITRINE = vitrine()

ACCUEIL = f'''<?xml version="1.0" encoding="UTF-8"?>
<!-- Apple Kodi TV : accueil (vitrine plein écran, dock d'apps en verre, rangées Jellyfin). Généré par gen_accueil.py -->
<includes>
	<expression name="TVSurDock">Control.HasFocus(9000) + Container(9000).Row(0)</expression>
	<expression name="TVSurRangee">Control.HasFocus(9100) | Control.HasFocus(9120) | Control.HasFocus(9110)</expression>
	<expression name="TVAppApplekodi">String.Contains(Container(9000).ListItem.Property(tvchemin),script.applekodi) + !String.Contains(Container(9000).ListItem.Property(tvchemin),youtube)</expression>
	<expression name="TVAppYoutube">String.Contains(Container(9000).ListItem.Property(tvchemin),youtube)</expression>
	<!-- Tuile Apple Kodi TV redessinée ; toute autre app personnalisée garde son image -->
	<variable name="TVTuile1">
		<value condition="String.IsEqual(Skin.String(CustomMovies.1.Path),RunScript(script.applekodi))">special://skin/media/tv/app-applekodi.png</value>
		<value>$INFO[Skin.String(CustomMovies.1.Icon)]</value>
	</variable>
	<variable name="TVTuile2">
		<value condition="String.IsEqual(Skin.String(CustomMovies.2.Path),RunScript(script.applekodi))">special://skin/media/tv/app-applekodi.png</value>
		<value>$INFO[Skin.String(CustomMovies.2.Icon)]</value>
	</variable>
{VITRINE}

	<include name="TVHome">
		<!-- Fond : image plein écran + un seul voile à la fois -->
		<control type="group">
			<include>overlayed-windowfade</include>
			<control type="image">
				<left>0</left><top>0</top><width>1920</width><height>1080</height>
				<texture background="true" fallback="tv/fond-defaut.jpg">$VAR[TVVitrine]</texture>
				<aspectratio>scale</aspectratio>
				<fadetime>500</fadetime>
			</control>
			<control type="image">
				<left>0</left><top>0</top><width>1920</width><height>1080</height>
				<texture>tv/voile-dock.png</texture>
				<visible>$EXP[TVSurDock] + $EXP[TVAppApplekodi]</visible>
				<animation effect="fade" time="300">VisibleChange</animation>
			</control>
			<control type="image">
				<left>0</left><top>0</top><width>1920</width><height>1080</height>
				<texture>tv/voile-rangees.png</texture>
				<visible>$EXP[TVSurRangee]</visible>
				<animation effect="fade" time="300">VisibleChange</animation>
			</control>
			<control type="image">
				<left>0</left><top>0</top><width>1920</width><height>1080</height>
				<texture colordiffuse="tv_voile_leger">tv/noir.png</texture>
				<visible>!$EXP[TVSurDock] + !$EXP[TVSurRangee]</visible>
				<animation effect="fade" time="300">VisibleChange</animation>
			</control>
		</control>
		<!-- Vitrine : logo ou titre, infos, résumé -->
		<control type="group">
			<left>tv_marge_x</left><top>112</top>
			<visible>[$EXP[TVSurDock] + $EXP[TVAppApplekodi]] | $EXP[TVSurRangee]</visible>
			<animation effect="fade" time="300">VisibleChange</animation>
			<control type="image" id="9031">
				<left>0</left><top>0</top><width>640</width><height>208</height>
				<aspectratio aligny="bottom" align="left">keep</aspectratio>
				<fadetime>300</fadetime>
				<texture background="true">$VAR[TVVitrineLogo]</texture>
			</control>
			<control type="textbox">
				<left>0</left><top>0</top><width>1100</width><height>208</height>
				<aligny>bottom</aligny><font>tv_vitrine</font><textcolor>tv_texte</textcolor><shadowcolor>80000000</shadowcolor>
				<label>$VAR[TVVitrineTitre]</label>
				<visible>String.IsEmpty(Control.GetLabel(9031))</visible>
			</control>
			<control type="label">
				<left>0</left><top>232</top><width>1000</width><height>40</height>
				<aligny>center</aligny>
				<font>tv_second_fort</font><textcolor>tv_texte</textcolor><shadowcolor>80000000</shadowcolor>
				<label>$VAR[TVVitrineSousTitre]</label>
			</control>
			<control type="textbox">
				<left>0</left><top>284</top><width>840</width><height>88</height>
				<font>tv_second</font><textcolor>tv_texte_doux</textcolor><shadowcolor>80000000</shadowcolor>
				<label>$VAR[TVVitrineResume]</label>
			</control>
		</control>
		<include>tv-heure</include>
		<!-- Contenu qui remonte quand on descend (dock → apps → rangées) -->
		<control type="group">
			<animation effect="slide" end="0,-576" time="320" tween="cubic" easing="out" condition="!$EXP[TVSurDock]">Conditional</animation>
			<animation effect="slide" end="0,-104" time="320" tween="cubic" easing="out" condition="$EXP[TVSurRangee]">Conditional</animation>
			<animation effect="slide" end="0,-376" time="320" tween="cubic" easing="out" condition="Control.IsVisible(91001) + [Control.HasFocus(9120) | Control.HasFocus(9110)]">Conditional</animation>
			<animation effect="slide" end="0,-376" time="320" tween="cubic" easing="out" condition="Control.IsVisible(91201) + Control.HasFocus(9110)">Conditional</animation>
			<!-- Dock en verre -->
			<control type="group">
			<animation effect="fade" start="100" end="0" time="200" condition="$EXP[TVSurRangee]">Conditional</animation>
			<include content="tv-verre"><param name="gauche" value="96"/><param name="haut" value="684"/><param name="largeur" value="1728"/><param name="hauteur" value="264"/><param name="texture" value="tv/verre-dock.png"/></include>
			<control type="panel" id="9000">
				<left>96</left><top>676</top><width>1728</width><height>640</height>
				<onleft>6100</onleft>
				<ondown>9100</ondown>
				<orientation>vertical</orientation>
				<scrolltime tween="cubic" easing="out">250</scrolltime>
				<itemlayout width="336" height="288">
						<control type="image">
							<left>40</left><top>40</top><width>304</width><height>171</height>
							<aspectratio>scale</aspectratio>
							<texture diffuse="tv/masque-304x171.png">$INFO[ListItem.Art(thumb)]</texture>
						</control>
						<control type="image">
							<left>40</left><top>40</top><width>304</width><height>171</height>
							<texture>tv/lisere-304x171.png</texture>
						</control>
				</itemlayout>
				<focusedlayout width="336" height="288">
					<control type="group">
						<include content="tv-focus-zoom"><param name="centre" value="192,125"/><param name="taux" value="110"/></include>
						<include content="tv-ombre-focus"><param name="gauche" value="-48"/><param name="haut" value="-48"/><param name="largeur" value="480"/><param name="hauteur" value="347"/></include>
						<control type="image">
							<left>40</left><top>40</top><width>304</width><height>171</height>
							<aspectratio>scale</aspectratio>
							<texture diffuse="tv/masque-304x171.png">$INFO[ListItem.Art(thumb)]</texture>
						</control>
						<control type="image">
							<left>40</left><top>40</top><width>304</width><height>171</height>
							<texture>tv/lisere-304x171.png</texture>
						</control>
						<control type="image">
							<left>40</left><top>40</top><width>304</width><height>171</height>
							<texture>tv/eclat-304x171.png</texture>
							<include>tv-focus-fondu</include>
						</control>
					</control>
					<control type="label">
						<left>24</left><top>226</top><width>336</width><height>36</height>
						<align>center</align><aligny>center</aligny>
						<font>tv_libelle_fort</font><textcolor>tv_texte</textcolor><shadowcolor>66000000</shadowcolor>
						<label>$INFO[ListItem.Label]</label>
						<include>tv-focus-fondu</include>
					</control>
				</focusedlayout>
				<content>
				{CONTENU}
				</content>
			</control>
			</control>
			<!-- Rangées Jellyfin (lues via JellyCon, sans le modifier) -->
			<control type="grouplist" id="9010">
				<left>0</left><top>1280</top><width>1920</width><height>1200</height>
				<orientation>vertical</orientation>
				<itemgap>16</itemgap>
				<onup>9000</onup>
				<include content="tv-rangee"><param name="id" value="9100"/><param name="haut" value="9000"/><param name="bas" value="9120"/><param name="cacher" value="Control.HasFocus(9120) | Control.HasFocus(9110)"/><param name="titre" value="À reprendre"/><param name="progression" value="true"/><param name="contenu" value="{rangee('reprendre','inprogress_movies')}"/></include>
				<include content="tv-rangee"><param name="id" value="9120"/><param name="haut" value="9100"/><param name="bas" value="9110"/><param name="cacher" value="Control.HasFocus(9110)"/><param name="titre" value="Prochains épisodes"/><param name="contenu" value="{rangee('suite','nextup_episodes')}"/></include>
				<include content="tv-rangee"><param name="id" value="9110"/><param name="haut" value="9120"/><param name="titre" value="Ajouts récents"/><param name="contenu" value="{rangee('ajouts','recent_all')}"/></include>
			</control>
		</control>
	</include>
</includes>
'''
open(os.path.join(X, "Includes_TV_Accueil.xml"), "w", encoding="utf8").write(ACCUEIL)

h = open(os.path.join(sys.argv[2], "xml/Home.xml"), encoding="utf8").read()
debut = h.index("<controls>")+len("<controls>"); fin = h.index("<control type=\"group\"><!-- Screen Settings Menu -->")
h = h[:debut] + "\n\t\t<include>TVHome</include>\n\t\t" + h[fin:]
h = h.replace("<include>zoom-openclose</include>", "<include>tv-ouverture</include>")
open(os.path.join(X, "Home.xml"), "w", encoding="utf8").write(h)
inc = os.path.join(X, "Includes.xml"); t = open(inc, encoding="utf8").read()
if "Includes_TV_Accueil.xml" not in t: t = t.replace('<include file="Includes_TV.xml" />', '<include file="Includes_TV.xml" />\n\t<include file="Includes_TV_Accueil.xml" />')
open(inc, "w", encoding="utf8").write(t)
print("accueil ok", len(sortie), "items")
