MEGAS = dict(art="mega_art_installation",gallery="mega_art_installation",nexus="think_tank",
             assembly="interstellar_assembly",hub="interstellar_assembly",matter="matter_decompressor",
             yard="mega_shipyard",coordination="strategic_coordination_center",dyson="dyson_sphere")


def render():
    """Draw original component textures at four times their in-game size."""
    import re
    import os
    from PIL import Image, ImageDraw, ImageFont
    from build import ROOT, MARKS, mark
    from building_icons import COLORS, shade
    font=ImageFont.truetype(os.getenv("BL_FONT","DejaVuSerif-Bold.ttf"),53)
    atlas=Image.new("RGB",(600,60*len(MARKS)),(14,28,39))
    for mod in ("systems","weapons"):
        folder=ROOT/"mods"/("bl_"+mod)
        out=folder/"gfx/interface/icons/ship_parts"
        out.mkdir(parents=True,exist_ok=True)
        gfx=(folder/"interface"/f"bl_{mod}.gfx").read_text()
        for name in re.findall(r'name = "GFX_(ship_part_bl_\w+)"',gfx):
            k,s=name[13:].split("_",1)
            cpu=k=="computer"
            level=1 if cpu else int(s)
            idx=list(MARKS).index(k)
            col=tuple(bytes.fromhex(COLORS[level-1]))
            im=Image.new("RGBA",(232,232))
            d=ImageDraw.Draw(im)
            dark=(12,21,34)
            metal=(136,161,180)
            gold=(218,169,92)
            def disk(x,y,r,c):
                for j in range(r,0,-1):
                    u=x-(r-j)*.38
                    v=y-(r-j)*.48
                    d.ellipse((u-j,v-j,u+j,v+j),shade(c,.24+1.65*(1-j/r)))
                d.arc((x-r,y-r,x+r,y+r),190,305,shade(c,1.6),4)
            def rod(x,y,w,h,c=metal):
                for j in range(h):
                    a=j/h
                    d.line((x,y+j,x+w,y+j),shade(c,.28+1.35*(1-abs(a-.27)/.75)**4+.24*a))
                d.rectangle((x,y,x+w,y+h),outline=dark,width=2)
            def shell(points,c):
                d.polygon(points,c,dark,4)
                d.line(points[:3],shade(c,1.65),4)
            if k in ("armor","shield","psishield"):
                for j in ([2,1,0] if k=="armor" else [0]):
                    y=15+26*j
                    edge=gold if k=="psishield" else metal
                    shell([(21,y+28),(102,y),(183,y+28),(159,y+95),(102,y+139),(45,y+95)],edge)
                    shell([(34,y+34),(102,y+10),(170,y+34),(149,y+89),(102,y+125),(55,y+89)],shade(edge,.42))
                    d.polygon([(39,y+36),(102,y+15),(102,y+118),(59,y+85)],shade(edge,.94))
                    d.line([(42,y+40),(102,y+65),(162,y+40)],col,9)
                    if k!="armor":
                        disk(102,85,48,col)
                        d.arc((14,7,191,195),115,392,col,6)
            elif k in ("reactor","sensor","computer"):
                for i in range(9):
                    rod(15,37+i*16,176,10,gold)
                d.rounded_rectangle((29,22,177,182),18,dark,metal,7)
                if cpu:
                    roles="artillery buffer carrier debuffer line paladin_line picket platform swarm torpedo".split()
                    pos=roles.index(s)
                    for i in range(4):
                        for j in range(4):
                            rod(42+i*32,37+j*32,26,25,col if (i+4*j+pos)%7<2 or i+4*j==pos else metal)
                    d.text((103,95),s[:2].upper(),anchor="mm",font=font,fill="white",stroke_width=5,stroke_fill=dark)
                for r,c in ([] if cpu else [(82,metal),(71,dark),(63,col),(57,metal),(48,dark),(41,col)]):
                    disk(103,101,r,c)
                if k=="sensor":
                    disk(103,101,22,dark)
                    disk(89,84,10,(230,255,255))
                if k=="reactor":
                    for x in (53,145):
                        rod(x,19,10,170,gold)
            elif k=="hangar":
                for x,y in [(53,53),(129,109),(76,124)]:
                    shell([(x-48,y+31),(x+67,y-52),(x+16,y+46),(x,y+7)],metal)
                    rod(x-29,y+2,42,14,col)
                    disk(x+8,y-6,12,gold)
            else:
                missile=k in ("torpedo","missile","psitorp","drive")
                if not missile:
                    disk(75,122,61,metal)
                    disk(75,122,47,dark)
                    disk(75,122,34,col)
                count={"pd":3,"gauss":2,"artillery":2,"missile":3,"drive":2,"arc":2}.get(k,1)
                for i in range(count):
                    h=(74 if missile else 57)//count
                    y=99-count*(h+9)//2+i*(h+9)
                    x=22+i*7
                    rod(x,y,145,h,gold if k in ("psiarc","psitorp") else metal)
                    for a in range(3,83,15):
                        rod(x+a,y-3,10,h+6,metal if a%2 else dark)
                    rod(x+15,y+h//3,116,6,col)
                    if missile:
                        shell([(x+143,y),(217,y+h//2),(x+143,y+h)],gold if k=="torpedo" else metal)
                        rod(x-12,y+3,22,h-6,col)
                        if k=="drive":
                            rod(x-17,y-5,42,h+10,metal)
                            rod(x-17,y,12,h,col)
                    else:
                        rod(156,y-4,24,h+8,metal)
                        rod(176,y,8,h,col)
                        if k in ("arc","psiarc","lance","laser"):
                            disk(188,y+h//2,12 if count>1 else 21,col)
                            d.line((186,y+h//2,229,y+h//2),col,8)
                if k=="lance":
                    for y in (54,130):
                        rod(55,y,139,14,gold)
                        rod(87,y+3,98,6,col)
                    d.line((177,99,231,99),"white",5)
                elif k=="artillery":
                    for y in (60,96):
                        rod(62,y,82,35,metal)
                        rod(70,y+9,65,8,col)
                        rod(159,y,31,37,gold)
                elif k=="drive":
                    for y in (57,99):
                        rod(17,y,64,36,metal)
                        rod(3,y+6,28,24,col)
                        rod(144,y,55,33,metal)
                im=im.rotate(41,resample=Image.Resampling.BICUBIC)
            # Typeset directly in the transparent corner, without a badge.
            label=mark(k,level)
            f=font.font_variant(size=min(53,int(53*132/font.getlength(label))))
            ImageDraw.Draw(im).text((222,216),label,font=f,anchor="rs",fill="#bcf4fa",stroke_width=5,stroke_fill=dark)
            im=im.resize((58,58),Image.Resampling.LANCZOS)
            im.save(out/(name+".dds"))
            atlas.paste(im,((pos if cpu else level-1)*60,idx*60),im)
    atlas.save(ROOT/"component-icons.png")


if __name__=="__main__":
    render()

