"""Correctifs ciblés après restyle (audit) : réglages sans effet masqués, textes tronqués, navigation Retour."""
import re, sys
D = sys.argv[1] + "/xml/"
def edit(f, fn):
    p = D + f; s = open(p, encoding="utf8").read(); n = fn(s); assert n != s, f; open(p, "w", encoding="utf8").write(n)
def cacher(s, ids, balise="control"):
    for i in ids:
        s, k = re.subn(r'(<%s [^>]*id="%s"[^>]*>)' % (balise, i), r'\1<visible>false</visible><!--audit : sans effet sur le nouvel accueil-->', s, count=1); assert k, i
    return s
# Menu d'écran de l'accueil : type de menu, image d'étagère, heure, météo, nom du profil n'agissent plus
edit("Home.xml", lambda s: cacher(s, [6101, 6103, 6106, 6107, 6109]).replace("<defaultcontrol>6101</defaultcontrol>", "<defaultcontrol>6102</defaultcontrol>"))
# Réglages du thème : widgets et arrière-plan de l'ancien accueil
edit("SkinSettings.xml", lambda s: cacher(s, [983, 985], "item"))
# Menu contextuel : pas de compteur « (3) » dans le titre
edit("DialogContextMenu.xml", lambda s: s.replace("$INFO[Container(996).NumItems, (,)]", ""))
# Clavier numérique : « Terminé » tenait mal dans 192 px avec la police par défaut
edit("DialogNumeric.xml", lambda s: s.replace('<control type="button" id="21"><!-- DONE button -->', '<control type="button" id="21"><!-- DONE button --><font>tv_second_fort</font><textoffsetx>12</textoffsetx><aligny>center</aligny>', 1))
# Menu d'écran : un ou deux boutons restent, le panneau suit
edit("Home.xml", lambda s: s.replace('value="$LOCALIZE[31557]$INFO[Container(6100).NumItems, (,)]"', 'value="$LOCALIZE[31557]"').replace('<param name="dialogheight" value="550"/>', '<param name="dialogheight" value="300"/>', 1))
