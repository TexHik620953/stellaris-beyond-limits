"""Render original, self-contained 78px RGBA building textures with Pillow."""
from math import sqrt, sin, cos, pi, exp
from os import environ
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from build import ROOT, N, roman

OUT = ROOT / "mods/bl_buildings/gfx/interface/icons/buildings"
KINDS = ("lab","forge","silo","felab","feforge","fesilo")
COLORS = ("59bfff","28efc4","92fa49","ffcd39","ff7826",
          "fa3848","ff5bce","be72ff","667bff","ecffff")
S = 312


def shade(color, intensity):
    return tuple(max(0,min(255,round(v*intensity))) for v in color)


def icon(kind,level):
    ancient=kind.startswith("fe")
    steel=(174,162,140) if ancient else (126,150,169)
    trim=(221,166,84) if ancient else (188,206,224)
    dark=(15,22,36)
    light=tuple(bytes.fromhex(COLORS[level-1]))
    im=Image.new("RGBA",(S,S))
    d=ImageDraw.Draw(im)
    glow=Image.new("L",im.size)
    g=ImageDraw.Draw(glow)

    def line(points,w=6):
        g.line(points,245,w,joint="curve")
        d.line(points,light,w,joint="curve")
        d.line(points,shade(light,1.6),max(1,w//3))

    def rim(x,y,r,c=trim):
        h=round(r*.29)
        d.ellipse((x-r,y-h,x+r,y+h),fill=c,outline=dark,width=3)
        d.ellipse((x-r+6,y-h+4,x+r-6,y+h-4),fill=shade(c,.44))

    def tower(x,y,r,base,c=steel):
        for dx in range(-r,r+1):
            t=dx/r
            curve=int(r*.29*sqrt(1-t*t))
            v=.27+.57*(1-t*t)+.81*exp(-((t+.49)/.24)**2)-.28*t
            if dx%17==0: v*=.7
            d.line((x+dx,y+curve,x+dx,base+curve),shade(c,v))
        for yy in range(y+21,base-3,25):
            box=(x-r,yy-r*.29,x+r,yy+r*.29)
            d.arc(box,0,180,shade(c,.35),4)
            if yy==y+21 or ancient:
                d.arc(box,16,164,light,4)
                g.arc(box,16,164,255,5)
        rim(x,y,r,trim)

    def orb(x,y,r,c):
        for radius in range(r,0,-1):
            t=radius/r
            a=x-int(.32*(r-radius))
            b=y-int(.46*(r-radius))
            v=.24+.96*(1-t)+.74*exp(-((t-.13)/.19)**2)
            d.ellipse((a-radius,b-radius,a+radius,b+radius),shade(c,v))
        d.arc((x-r,y-r,x+r,y+r),175,318,shade(c,1.8),4)
        d.arc((x-r,y-r,x+r,y+r),206,268,"white",4)

    def block(x,y,w,h,c=steel):
        a,b=w//2,w//7
        d.polygon([(x-a,y),(x,y+b),(x,y+b+h),(x-a,y+h)],shade(c,.8),dark,2)
        d.polygon([(x,y+b),(x+a,y),(x+a,y+h),(x,y+b+h)],shade(c,.42),dark,2)
        d.polygon([(x-a,y),(x,y-b),(x+a,y),(x,y+b)],shade(c,1.26),dark,2)
        d.line((x-a,y,x,y+b,x+a,y),trim,3)
        for z in range(13,h-5,16):
            for sign in (-1,1):
                for j in range(7,a-5,15):
                    u,v=x+sign*j,y+z+b-j*b/a
                    d.line((u,v,u+sign*9,v-3),light if z%3 else dark,5)

    def crystal(x,y,w,h):
        top=(x,y-h); bottom=(x,y+h)
        for sign,m in [(-1,1.2),(1,.53)]:
            d.polygon([top,(x+sign*w,y),bottom,(x,y+7)],shade(light,m),light,3)
        line([top,bottom],4)

    # Bevelled foundation and recessed light strip.
    block(148,199,262,36,shade(steel,.68))
    block(148,185,252,17)
    if kind=="lab":
        for x,y,r in [(63,127,37),(220,103,42),(135,83,65)]:
            tower(x,y+12,r,195)
            orb(x,y,r,light)
            rim(x,y+25,r+3)
            d.arc((x-r,y-r,x+r,y+r),189,345,trim,4)
            line([(x-r+6,y+26),(x,y+26+r*.29),(x+r-6,y+26)],5)
        block(118,185,136,42)
    elif kind=="forge":
        for x,y in [(45,91),(86,55),(191,39),(242,78)]:
            tower(x,y,19,187,shade(steel,.69))
            rim(x,y+9,23)
            d.ellipse((x-14,y-4,x+14,y+4),"#ffc274")
            g.ellipse((x-17,y-13,x+17,y+8),255)
        block(145,117,203,80,shade(steel,.74))
        for x in (68,100,132,164,196,228):
            y=155-abs(144-x)*.26
            d.rectangle((x-11,y-5,x+11,y+53),fill=dark)
            line([(x,y),(x,y+45)],12)
        block(139,193,91,30)
    elif kind=="silo":
        for x,y,r,base in [(103,46,37,152),(188,36,40,160),(63,99,38,200),
                           (219,101,42,199),(139,81,47,225)]:
            tower(x,y,r,base)
            rim(x,y-5,r-7,steel)
            line([(x+r//3,y+25),(x+r//3,base-13)],6)
    elif kind=="felab":
        for a in (0, pi/3, -pi/3):
            pts=[]
            for i in range(161):
                t=i*pi/80
                u,v=123*cos(t),49*sin(t)
                pts.append((146+u*cos(a)-v*sin(a),124+u*sin(a)+v*cos(a)))
            d.line(pts,shade(trim,.6),13)
            line(pts,5)
        orb(146,120,48,light)
        for x in (62,230):
            tower(x,151,18,199)
            crystal(x,118,13,39)
        tower(146,183,65,217)
    elif kind=="feforge":
        for s in (-1,1):
            x=148+s*86
            d.polygon([(x-45*s,207),(x+34*s,187),(x+57*s,64),(x-34*s,11),
                       (x+5*s,86)],steel,dark,5)
            line([(x-22*s,24),(x+29*s,82),(x-5*s,181)],9)
        orb(148,97,43,(255,133,39))
        line([(148,124),(148,186)],24)
        for r,y in [(73,183),(52,160)]:
            tower(148,y,r,y+33)
        for x in (44,252):
            block(x,145,48,58)
    else:
        for x in (52,245):
            tower(x,100,21,195)
            crystal(x,72,15,40)
        for r,c in [(101,trim),(90,dark),(81,light),(74,(15,20,38))]:
            d.ellipse((148-r,125-r,148+r,125+r),c)
        for i in range(12):
            a=pi*i/6
            line([(148+cos(a)*87,125+sin(a)*87),(148+cos(a)*99,125+sin(a)*99)],7)
        crystal(148,117,42,68)
        block(148,198,120,30)

    haze=Image.new("RGBA",im.size,light)
    haze.putalpha(glow.filter(ImageFilter.GaussianBlur(10)).point(lambda a:min(160,a*2)))
    im=Image.alpha_composite(im,haze)
    d=ImageDraw.Draw(im)
    label=roman(level)
    font=ImageFont.truetype(environ.get("BL_FONT","DejaVuSerif-Bold.ttf"),57)
    w=round(font.getlength(label))+27
    d.polygon([(303-w,229),(303,229),(303,301),(284-w,301)],(9,16,27,245),light,4)
    d.text((299-w//2,262),label,font=font,anchor="mm",fill="#fff4d7",stroke_width=2,stroke_fill=dark)
    return im.resize((78,78),Image.Resampling.LANCZOS)


def render():
    OUT.mkdir(parents=True,exist_ok=True)
    sheet=Image.new("RGB",(82*N,82*len(KINDS)),(16,30,40))
    for row,kind in enumerate(KINDS):
        for level in range(1,N+1):
            path=OUT/f"building_bl_{kind}_{level}.dds"
            icon(kind,level).save(path)
            with Image.open(path) as image:
                sheet.paste(image,(2+82*(level-1),2+82*row),image)
    sheet.save(ROOT/"building-icons.png")


if __name__=="__main__":
    render()
