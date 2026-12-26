# Icône (512x512) et tuile (768x432) de l'application « Jellyfin » ; la tuile sert aussi de source à la tuile de l'accueil du thème.
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont
ICI = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(ICI, "..", "script.applekodi", "resources")
POLICE = os.path.join(R, "fonts", "Inter-Bold.ttf"); ROUGE = (229, 9, 20); SS = 3          # ROUGE : couleur de l'app (#E50914)

def texte(im, mot, taille, espace):
    """Mot centré, lettres espacées, avec une lueur rouge discrète (dessiné en x3 puis réduit)."""
    W, H = im.size; f = ImageFont.truetype(POLICE, taille * SS); g = Image.new("L", (W * SS * 2, H * SS * 2), 0); d = ImageDraw.Draw(g); x = 0
    for c in mot: d.text((x, 0), c, font=f, fill=255); x += d.textlength(c, font=f) + espace * SS
    g = g.crop(g.getbbox()); m = Image.new("L", (W * SS, H * SS), 0); m.paste(g, ((W * SS - g.width) // 2, (H * SS - g.height) // 2)); g = m
    g = g.resize((W, H), Image.LANCZOS)
    im.paste((120, 0, 8), (0, 0), g.filter(ImageFilter.GaussianBlur(10)).point(lambda p: p * 110 // 255))
    im.paste(ROUGE, (0, 0), g)

def fond(W, H, a, b):
    im = Image.new("RGB", (W, H)); px = im.load()
    for y in range(H):
        for x in range(W):
            k = min(1, .45 * x / W + .55 * y / H); px[x, y] = tuple(round(a[i] * (1 - k) + b[i] * k) for i in range(3))
    return im

t = fond(768, 432, (44, 16, 20), (14, 9, 11)); texte(t, "JELLYFIN", 116, 8); t.save(os.path.join(R, "tuile.png"))
t.save(os.path.join(ICI, "..", "..", "..", "theme", "sources", "images", "tuile-applekodi.png"))
i = Image.new("RGB", (512, 512), (20, 20, 20)); texte(i, "J", 360, 0); i.save(os.path.join(R, "icon.png"))
print("marque ok")
