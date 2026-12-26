# Génère les écrans de script.applekodi.youtube (1920x1080)
import sys; OUT=sys.argv[1]
P=lambda n:f"$INFO[Window.Property({n})]"
def img(x,y,w,h,t,col=None,vis=None,extra="",diff=None,border=None):
    at=(f' diffuse="{diff}"' if diff else "")+(f' border="{border}"' if border else "")
    return (f'<control type="image"><left>{x}</left><top>{y}</top><width>{w}</width><height>{h}</height><texture{at}>{t}</texture>'
            +(f'<colordiffuse>{col}</colordiffuse>' if col else "")+(f'<visible>{vis}</visible>' if vis else "")+extra+'</control>')
def lab(x,y,w,h,t,font,col="FFFFFFFF",al="left",vis=None,extra="",ay="center"):
    return (f'<control type="label"><left>{x}</left><top>{y}</top><width>{w}</width><height>{h}</height><font>{font}</font><textcolor>{col}</textcolor>'
            f'<align>{al}</align><aligny>{ay}</aligny><label>{t}</label>'+(f'<visible>{vis}</visible>' if vis else "")+extra+'</control>')
FOND="FF0F0F0F"
# ================= accueil =================
A=[]; a=A.append
a(f'<?xml version="1.0" encoding="UTF-8"?>\n<window><defaultcontrol always="true">300</defaultcontrol><backgroundcolor>{FOND}</backgroundcolor><controls>')
a(img(0,0,1920,1080,"blanc.png",FOND))
RF="Control.HasFocus(300)"
# --- contenu (dessiné d'abord : le menu ouvert passe par-dessus, comme sur l'app YouTube TV) ---
X0=136
a(lab(X0+14,30,1300,56,"[B]"+P("titre")+"[/B]","vf_marque",vis="!"+RF))
a(img(1836,40,40,40,"attente.png",vis="!String.IsEmpty(Window.Property(charge))",extra='<animation effect="rotate" end="-360" center="auto" time="1000" loop="true" condition="true">Conditional</animation>'))
CW,CH_=436,380; TW,TH=416,234
def carte(foc):
    s=[]
    CH="String.IsEqual(ListItem.Property(type),chaine)"
    s.append(img(10,10,TW,TH,"rond12.png","1FFFFFFF",border=12,vis="!"+CH))
    s.append(img(10,10,TW,TH,"$INFO[ListItem.Art(thumb)]",diff="masque_large.png",vis="!"+CH,extra='<aspectratio>scale</aspectratio><fadetime>150</fadetime>'))
    s.append(img(118,15,200,200,"masque_rond.png","1FFFFFFF",vis=CH))
    s.append(img(118,15,200,200,"$INFO[ListItem.Art(thumb)]",diff="masque_rond.png",vis=CH,extra='<aspectratio>scale</aspectratio><fadetime>150</fadetime>'))
    if foc:
        s.append(img(3,3,TW+14,TH+14,"cadre_large.png","FFFFFFFF",vis="Control.HasFocus($PARAM[ID]) + !"+CH))
        s.append(img(109,6,218,218,"anneau_rond.png","FFFFFFFF",vis="Control.HasFocus($PARAM[ID]) + "+CH))
    larg={"4":62,"5":70,"6":80,"7":92,"8":102,"L":118}
    for k,w in larg.items():
        v=f"String.IsEqual(ListItem.Property(dl),{k})"
        s.append(img(TW+2-w,TH-24,w,30,"rond6.png","FFCC0000" if k=="L" else "D9000000",vis=v,border=6))
        s.append(lab(TW+2-w,TH-24,w,30,"$INFO[ListItem.Property(duree)]","vf_badge",al="center",vis=v))
    for k in range(1,11):
        s.append(img(10,TH+6,TW,4,"blanc.png","66FFFFFF",vis=f"String.IsEqual(ListItem.Property(prog),{k})"))
        s.append(img(10,TH+6,round(TW/10*k),4,"blanc.png","FFFF0000",vis=f"String.IsEqual(ListItem.Property(prog),{k})"))
    tc="FFFFFFFF" if foc else "E6FFFFFF"
    s.append(f'<control type="textbox"><left>10</left><top>{TH+22}</top><width>{TW}</width><height>46</height><font>vf_carte</font><textcolor>{tc}</textcolor><align>left</align><aligny>top</aligny><autoscroll>false</autoscroll><label>$INFO[ListItem.Label]</label></control>')
    s.append(lab(10,TH+80,TW,26,"$INFO[ListItem.Property(chaine)]","vf_texte","FFAAAAAA"))
    s.append(lab(10,TH+104,TW,26,"$INFO[ListItem.Property(meta)]","vf_texte","FFAAAAAA"))
    return "".join(s)
