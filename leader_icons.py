"""Render 19×22 skill badges. The main sprite reserves frame zero."""
from PIL import Image, ImageDraw, ImageFont
from scaffold import ROOT

def badge(level):
    im=Image.new("RGBA",(76,88))
    draw=ImageDraw.Draw(im)
    colors=["#de945f","#d5d6da","#ffcc49","#66e8ce","#7fcaff","#c39aff","#ffa7ca"]
    color=colors[0 if level<5 else 1 if level<10 else 1+level//10]
    draw.polygon([(37,1),(74,21),(74,66),(37,86),(1,66),(1,21)],
                 fill=color if level else None,outline="#225a50" if not level else "#453c30",width=4)
    if level:
        text=str(level)
        font=ImageFont.truetype("DejaVuSans-Bold.ttf",50 if level<10 else 43)
        draw.text((37,41),text,font=font,anchor="mm",fill="#101b23")
    return im.resize((19,22),Image.Resampling.LANCZOS)

if __name__=="__main__":
    root=ROOT/"mods/bl_leaders/gfx/interface"
    root.mkdir(parents=True,exist_ok=True)
    for count in (50,51):
        strip=Image.new("RGBA",(19*count,22))
        for i in range(count):
            strip.paste(badge(i+51-count),(19*i,0))
        strip.save(root/f"bl_levels_{count}.dds")
