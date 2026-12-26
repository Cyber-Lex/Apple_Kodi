"""Génère les textures du thème Apple Kodi TV (verre, ombres, masques, icônes au trait fin)."""
import math, os, sys
from PIL import Image, ImageDraw, ImageFilter
O = sys.argv[1]; os.makedirs(O, exist_ok=True)
SS = 4  # suréchantillonnage pour l'anticrénelage
def sauver(im, nom): im.save(os.path.join(O, nom), optimize=True)
def arrondi(w, h, r, rempl, contour=None, ep=0):
    im = Image.new("RGBA", (w*SS, h*SS), (0,0,0,0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0,0,w*SS-1,h*SS-1), r*SS, fill=rempl)
    if contour: d.rounded_rectangle((0,0,w*SS-1,h*SS-1), r*SS, outline=contour, width=ep*SS)
    return im.resize((w,h), Image.LANCZOS)
# Verre sombre : noir 60 %, liseré blanc 13 % (border=48)
sauver(arrondi(160,160,40,(0,0,0,153),(255,255,255,33),1), "verre.png")
# Verre plus dense pour les dialogues (border=48)
sauver(arrondi(160,160,40,(28,28,30,242),(255,255,255,30),1), "verre-dense.png")
# Pilule pleine blanche (border=36) : sélection, boutons
sauver(arrondi(96,72,36,(255,255,255,255)), "pilule.png")
sauver(arrondi(96,72,36,(255,255,255,26)), "pilule-repos.png")
# Barre de progression fine
sauver(arrondi(24,8,4,(255,255,255,70)), "barre-fond.png")
sauver(arrondi(24,8,4,(255,255,255,235)), "barre-plein.png")
# Masques arrondis rayon 24 aux tailles réelles
for w,h in ((304,171),(384,216)): sauver(arrondi(w,h,24,(255,255,255,255)), f"masque-{w}x{h}.png")
# Ombre douce (border=64) : rectangle arrondi flouté
def ombre(nom, a):
    im = Image.new("RGBA",(256,256),(0,0,0,0)); d=ImageDraw.Draw(im)
    d.rounded_rectangle((52,60,204,212),24,fill=(0,0,0,a)); sauver(im.filter(ImageFilter.GaussianBlur(18)), nom)
ombre("ombre.png", 190)
# Dégradés
def degrade(nom, w, h, f, vertical=True):
    im = Image.new("RGBA",(w,h)); p=im.load()
    for y in range(h):
        for x in range(w):
            t = (y/(h-1)) if vertical else (x/(w-1)); p[x,y]=(0,0,0,int(255*f(t)))
    sauver(im, nom)
degrade("degrade-bas.png", 8, 512, lambda t: 0.82*(t**1.6))
degrade("degrade-haut.png", 8, 256, lambda t: 0.55*((1-t)**1.8))
degrade("degrade-gauche.png", 512, 8, lambda t: 0.65*((1-t)**1.5), vertical=False)
sauver(Image.new("RGBA",(8,8),(0,0,0,255)), "noir.png")
sauver(Image.new("RGBA",(8,8),(255,255,255,255)), "blanc.png")
# Fonds par défaut (dégradés sombres discrets)
def fond(nom, c1, c2, c3):
    W,H=640,360; im=Image.new("RGB",(W,H)); p=im.load()
    for y in range(H):
        for x in range(W):
            dx,dy=(x-W*0.72)/W,(y-H*0.25)/H; t=min(1,math.hypot(dx,dy)*1.6)
            c=[int(c1[i]*(1-t)+c2[i]*t) for i in range(3)]; u=y/H; c=[int(c[i]*(1-u*0.6)+c3[i]*u*0.6) for i in range(3)]
            p[x,y]=tuple(c)
    im=im.filter(ImageFilter.GaussianBlur(6)).resize((1280,720),Image.BICUBIC); im.save(os.path.join(O,nom),quality=90)
fond("fond-defaut.jpg",(46,52,78),(14,15,22),(0,0,0))
fond("fond-youtube.jpg",(96,22,24),(18,10,12),(0,0,0))
# Icônes d'apps 304x171 : dégradé + pictogramme au trait fin arrondi
W,H=304,171
def icone(nom, c1, c2, dessin):
    im=Image.new("RGB",(W*SS,H*SS)); d=ImageDraw.Draw(im)
    for y in range(H*SS):
        t=y/(H*SS); d.line([(0,y),(W*SS,y)],fill=tuple(int(c1[i]*(1-t)+c2[i]*t) for i in range(3)))
    g=Image.new("RGBA",(W*SS,H*SS),(0,0,0,0)); dessin(ImageDraw.Draw(g), W*SS/2, H*SS/2, SS)
    im.paste(g,(0,0),g); sauver(im.resize((W,H),Image.LANCZOS), nom)