ACC="String.IsEqual(Window.Property(page),accueil)"
a(f'<control type="panel" id="500"><left>{X0}</left><top>100</top><width>{CW*4}</width><height>980</height><orientation>vertical</orientation><scrolltime tween="cubic" easing="out">220</scrolltime><onleft>300</onleft>'
  f'<visible>!{ACC}</visible><itemlayout width="{CW}" height="{CH_}">{carte(False)}</itemlayout><focusedlayout width="{CW}" height="{CH_}">{carte(True).replace("$PARAM[ID]","500")}</focusedlayout></control>')
a(f'<control type="grouplist" id="600"><left>{X0}</left><top>96</top><width>{1920-X0}</width><height>984</height><orientation>vertical</orientation><itemgap>8</itemgap><scrolltime tween="cubic" easing="out">260</scrolltime><usecontrolcoords>true</usecontrolcoords><visible>{ACC}</visible>')
for i in (601,602,603,604,605):
    a(f'<control type="group"><width>{1920-X0}</width><height>{CH_+52}</height><visible>Integer.IsGreater(Container({i}).NumItems,0)</visible>')
    a(lab(14,0,900,46,"[B]"+P(f"rang{i}")+"[/B]","vf_rang"))
    a(f'<control type="list" id="{i}"><left>0</left><top>50</top><width>{1920-X0}</width><height>{CH_}</height><orientation>horizontal</orientation><scrolltime tween="cubic" easing="out">220</scrolltime><onleft>300</onleft>'
      f'<itemlayout width="{CW}" height="{CH_}">{carte(False)}</itemlayout><focusedlayout width="{CW}" height="{CH_}">{carte(True).replace("$PARAM[ID]",str(i))}</focusedlayout></control>')
    a('</control>')
a('</control>')
a(lab(X0,420,1920-X0-40,60,P("message"),"vf_resume","FFAAAAAA","center",vis="!String.IsEmpty(Window.Property(vide))"))
# --- menu de gauche : replié en icônes, ouvert (avec libellés) quand il a le focus ---
a(img(0,0,110,1080,"blanc.png",FOND,vis="!"+RF))
a(img(0,0,360,1080,"blanc.png","FF161616",vis=RF,extra='<animation effect="fade" start="0" end="100" time="120">Visible</animation>'))
a(img(32,44,46,32,"logo.png")); a(lab(88,40,200,40,"[B]YouTube[/B]","vf_marque",vis=RF))
def rail_item(foc):
    s=[]
    sel="String.IsEqual(ListItem.Property(cle),Window.Property(page))"
    if foc:
        s.append(img(0,4,316,56,"rond12.png","FFFFFFFF",vis=RF,border=12))
        s.append(img(18,16,32,32,"$INFO[ListItem.Icon]","FF0F0F0F",vis=RF))
        s.append(lab(66,4,244,56,"$INFO[ListItem.Label]","vf_nav","FF0F0F0F",vis=RF))
    vis_rep="!"+RF if foc else "true"
    s.append(img(0,4,68,56,"rond12.png","26FFFFFF",border=12,vis=sel+" + !"+RF))
    s.append(img(0,4,316,56,"rond12.png","1AFFFFFF",border=12,vis=sel+" + "+RF+(" + false" if foc else "")))
    s.append(img(18,16,32,32,"$INFO[ListItem.Icon]","FFFFFFFF",vis=sel+" + "+vis_rep))
    s.append(img(18,16,32,32,"$INFO[ListItem.Icon]","99FFFFFF",vis="!"+sel+" + "+vis_rep))
    s.append(lab(66,4,244,56,"$INFO[ListItem.Label]","vf_nav","E6FFFFFF",vis=RF+(" + false" if foc else "")))
    return "".join(s)
