"""Generate launcher/Workshop PNGs. Requires NumPy, Pillow and DejaVu Sans."""
import math
from random import Random

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

from scaffold import ROOT, MODULES

COLORS = dict(core="61DFE8", weapons="FF563C", systems="5C95FF", buildings="FFAD45",
              districts="64DDA0", worlds="49BEFA", fleets="9295FF", stations="FFC661",
              mega="DB80FF", research="50E6DC", administration="F4CD88", debug="FC7697",
              leaders="FFB969", rings="44DFE8", traditions="C998FF", sections="81ABFF")


def sky(key, seed):
    rng=np.random.default_rng(seed)
    color=np.array(list(bytes.fromhex(COLORS[key])))/255
    y,x=np.mgrid[0:1024,0:1024].astype(np.float32)/1024
    cloud=np.zeros_like(x)
    for n in (5,10,20,40,80,160,320,640):
        layer=Image.fromarray(rng.standard_normal((n,n),dtype=np.float32))
        cloud+=np.asarray(layer.resize((1024,1024),Image.Resampling.BICUBIC))*(5/n)**.46
    r=np.hypot(x-.5,y-1.61)-.83
    h=np.hypot(x-.5,y-.43)
    mist=np.exp(-((y-.6+(.4 if seed%2 else -.4)*(x-.5)+.05*cloud)/.19)**2)
    rim=np.exp(-np.abs(r)*23)
    glow=35*np.exp(-h*4)+mist*(27+9*cloud)+rim*150
    glow=np.where(r<0,(12+6*cloud)*np.exp(r*8)+rim**4*80,glow)
    pixels=np.array([4,8,19])+glow[:,:,None]*color
    pixels+=np.exp(-np.abs(r)*340)[:,:,None]*195
    pixels+=rng.normal(0,1.8,x.shape)[:,:,None]
    img=Image.fromarray(np.clip(pixels,0,255).astype("uint8"))
    d=ImageDraw.Draw(img)
    stars=Random(seed)
    for _ in range(1450):
        a,b=stars.randrange(1024),stars.randrange(1024)
        if r[b,a]<0: continue
        s=stars.random()**5
        c=int(60+190*s)
        d.ellipse((a,b,a+int(3*s),b+int(3*s)),fill=(c,c,min(255,c+20)))
        if s>.96:
            d.line((a-5,b+1,a+7,b+1),fill=(170,190,240))
            d.line((a+1,b-5,a+1,b+7),fill=(170,190,240))
    return img


