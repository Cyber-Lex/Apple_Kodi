"""Redessine les icônes des boutons (fiches d'info et lecteur) au trait fin : repos = verre + pictogramme blanc,
focus = fond blanc + pictogramme sombre. Usage : python3 icones.py <dossier media/tv/btn>"""
import math, os, sys
from PIL import Image, ImageDraw
O = sys.argv[1]; os.makedirs(O, exist_ok=True); SS = 4
def glyphe(nom):
    """Renvoie une fonction de dessin (d, couleur, s, cx, cy) pour un nom de bouton."""
    def L(d,c,s,pts,ep=6,ferme=False):
        pts=[(x*s,y*s) for x,y in pts]
        if ferme: pts=pts+pts[:2]
        d.line(pts,fill=c,width=int(ep*s),joint="curve")
        for x,y in (pts if not ferme else pts[:-2]): d.ellipse((x-ep*s/2,y-ep*s/2,x+ep*s/2,y+ep*s/2),fill=c)
    def C(d,c,s,cx,cy,r,ep=6,a0=0,a1=360):
        d.arc(((cx-r)*s,(cy-r)*s,(cx+r)*s,(cy+r)*s),a0,a1,fill=c,width=int(ep*s))
    def P(d,c,s,pts): d.polygon([(x*s,y*s) for x,y in pts],fill=c)
    def D(d,c,s,cx,cy,r): d.ellipse(((cx-r)*s,(cy-r)*s,(cx+r)*s,(cy+r)*s),fill=c)
    def R(d,c,s,x0,y0,x1,y1,r=6,ep=6,plein=False):
        if plein: d.rounded_rectangle((x0*s,y0*s,x1*s,y1*s),r*s,fill=c)
        else: d.rounded_rectangle((x0*s,y0*s,x1*s,y1*s),r*s,outline=c,width=int(ep*s))
    def fleche_circ(d,c,s,sens=1,txt=None):
        C(d,c,s,48,50,24,6,-60 if sens>0 else 240,200 if sens>0 else 520) if False else None
        if sens>0: C(d,c,s,48,50,24,6,-200,80); P(d,c,s,[(22,30),(34,40),(20,46)])
        else: C(d,c,s,48,50,24,6,100,380); P(d,c,s,[(74,30),(62,40),(76,46)])
    g = {
     "play": lambda d,c,s: P(d,c,s,[(34,24),(74,48),(34,72)]),
     "pause": lambda d,c,s: (R(d,c,s,30,24,42,72,4,plein=True), R(d,c,s,54,24,66,72,4,plein=True)),
     "stop": lambda d,c,s: R(d,c,s,28,28,68,68,6,plein=True),
     "rewind": lambda d,c,s: (P(d,c,s,[(48,26),(48,70),(18,48)]), P(d,c,s,[(78,26),(78,70),(48,48)])),
     "fastfwd": lambda d,c,s: (P(d,c,s,[(18,26),(18,70),(48,48)]), P(d,c,s,[(48,26),(48,70),(78,48)])),
     "skipback": lambda d,c,s: (P(d,c,s,[(70,26),(70,70),(36,48)]), R(d,c,s,24,26,32,70,3,plein=True)),
     "skipfwd": lambda d,c,s: (P(d,c,s,[(26,26),(26,70),(60,48)]), R(d,c,s,64,26,72,70,3,plein=True)),
     "back12": lambda d,c,s: fleche_circ(d,c,s,-1),
     "fwd12": lambda d,c,s: fleche_circ(d,c,s,1),
     "refresh": lambda d,c,s: fleche_circ(d,c,s,1),
     "subtitle": lambda d,c,s: (R(d,c,s,16,24,80,72,10), L(d,c,s,[(28,52),(46,52)]), L(d,c,s,[(54,52),(68,52)]), L(d,c,s,[(28,62),(60,62)])),
     "audio": lambda d,c,s: (P(d,c,s,[(18,38),(32,38),(50,22),(50,74),(32,58),(18,58)]), C(d,c,s,52,48,14,6,-50,50), C(d,c,s,52,48,26,6,-50,50)),
     "volumeup": lambda d,c,s: (P(d,c,s,[(14,38),(28,38),(46,22),(46,74),(28,58),(14,58)]), L(d,c,s,[(58,48),(82,48)]), L(d,c,s,[(70,36),(70,60)])),
     "volumedown": lambda d,c,s: (P(d,c,s,[(14,38),(28,38),(46,22),(46,74),(28,58),(14,58)]), L(d,c,s,[(58,48),(82,48)])),
     "video": lambda d,c,s: (R(d,c,s,14,24,82,66,8), L(d,c,s,[(36,78),(60,78)])),
     "setting": None, "settings": None, "vissetting": None,
     "more": lambda d,c,s: [D(d,c,s,x,48,6) for x in (26,48,70)],
     "playlist": lambda d,c,s: [L(d,c,s,[(18,y),(78,y)]) for y in (30,48,66)],
     "repeat": lambda d,c,s: (L(d,c,s,[(20,54),(20,36),(70,36)]), P(d,c,s,[(66,26),(80,36),(66,46)]), L(d,c,s,[(76,42),(76,60),(26,60)]), P(d,c,s,[(30,50),(16,60),(30,70)])),
     "random": lambda d,c,s: (L(d,c,s,[(16,32),(34,32),(60,64),(74,64)]), L(d,c,s,[(16,64),(34,64),(60,32),(74,32)]), P(d,c,s,[(72,22),(84,32),(72,42)]), P(d,c,s,[(72,54),(84,64),(72,74)])),
     "vis": lambda d,c,s: [R(d,c,s,x-4,48-h,x+4,48+h,4,plein=True) for x,h in ((22,10),(36,22),(50,30),(64,18),(78,8))],
     "lyric": lambda d,c,s: (L(d,c,s,[(30,66),(30,26),(56,22)]), D(d,c,s,24,68,8), L(d,c,s,[(56,44),(80,44)]), L(d,c,s,[(56,58),(80,58)]), L(d,c,s,[(56,72),(80,72)])),
     "zoom": lambda d,c,s: (C(d,c,s,42,42,20), L(d,c,s,[(57,57),(76,76)]), L(d,c,s,[(32,42),(52,42)]), L(d,c,s,[(42,32),(42,52)])),
     "guide": lambda d,c,s: (R(d,c,s,16,22,80,74,8), L(d,c,s,[(16,40),(80,40)]), L(d,c,s,[(38,40),(38,74)])),
     "calendar": lambda d,c,s: (R(d,c,s,18,24,78,76,8), L(d,c,s,[(18,42),(78,42)]), L(d,c,s,[(34,16),(34,30)]), L(d,c,s,[(62,16),(62,30)])),
     "timer": lambda d,c,s: (C(d,c,s,48,50,28), L(d,c,s,[(48,34),(48,50),(60,58)])),
     "reminder": lambda d,c,s: (L(d,c,s,[(26,66),(30,58),(30,42)]), C(d,c,s,48,42,18,6,180,360), L(d,c,s,[(66,42),(66,58),(70,66),(26,66)]), D(d,c,s,48,76,6)),
     "channelup": lambda d,c,s: L(d,c,s,[(26,60),(48,36),(70,60)],7),
     "channeldown": lambda d,c,s: L(d,c,s,[(26,36),(48,60),(70,36)],7),
     "dvdmenu": lambda d,c,s: (C(d,c,s,48,48,30), C(d,c,s,48,48,8)),
     "disc": lambda d,c,s: (C(d,c,s,48,48,30), C(d,c,s,48,48,8)),
     "eject": lambda d,c,s: (P(d,c,s,[(48,22),(74,54),(22,54)]), R(d,c,s,22,64,74,72,3,plein=True)),
     "rec": lambda d,c,s: D(d,c,s,48,48,20), "record": lambda d,c,s: D(d,c,s,48,48,20),
     "rec-recording": lambda d,c,s: (D(d,c,s,48,48,16), C(d,c,s,48,48,28)),
     "tempoup": lambda d,c,s: (C(d,c,s,48,52,26,6,180,360), L(d,c,s,[(48,52),(64,36)])),
     "tempodown": lambda d,c,s: (C(d,c,s,48,52,26,6,180,360), L(d,c,s,[(48,52),(32,36)])),
     "playthru": lambda d,c,s: (P(d,c,s,[(26,24),(60,48),(26,72)]), R(d,c,s,66,24,74,72,3,plein=True)),
     "bookmark": lambda d,c,s: L(d,c,s,[(30,20),(66,20),(66,76),(48,62),(30,76)],6,True),
     "teletext": lambda d,c,s: (R(d,c,s,16,22,80,74,8), [L(d,c,s,[(28,y),(68,y)]) for y in (38,50,62)]),
     "cms": lambda d,c,s: (C(d,c,s,40,40,16), C(d,c,s,56,40,16), C(d,c,s,48,56,16)),
     "3D": lambda d,c,s: (R(d,c,s,14,28,82,68,10), L(d,c,s,[(30,48),(42,48)]), L(d,c,s,[(54,48),(66,48)])),
     "browse": lambda d,c,s: (L(d,c,s,[(16,30),(16,72),(80,72),(80,36),(46,36),(40,28),(16,28)],6,True)),
     "cast": lambda d,c,s: (C(d,c,s,38,36,12), C(d,c,s,38,80,26,6,200,340), C(d,c,s,64,40,10), C(d,c,s,66,78,20,6,220,330)),
     "extras": lambda d,c,s: (C(d,c,s,48,48,28), L(d,c,s,[(48,34),(48,62)]), L(d,c,s,[(34,48),(62,48)])),
     "install": lambda d,c,s: (L(d,c,s,[(48,18),(48,58)]), L(d,c,s,[(32,44),(48,60),(64,44)]), L(d,c,s,[(20,74),(76,74)])),
     "update": lambda d,c,s: (C(d,c,s,48,48,28), L(d,c,s,[(48,32),(48,62)]), L(d,c,s,[(36,52),(48,64),(60,52)])),
     "plot": lambda d,c,s: [L(d,c,s,[(20,y),(76 if y<70 else 56,y)]) for y in (28,42,56,70)],
     "switch": lambda d,c,s: (L(d,c,s,[(18,36),(74,36)]), P(d,c,s,[(70,26),(82,36),(70,46)]), L(d,c,s,[(78,60),(22,60)]), P(d,c,s,[(26,50),(14,60),(26,70)])),
     "trailer": lambda d,c,s: (R(d,c,s,14,22,82,74,6), [R(d,c,s,x,28,x+6,34,1,plein=True) for x in (20,36,52,68)], [R(d,c,s,x,62,x+6,68,1,plein=True) for x in (20,36,52,68)], P(d,c,s,[(42,38),(58,48),(42,58)])),
     "version": lambda d,c,s: (R(d,c,s,26,18,78,62,6), R(d,c,s,16,32,68,78,6)),
     "versions": lambda d,c,s: (R(d,c,s,26,18,78,62,6), R(d,c,s,16,32,68,78,6)),
    }
    def roue(d,c,s):
        pts=[]
        for k in range(32):
            a=k*2*math.pi/32; r=30 if (k%4) in (0,1) else 23; pts.append((48+r*math.cos(a+0.1),48+r*math.sin(a+0.1)))
        L(d,c,s,pts,5,True); C(d,c,s,48,48,9,5)
    def curseurs(d,c,s):
        for y,x in ((30,60),(48,34),(66,54)): L(d,c,s,[(16,y),(80,y)],4); D(d,c,s,x,y,8)
    for k in ("setting","settings"): g[k]=roue
    g["vissetting"]=curseurs
    return g.get(nom)