a('<control type="list" id="300"><left>22</left><top>104</top><width>316</width><height>960</height><orientation>vertical</orientation><scrolltime tween="cubic" easing="out">160</scrolltime>'
  f'<itemlayout width="316" height="64">{rail_item(False)}</itemlayout><focusedlayout width="316" height="64">{rail_item(True)}</focusedlayout></control>')
a('</controls></window>')
open(f"{OUT}/script-vfyt-accueil.xml","w").write("".join(A))
# ================= connexion =================
C=[]; c=C.append
c(f'<?xml version="1.0" encoding="UTF-8"?>\n<window><defaultcontrol always="true">10</defaultcontrol><backgroundcolor>{FOND}</backgroundcolor><controls>')
c(img(0,0,1920,1080,"blanc.png",FOND)); c(img(44,42,46,32,"logo.png")); c(lab(100,38,300,40,"[B]YouTube[/B]","vf_marque"))
c('<control type="button" id="10"><left>0</left><top>0</top><width>1</width><height>1</height><texturefocus>-</texturefocus><texturenofocus>-</texturenofocus><label></label></control>')
c(lab(0,130,1920,80,"[B]Connecte-toi à YouTube[/B]","vf_heros",al="center"))
c(lab(0,215,1920,36,P("etape")+" · "+P("quoi"),"vf_nav","FFFF4E45",al="center"))
c(img(300,300,460,460,"rond12.png","FFFFFFFF",border=12))
c(img(320,320,420,420,P("qr"),vis="!String.IsEmpty(Window.Property(qr))",extra="<aspectratio>keep</aspectratio>"))
c(img(500,500,60,60,"attente.png","FF0F0F0F",vis="String.IsEmpty(Window.Property(qr))",extra='<animation effect="rotate" end="-360" center="auto" time="1000" loop="true" condition="true">Conditional</animation>'))
X=840
c(lab(X,310,980,40,"1.  Scanne ce QR code avec l'appareil photo de ton iPhone","vf_resume"))
c(lab(X,352,980,36,"     ou ouvre  [B]"+P("adresse")+"[/B]  sur ton téléphone","vf_resume","FFAAAAAA"))
c(lab(X,420,980,40,"2.  Vérifie que ce code s'affiche (ou saisis-le) :","vf_resume"))
c(img(X+40,470,560,110,"rond12.png","1FFFFFFF",border=12))
c(lab(X+40,470,560,110,"[B]"+P("code")+"[/B]","vf_heros",al="center"))
c(lab(X,610,980,40,"3.  Choisis ton compte et ta chaîne, puis touche « Autoriser »","vf_resume"))
c(lab(X,720,980,40,P("statut"),"vf_meta","FFDDDDDD"))
c(lab(0,960,1920,40,"Retour pour annuler","vf_texte","80FFFFFF","center"))
c('</controls></window>')
open(f"{OUT}/script-vfyt-connexion.xml","w").write("".join(C))
# ================= lecteur (surcouche du lecteur natif), disposition SmartTube =================
L=[]; l=L.append
MODE="!String.IsEmpty(Window.Property(mode))"; TOUT="String.IsEqual(Window.Property(mode),tout)"; PAUSE="String.IsEqual(Window.Property(pause),1)"; SUG="Control.HasFocus(60)"
on=lambda k,v:f'<on{k}>{v}</on{k}>'
def fondu(a=140,b=200): return f'<animation effect="fade" start="0" end="100" time="{a}">Visible</animation><animation effect="fade" start="100" end="0" time="{b}">Hidden</animation>'
l('<?xml version="1.0" encoding="UTF-8"?>\n<window type="dialog"><defaultcontrol always="true">1</defaultcontrol><controls>')
l('<control type="button" id="1"><left>0</left><top>0</top><width>1920</width><height>1080</height><label></label><texturefocus>-</texturefocus><texturenofocus>-</texturenofocus></control>')
l('<control type="button" id="2"><left>0</left><top>0</top><width>1920</width><height>1080</height><label></label><visible>!String.IsEqual(Window.Property(mode),tout)</visible><texturefocus>-</texturefocus><texturenofocus>-</texturenofocus></control>')
FL="!String.IsEmpty(Window.Property(flash))"
fl=img(880,460,160,160,"disque.png","8C000000")
for n,ic in (("pause","ic_pause"),("lecture","ic_lecture"),("avance","ic_flash_avance"),("recul","ic_flash_recul")):
    fl+=img(912,492,96,96,ic+".png",vis=f"String.IsEqual(Window.Property(flash),{n})")