def symbol(key):
    mask=Image.new("L",(1024,1024))
    d=ImageDraw.Draw(mask)
    def p(x,y): return (512+x,470+y)
    def line(*pts,w=19):
        d.line([p(*a) for a in pts],255,w,joint="curve")
    def circle(x,y,r,w=15):
        d.ellipse((*p(x-r,y-r),*p(x+r,y+r)),outline=255,width=w)
    def solid(*pts,fill=255):
        d.polygon([p(*a) for a in pts],fill)
    def ship(x,y,s):
        solid((x,y-s),(x-.56*s,y+.75*s),(x,y+.43*s),(x+.56*s,y+.75*s))
    if key=="core":
        for i in range(3):
            y=(i-1)*102
            x=(i%2*2-1)*68
            line((-151,y),(x-32,y));line((x+32,y),(151,y))
            circle(x,y,38)
    elif key=="weapons":
        solid((-155,95),(134,-134),(-94,156))
        solid((-52,-53),(162,-162),(58,47),(80,-78))
        line((-136,-4),(-136,-136),(-4,-136))
        line((136,4),(136,136),(4,136))
    elif key=="systems":
        for s in (-1,1):
            line((0,-158),(s*142,-100),(s*115,54),(0,169))
            line((0,-80),(s*72,-47),(s*57,27),(0,86))
        line((0,-70),(0,83))
    elif key in ("buildings","districts"):
        if key=="buildings":
            for x,y in [(-110,-29),(0,-170),(110,-74)]:
                solid((x-40,126),(x-40,y+36),(x+40,y),(x+40,126))
                solid((x-17,98),(x-17,y+58),(x+13,y+45),(x+13,98),fill=0)
        else:
            for dy in (-93,0,93):
                line((-164,dy),(0,dy+69),(164,dy))
            line((-164,-93),(0,-162),(164,-93))
    elif key=="worlds":
        circle(0,0,139,23)
        line(*[(int(194*math.cos(t)-22*math.sin(t)),int(-78*math.cos(t)-40*math.sin(t)))
               for t in np.linspace(-.55,3.65,110)],w=18)
        circle(132,-128,20,20)
    elif key=="fleets":
        ship(0,-23,142);ship(-134,68,73);ship(134,68,73)
    elif key=="stations":
        for j in range(6):
            a=j*math.pi/3
            line((67*math.sin(a),67*math.cos(a)),(170*math.sin(a),170*math.cos(a)),w=31)
        circle(0,0,130,20);circle(0,0,60,30)
    elif key=="mega":
        circle(0,0,164,20);circle(0,0,62,62)
        for angle in (-.7,.7):
            line(*[(145*math.cos(a)*math.cos(angle)-49*math.sin(a)*math.sin(angle),
                    145*math.cos(a)*math.sin(angle)+49*math.sin(a)*math.cos(angle))
                   for a in np.linspace(0,math.tau,120)],w=13)
    elif key=="research":
        for i in range(3):
            a=i*math.pi/3
            line(*[(175*math.cos(t)*math.cos(a)-57*math.sin(t)*math.sin(a),
                    175*math.cos(t)*math.sin(a)+57*math.sin(t)*math.cos(a))
                   for t in np.linspace(0,math.tau,120)],w=15)
        circle(0,0,26,26)
    elif key=="administration":
        solid((-168,-57),(0,-158),(168,-57))
        for x in (-116,-39,39,116):
            line((x,-30),(x,91),w=34)
        line((-159,125),(159,125),w=26)
    elif key=="leaders":
        circle(0,-71,66,22)
        line((-147,114),(-113,41),(-64,20),(0,90),(64,20),(113,41),(147,114),w=24)
    elif key=="rings":
        circle(0,0,115,18)
        line(*[(192*math.cos(t),58*math.sin(t)-78*math.cos(t)) for t in np.linspace(0,math.tau,120)],w=16)
    elif key=="traditions":
        for x in (-128,0,128):
            line((0,130),(0,24),(x,24),(x,-80),w=18)
            circle(x,-107,30,15)
    elif key=="sections":
        solid((0,-190),(-78,-54),(78,-54))
        solid((-90,-27),(90,-27),(130,45),(-130,45))
        solid((-140,72),(140,72),(165,133),(0,101),(-165,133))
    elif key=="debug":
        line((-183,13),(-97,13),(-50,-111),(12,119),(67,-49),(95,13),(183,13),w=24)
        for x in (-165,165):
            for y in (-137,137):
                line((x*.61,y),(x,y),(x,y*.57),w=14)
    # Keep the symbol inside the inner edge (215 px), including pointed tips.
    y,x=np.nonzero(np.asarray(mask))
    radius=np.hypot(x-512,y-470).max()
    scale=min(.97,198/radius)
    mask=mask.transform(mask.size,Image.Transform.AFFINE,
                        (1/scale,0,512*(1-1/scale),0,1/scale,470*(1-1/scale)),
                        resample=Image.Resampling.BICUBIC)
    y,x=np.nonzero(np.asarray(mask))
    assert np.hypot(x-512,y-470).max()<=201, key
    return mask


def cover(key,title,seed):
    image=sky(key,seed)
    hue="#"+COLORS[key]
    d=ImageDraw.Draw(image)
    for radius in (218,231):
        for a in (0,90,180,270):
            d.arc((512-radius,470-radius,512+radius,470+radius),a+7,a+83,hue,3)
    for x in (-254,254):
        d.line((512+x,470,512+x*.8,470),hue,5)
    mask=symbol(key)
    aura=Image.new("RGB",image.size)
    aura.paste(hue,(0,0,1024,1024),mask.filter(ImageFilter.GaussianBlur(23)))
    image=ImageChops.add(image,aura)
    image.paste("#fffef5",(0,0,1024,1024),mask)
    d=ImageDraw.Draw(image)
    def label(text,y,sz,fill):
        font=ImageFont.truetype("DejaVuSansCondensed-Bold.ttf",sz)
        if font.getlength(text)>934:
            font=ImageFont.truetype("DejaVuSansCondensed-Bold.ttf",int(sz*934/font.getlength(text)))
        d.text((512,y),text,fill=fill,font=font,anchor="mm",stroke_width=2,stroke_fill="#050c18")
    label("BEYOND LIMITS",110,109,"#F0F4FB")
    label(title.upper(),896,124,hue)
    return image.resize((512,512),Image.Resampling.LANCZOS)


if __name__=="__main__":
    sheet=Image.new("RGB",(4*224,4*224))
    for i,(key,(title,_)) in enumerate(MODULES.items()):
        path=ROOT/"mods"/f"bl_{key}"
        image=cover(key,title,i+11)
        image.save(path/"thumbnail.png",optimize=True)
        sheet.paste(image.resize((220,220)),(224*(i%4),224*(i//4)))
    sheet.save(ROOT/"covers.png")
