"""Remplace les derniers contenus JellyCon d'AppTV par ceux d'Apple Kodi TV, et met les polices d'Apple Kodi TV dans le thème."""
import re, sys
N = sys.argv[1]; p = N + "/xml/Includes_Shelf.xml"; s = open(p, encoding="utf8").read(); k = iter(("films", "episodes"))
s = re.sub(r"plugin://plugin\.video\.jellycon/[^<]*", lambda m: f"plugin://script.applekodi/?rangee={next(k)}&amp;maj=$INFO[Window(Home).Property(applekodi.maj)]", s); open(p, "w", encoding="utf8").write(s)
src = open("../extensions/jellyfin/script.applekodi/resources/lib/police.py", encoding="utf8").read(); d = {}
exec(src[src.index("TAILLES"):src.index("def fichier")], d)
b = "<!--applekodi-->" + "".join(f"<font><name>{n}</name><filename>Inter-{g}.ttf</filename><size>{z}</size>{d['ESPACE'].get(n, '')}</font>" for n, (g, z) in d["TAILLES"].items()) + "<!--/applekodi-->"
p = N + "/xml/Font.xml"; s = open(p, encoding="utf8").read(); s, n = re.subn(r"<!--applekodi-->.*?<!--/applekodi-->", lambda m: b, s, flags=re.S); open(p, "w", encoding="utf8").write(s); print("sans JellyCon ;", n, "jeux de polices")
