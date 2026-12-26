# Génère script-applekodi-accueil.xml (1920x1080)
N=14; A=[]; a=A.append
P=lambda n:f"$INFO[Window.Property({n})]"
G="Integer.IsGreater(Window.Property(rang),%d)"
def img(x,y,w,h,t,extra="",diff=None,border=None,col=None,vis=None,cid=None):
    at=(f' diffuse="{diff}.png"' if diff else "")+(f' border="{border}"' if border else "")
    tx=t if ("$" in t or t=="-") else t+".png"
    return (f'<control type="image"{f" id=\"{cid}\"" if cid else ""}><left>{x}</left><top>{y}</top><width>{w}</width><height>{h}</height>'
      f'<texture{at}{" background=\"true\"" if "$" in t and "Property" in t and not t.startswith("num_") or "ListItem.Art" in t else ""}>{tx}</texture>'
      +(f'<colordiffuse>{col}</colordiffuse>' if col else "")+(f'<visible>{vis}</visible>' if vis else "")+extra+'</control>')
def lab(x,y,w,h,t,font,col="FFFFFFFF",al="left",extra="",vis=None,typ="label"):
    return (f'<control type="{typ}"><left>{x}</left><top>{y}</top><width>{w}</width><height>{h}</height><font>{font}</font><textcolor>{col}</textcolor>'
      f'<align>{al}</align><aligny>{"top" if typ=="textbox" else "center"}</aligny><label>{t}</label>'+(f'<visible>{vis}</visible>' if vis else "")+extra+'</control>')
def btn(i,x,y,w,h,ring,b,nav,vis=None):
    return (f'<control type="button" id="{i}"><left>{x}</left><top>{y}</top><width>{w}</width><height>{h}</height><label></label>'
      f'<texturefocus border="{b}">{ring}.png</texturefocus><texturenofocus>-</texturenofocus>'+"".join(f"<on{k}>{v}</on{k}>" for k,v in nav.items())+(f"<visible>{vis}</visible>" if vis else "")+'</control>')
an=lambda eff,s,e,t,c,x="":f'<animation effect="{eff}" start="{s}" end="{e}" time="{t}" tween="cubic" easing="out" condition="{c}" {x}>Conditional</animation>'
T=P("teinte")
a('<?xml version="1.0" encoding="UTF-8"?>\n<window><defaultcontrol always="true">201</defaultcontrol><backgroundcolor>FF141414</backgroundcolor><controls>')
a(img(0,0,1920,1080,"blanc",col=T))
a(img(0,0,1920,1080,P("fond"),'<aspectratio scalediffuse="false" aligny="top">scale</aspectratio><fadetime>500</fadetime>'))
a(img(-10,0,1940,1090,"voile_gauche",col=T)); a(img(-10,-4,1940,400,"voile_haut",col="FF000000")); a(img(-10,0,1940,1090,"voile_bas",col=T))
a('<control type="group">'+an("fade",0,100,300,G%0)+img(0,0,1920,1080,"blanc",col="66101214")+img(-10,0,1940,1090,"voile_bas",an("slide","0,0","0,-240",0,"true"),col=T)+img(0,800,1920,280,"blanc",col=T)+'</control>')
# ---------- en-tête ----------
a('<control type="group">'+an("slide","0,0","0,-170",320,G%0)+an("fade",100,0,250,G%0))
a(lab(70,10,500,34,"[B]"+P("marque")+"[/B]","vf_marque","FFE50914"))
a(img(1764,12,34,34,"blanc",diff="masque_avatar",col=P("profil_couleur"))); a(img(1769,17,24,24,P("profil_avatar")))
a(lab(1764,12,34,34,P("profil_lettre"),"vf_bouton",al="center",vis="String.IsEmpty(Window.Property(profil_avatar))"))
a(lab(1640,12,114,34,P("profil"),"vf_nav",al="right")); a(img(1806,21,17,17,"ic_bas",col="CCFFFFFF"))
a(btn(113,1752,5,80,48,"anneau16",16,{"left":112,"down":112}))
tabs=[(101,"accueil","Accueil",94),(102,"series","Séries",84),(103,"nouveautes","Nouveautés",132),(104,"films","Films",76),(105,"collections","Collections",124),(106,"top10","Top 10",88),(107,"liste","Ma liste",98)]
C="String.IsEqual(Window.Property(avec_collections),1)"
wid=sum(t[3] for t in tabs)+10; wc=wid-124
for w,v in ((wid,C),(wc,"!"+C)):
    a(img(67,86,w,46,"rond12",col="8C1C1C20",border=12,vis=v)); a(img(67,86,w,46,"trait12",col="1FFFFFFF",border=12,vis=v))
