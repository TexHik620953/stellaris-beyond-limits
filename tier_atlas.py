"""Build transparent tier sheets and an in-game-size preview. Requires Pillow and NumPy."""
import os
import json
import re
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

from build import ROOT, MARKS, N, roman

from expansion import LINES
KINDS = ("lab","forge","silo","felab","feforge","fesilo","market","trade","grid","food","mining",*LINES)
COLORS = ("59bfff","28efc4","92fa49","ffcd39","ff7826",
          "fa3848","ff5bce","be72ff","667bff","ecffff")
ROLES = ("line","picket","swarm","artillery","torpedo","debuffer","buffer",
         "carrier","paladin_line","platform")

BASE = ROOT / "assets/vanilla-inspired"
OUT = BASE / "tiers"
CELL = 256
PARTS = ("laser","gauss","missile","pd","torpedo","hangar","arc","artillery",
         "lance","psiarc","psitorp","armor","shield","psishield","drive","reactor","sensor","computer")


@lru_cache(None)
def font(size):
    return ImageFont.truetype(os.getenv("BL_FONT","DejaVuSerif-Bold.ttf"),size)


def variants(path):
    with Image.open(path) as source:
        rgba = source.convert("RGBA").resize((CELL,CELL), Image.Resampling.LANCZOS)
    pixels = np.asarray(rgba,dtype=np.float32)/255
    rgb, alpha = pixels[:,:,:3], pixels[:,:,3]
    peak = rgb.max(2)
    low = rgb.min(2)
    chroma = peak-low
    # Prefer colored lights over the neutral metal and warm structural trim.
    mask = np.clip((chroma-.055)*4,0,1)*np.clip((peak-.15)*2.3,0,1)
    if path.stem in ("felab","fesilo","artillery","torpedo","market"):
        mask *= np.where(rgb[:,:,0]>rgb[:,:,2],.24,1)
    # Pick out small luminous details on the relatively neutral buildings.
    if path.parent.name=="buildings":
        blur = np.asarray(rgba.convert("L").filter(ImageFilter.GaussianBlur(4)))/255
        accents = np.clip((peak-blur-.14)*2.7,0,1)
        mask = np.maximum(mask,.75*accents)
    # Keep the bronze hull and the three resource emblems in their original colors.
    if path.stem.startswith("fe_") or path.stem in ("market","affluence_center","dimensional_fabricator","nourishment_center"):
        mask *= np.where(rgb[:,:,0]>rgb[:,:,2],.2,1)
    emblems={"grid":(.68,.32),"food":(.64,.32),"mining":(.69,.26),
             "chemical_plant":(.63,.32),"crystal_plant":(.68,.32),"crystal_plant_2":(.68,.32),
             "factory_3":(.62,.36),"fortress":(.68,.31)}
    if path.stem in emblems:
        x,y=emblems[path.stem]
        mask[:round(y*CELL),round(x*CELL):]=0
    halo = np.asarray(Image.fromarray(np.uint8(mask*alpha*255)).filter(
        ImageFilter.GaussianBlur(5)),dtype=np.float32)/255
    for color in COLORS[:N]:
        tint = np.array(list(bytes.fromhex(color)),dtype=np.float32)/255
        target = low[:,:,None]*.45 + tint*(peak-.32*low)[:,:,None]
        lit = rgb + mask[:,:,None]*(target-rgb) + .38*halo[:,:,None]*tint
        data = np.dstack((lit,alpha))
        yield Image.fromarray(np.uint8(np.clip(data*255,0,255)))


def label(image,text):
    # Supersample the type separately so it stays sharp in the small preview.
    w = image.width
    scale = 4
    size = w*scale
    layer = Image.new("RGBA",(size,size))
    f = font(round(size*.232))
    if f.getlength(text)>size*.57:
        f = font(int(f.size*size*.57/f.getlength(text)))
    d = ImageDraw.Draw(layer)
    d.text((size*.963,size*.942),text,font=f,anchor="rs",fill="#d8f8ff",
           stroke_width=round(size*.023),stroke_fill="#030b17")
    return Image.alpha_composite(image,layer.resize(image.size,Image.Resampling.LANCZOS))


def main():
    # Check the artwork before colored lights and numbers mask near duplicates.
    previous={}
    for kind in KINDS:
        with Image.open(BASE/"buildings"/f"{kind}.png") as im:
            sample=np.asarray(im.convert("RGBA").resize((50,50)),dtype=float)
        for other,ref in previous.items():
            if np.abs(sample-ref).mean()<13:
                raise ValueError(f"Inspect similar building art: {kind} and {other}")
        previous[kind]=sample
    assert set(PARTS)==set(MARKS) and len(COLORS)==N
    OUT.mkdir(exist_ok=True)
    paths = {}
    for mod in ("systems","weapons"):
        folder=ROOT/"mods"/("bl_"+mod)
        gfx=(folder/"interface"/f"bl_{mod}.gfx").read_text()
        for rel in re.findall(r'texturefile = "(gfx/interface/icons/ship_parts/ship_part_bl_\w+\.dds)"',gfx):
            dest=folder/rel
            paths[dest.stem.removeprefix("ship_part_bl_")]=dest
    assert len(paths)==180, "Run build.py before generating icons"
    building_dir=ROOT/"mods/bl_buildings/gfx/interface/icons/buildings"
    building_dir.mkdir(exist_ok=True,parents=True)
    index = dict(cell=CELL,colors=COLORS,rows={})
    preview = Image.new("RGB",(N*84,84*len(KINDS)+64*len(PARTS)),"#0e1b25")
    y=0
    for group,names,small in (("buildings",KINDS,78),("components",PARTS,58)):
        sheet = Image.new("RGBA",(N*CELL,len(names)*CELL))
        rows = index["rows"][group] = []
        for row,name in enumerate(names):
            labels = [roman(MARKS.get(name,0)+i) for i in range(1,N+1)]
            entry=dict(name=name,labels=labels,playable=1 if name=="computer" else N)
            if name=="computer":
                entry["game_roles"]=ROLES
                entry["game_label"]=labels[0]
            rows.append(entry)
            for col,im in enumerate(variants(BASE/group/(name+".png"))):
                sheet.paste(label(im,labels[col]),(col*CELL,row*CELL))
                # Re-typeset at native size; every computer role is still tier IV.
                if group=="buildings":
                    dest=building_dir/f"building_bl_{name}_{col+1}.dds"
                else:
                    suffix=ROLES[col] if name=="computer" else col+1
                    dest=paths.pop(f"{name}_{suffix}")
                dest.parent.mkdir(exist_ok=True,parents=True)
                text=labels[0] if name=="computer" else labels[col]
                icon=label(im.resize((small,small),Image.Resampling.LANCZOS),text)
                icon.save(dest)
                preview.paste(icon,(84*col+(84-small)//2,y+3),icon)
            y+=small+6
        sheet.save(OUT/(group+".png"))
    assert not paths,paths
    preview.save(OUT/"preview.png")
    (OUT/"atlas.json").write_text(json.dumps(index,indent=2)+"\n")


if __name__=="__main__":
    main()
