"""Ajoute la police Inter au thème actif (un addon ne peut pas charger la sienne)."""
import os, re, shutil
import xbmc, xbmcvfs
from .api import CHEMIN, journal
TAILLES = {"vf_marque": ("Bold", 29), "vf_nav": ("SemiBold", 17), "vf_bouton": ("Bold", 19), "vf_badge": ("Bold", 14), "vf_petit": ("Bold", 13), "vf_petit_fin": ("Medium", 15), "vf_meta": ("Medium", 17),
           "vf_meta_gras": ("Bold", 17), "vf_texte": ("Regular", 17), "vf_resume": ("Regular", 20), "vf_rang": ("Bold", 25), "vf_heros": ("Bold", 64), "vf_carte": ("Bold", 18),
           "vf_cx_titre": ("Bold", 56), "vf_cx_texte": ("Regular", 28), "vf_cx_fort": ("SemiBold", 28), "vf_cx_petit": ("Medium", 24), "vf_cx_code": ("Bold", 110), "vf_cx_lettre": ("Bold", 72)}
ESPACE = {"vf_resume": "<linespacing>1.25</linespacing>"}
def fichier():
    import xml.etree.ElementTree as E
    s = xbmcvfs.translatePath("special://skin/"); d = [r.get("folder") for r in E.parse(os.path.join(s, "addon.xml")).iter("res")]
    return s, next((p for p in (os.path.join(s, x, "Font.xml") for x in d) if os.path.exists(p)), None)
def presente():
    try:
        s, f = fichier(); return bool(f) and all(f"<name>{n}</name>" in open(f, encoding="utf8").read() for n in TAILLES)
    except Exception: return False
def installer():
    s, f = fichier()
    if not f or not os.access(f, os.W_OK): return False
    t = open(f, encoding="utf8").read()
    if not os.path.exists(f + ".avant-applekodi"): shutil.copy(f, f + ".avant-applekodi")
    t = re.sub(r"\s*<!--applekodi-->.*?<!--/applekodi-->", "", t, flags=re.S)
    for g in {v[0] for v in TAILLES.values()}: shutil.copy(os.path.join(CHEMIN, "resources/fonts", f"Inter-{g}.ttf"), os.path.join(s, "fonts"))
    b = "\n\t\t<!--applekodi-->" + "".join(f"<font><name>{n}</name><filename>Inter-{g}.ttf</filename><size>{z}</size>{ESPACE.get(n, '')}</font>" for n, (g, z) in TAILLES.items()) + "<!--/applekodi-->\n\t"
    open(f, "w", encoding="utf8").write(t.replace("</fontset>", b + "</fontset>")); journal("police ajoutée au thème"); xbmc.executebuiltin("ReloadSkin()"); return True