a('<control type="grouplist" id="100"><left>72</left><top>84</top><width>900</width><height>50</height><orientation>horizontal</orientation><itemgap>0</itemgap><usecontrolcoords>true</usecontrolcoords>')
for k,(i,key,txt,w) in enumerate(tabs):
    act=f"String.IsEqual(Window.Property(page),{key})"; v=C if i==105 else None
    nav={"up":113,"down":201}
    l=tabs[k-1][0] if k else None; r=tabs[k+1][0] if k<6 else 111
    a(f'<control type="group"><left>0</left><top>0</top><width>{w}</width><height>50</height>'+(f"<visible>{v}</visible>" if v else ""))
    a(img(0,6,w,38,"rond8",col="FFE50914",border=8,vis=act)); a(img(0,6,w,36,"rond8",col="FFFFFFFF",border=8,vis=act))
    a(lab(0,6,w,36,txt,"vf_nav","FF0A0A0A","center",vis=act)); a(lab(0,6,w,36,txt,"vf_nav","D9FFFFFF","center",vis=f"!{act}"))
    b=btn(i,0,2,w,46,"anneau13",13,nav)
    extra=""
    if i==104: extra=f'<onright condition="{C}">105</onright><onright condition="!{C}">106</onright>'
    elif r: extra=f"<onright>{r}</onright>"
    if i==106: extra+=f'<onleft condition="{C}">105</onleft><onleft condition="!{C}">104</onleft>'
    elif l: extra+=f"<onleft>{l}</onleft>"
    a(b.replace("</control>",extra+"</control>")); a('</control>')
a('</control>')
a(img(1497,86,46,46,"rond12",col="8C101828",border=12)); a(img(1497,86,46,46,"trait12",col="1FFFFFFF",border=12)); a(img(1508,97,24,24,"ic_hasard",col="FFE50914")); a(btn(111,1493,82,54,54,"anneau16",16,{"left":107,"right":112,"up":113,"down":212}))
a(img(1553,86,300,46,"rond12",col="A6101A2C",border=12)); a(img(1553,86,300,46,"trait12",col="1FFFFFFF",border=12)); a(img(1570,100,18,18,"ic_loupe",col="B3FFFFFF")); a(lab(1600,86,240,46,"Titres, genres…","vf_texte","8CFFFFFF")); a(btn(112,1549,82,308,54,"anneau16",16,{"left":111,"up":113,"down":212}))
a('</control>')
# ---------- bannière ----------
a('<control type="group">'+an("slide","0,0","0,-262",350,G%0)+'<visible>!String.IsEmpty(Window.Property(titre))</visible>')
a(img(67,318,24,24,"pastille")); a(lab(67,318,24,24,P("initiale"),"vf_badge",al="center"))
a(lab(102,318,170,24,P("genre_type"),"vf_badge","D9FFFFFF"))
a('<control type="grouplist"><left>'+"180"+'</left><top>316</top><width>400</width><height>28</height><orientation>horizontal</orientation>'
  '<control type="button"><width min="60" max="300">auto</width><height>28</height><enable>false</enable><font>vf_petit</font><textcolor>FFFFFFFF</textcolor><disabledcolor>FFFFFFFF</disabledcolor><textoffsetx>12</textoffsetx><aligny>center</aligny><align>center</align><texturefocus>-</texturefocus><texturenofocus border="12" colordiffuse="38FFFFFF">rond12.png</texturenofocus><label>'+P("pastille")+'</label><visible>!String.IsEmpty(Window.Property(pastille))</visible></control></control>')
