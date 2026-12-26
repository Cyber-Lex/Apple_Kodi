"""Textures v2 Apple Kodi TV : fonds d'ambiance sans bandes, verre lumineux, icônes pleines, reflets de vignettes.
Usage : python3 textures_v2.py <media/tv>   (à lancer après textures.py, remplace certains fichiers)"""
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops
O = sys.argv[1]; ICI = os.path.dirname(os.path.abspath(__file__)); SS = 4
rng = np.random.default_rng(7)
def sauver(im, nom, **k): im.save(os.path.join(O, nom), optimize=True, **k)

# ---------- Fonds d'ambiance 1920x1080 : rubans de lumière, tramés (aucune bande visible) ----------
def fond(nom, base, c1, c2, graine):
    W, H = 1920, 1080
    y, x = np.mgrid[0:H, 0:W].astype(np.float32); u = x/W; v = y/H
    r = np.random.default_rng(graine); im = np.zeros((H, W, 3), np.float32) + np.array(base, np.float32)
    c1 = np.array(c1, np.float32); c2 = np.array(c2, np.float32)
    halo = np.exp(-(((u-.74)/.42)**2 + ((v-.22)/.5)**2))[..., None]; im += c1*halo*.55
    for k in range(5):
        a, f, p = r.uniform(.05, .11), r.uniform(.7, 1.5), r.uniform(0, 6.28)
        crete = .16 + k*.13 + a*np.sin(u*f*6.28+p) + .04*np.sin(u*f*11+p*2) - .22*(u-.5)
        d = v - crete; coul = c1*(1-k/4) + c2*(k/4)
        lum = np.where(d > 0, np.exp(-d/.16), np.exp(d/.012))   # arête nette au-dessus, traîne douce dessous
        im += coul*(lum*(.22+.5*np.clip(u*1.15-.1, 0, 1)))[..., None]*.62
    im *= (1 - .55*np.clip((v-.45)/.55, 0, 1)**1.2)[..., None]   # bas plus sombre (dock)
    im = 255*(1-np.exp(-im/150))
    im += rng.normal(0, 1.1, (H, W, 1))                           # grain : casse les bandes
    Image.fromarray(np.clip(im, 0, 255).astype(np.uint8)).save(os.path.join(O, nom), quality=91, subsampling=0)
fond("fond-defaut.jpg",     (7, 8, 13),  (30, 36, 66),  (20, 18, 46), 3)   # sert aussi derrière les listes : discret
fond("fond-applekodi.jpg",  (14, 5, 8),   (190, 22, 40),  (92, 10, 62),  11)
fond("fond-youtube.jpg",    (15, 7, 7),   (205, 40, 34),  (120, 40, 20), 5)
fond("fond-videos.jpg",     (6, 10, 22),  (40, 110, 230), (50, 46, 170), 8)
fond("fond-favoris.jpg",    (16, 10, 5),  (220, 140, 40), (170, 56, 40), 21)
fond("fond-musique.jpg",    (16, 6, 13),  (225, 56, 100), (110, 40, 170), 14)
fond("fond-addons.jpg",     (5, 14, 16),  (30, 165, 160), (20, 80, 150), 17)
fond("fond-neutre.jpg",     (11, 12, 14), (104, 110, 124), (56, 60, 74), 9)

# ---------- Voile de vitrine : un seul calque (gauche + bas), l'image garde ses couleurs ----------
W, H = 960, 540; y, x = np.mgrid[0:H, 0:W].astype(np.float32); u = x/(W-1); v = y/(H-1)
def voile(nom, g, b, plancher):
    a = 1 - (1-g*np.clip(1-u/.68, 0, 1)**1.3)*(1-b*np.clip((v-.34)/.66, 0, 1)**1.25)*(1-plancher)
    a = np.clip(a*255 + rng.uniform(-.5, .5, a.shape), 0, 255).astype(np.uint8)
    z = np.zeros_like(a); sauver(Image.fromarray(np.dstack([z, z, z, a])), nom)
