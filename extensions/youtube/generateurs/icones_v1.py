"""Icônes 96x96 blanches de la v1.0 (dessinées ici, trait arrondi)."""
import math, sys
from PIL import Image, ImageDraw, ImageFont
O=sys.argv[1]; Z=4; B=(255,)*4; POLICE="../jellyfin/script.applekodi/resources/fonts/Inter-Bold.ttf"
def ic(nom,f):
    im=Image.new("RGBA",(96*Z,96*Z),(0,0,0,0)); d=ImageDraw.Draw(im)
    def T(*p,e=7):
        p=[(x*Z,y*Z) for x,y in p]; d.line(p,fill=B,width=e*Z,joint="curve")
        for x,y in p: d.ellipse((x-e*Z/2,y-e*Z/2,x+e*Z/2,y+e*Z/2),fill=B)
    def P(*p,r=0):
        p=[(x*Z,y*Z) for x,y in p]; d.polygon(p,fill=B)
        if r: d.line(p+p[:2],fill=B,width=int(2*r*Z),joint="curve"); [d.ellipse((x-r*Z,y-r*Z,x+r*Z,y+r*Z),fill=B) for x,y in p]
    def C(x,y,r,e=7): d.ellipse(((x-r)*Z,(y-r)*Z,(x+r)*Z,(y+r)*Z),outline=B,width=e*Z)
    def D(x,y,r): d.ellipse(((x-r)*Z,(y-r)*Z,(x+r)*Z,(y+r)*Z),fill=B)
    def R(a,b,c,g,r=10,e=7): d.rounded_rectangle((a*Z,b*Z,c*Z,g*Z),r*Z,outline=B,width=e*Z)
    def A(x,y,r,a,b,e=7): d.arc(((x-r)*Z,(y-r)*Z,(x+r)*Z,(y+r)*Z),a,b,fill=B,width=e*Z)
    def X(t,s,y=48): d.text((48*Z,y*Z),t,font=ImageFont.truetype(POLICE,s*Z),fill=B,anchor="mm")
    f(T,P,C,D,R,A,X); im.resize((96,96),Image.LANCZOS).save(f"{O}/ic_{nom}.png",optimize=True)
L=lambda f:(lambda T,P,C,D,R,A,X:f(T,P,C,D,R,A,X))
def pouce(T,P,s):
    y=lambda v:48+s*(v-48); T(*[(a,y(b)) for a,b in ((34,42),(48,14),(56,18),(54,38),(80,38),(74,78),(34,78),(34,42))]); T((18,y(44)),(18,y(78)))
I={"repeter":lambda T,P,C,D,R,A,X:(T((18,48),(18,32),(70,32)),P((66,18),(84,32),(66,46)),T((78,48),(78,66),(26,66)),P((30,52),(12,66),(30,80))),
"vitesse":lambda T,P,C,D,R,A,X:(A(48,54,34,150,390),T((48,56),(64,36)),D(48,56,7)),
"soustitres":lambda T,P,C,D,R,A,X:(R(10,20,86,76),T((26,50),(42,50)),T((56,50),(70,50)),T((26,63),(54,63)),T((66,63),(70,63))),
"qualite":lambda T,P,C,D,R,A,X:(R(8,20,88,76),X("HQ",34)),
"audio":lambda T,P,C,D,R,A,X:(T((34,70),(34,24),(74,16),(74,60)),D(24,70,12),D(64,62,12)),
"format":lambda T,P,C,D,R,A,X:(R(10,20,86,76),T((26,48),(26,36),(38,36)),T((70,48),(70,60),(58,60))),
"jaimepas":lambda T,P,C,D,R,A,X:pouce(T,P,-1),
"abonner":lambda T,P,C,D,R,A,X:(T((20,68),(28,56),(28,40)),A(48,40,23,180,360),T((68,40),(68,56),(76,68),(20,68)),A(48,74,11,10,170)),
"chaine":lambda T,P,C,D,R,A,X:(C(48,34,18),A(48,88,34,195,345)),
"enregistrer":lambda T,P,C,D,R,A,X:(T((14,26),(64,26)),T((14,46),(64,46)),T((14,66),(44,66)),T((70,54),(70,82)),T((56,68),(84,68))),
"description":lambda T,P,C,D,R,A,X:(C(48,48,36),T((48,46),(48,66)),D(48,31,5)),
"commentaires":lambda T,P,C,D,R,A,X:(R(12,16,84,66,12),P((28,62),(28,84),(50,62)),T((30,34),(66,34),e=6),T((30,48),(54,48),e=6)),
"chapitres":lambda T,P,C,D,R,A,X:[(D(18,y,6),T((36,y),(82,y))) for y in (24,48,72)],
"sponsor":lambda T,P,C,D,R,A,X:(T((48,10),(80,22),(78,52),(48,86),(18,52),(16,22),(48,10)),P((40,32),(64,47),(40,62))),
"minuterie":lambda T,P,C,D,R,A,X:(C(48,52,32),T((48,34),(48,52),(60,60)),T((38,10),(58,10))),
"coche":lambda T,P,C,D,R,A,X:T((16,50),(38,72),(80,26),e=10),
"musique":lambda T,P,C,D,R,A,X:(C(48,48,36),C(48,48,9),A(48,48,23,200,260,5),A(48,48,23,20,80,5)),
"jeux":lambda T,P,C,D,R,A,X:(R(8,28,88,74,22),T((30,42),(30,60)),T((21,51),(39,51)),D(62,57,5),D(72,45,5)),
"actus":lambda T,P,C,D,R,A,X:(R(10,18,86,78,8),T((24,34),(48,34)),T((24,48),(48,48)),T((24,62),(72,62)),R(58,32,74,50,3,6)),
"sport":lambda T,P,C,D,R,A,X:(T((30,14),(66,14),(64,40),(48,54),(32,40),(30,14)),A(28,26,14,80,270),A(68,26,14,270,460),T((48,54),(48,76)),T((32,80),(64,80))),
"direct":lambda T,P,C,D,R,A,X:(D(48,48,9),A(48,48,22,-45,45),A(48,48,22,135,225),A(48,48,38,-45,45),A(48,48,38,135,225)),
"epingle":lambda T,P,C,D,R,A,X:(T((34,14),(62,14)),T((38,14),(36,44),(24,56),(72,56),(60,44),(58,14)),T((48,56),(48,84)))}
def roue(T,P,C,D,R,A,X):
    p=[]
    for k in range(8):
        for da,r in ((-.24,28),(-.15,38),(.15,38),(.24,28)): a=k*math.pi/4+da; p.append((48+r*math.cos(a),48+r*math.sin(a)))
    T(*p,p[0]); C(48,48,12)
I["reglages"]=roue
for n,f in I.items(): ic(n,f)
print(len(I),"icônes")
