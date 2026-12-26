"""Construit les zips à installer dans Kodi, dans dist/. Fonctionne sous Windows, macOS et Linux (Python 3.12+, pillow, numpy).
  python construire.py                     les deux applications et le thème (sans son zip)
  python construire.py skin.apptv.zip      la même chose, plus le zip du thème (AppTV v1.8.0Alpha3)
TV_SOURCE=... (variable d'environnement) : remplace le contenu Jellyfin de l'accueil par une autre source, pour une démonstration."""
import os, re, shutil, subprocess, sys, zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

RACINE = Path(__file__).resolve().parent; DIST = RACINE / "dist"; THEME = RACINE / "theme"; EXT = RACINE / "extensions"
IGNORES = shutil.ignore_patterns(".DS_Store", "__pycache__")

def lancer(dossier, script, *args):
    # UTF-8 imposé : sous Windows, Python écrirait sinon les fichiers dans l'encodage du système
    subprocess.run([sys.executable, script, *args], cwd=dossier, check=True, stdout=subprocess.DEVNULL, env={**os.environ, "PYTHONUTF8": "1"})

def version(addon): return ET.parse(addon / "addon.xml").getroot().get("version")

def fichiers(dossier): return {f.relative_to(dossier).as_posix(): f for f in sorted(dossier.rglob("*")) if f.is_file() and f.name != ".DS_Store" and "__pycache__" not in f.parts}

def zipper(nom, version, contenu):
    DIST.mkdir(exist_ok=True); z = DIST / f"{nom}-{version}.zip"
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as h:
        for chemin, source in contenu.items():
            if isinstance(source, bytes): h.writestr(f"{nom}/{chemin}", source)
            else: h.write(source, f"{nom}/{chemin}")
    print("zip :", z.relative_to(RACINE))

def application(dossier, nom, *generateurs):
    for script, *args in generateurs: lancer(EXT / dossier, f"generateurs/{script}.py", *args)
    f = fichiers(EXT / dossier / nom)
    for p in f.values():
        if p.suffix == ".py": compile(p.read_bytes(), str(p), "exec")
    zipper(nom, version(EXT / dossier / nom), f)

def theme():
    n = THEME / "construction"; shutil.rmtree(n, ignore_errors=True); (n / "media/tv/btn").mkdir(parents=True)
    for d in ("xml", "colors"): shutil.copytree(THEME / "sources/apptv" / d, n / d, ignore=IGNORES)
    a = (THEME / "sources/apptv/addon.xml").read_text(encoding="utf8"); b = a.replace('<addon id="skin.apptv" name="AppTV" provider-name="Wyrm"', '<addon id="skin.applekodi.tv" name="Apple Kodi TV" provider-name="Wyrm (AppTV), adapté"')
    assert a != b, "addon.xml d'AppTV inattendu"; (n / "addon.xml").write_text(b, encoding="utf8")
    m = "construction/media/tv"
    for script, *args in (("textures", m), ("icones", m + "/btn"), ("textures_v2", m), ("fondations", "construction")): lancer(THEME, f"etapes/{script}.py", *args)
    for f in (THEME / "sources/fenetres").glob("*.xml"): shutil.copy(f, n / "xml")
    lancer(THEME, "etapes/gen_accueil.py", "construction", "sources/apptv")
    for script in ("restyle", "correctifs", "vues_v2", "sans_jellycon", "quitter", "parametres"): lancer(THEME, f"etapes/{script}.py", "construction")
    for f in (*n.glob("xml/*.xml"), *n.glob("colors/*.xml")): ET.parse(f)
    print("thème construit : theme/construction")

def zip_theme(apptv):
    """AppTV d'origine + icônes modifiées et polices + construction/ + police Inter."""
    n = THEME / "construction"; v = version(n)
    with zipfile.ZipFile(apptv) as z: c = {i.filename.removeprefix("skin.apptv/"): z.read(i) for i in z.infolist() if not i.is_dir() and i.filename.startswith("skin.apptv/")}
    if "addon.xml" not in c or ET.fromstring(c["addon.xml"]).get("version") != v: sys.exit(f"Il faut le fichier skin.apptv.zip d'AppTV {v}.")
    c = {k: v for k, v in c.items() if not k.startswith("extras/homeicons/")}      # sources/ a les siennes, sans les logos de marques
    for d in ("extras", "fonts"): c |= {f"{d}/{k}": f for k, f in fichiers(THEME / "sources/apptv" / d).items()}
    c |= fichiers(n) | {f"fonts/{f.name}": f for f in (EXT / "jellyfin/script.applekodi/resources/fonts").glob("Inter-*.ttf")}
    zipper("skin.applekodi.tv", v, c)

if __name__ == "__main__":
    if len(sys.argv) > 2 or sys.argv[1:] and not zipfile.is_zipfile(sys.argv[1]): sys.exit(__doc__)
    e = "resources/skins/Default"
    application("jellyfin", "script.applekodi", ("gen_connexion", "script.applekodi/" + e), ("gen_xml",), ("gen_episodes",), ("gen_lecteur",))
    application("youtube", "script.applekodi.youtube", ("gen_yt", f"script.applekodi.youtube/{e}/1080i"), ("icones_v1", f"script.applekodi.youtube/{e}/media"))
    theme()
    if sys.argv[1:]: zip_theme(sys.argv[1])
    else: print("Pour le zip du thème : python construire.py skin.apptv.zip")