voile("voile-dock.png", .82, .62, .04); voile("voile-rangees.png", .84, .92, .10)

# ---------- Verre du dock : teinte claire, arête supérieure lumineuse ----------
def masque(w, h, r): 
    m = Image.new("L", (w*SS, h*SS), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w*SS-1, h*SS-1), r*SS, fill=255); return m
def anneau(w, h, r, ep=1.0):
    m = masque(w, h, r); i = Image.new("L", m.size, 0); e = int(ep*SS)
    ImageDraw.Draw(i).rounded_rectangle((e, e, w*SS-1-e, h*SS-1-e), r*SS-e, fill=255)
    return ImageChops.subtract(m, i).resize((w, h), Image.LANCZOS)
def verre(nom, w, h, r, coul, haut, bas, la, lb):
    m = np.asarray(masque(w, h, r).resize((w, h), Image.LANCZOS), np.float32)/255
    ann = np.asarray(anneau(w, h, r, 1.25), np.float32)/255
    t = np.linspace(0, 1, h)[:, None]; af = m*(haut*(1-t)+bas*t); al = ann*(la*(1-t)**1.4 + lb)
    a = al + af*(1-al); rgb = np.zeros((h, w, 3)); 
    for i in range(3): rgb[..., i] = np.where(a > 0, (255*al + coul[i]*af*(1-al))/np.maximum(a, 1e-6), 255)
    sauver(Image.fromarray(np.dstack([rgb, a*255]).round().clip(0, 255).astype(np.uint8)), nom)
verre("verre-dock.png", 160, 256, 44, (84, 86, 98), .44, .36, .38, .09)

# ---------- Ombre portée du focus (cadre 88 px autour de l'élément, border=132) ----------
im = Image.new("RGBA", (352, 352), (0, 0, 0, 0)); ImageDraw.Draw(im).rounded_rectangle((90, 106, 261, 279), 24, fill=(0, 0, 0, 215))
sauver(im.filter(ImageFilter.GaussianBlur(24)), "ombre-focus.png")

# ---------- Reflets des vignettes : liseré permanent, éclat au focus ----------
for w, h in ((304, 171), (384, 216), (232, 348), (196, 294), (232, 232), (196, 196)):
    if h >= w: sauver(Image.merge("RGBA", [Image.new("L", (w, h), 255)]*3 + [masque(w, h, 24).resize((w, h), Image.LANCZOS)]), f"masque-{w}x{h}.png")
    ann = np.asarray(anneau(w, h, 24, 1.25), np.float32)/255; t = np.linspace(0, 1, h)[:, None]
    a = ann*(.34*(1-t)**1.5+.10); b = np.full((h, w, 3), 255, np.uint8)
    sauver(Image.fromarray(np.dstack([b, (a*255).astype(np.uint8)])), f"lisere-{w}x{h}.png")
    m = np.asarray(masque(w, h, 24).resize((w, h), Image.LANCZOS), np.float32)/255
    y, x = np.mgrid[0:h, 0:w]; e = np.clip(1-np.hypot((x-w*.28)/(w*.85), (y+h*.18)/(h*.95)), 0, 1)**1.3*.34
    a = np.maximum(m*e, ann*(.55*(1-t)+.12)); sauver(Image.fromarray(np.dstack([b, (a*255).astype(np.uint8)])), f"eclat-{w}x{h}.png")
# Pied de vignette : dégradé sombre sous le logo ou la barre de progression
w, h = 384, 216; m = np.asarray(masque(w, h, 24).resize((w, h), Image.LANCZOS), np.float32)/255
t = np.linspace(0, 1, h)[:, None]; a = m*(.78*np.clip((t-.42)/.58, 0, 1)**1.3); z = np.zeros((h, w, 3), np.uint8)
sauver(Image.fromarray(np.dstack([z, (a*255).astype(np.uint8)])), "pied-384x216.png")
a = m*(.60*np.clip((t-.78)/.22, 0, 1)); sauver(Image.fromarray(np.dstack([z, (a*255).astype(np.uint8)])), "pied-court-384x216.png")

