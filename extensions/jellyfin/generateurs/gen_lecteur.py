# Génère script-applekodi-lecteur.xml : surcouche du lecteur, sans animation ni flou
src=open("generateurs/gen_xml.py",encoding="utf8").read(); exec(src[src.index("P=lambda"):src.index("an=lambda")])
A=[];a=A.append; V="String.IsEqual(Window.Property(mode),tout)"; B="!String.IsEmpty(Window.Property(mode))"; SE="String.IsEqual(Window.Property(serie),1)"
g=lambda v,s:a(f'<control type="group"><visible>{v}</visible>{s}</control>')
a('<?xml version="1.0" encoding="UTF-8"?>\n<window type="dialog"><defaultcontrol always="true">1</defaultcontrol><controls>')
a('<control type="button" id="1"><left>-10</left><top>-10</top><width>4</width><height>4</height><label></label><texturefocus>-</texturefocus><texturenofocus>-</texturenofocus></control>')
def bt(i,cx,cy,ico,nav,vis=None,t=34,d=60):
    s=f'<control type="group"><left>{cx-d//2}</left><top>{cy-d//2}</top><width>{d}</width><height>{d}</height>'+(f"<visible>{vis}</visible>" if vis else "")
    s+=f'<control type="button" id="{i}"><width>{d}</width><height>{d}</height><label></label><texturefocus colordiffuse="FFE50914">disque.png</texturefocus><texturenofocus>-</texturenofocus>'+nav+'</control>'
    o=(d-t)//2
    for n,c in (ico if isinstance(ico,list) else [(ico,None)]): s+=img(o,o,t,t,"ic_"+n,vis=c)
    return s+'</control>'
on=lambda k,v,c=None:f'<on{k}'+(f' condition="{c}"' if c else "")+f'>{v}</on{k}>'
# haut
h=img(0,-2,1920,180,"voile_lecteur_haut",col="FF000000")+bt(10,70,62,"retour",on("down",20)+on("right",20))
h+=lab(116,44,900,36,"Appuie encore sur Retour pour quitter","vf_resume",vis="String.IsEqual(Window.Property(quitter),1)")
g(V,h)
# barre (mode complet ou saut)
b=img(0,722,1920,360,"voile_lecteur",col="FF000000")
b+=lab(40,946,110,30,P("temps"),"vf_meta",al="center")+lab(1778,946,114,30,P("reste"),"vf_meta",al="center")
b+=img(160,959,1606,4,"blanc",col="66FFFFFF")+img(160,959,4,4,"blanc",col="FFE50914",cid=21)
b+=f'<control type="image" id="22"><left>152</left><top>953</top><width>16</width><height>16</height><texture colordiffuse="FFE50914">disque.png</texture><visible>Control.HasFocus(20) | String.IsEqual(Window.Property(mode),saut)</visible></control>'
g(B,b)
# boutons
y=1018; U=on("up",20); s='<control type="button" id="20"><left>160</left><top>950</top><width>1606</width><height>22</height><label></label><texturefocus>-</texturefocus><texturenofocus>-</texturenofocus>'+on("up",10)+on("down",31)+'</control>'
s+=bt(31,84,y,[("lecture","String.IsEqual(Window.Property(pause),1)"),("pause","!String.IsEqual(Window.Property(pause),1)")],U+on("right",32)+on("left",45),t=40)
s+=bt(32,154,y,"recul10",U+on("left",31)+on("right",33),t=40)+bt(33,224,y,"avance30",U+on("left",32)+on("right",34),t=40)
s+=bt(34,294,y,[("muet","Player.Muted"),("son","!Player.Muted")],U+on("left",33)+on("right",41))
s+='<control type="grouplist"><left>380</left><top>998</top><width>1160</width><height>40</height><orientation>horizontal</orientation><align>center</align><itemgap>14</itemgap>'
s+=f'<control type="label"><width max="760">auto</width><height>40</height><font>vf_rang</font><aligny>center</aligny><label>{P("titre")}</label><scroll>false</scroll></control><control type="label"><width max="380">auto</width><height>40</height><font>vf_resume</font><textcolor>B3FFFFFF</textcolor><aligny>center</aligny><label>{P("detail")}</label></control></control>'
AS="String.IsEqual(Window.Property(a_suivre),1)"
s+='<control type="grouplist"><left>1466</left><top>988</top><width>400</width><height>60</height><orientation>horizontal</orientation><align>right</align><itemgap>10</itemgap>'
s+=bt(41,30,30,"audio",U+on("left",34)+on("right",42))+bt(42,30,30,"sous",U+on("left",41)+on("right",43,SE)+on("right",45,"!"+SE))
s+=bt(43,30,30,"episodes",U+on("left",42)+on("right",44,AS)+on("right",45,"!"+AS),SE)+bt(44,30,30,"suivant",U+on("left",43)+on("right",45),AS)
s+=bt(45,30,30,"reglages",U+on("left",44,AS)+on("left",43,SE+" + !"+AS)+on("left",42,"!"+SE)+on("right",31))+'</control>'
g(V,s)
# passer l'intro, le résumé, le générique
X="!String.IsEmpty(Window.Property(passer))"
g(X+" + String.IsEmpty(Window.Property(panneau))",img(1530,846,350,56,"rond12",col="E60E0E12",border=12)+img(1530,846,350,56,"trait12",col="47FFFFFF",border=12)
  +f'<control type="button" id="50"><left>1530</left><top>846</top><width>350</width><height>56</height><font>vf_bouton</font><label>{P("passer")}</label><align>center</align><aligny>center</aligny><textcolor>FFFFFFFF</textcolor><focusedcolor>FF09090B</focusedcolor><texturefocus border="12" colordiffuse="F2FFFFFF">rond12.png</texturefocus><texturenofocus>-</texturenofocus>{on("down",45)}{on("up",10)}{on("left",20)}</control>')