B=(255,255,255,255); E=5  # épaisseur du trait (px à 1x)
def ligne(d,pts,s,ferme=False):
    if ferme: pts=pts+[pts[0],pts[1]]
    d.line(pts,fill=B,width=E*s,joint="curve")
    for x,y in pts: d.ellipse((x-E*s/2,y-E*s/2,x+E*s/2,y+E*s/2),fill=B)
def lecture(d,cx,cy,s):
    r=34*s; pts=[(cx-r*0.55,cy-r),(cx+r*0.95,cy),(cx-r*0.55,cy+r)]; ligne(d,pts,s,True)
def etoile(d,cx,cy,s):
    R,r=40*s,17*s; pts=[(cx+(R if i%2==0 else r)*math.sin(i*math.pi/5),cy-(R if i%2==0 else r)*math.cos(i*math.pi/5)) for i in range(10)]; ligne(d,pts,s,True)
def loupe(d,cx,cy,s):
    r=24*s; x,y=cx-8*s,cy-8*s; d.ellipse((x-r,y-r,x+r,y+r),outline=B,width=E*s); ligne(d,[(x+r*0.72,y+r*0.72),(x+r*1.6,y+r*1.6)],s)
def note(d,cx,cy,s):
    ligne(d,[(cx-14*s,cy+22*s),(cx-14*s,cy-30*s),(cx+24*s,cy-38*s),(cx+24*s,cy+14*s)],s)
    for x,y in ((cx-24*s,cy+24*s),(cx+14*s,cy+16*s)): d.ellipse((x-11*s,y-9*s,x+11*s,y+9*s),fill=B)
def grille(d,cx,cy,s):
    c=26*s; g=8*s
    for i in (-1,1):
        for j in (-1,1):
            x0=cx+(g/2 if i>0 else -g/2-c); y0=cy+(g/2 if j>0 else -g/2-c); d.rounded_rectangle((x0,y0,x0+c,y0+c),7*s,outline=B,width=E*s)
def roue(d,cx,cy,s):
    R1,R2,n=40*s,31*s,8; pts=[]
    for k in range(n*4):
        a=k*2*math.pi/(n*4); r=R1 if (k%4) in (0,1) else R2; pts.append((cx+r*math.cos(a+math.pi/(n*4)),cy+r*math.sin(a+math.pi/(n*4))))
    ligne(d,pts,s,True); r=12*s; d.ellipse((cx-r,cy-r,cx+r,cy+r),outline=B,width=E*s)
def marche(d,cx,cy,s):
    r=32*s; d.arc((cx-r,cy-r+4*s,cx+r,cy+r+4*s),-55,235,fill=B,width=E*s); ligne(d,[(cx,cy-36*s),(cx,cy-4*s)],s)
icone("app-videos.png",(40,84,190),(14,34,96),lecture)
icone("app-favoris.png",(222,150,40),(170,92,18),etoile)
icone("app-recherche.png",(72,72,78),(32,32,36),loupe)
icone("app-musique.png",(232,70,92),(150,24,52),note)
icone("app-addons.png",(30,150,160),(10,82,98),grille)
icone("app-reglages.png",(110,112,120),(52,54,60),roue)
icone("app-extinction.png",(56,56,62),(22,22,26),marche)
print("ok", len(os.listdir(O)))
# --- Lot b et suivants ---
sauver(arrondi(72,72,18,(255,255,255,235)), "selection.png")          # border=24
sauver(arrondi(72,72,18,(255,255,255,40)), "selection-repos.png")
sauver(arrondi(72,72,18,(255,255,255,22)), "touche.png")              # touches du clavier
im = Image.new("RGBA",(16,6),(0,0,0,0)); d = ImageDraw.Draw(im); d.line([(0,3),(15,3)], fill=(255,255,255,40)); sauver(im, "separateur.png")
sauver(arrondi(8,32,4,(255,255,255,26)), "defil-fond.png")
sauver(arrondi(8,32,4,(255,255,255,110)), "defil-curseur.png")
sauver(arrondi(8,32,4,(255,255,255,230)), "defil-curseur-focus.png")
im = Image.new("RGBA",(24*SS,24*SS),(0,0,0,0)); ImageDraw.Draw(im).ellipse((1*SS,1*SS,23*SS,23*SS), fill=(255,255,255,255)); sauver(im.resize((24,24),Image.LANCZOS), "curseur.png")
im = Image.new("RGBA",(96*SS,96*SS),(0,0,0,0)); ImageDraw.Draw(im).arc((6*SS,6*SS,90*SS,90*SS), 0, 280, fill=(255,255,255,205), width=6*SS); sauver(im.resize((96,96),Image.LANCZOS), "anneau.png")
def pictogramme(nom, dessin, t=96):
    g = Image.new("RGBA",(t*SS,t*SS),(0,0,0,0)); dessin(ImageDraw.Draw(g), t*SS/2, t*SS/2, SS*t/96); sauver(g.resize((t,t),Image.LANCZOS), nom)