a(img(67,358,515,172,P("logo"),'<aspectratio align="left" aligny="bottom">keep</aspectratio><fadetime>250</fadetime>'))
a('<control type="label"><left>67</left><top>358</top><width>900</width><height>172</height><font>vf_heros</font><wrapmultiline>true</wrapmultiline><aligny>bottom</aligny><label>'+P("titre")+'</label><visible>String.IsEmpty(Window.Property(logo))</visible></control>')
a('<control type="grouplist"><left>67</left><top>544</top><width>1100</width><height>28</height><orientation>horizontal</orientation><itemgap>13</itemgap>')
a('<control type="group"><width>52</width><height>28</height><visible>!String.IsEmpty(Window.Property(note))</visible>'+img(0,6,15,15,"ic_etoile",col="FFF5C518")+lab(21,0,40,28,P("note"),"vf_meta_gras")+'</control>')
auto=lambda p,f="vf_meta",c="DBFFFFFF":f'<control type="label"><width max="620">auto</width><height>28</height><font>{f}</font><textcolor>{c}</textcolor><aligny>center</aligny><label>{P(p)}</label><visible>!String.IsEmpty(Window.Property({p}))</visible></control>'
a(auto("annee"))
a('<control type="button"><top>2</top><width min="30" max="200">auto</width><height>24</height><enable>false</enable><font>vf_petit</font><disabledcolor>FFFFFFFF</disabledcolor><textcolor>FFFFFFFF</textcolor><textoffsetx>8</textoffsetx><align>center</align><aligny>center</aligny><texturefocus>-</texturefocus><texturenofocus border="8" colordiffuse="73FFFFFF">trait8.png</texturenofocus><label>'+P("age")+'</label><visible>!String.IsEmpty(Window.Property(age))</visible></control>')
a(auto("duree")); a(auto("genres")); a('</control>')
a(lab(67,580,640,92,P("resume"),"vf_resume","D6FFFFFF",typ="textbox",extra="<autoscroll>false</autoscroll>"))
a('<control type="group">'+an("fade",100,0,180,G%0)+'<visible>!Integer.IsGreater(Window.Property(rang),0)</visible>')
a(img(67,700,158,54,"rond12",col="FFFFFFFF",border=12)); a(img(88,716,22,22,"ic_lecture",col="FF0A0A0A")); a(lab(116,700,102,54,P("bouton"),"vf_bouton","FF0A0A0A"))
a(btn(201,62,695,168,64,"anneau16",16,{"up":101,"right":202}))
a(img(237,700,196,54,"rond12",col="40FFFFFF",border=12)); a(img(237,700,196,54,"trait12",col="29FFFFFF",border=12)); a(img(260,716,22,22,"ic_info")); a(lab(292,700,138,54,"Plus d'infos","vf_bouton"))
a(btn(202,232,695,206,64,"anneau16",16,{"up":102,"left":201,"right":203}))
F="String.IsEqual(Window.Property(favori),1)"
a(img(445,700,54,54,"disque",col="2BFFFFFF",vis="!"+F)); a(img(445,700,54,54,"cercle_trait",col="47FFFFFF",vis="!"+F)); a(img(460,715,24,24,"ic_plus",vis="!"+F))
a(img(445,700,54,54,"disque",vis=F)); a(img(460,715,24,24,"ic_coche",col="FF0A0A0A",vis=F))
a(btn(203,440,695,64,64,"cercle_anneau",0,{"up":103,"left":202,"right":211}))
H="Integer.IsGreater(Window.Property(nb_heros),1)"
a(f'<control type="group"><visible>{H}</visible><control type="grouplist"><left>1353</left><top>709</top><width>500</width><height>36</height><align>right</align><orientation>horizontal</orientation><itemgap>7</itemgap><usecontrolcoords>true</usecontrolcoords>')
def rond(i,ico,nav): return f'<control type="group"><width>36</width><height>36</height>{img(0,0,36,36,"disque",col="8C121216")}{img(0,0,36,36,"cercle_trait",col="38FFFFFF")}{img(9,9,18,18,ico)}{btn(i,0,0,36,36,"cercle_anneau",0,nav)}</control>'
a(rond(211,"ic_gauche",{"up":111,"left":203,"right":212}))
for i in range(8):
    on=f"String.IsEqual(Window.Property(heros),{i})"; ex=f"Integer.IsGreater(Window.Property(nb_heros),{i})"
    a(img(0,16,31,4,"trait_plein",col="99FFFFFF",vis=f"{ex} + Integer.IsGreater(Window.Property(heros),{i})"))
    a(img(0,16,62,4,"seg_$INFO[Window.Property(avance)].png",vis=f"{ex} + {on}"))
    a(img(0,16,31,4,"trait_plein",col="40FFFFFF",vis=f"{ex} + !{on} + !Integer.IsGreater(Window.Property(heros),{i})"))
a(rond(212,"ic_droite",{"up":111,"left":211})); a('</control></control></control></control>')
# ---------- rangées ----------
H_={"affiche":400,"large":292,"top":400}
a('<control type="group">'+an("slide","0,0","0,-346",350,G%0))
for j in range(N):
    for t,h in (("affiche",400),("large",292)):
        a(an("slide","0,0",f"0,-{h}",300,f"{G%(j+1)} + "+(f"String.IsEqual(Window.Property(type.{j}),large)" if t=="large" else f"!String.IsEqual(Window.Property(type.{j}),large)")))