def rendu(nom, f, taille, rond, focus, vierge=False):
    W = taille*SS; im = Image.new("RGBA",(W,W),(0,0,0,0)); d = ImageDraw.Draw(im)
    if focus:
        if rond: d.ellipse((0,0,W-1,W-1),fill=(255,255,255,240))
        else: d.rounded_rectangle((0,0,W-1,W-1),24*SS*taille/144,fill=(255,255,255,240))
        c=(28,28,30,255)
    else:
        if not rond: d.rounded_rectangle((0,0,W-1,W-1),24*SS*taille/144,fill=(255,255,255,30))
        c=(255,255,255,235)
    if f:
        g = Image.new("RGBA",(96*SS,96*SS),(0,0,0,0)); f(ImageDraw.Draw(g), c, SS)
        k = 0.62 if rond else 0.5; t = int(W*k); g = g.resize((t,t), Image.LANCZOS)
        y = (W-t)//2 if rond else int(W*0.08)
        im.alpha_composite(g, ((W-t)//2, y))
    im.resize((taille,taille),Image.LANCZOS).save(os.path.join(O, nom+".png"), optimize=True)
NOMS_OSD = "3D audio back12 bookmark calendar channeldown channelup cms dvdmenu eject fastfwd fwd12 guide lyric more pause play playlist playthru random rec rec-recording repeat repeatall repeatone rewind setting skipback skipfwd stop subtitle teletext tempodown tempoup video vis vissetting volumedown volumeup zoom".split()
NOMS_INFO = "browse cast disc extras install more play plot record refresh reminder settings switch timer trailer update version versions video".split()
manque=[]
for n in NOMS_OSD:
    f = glyphe({"repeatall":"repeat","repeatone":"repeat"}.get(n,n)) or manque.append(n)
    rendu("osd-btn-"+n, f, 96, True, False); rendu("osd-btn-"+n+"-focus", f, 96, True, True)
for n in NOMS_INFO:
    f = glyphe(n) or manque.append(n)
    rendu("button-info-"+n, f, 144, False, False); rendu("button-info-"+n+"-focus", f, 144, False, True)
print("icônes :", len(os.listdir(O)), "manquants :", manque)