# épisode suivant
c=img(1400,742,480,166,"rond12",col="F0101012",border=12)+img(1400,742,480,166,"trait12",col="24FFFFFF",border=12)
c+=lab(1420,756,440,22,"ÉPISODE SUIVANT","vf_badge","A6FFFFFF")+lab(1420,782,440,34,P("suivant"),"vf_bouton")
for i,x,w,t,nav in ((60,1420,170,"Suivant",on("right",61)),(61,1602,230,"Voir le générique",on("left",60))):
    c+=img(x,834,w,52,"rond8",col="26FFFFFF",border=8)+f'<control type="button" id="{i}"><left>{x}</left><top>834</top><width>{w}</width><height>52</height><font>vf_bouton</font><label>{t}</label><align>center</align><aligny>center</aligny><textcolor>FFFFFFFF</textcolor><focusedcolor>FF0A0A0A</focusedcolor><texturefocus border="8">rond8.png</texturefocus><texturenofocus>-</texturenofocus>{nav}{on("down",45)}</control>'
g("String.IsEqual(Window.Property(carte),1) + String.IsEmpty(Window.Property(panneau))",c)
# panneau audio / sous-titres / épisodes / qualité
p=img(1290,330,600,590,"rond12",col="F5101012",border=12)+lab(1318,346,540,44,P("panneau"),"vf_rang")
ligne=lambda f:(img(8,2,564,56,"rond8",col="FFE50914",border=8) if f else "")+lab(24,0,470,60,"$INFO[ListItem.Label]","vf_bouton" if f else "vf_resume")+img(522,18,24,24,"ic_coche",vis="String.IsEqual(ListItem.Property(choisi),1)")
p+=f'<control type="list" id="71"><left>1300</left><top>400</top><width>580</width><height>480</height><orientation>vertical</orientation><scrolltime>0</scrolltime><pagecontrol>-</pagecontrol>{on("left",71)}{on("right",71)}<itemlayout width="580" height="60">{ligne(False)}</itemlayout><focusedlayout width="580" height="60">{ligne(True)}</focusedlayout></control>'
g("!String.IsEmpty(Window.Property(panneau))",p)
a('</controls></window>'); x="\n".join(A); open("script.applekodi/resources/skins/Default/1080i/script-applekodi-lecteur.xml","w",encoding="utf8").write(x)
import xml.dom.minidom as m; m.parseString(x.encode()); print("XML lecteur ok",len(x))
