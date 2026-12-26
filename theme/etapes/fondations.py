"""Ajoute couleurs, polices et l'include commun du thème Apple Kodi TV (idempotent)."""
import re, sys, os
R = sys.argv[1]
COULEURS = {"tv_texte":"FFFFFFFF","tv_texte2":"99FFFFFF","tv_texte_doux":"CCFFFFFF","tv_texte3":"4DFFFFFF","tv_selection":"EBFFFFFF",
 "tv_texte_sel":"FF1C1C1E","tv_fond":"FF000000","tv_voile":"B3000000","tv_voile_leger":"66000000","tv_focus_eclat":"FFFFFFFF","tv_repos":"E6E6E6E6"}
POLICES = {"tv_vitrine":("SemiBold",76),"tv_ecran":("SemiBold",60),"tv_rangee":("SemiBold",36),"tv_libelle":("Medium",28),
 "tv_libelle_fort":("SemiBold",28),"tv_second":("Regular",24),"tv_second_fort":("Medium",24),"tv_heure":("Medium",30)}
c = os.path.join(R,"colors/Defaults.xml"); t = open(c,encoding="utf8").read()
t = re.sub(r"\s*<!--tv-->.*?<!--/tv-->","",t,flags=re.S)
t = t.replace("</colors>","\t<!--tv-->"+"".join(f'\n\t<color name="{k}">{v}</color>' for k,v in COULEURS.items())+"\n\t<!--/tv-->\n</colors>")
open(c,"w",encoding="utf8").write(t)
f = os.path.join(R,"xml/Font.xml"); t = open(f,encoding="utf8").read()
t = re.sub(r"\s*<!--tv-->.*?<!--/tv-->","",t,flags=re.S)
b = "\n\t\t<!--tv-->"+"".join(f"<font><name>{n}</name><filename>Inter-{g}.ttf</filename><size>{z}</size></font>" for n,(g,z) in POLICES.items())+"<!--/tv-->"
t = t.replace("</fontset>", b+"\n\t</fontset>")
open(f,"w",encoding="utf8").write(t)
i = os.path.join(R,"xml/Includes.xml"); t = open(i,encoding="utf8").read()
if "Includes_TV.xml" not in t: t = t.replace('<include file="Includes_Variables.xml" />','<include file="Includes_Variables.xml" />\n\t<include file="Includes_TV.xml" />')
open(i,"w",encoding="utf8").write(t)
print("fondations ok")