l(f'<control type="group"><visible>{FL}</visible><animation effect="zoom" start="85" end="100" center="960,540" time="160" tween="cubic" easing="out">Visible</animation><animation effect="fade" start="100" end="0" time="220">Hidden</animation>{fl}</control>')
AV="!String.IsEmpty(Window.Property(avis))"
l(f'<control type="group"><left>1320</left><top>60</top><visible>{AV}</visible>{fondu()}'+img(0,0,520,72,"rond12.png","E61C1C1E",border=12)+lab(24,0,472,72,P("avis"),"vf_meta",al="center")+'</control>')
g=img(0,460,1920,620,"voile_lecteur.png","FF000000")
g+=lab(96,600,1500,40,"Appuie encore sur Retour pour quitter la vidéo","vf_meta","FFFFFFFF",vis="String.IsEqual(Window.Property(quitter),1)")
g+=f'<control type="group"><visible>{TOUT} + !{SUG}</visible>{fondu()}'+lab(96,648,1728,52,"[B]"+P("titre")+"[/B]","vf_rang")+lab(96,702,1728,34,P("infos"),"vf_meta","FFBBBBBB")+'</control>'
Y=872
b_=img(96,Y,1728,8,"blanc.png","4DFFFFFF")
b_+=f'<control type="image" id="23"><left>96</left><top>{Y}</top><width>1</width><height>8</height><texture>blanc.png</texture><colordiffuse>66FFFFFF</colordiffuse></control>'
b_+=f'<control type="image" id="21"><left>96</left><top>{Y}</top><width>1</width><height>8</height><texture>blanc.png</texture><colordiffuse>FFFF0000</colordiffuse></control>'
for i in range(12): b_+=f'<control type="image" id="{101+i}"><left>-20</left><top>{Y}</top><width>4</width><height>8</height><texture>blanc.png</texture></control>'
for i in range(40): b_+=f'<control type="image" id="{121+i}"><left>-20</left><top>{Y}</top><width>4</width><height>8</height><texture>blanc.png</texture><colordiffuse>FF000000</colordiffuse></control>'
b_+=f'<control type="image" id="22"><left>96</left><top>{Y-10}</top><width>28</width><height>28</height><texture colordiffuse="FFFF0000">disque.png</texture><visible>Control.HasFocus(20) | String.IsEqual(Window.Property(cherche),1) | String.IsEqual(Window.Property(mode),saut)</visible></control>'
b_+=lab(96,Y+18,1000,34,"[B]$INFO[Window.Property(temps)][/B]  [COLOR B3FFFFFF]/  $INFO[Window.Property(duree)]$INFO[Window.Property(chapitre),   ·   ,][/COLOR]","vf_meta")
b_+=lab(1224,Y+18,600,34,"[COLOR B3FFFFFF]← →  10 s     OK  pause[/COLOR]","vf_texte",al="right",vis="String.IsEqual(Window.Property(mode),saut)")
g+=f'<control type="group"><visible>!{SUG}</visible>{fondu()}{b_}</control>'
l(f'<control type="group"><visible>{MODE}</visible>{fondu()}{g}</control>')
# boutons : (id, icônes, nom, propriété d'état, compteur)
H=[(31,[("lecture",PAUSE),("pause","!"+PAUSE)],"Lecture / pause","",""),(35,"precedent","Vidéo précédente","",""),(36,"suivant","Vidéo suivante","",""),(32,"recul10","Reculer de 10 s","",""),(33,"avance10","Avancer de 10 s","",""),
   (37,"repeter","Répéter","e_repeter",""),(38,"vitesse","Vitesse","e_vitesse",""),(39,"soustitres","Sous-titres","",""),(40,"qualite","Qualité vidéo","",""),(70,"audio","Piste audio","",""),(71,"format","Format de l'image","",""),(34,[("muet","Player.Muted"),("son","!Player.Muted")],"Son","","")]
