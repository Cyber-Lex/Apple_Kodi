# Génère script-applekodi-episodes.xml : choix de la saison et de l'épisode
src=open("generateurs/gen_xml.py",encoding="utf8").read(); exec(src[src.index("P=lambda"):src.index("an=lambda")])
LI="$INFO[ListItem.%s]"; A=[]; a=A.append; F="Control.HasFocus(400)"; S="Control.HasFocus(300)"
a('<?xml version="1.0" encoding="UTF-8"?>\n<window type="dialog"><defaultcontrol always="true">400</defaultcontrol><controls>')
a(img(0,0,1920,1080,"blanc",col="FF0B0B0E"))
a(img(0,0,1920,1080,P("fond"),'<aspectratio scalediffuse="false" aligny="top">scale</aspectratio><fadetime>300</fadetime>'))
a(img(0,0,1920,1080,"blanc",col="B30B0B0E")); a(img(-10,0,1940,1090,"voile_gauche",col="FF0B0B0E")); a(img(-10,0,1940,1090,"voile_bas",col="FF0B0B0E"))
# en-tête : logo (ou titre), infos, résumé
a(img(96,52,520,140,P("logo"),'<aspectratio align="left" aligny="bottom">keep</aspectratio><fadetime>200</fadetime>'))
a(lab(96,92,1400,100,P("titre"),"vf_heros",vis="String.IsEmpty(Window.Property(logo))"))
a(lab(96,206,1400,30,P("meta"),"vf_meta_gras","CCFFFFFF"))
a(lab(96,242,1150,60,P("resume"),"vf_resume","B3FFFFFF",typ="textbox"))
a(lab(96,500,800,40,"Chargement…","vf_meta","99FFFFFF",vis="String.IsEqual(Window.Property(attente),1)"))
# saisons
def saison(f):
    o=img(0,6,180,44,"rond12",col="FFFFFFFF",border=12,vis=S) if f else ""
    o+=lab(0,6,180,44,LI%"Label","vf_nav","FF0A0A0A" if f else "CCFFFFFF","center",vis=S if f else None)
    if f: o+=lab(0,6,180,44,LI%"Label","vf_nav","FFFFFFFF","center",vis="!"+S)
    o+=img(50,48,80,4,"rond6",col="FFE50914",vis="String.IsEqual(ListItem.Property(choisi),1)"+(" + !"+S if f else ""))
    return o
a(f'<control type="list" id="300"><left>86</left><top>318</top><width>1750</width><height>58</height><orientation>horizontal</orientation><scrolltime>150</scrolltime><ondown>400</ondown><onup>300</onup>'
  f'<visible>String.IsEqual(Window.Property(plusieurs),1)</visible><itemlayout width="196" height="58">{saison(False)}</itemlayout><focusedlayout width="196" height="58">{saison(True)}</focusedlayout></control>')
a(lab(96,324,600,44,P("saison_unique"),"vf_nav","CCFFFFFF",vis="!String.IsEqual(Window.Property(plusieurs),1)"))
# épisodes
def ep(f):
    o=img(0,0,1728,188,"rond12",col="1FFFFFFF",border=12,vis=F) if f else ""
    o+=lab(14,0,60,188,LI%"Property(num)","vf_rang","FFFFFFFF" if f else "99FFFFFF","center")
    o+=img(88,14,285,160,"blanc",diff="masque_large",col="FF1D1D22")+img(88,14,285,160,LI%"Art(thumb)",'<aspectratio scalediffuse="false">scale</aspectratio>',diff="masque_large")
    o+=img(100,160,261,5,"prog_$INFO[ListItem.Property(pct)].png",vis="!String.IsEmpty(ListItem.Property(pct))")
    if f: o+=img(83,9,295,170,"cadre_large",vis=F)+img(202,66,56,56,"disque",col="E6FFFFFF",vis=F)+img(219,82,24,24,"ic_lecture",col="FF0A0A0A",vis=F)
    o+=lab(406,20,1060,36,LI%"Label","vf_rang","FFFFFFFF" if f else "D9FFFFFF")+lab(1480,20,220,36,LI%"Label2","vf_meta","B3FFFFFF","right")
    o+=img(406,64,20,20,"ic_coche",vis="String.IsEqual(ListItem.Property(vu),1)")+lab(406,58,1000,32,LI%"Property(info)","vf_meta","99FFFFFF",extra="<visible>!String.IsEqual(ListItem.Property(vu),1)</visible>")
    o+=lab(434,58,1000,32,LI%"Property(info)","vf_meta","99FFFFFF",vis="String.IsEqual(ListItem.Property(vu),1)")
    o+=lab(406,96,1280,60,LI%"Property(resume)","vf_texte","B3FFFFFF" if f else "80FFFFFF",typ="textbox")
    return o
a(f'<control type="list" id="400"><left>96</left><top>392</top><width>1728</width><height>688</height><orientation>vertical</orientation><scrolltime tween="quadratic">180</scrolltime><focusposition>0</focusposition><movement>2</movement>'
  f'<onup condition="String.IsEqual(Window.Property(plusieurs),1)">300</onup><onleft>400</onleft><onright>400</onright><itemlayout width="1728" height="200">{ep(False)}</itemlayout><focusedlayout width="1728" height="200">{ep(True)}</focusedlayout></control>')
a('</controls></window>'); x="\n".join(A); open("script.applekodi/resources/skins/Default/1080i/script-applekodi-episodes.xml","w",encoding="utf8").write(x)
import xml.dom.minidom as m; m.parseString(x.encode()); print("XML épisodes ok",len(x))