a('<control type="grouplist"><left>0</left><top>806</top><width>1920</width><height>7000</height><orientation>vertical</orientation><itemgap>0</itemgap>')
LI="$INFO[ListItem.%s]"
def carte(t,i,foc):
    h=f"Control.HasFocus({i})"; z=lambda cx,cy:(f'<animation effect="zoom" start="100" end="104" center="{cx},{cy}" time="180" tween="cubic" easing="out" condition="{h}">Conditional</animation>' if foc else "")
    if t=="large":
        o='<control type="group">'+z(207,125)+img(-4,-4,422,258,"ombre_large")+img(20,20,374,210,"blanc",diff="masque_large",col="FF1D1D22")+img(20,20,374,210,LI%"Art(thumb)",'<aspectratio scalediffuse="false">scale</aspectratio>',diff="masque_large")+img(20,20,374,210,"voile_carte",diff="masque_large")
        o+=lab(34,170,346,24,LI%"Label","vf_carte")+lab(34,193,346,20,LI%"Label2","vf_petit_fin","B8FFFFFF")+img(34,219,346,5,"prog_$INFO[ListItem.Property(pct)].png",vis="!String.IsEmpty(ListItem.Property(pct))")
        return o+(img(14,14,386,222,"cadre_large",vis=h) if foc else "")+'</control>'
    dx=136 if t=="top" else 0
    o=(img(0,20,230,320,"num_$INFO[ListItem.Property(rang)].png") if dx else "")
    o+=f'<control type="group"><left>{dx}</left>'+z(126+dx,180)+img(-4,-4,261,368,"ombre_affiche")+img(20,20,213,320,"blanc",diff="masque_affiche",col="FF1D1D22")+lab(30,120,193,120,LI%"Label","vf_carte","99FFFFFF","center","<wrapmultiline>true</wrapmultiline>",vis="String.IsEmpty(ListItem.Art(poster))")+img(20,20,213,320,LI%"Art(poster)",'<aspectratio scalediffuse="false">scale</aspectratio>',diff="masque_affiche")
    o+=img(29,29,46,23,"rond6",col="FFE50914",border=6,vis="String.IsEqual(ListItem.Property(badge),NEW)")+img(29,29,34,26,"rond6",col="FFE50914",border=6,vis="!String.IsEmpty(ListItem.Property(rang_badge))")
    o+=lab(29,29,46,23,"NEW","vf_petit",al="center",vis="String.IsEqual(ListItem.Property(badge),NEW)")+lab(29,29,34,26,LI%"Property(rang_badge)","vf_petit",al="center")
    o+=img(199,29,25,25,"disque",col="B30A0A0C",vis="String.IsEqual(ListItem.Property(vu),1)")+img(204,34,15,15,"ic_coche",col="FF46D369",vis="String.IsEqual(ListItem.Property(vu),1)")
    return o+(img(14,14,225,332,"cadre_affiche",vis=h) if foc else "")+'</control>'
for j in range(N):
    v=f"Integer.IsGreater(Window.Property(nb_rangs),{j})"
    for t,base,h,iw in (("affiche",1100,400,224),("large",1200,292,385),("top",1300,400,360)):
        i=base+j; near=f"Integer.IsGreater(Window.Property(rang),{j-3})"+(f" + !Integer.IsGreater(Window.Property(rang),{j+3})")
        if j<3: near=f"!Integer.IsGreater(Window.Property(rang),{j+3})"
        a(f'<control type="group"><width>1920</width><height>{h}</height><visible>{v} + String.IsEqual(Window.Property(type.{j}),{t})</visible>'+an("fade",100,0,200,G%(j+1)))
        a(lab(67,-7,1500,32,P(f"titre.{j}"),"vf_rang"))
        ih=h-40+ (0 if t!="large" else 0)
        a(f'<control type="list" id="{i}"><left>47</left><top>20</top><width>1873</width><height>{ih}</height><orientation>horizontal</orientation><scrolltime tween="cubic" easing="out">260</scrolltime><preloaditems>2</preloaditems><pagecontrol>-</pagecontrol><visible>{near}</visible>')
        a(f'<itemlayout width="{iw}" height="{ih}">{carte(t,i,False)}</itemlayout><focusedlayout width="{iw}" height="{ih}">{carte(t,i,True)}</focusedlayout></control></control>')
a('</control></control>')
# ---------- attente ----------
a('<control type="group"><visible>String.IsEqual(Window.Property(attente),1)</visible>'+img(912,492,96,96,"attente",'<animation effect="rotate" start="0" end="360" center="960,540" time="1000" loop="true" condition="String.IsEqual(Window.Property(attente),1)">Conditional</animation>')+'</control>')
# ---------- message (bibliothèque vide, serveur injoignable) ----------
a('<control type="label"><left>260</left><top>500</top><width>1400</width><height>80</height><font>vf_resume</font><textcolor>D6FFFFFF</textcolor><align>center</align><aligny>center</aligny><label>$INFO[Window.Property(message)]</label><visible>!String.IsEmpty(Window.Property(message))</visible></control>')
a('</controls></window>')
x="\n".join(A); open("script.applekodi/resources/skins/Default/1080i/script-applekodi-accueil.xml","w",encoding="utf8").write(x)
import xml.dom.minidom as m; m.parseString(x.encode()); print("XML ok",len(x))