def hp(d,cx,cy,s, ondes=2, barre=False):
    pts=[(cx-34*s,cy-12*s),(cx-18*s,cy-12*s),(cx-2*s,cy-28*s),(cx-2*s,cy+28*s),(cx-18*s,cy+12*s),(cx-34*s,cy+12*s)]
    d.polygon(pts, fill=B)
    for k in range(ondes): r=(16+14*k)*s; d.arc((cx+2*s-r,cy-r,cx+2*s+r,cy+r),-45,45,fill=B,width=int(6*s))
    if barre: d.line([(cx+12*s,cy-16*s),(cx+40*s,cy+16*s)],fill=B,width=int(6*s)); d.line([(cx+40*s,cy-16*s),(cx+12*s,cy+16*s)],fill=B,width=int(6*s))
pictogramme("vol.png", lambda d,cx,cy,s: hp(d,cx,cy,s,2))
pictogramme("vol-muet.png", lambda d,cx,cy,s: hp(d,cx,cy,s,0,True))
def pause(d,cx,cy,s):
    for x in (-14,14): d.rounded_rectangle((cx+x*s-6*s,cy-28*s,cx+x*s+6*s,cy+28*s),4*s,fill=B)
def lect(d,cx,cy,s): d.polygon([(cx-18*s,cy-30*s),(cx+30*s,cy),(cx-18*s,cy+30*s)],fill=B)
def avance(d,cx,cy,s,sens=1):
    for o in (-22,10): d.polygon([(cx+sens*(o-4)*s,cy-24*s),(cx+sens*(o+26)*s,cy),(cx+sens*(o-4)*s,cy+24*s)],fill=B)
pictogramme("etat-pause.png", pause); pictogramme("etat-lecture.png", lect)
pictogramme("etat-avance.png", avance); pictogramme("etat-recul.png", lambda d,cx,cy,s: avance(d,cx,cy,s,-1))
def info(d,cx,cy,s):
    r=36*s; d.ellipse((cx-r,cy-r,cx+r,cy+r),outline=B,width=int(5*s)); d.rounded_rectangle((cx-4*s,cy-6*s,cx+4*s,cy+22*s),3*s,fill=B); d.ellipse((cx-5*s,cy-22*s,cx+5*s,cy-12*s),fill=B)
pictogramme("info.png", info)
print("ok lot b", len(os.listdir(O)))
sauver(Image.new("RGBA",(8,8),(0,0,0,0)), "transparent.png")
im = Image.new("RGBA",(4,20),(0,0,0,0))
for y in range(4,16):
    for x in range(1,3): im.putpixel((x,y),(255,255,255,170))
sauver(im, "repere.png")
# Grande icône Réglages (écran Paramètres)
def grande_roue(nom, t=420):
    g = Image.new("RGBA",(t*SS,t*SS),(0,0,0,0)); d = ImageDraw.Draw(g); cx = cy = t*SS/2; s = SS*4.2
    R1,R2,n = 40*s,31*s,8; pts = []
    for k in range(n*4):
        a = k*2*math.pi/(n*4); r = R1 if (k%4) in (0,1) else R2; pts.append((cx+r*math.cos(a+math.pi/(n*4)), cy+r*math.sin(a+math.pi/(n*4))))
    d.line(pts+pts[:2], fill=(255,255,255,235), width=int(5*s), joint="curve")
    r = 12*s; d.ellipse((cx-r,cy-r,cx+r,cy+r), outline=(255,255,255,235), width=int(5*s))
    sauver(g.resize((t,t),Image.LANCZOS), nom)
grande_roue("grand-reglages.png")
im = Image.new("RGBA",(20*SS,20*SS),(0,0,0,0)); ImageDraw.Draw(im).ellipse((2*SS,2*SS,18*SS,18*SS), fill=(255,255,255,220)); sauver(im.resize((20,20),Image.LANCZOS), "point.png")
sauver(Image.new("RGBA",(8,24),(0,0,0,0)), "transparent-24.png")