# ---------- Icônes d'apps 608x342 (nettes même agrandies) ----------
IW, IH = 608, 342; Z = 3; B = 255
def tuile(nom, c1, c2, glyphe, ombre=70):
    y, x = np.mgrid[0:IH, 0:IW].astype(np.float32); t = np.clip(.25*x/IW+.85*y/IH, 0, 1)[..., None]
    im = np.array(c1, np.float32)*(1-t)+np.array(c2, np.float32)*t
    lum = np.clip(1-np.hypot((x-IW*.3)/(IW*.75), (y+IH*.1)/(IH*.9)), 0, 1)[..., None]; im += (255-im)*lum*.20
    im += rng.normal(0, .8, im.shape[:2]+(1,)); fond = Image.fromarray(im.clip(0, 255).astype(np.uint8)).convert("RGBA")
    g = Image.new("L", (IW*Z, IH*Z), 0); glyphe(ImageDraw.Draw(g), IW*Z/2, IH*Z/2, 2*Z); g = g.resize((IW, IH), Image.LANCZOS)
    o = ImageChops.offset(g, 0, 6).filter(ImageFilter.GaussianBlur(9)).point(lambda p: p*ombre//255)
    fond.paste((0, 0, 0), (0, 0), o)
    deg = np.linspace(255, 226, IH)[:, None]*np.ones((1, IW)); blanc = Image.fromarray(np.dstack([deg]*3).astype(np.uint8))
    fond.paste(blanc, (0, 0), g); sauver(fond.convert("RGB"), nom)
def poly_arrondi(d, pts, r, f=B):
    """Polygone aux angles arrondis (pts = centres des arrondis)."""
    d.polygon(pts, fill=f); d.line(pts+pts[:2], fill=f, width=int(2*r), joint="curve")
    for px, py in pts: d.ellipse((px-r, py-r, px+r, py+r), fill=f)
def trait(d, pts, e, f=B):
    d.line(pts, fill=f, width=int(e), joint="curve")
    for px, py in pts: d.ellipse((px-e/2, py-e/2, px+e/2, py+e/2), fill=f)
def g_lecture(d, cx, cy, s): poly_arrondi(d, [(cx-18*s, cy-27*s), (cx+29*s, cy), (cx-18*s, cy+27*s)], 8*s)
def g_etoile(d, cx, cy, s):
    cy += 3*s; pts = []
    for i in range(10):
        R = 37*s if i % 2 == 0 else 18.5*s; a = i*math.pi/5; pts.append((cx+R*math.sin(a), cy-R*math.cos(a)))
    poly_arrondi(d, pts, 4.5*s)
def g_loupe(d, cx, cy, s):
    x, y, r = cx-7*s, cy-7*s, 27*s; d.ellipse((x-r, y-r, x+r, y+r), outline=B, width=int(8.5*s)); trait(d, [(x+r*.75, y+r*.75), (x+r*1.62, y+r*1.62)], 10.5*s)
def g_note(d, cx, cy, s):
    cx += 3*s
    poly_arrondi(d, [(cx-15*s, cy-27*s), (cx+25*s, cy-35*s), (cx+25*s, cy-26*s), (cx-15*s, cy-18*s)], 3*s)
    trait(d, [(cx-15*s, cy-24*s), (cx-15*s, cy+24*s)], 6*s); trait(d, [(cx+25*s, cy-32*s), (cx+25*s, cy+16*s)], 6*s)
    for x, y in ((cx-24*s, cy+25*s), (cx+16*s, cy+17*s)):
        e = [(x+(13*math.cos(a)*math.cos(-.35)-9.5*math.sin(a)*math.sin(-.35))*s, y+(13*math.cos(a)*math.sin(-.35)+9.5*math.sin(a)*math.cos(-.35))*s) for a in np.linspace(0, 2*math.pi, 60)]
        d.polygon(e, fill=B)
def g_grille(d, cx, cy, s):
    c, g = 28*s, 8*s
    for i in (0, 1):
        for j in (0, 1):
            x, y = cx-c-g/2+i*(c+g), cy-c-g/2+j*(c+g); d.rounded_rectangle((x, y, x+c, y+c), 8.5*s, fill=B)
def g_roue(d, cx, cy, s):
    n = 8; pts = []
    for k in range(n):
        a = k*2*math.pi/n
        for da, r in ((-.235, 27), (-.15, 37), (.15, 37), (.235, 27)): pts.append((cx+r*s*math.cos(a+da), cy+r*s*math.sin(a+da)))
    poly_arrondi(d, pts, 2.5*s); r = 28*s; d.ellipse((cx-r, cy-r, cx+r, cy+r), fill=B)
    r = 13.5*s; d.ellipse((cx-r, cy-r, cx+r, cy+r), fill=0)
def g_marche(d, cx, cy, s):
    r = 33*s; cy += 3*s; e = 8.5*s; d.arc((cx-r, cy-r, cx+r, cy+r), -52, 232, fill=B, width=int(e))
    for a in (-52, 232): q = math.radians(a); x, y = cx+(r-e/2)*math.cos(q), cy+(r-e/2)*math.sin(q); d.ellipse((x-e/2, y-e/2, x+e/2, y+e/2), fill=B)
    trait(d, [(cx, cy-37*s), (cx, cy-4*s)], e)
tuile("app-videos.png", (64, 142, 255), (24, 62, 206), g_lecture)
tuile("app-favoris.png", (255, 190, 64), (240, 118, 22), g_etoile)
tuile("app-recherche.png", (126, 130, 144), (62, 65, 76), g_loupe)
tuile("app-musique.png", (255, 96, 120), (226, 28, 72), g_note)
tuile("app-addons.png", (60, 214, 200), (12, 128, 158), g_grille)
tuile("app-reglages.png", (160, 164, 174), (88, 91, 102), g_roue)
tuile("app-extinction.png", (84, 86, 98), (36, 37, 44), g_marche)

# ---------- Tuile Apple Kodi TV : le mot-symbole existant, sur un fond rouge profond plus lisible ----------
src = os.path.join(ICI, "..", "sources", "images", "tuile-applekodi.png")
t = np.asarray(Image.open(src).convert("RGB").resize((IW, IH), Image.LANCZOS), np.float32)
al = np.clip((t[..., 0]-t[..., 1:].max(-1)-70)/95, 0, 1)                      # détourage du lettrage rouge
al = Image.fromarray((al*255).astype(np.uint8))
y, x = np.mgrid[0:IH, 0:IW].astype(np.float32); k = np.clip(.3*x/IW+.8*y/IH, 0, 1)[..., None]
f = np.array((226, 24, 40), np.float32)*(1-k)+np.array((104, 4, 22), np.float32)*k
f += (255-f)*(np.clip(1-np.hypot((x-IW*.3)/(IW*.75), (y+IH*.1)/(IH*.9)), 0, 1)**1.2)[..., None]*.22
f = Image.fromarray(f.clip(0, 255).astype(np.uint8)).convert("RGB")
f.paste((40, 0, 6), (0, 0), ImageChops.offset(al, 0, 5).filter(ImageFilter.GaussianBlur(8)).point(lambda p: p*150//255)); f.paste((255, 255, 255), (0, 0), al)
sauver(f, "app-applekodi.png")
# Repère « vu » : coche blanche sur pastille sombre
g = Image.new("RGBA", (36*SS, 36*SS), (0, 0, 0, 0)); d = ImageDraw.Draw(g); d.ellipse((SS, SS, 35*SS, 35*SS), fill=(20, 20, 24, 190))
trait(d, [(11*SS, 18.5*SS), (16*SS, 23.5*SS), (25.5*SS, 13*SS)], 3.2*SS, (255, 255, 255, 255)); sauver(g.resize((36, 36), Image.LANCZOS), "vu.png")
print("textures v2 ok")
