"""Beyond Limits 0.2.0 original icon renderer, with a standalone atlas entry point.

Requires Pillow >= 10 and DejaVu Sans Bold. Run `python orig-artwork.py`.
Set BL_FONT to a font file path if the font is not installed system-wide.
"""
from math import cos, sin, pi
from random import Random
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops, ImageOps
from pathlib import Path
import os

ROOT = Path(__file__).resolve().parent
FONT = os.environ.get("BL_FONT", "DejaVuSans-Bold.ttf")
ROLES = {"swarm":"SW","line":"LN","picket":"PD","artillery":"AR","carrier":"CV",
         "torpedo":"TP","platform":"DF","paladin_line":"PL","buffer":"B+","debuffer":"B-"}


def art(kind, tier):
    rng = Random(kind)
    hue = (84,225,255)
    if kind.startswith("psi") or kind in ("unity","art","assembly","felab"):
        hue = (209,112,255)
    elif kind in ("forge","feforge","alloys","laser","torpedo","missile","matter","drive"):
        hue = (255,115,46)
    elif kind in ("lance","silo","fesilo","energy","armor","dyson","stations","coordination"):
        hue = (255,210,83)
    elif kind in ("districts","worlds","expand","lab","sensor"):
        hue = (72,255,181)
    def tint(f):
        return tuple(min(255,int(x*f)) for x in hue)
    bg = ImageOps.colorize(Image.radial_gradient("L").resize((160,160)), tint(.34), (3,8,20))
    d = ImageDraw.Draw(bg)
    for _ in range(85):
        x,y = rng.randrange(160),rng.randrange(160)
        d.ellipse((x,y,x+1,y+1),tint(rng.uniform(.2,.9)))
    light = Image.new("RGB",bg.size)
    g = ImageDraw.Draw(light)
    def beam(points, width=5):
        g.line(points,hue,width,joint="curve")
        g.line(points,(245,255,255),max(1,width//3))
    def ring(x,y,r,h=None):
        h = h or r
        g.ellipse((x-r,y-h,x+r,y+h),outline=hue,width=5)
        g.ellipse((x-r+1,y-h+1,x+r-1,y+h-1),outline="white",width=1)
    def poly(p):
        d.polygon(p,fill=(18,31,54),outline=tint(.92),width=3)
        d.line(p[:2],(215,239,252),4)
    def hexagon(x,y,r):
        return [(x+r*cos(i*pi/3),y+r*sin(i*pi/3)) for i in range(6)]
    if kind in ("laser","lance","gauss","artillery","pd","missile","torpedo","psitorp","drive"):
        for a in (-1,1):
            poly([(25,117+a*12),(65,87+a*25),(104,57+a*8),(49,135+a*8)])
        if kind in ("torpedo","psitorp","missile","drive"):
            poly([(38,102),(107,33),(141,18),(125,54),(56,123)])
            beam([(19,143),(52,109)],16)
            beam([(72,86),(110,48)],5)
            if kind == "psitorp": ring(103,54,31)
            if kind == "drive": ring(51,109,24)
        else:
            poly([(22,107),(90,39),(121,70),(54,137)])
            for offset in ([-13,13] if kind in ("gauss","pd","artillery") else [0]):
                beam([(60+offset,100+offset),(141+offset,19+offset)],8 if offset else 15)
            ring(55,105,17)
    elif kind in ("arc","psiarc","energy"):
        for start in (20,59,110):
            beam([(start,141),(57,102),(43,83),(94,76),(73,49),(115,44),(141,12)],7)
        ring(81,80,60)
    elif kind in ("armor","shield","psishield"):
        poly([(18,40),(80,13),(142,40),(130,98),(80,146),(30,98)])
        for x,y in [(80,52),(54,79),(106,79),(80,106)]:
            p=hexagon(x,y,19)
            beam(p+[p[0]],5)
        if kind!="armor": ring(80,80,70)
    elif kind in ("computer","sensor","reactor","research","settings"):
        for i in range(12):
            a=i*pi/6
            beam([(80+r*cos(a),80+r*sin(a)) for r in (42,69)],4)
        if kind=="computer":
            d.rounded_rectangle((30,30,130,130),10,(18,30,55),hue,6)
            g.rectangle((42,42,118,118),outline=hue,width=4)
        else:
            ring(80,80,50)
            ring(80,80,21)
            if kind=="sensor": beam([(80,80),(118,30),(135,75),(80,80)])
            else: ring(80,80,64,15)
    elif kind in ("lab","felab","silo","fesilo","forge","feforge","districts","alloys"):
        for x,y in [(37,65),(122,50),(80,22)]:
            poly([(x-22,y),(x,y-10),(x+22,y),(x+22,123),(x,133),(x-22,123)])
            d.polygon([(x-19,y+5),(x,y+13),(x,125),(x-19,119)],tint(.42))
            for v in range(y+16,118,19):
                beam([(x-14,v),(x,v+6),(x+14,v)],4)
            if "silo" in kind: ring(x,y,22,9)
        if "lab" in kind: ring(80,48,34)
        if "forge" in kind: beam([(66,125),(80,60),(94,125)],14)
        if kind.startswith("fe"): ring(80,65,68,27)
    elif kind in ("hangar","fleets","yard","stations","coordination","bastion"):
        for x,y in [(37,92),(123,92),(80,57)]:
            poly([(x,y-48),(x+27,y+36),(x,y+22),(x-27,y+36)])
            beam([(x,y-21),(x,y+17)],7)
        if kind not in ("fleets","hangar"): ring(80,79,69,35)
    else:
        d.ellipse((28,28,132,132),tint(.54))
        d.ellipse((42,39,133,133),(8,18,39))
        ring(80,80,53)
        ring(80,80,75,18)
        if kind in ("expand","worlds"):
            beam([(80,49),(80,111)],12)
            beam([(49,80),(111,80)],12)
        else:
            ring(80,80,19,72)
            if kind in ("dyson","matter","mega"): ring(80,80,29)
            if kind in ("assembly","art","unity"): ring(80,80,69)
    im=ImageChops.add(bg,light.filter(ImageFilter.GaussianBlur(9)))
    im=ImageChops.add(im,light)
    d=ImageDraw.Draw(im)
    d.rounded_rectangle((1,1,158,158),9,outline=tint(.85),width=3)
    if tier:
        text=str(tier)
        w=43 if len(text)==1 else 68
        d.rounded_rectangle((159-w,112,159,159),6,(3,13,26),hue,3)
        d.text((159-w/2,135),text,fill="white",anchor="mm",font=ImageFont.truetype(FONT,36))
    return im


def save(im, path, size):
    path.parent.mkdir(exist_ok=True, parents=True)
    im.resize(size,Image.Resampling.LANCZOS).convert("RGBA").save(path)


def banner_image():
    banner=Image.new("RGB",(450,150),(3,8,20))
    d=ImageDraw.Draw(banner)
    rng=Random(23)
    for _ in range(450):
        x,y=rng.randrange(450),rng.randrange(150)
        d.point((x,y),fill=(105,155,180))
    for j in range(9):
        d.arc((-100,36+j*4,550,340+j*4),181,359,(25,105+12*j,200),2)
    banner.paste(art("dyson","").crop((6,6,154,154)),(151,1),Image.radial_gradient("L").resize((148,148)).point(lambda x: min(255, 4*(186-x))))
    return banner


# First appearance of each icon in the original 0.2.0 preview.
ATLAS = """
lab forge silo fesilo felab feforge settings menu
districts fleets mega dyson coordination art assembly nexus
matter yard unity energy alloys stations bastion psishield
armor shield sensor drive reactor computer arc psiarc
psitorp laser gauss lance artillery missile torpedo pd
hangar expand worlds
""".split()


def render():
    sheet=Image.new("RGB",(8*80,80*((len(ATLAS)+7)//8)))
    for i,kind in enumerate(ATLAS):
        tier="" if kind in ("settings","dyson","bastion") else "1"
        im=banner_image() if kind=="menu" else art(kind,tier)
        sheet.paste(im.resize((78,78)),(i%8*80,i//8*80))
    sheet.save(ROOT/"orig-artwork.png")


if __name__=="__main__":
    render()