B=[(72,"jaime","J'aime","e_jaime","n_jaime"),(73,"jaimepas","Je n'aime pas","e_jaimepas","n_jaimepas"),(74,"abonner","S'abonner","e_abonner",""),(75,"chaine","Ouvrir la chaîne","",""),(76,"enregistrer","Enregistrer dans une playlist","",""),
   (77,"description","Description","",""),(78,"commentaires","Commentaires","",""),(79,"chapitres","Chapitres","",""),(80,"sponsor","SponsorBlock","e_sponsor",""),(81,"minuterie","Minuterie de sommeil","e_minuterie",""),(82,"recherche","Rechercher","","")]
def rangee(R,y,haut,bas):
    s=""; D,T,PAS=72,36,92
    for n,(i,ico,nom,etat,cpt) in enumerate(R):
        x=96+n*PAS; g_,d_=R[n-1][0],R[(n+1)%len(R)][0]; o=(D-T)//2; foc=f"Control.HasFocus({i})"
        s+=f'<control type="group"><left>{x}</left><top>{y}</top><width>{D}</width><height>{D}</height>'
        s+=img(0,0,D,D,"disque.png","1FFFFFFF")
        s+=f'<control type="button" id="{i}"><width>{D}</width><height>{D}</height><label></label><texturefocus colordiffuse="FFFFFFFF">disque.png</texturefocus><texturenofocus>-</texturenofocus>{on("left",g_)}{on("right",d_)}{on("up",haut)}{on("down",bas)}</control>'
        for nm,c in (ico if isinstance(ico,list) else [(ico,"true")]):
            e=f"String.IsEqual(Window.Property({etat}),1)" if etat else "false"
            s+=img(o,o,T,T,f"ic_{nm}.png","FF0F0F0F",vis=f"{foc} + {c}")+img(o,o,T,T,f"ic_{nm}.png","FFFFFFFF",vis=f"!{foc} + {c} + !{e}")+img(o,o,T,T,f"ic_{nm}.png","FFFF4E45",vis=f"!{foc} + {c} + {e}")
        txt=nom+(f"$INFO[Window.Property({cpt}),  ·  ,]" if cpt else "")
        if n==0: s+=lab(0,D+6,460,28,txt,"vf_texte",vis=foc)
        else: s+=lab(D//2-230 if x>300 else 0,D+6,460,28,txt,"vf_texte",al="center" if x>300 else "left",vis=foc)
        s+='</control>'
    return s
bb=f'<control type="button" id="20"><left>96</left><top>{Y-16}</top><width>1728</width><height>40</height><label></label><texturefocus>-</texturefocus><texturenofocus>-</texturenofocus>{on("down",72)}{on("up",31)}</control>'
bb+=rangee(H,752,20,20)+rangee(B,936,20,60)
l(f'<control type="group"><visible>{TOUT}</visible><control type="group"><animation effect="fade" start="100" end="0" time="160" condition="{SUG}">Conditional</animation>{bb}</control>')
# suggestions : dépassent en bas, remontent quand on y descend
def sug(foc):
    s=img(10,10,368,207,"rond12.png","1FFFFFFF",border=12)+img(10,10,368,207,"$INFO[ListItem.Art(thumb)]",diff="masque_large.png",extra='<aspectratio>scale</aspectratio><fadetime>150</fadetime>')
    if foc: s+=img(3,3,382,221,"cadre_large.png","FFFFFFFF",vis=SUG)
    s+=img(274,178,96,30,"rond6.png","D9000000",vis="!String.IsEmpty(ListItem.Property(duree))",border=6)+lab(274,178,96,30,"$INFO[ListItem.Property(duree)]","vf_badge",al="center")
    s+=f'<control type="textbox"><left>10</left><top>228</top><width>368</width><height>46</height><font>vf_carte</font><textcolor>{"FFFFFFFF" if foc else "E6FFFFFF"}</textcolor><autoscroll>false</autoscroll><label>$INFO[ListItem.Label]</label></control>'
    return s+lab(10,284,368,26,"$INFO[ListItem.Property(chaine)]","vf_texte","FFAAAAAA")+lab(10,308,368,26,"$INFO[ListItem.Property(meta)]","vf_texte","FFAAAAAA")
l(f'<control type="group"><top>1080</top><visible>String.IsEqual(Window.Property(suites),1)</visible><animation effect="slide" end="0,-420" time="260" tween="cubic" easing="out" condition="{SUG}">Conditional</animation>'
  +lab(96,0,900,46,"[B]Suggestions[/B]","vf_rang")+f'<control type="list" id="60"><left>86</left><top>52</top><width>1834</width><height>350</height><orientation>horizontal</orientation><scrolltime tween="cubic" easing="out">220</scrolltime>{on("up",72)}{on("down",60)}<itemlayout width="388" height="350">{sug(False)}</itemlayout><focusedlayout width="388" height="350">{sug(True)}</focusedlayout></control></control></control>')
l('</controls></window>')
open(f"{OUT}/script-applekodi-lecteur.xml","w").write("".join(L))
# ================= panneau d'options (à droite) =================
N=[]; n_=N.append; PX,PW=1240,680
n_('<?xml version="1.0" encoding="UTF-8"?>\n<window type="dialog"><defaultcontrol always="true">50</defaultcontrol><controls>'+img(0,0,1920,1080,"blanc.png","66000000",extra='<animation effect="fade" start="0" end="100" time="160">WindowOpen</animation>'))
n_('<control type="group"><animation effect="slide" start="680,0" end="0,0" time="220" tween="cubic" easing="out">WindowOpen</animation><animation effect="slide" start="0,0" end="680,0" time="160" tween="cubic" easing="in">WindowClose</animation>')
n_(img(PX,0,PW,1080,"blanc.png","FF1C1C1E")); TX="String.IsEqual(Window.Property(pmode),texte)"
n_(f'<control type="textbox"><left>{PX+48}</left><top>56</top><width>{PW-96}</width><height>96</height><aligny>center</aligny><font>vf_rang</font><textcolor>FFFFFFFF</textcolor><label>[B]$INFO[Window.Property(ptitre)][/B]</label></control>')
def opt(foc):
    c1="FF0F0F0F" if foc else "FFFFFFFF"; c2="B30F0F0F" if foc else "99FFFFFF"
    s=img(0,4,616,76,"rond12.png","FFFFFFFF",border=12) if foc else ""
    SS="!String.IsEmpty(ListItem.Property(sous))"; w=500
    s+=lab(28,4,w,76,"$INFO[ListItem.Label]","vf_nav",c1,vis="!"+SS)+lab(28,12,w,34,"$INFO[ListItem.Label]","vf_nav",c1,vis=SS)+lab(28,44,w,28,"$INFO[ListItem.Property(sous)]","vf_texte",c2,vis=SS)
    s+=img(548,24,36,36,"ic_coche.png",c1,vis="String.IsEqual(ListItem.Property(coche),1)")
    for k in ("FF00D400","FFFFFF00","FFCC00FF","FF00FFFF","FF0202ED","FF008FD6","FFFF9900","FF7300FF"): s+=img(6,26,8,32,"rond6.png",k,vis=f"String.IsEqual(ListItem.Property(couleur),{k})",border=3)
    return s
n_(f'<control type="list" id="50"><left>{PX+32}</left><top>176</top><width>616</width><height>872</height><orientation>vertical</orientation><scrolltime tween="cubic" easing="out">160</scrolltime><visible>!{TX}</visible><itemlayout width="616" height="84">{opt(False)}</itemlayout><focusedlayout width="616" height="84">{opt(True)}</focusedlayout></control>')
n_(f'<control type="group"><visible>{TX}</visible><control type="textbox" id="60"><left>{PX+48}</left><top>176</top><width>{PW-116}</width><height>860</height><font>vf_meta</font><textcolor>E6FFFFFF</textcolor><pagecontrol>61</pagecontrol></control>'
   f'<control type="scrollbar" id="61"><left>{PX+PW-28}</left><top>176</top><width>6</width><height>860</height><texturesliderbackground colordiffuse="26FFFFFF">blanc.png</texturesliderbackground><texturesliderbar colordiffuse="99FFFFFF">blanc.png</texturesliderbar><texturesliderbarfocus colordiffuse="FFFFFFFF">blanc.png</texturesliderbarfocus><orientation>vertical</orientation><showonepage>true</showonepage></control></control>')
n_('</control></controls></window>')
open(f"{OUT}/script-vfyt-panneau.xml","w").write("".join(N))
import xml.dom.minidom as _m
for _f in ("vfyt-accueil","vfyt-connexion","applekodi-lecteur","vfyt-panneau"): _m.parse(f"{OUT}/script-{_f}.xml")
print("XML ok")
