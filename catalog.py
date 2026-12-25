"""Generate the GitHub catalog and bilingual Workshop copy from catalog.md."""
import re
from scaffold import ROOT, MODULES

URL="https://steamcommunity.com/sharedfiles/filedetails/?id="
REPO="https://github.com/TexHik620953/stellaris-beyond-limits"
OUT=ROOT/"assets/catalog"
CARDS={
    "leaders":["Level 20","Traits at 12 / 14 / 16 / 18 / 20","Council and lifespan","Leader capacity"],
    "rings":["Tier III orbital rings","Housing and shipyards","Research and industry","Defense platforms"],
    "traditions":["11 tradition trees","13 ascension perks","Cultural synthesis","Requires matching UI"],
    "sections":["5 new sections","Cruiser and battleship","3 Cosmogenesis hulls","+1 auxiliary slot"],
    "core":["1 / 5 / 10   Shared tiers","1–10   Per group","50 / 80   Planet size","+2 / +4 / +6   Districts"],
    "districts":["I     +2     5 000 alloys","II    +4   10 000 alloys","III   +6   15 000 alloys"],
    "worlds":["Planets   +1 / 2 / 5 / 10 / 25","Ring segments   up to 20","Habitats   +2 / +4 / +6"],
    "fleets":["Per level   I–X","+100   Naval capacity","+25   Command limit"],
    "stations":["+2   Starbases per level","+20%   Platform capacity","+12   Local hub bonus"],
    "mega":["+1   Parallel project per tier","+15%   Build speed per tier","6   Upgrade paths × 3 stages","6 000   Dyson sphere energy"],
    "research":["+5%   Energy from jobs","+5%   Alloys from jobs","+5%   Unity from jobs","Repeatable   ∞"],
    "administration":["Empire size penalties","−10 / 20 / 30 / 40 / 50%","3   Research paths × 10 tiers"],
    "debug":["Monthly pulse → BL_MONTH","game.log → monitor.py","CSV   Timing samples"]}
ROWS={
"weapons":"Gamma Laser|Gauss Cannon|Marauder Missile|Guardian PD|Devastator|Strike Craft|Arc Emitter|Kinetic Artillery|Tachyon Lance|Psi Lightning|Zro Launcher",
"systems":"Neutronium|Dark Matter Shield|Psionic Shield|Thrusters|Reactor|Sensors|Computer IV",
"buildings":"Quantum Campus|Plasma Foundry|Modular Silo|Innovation Nexus|Hyperforge|Subspace Vault|Galactic Exchange|Trade Arcology|Quantum Grid|Biosynthesis|Mineral Refinery"}

def images():
    from expansion import LINES
    from PIL import Image,ImageDraw,ImageFont
    from covers import COLORS
    from tier_atlas import ROLES, PARTS, KINDS
    OUT.mkdir(parents=True,exist_ok=True)
    def font(size):
        return ImageFont.truetype("DejaVuSansCondensed-Bold.ttf",size)
    for key,(title,_) in MODULES.items():
        folder=ROOT/"mods"/("bl_"+key)
        color="#"+COLORS[key]
        rows=ROWS[key].split("|") if key in ROWS else []
        if key=="buildings":
            rows.extend(en for en,ru in LINES.values())
        im=Image.new("RGB",(1120,100+90*len(rows) if rows else 400),"#091523")
        d=ImageDraw.Draw(im)
        if rows:
            d.text((32,26),"BEYOND LIMITS    /    "+title.upper(),font=font(35),fill=color)
            kinds={"buildings":KINDS,"systems":PARTS[11:],"weapons":PARTS[:11]}[key]
            for r,(label,k) in enumerate(zip(rows,kinds,strict=True)):
                y=90+90*r
                if r%2==0:d.rectangle((0,y,1120,y+89),fill="#122637")
                d.text((21,y+44),label,font=font(min(21,int(195*21/font(21).getlength(label)))),fill="white",anchor="lm")
                for j in range(10):
                    suffix=ROLES[j] if k=="computer" else j+1
                    path=("buildings/building_" if key=="buildings" else "ship_parts/ship_part_")+f"bl_{k}_{suffix}.dds"
                    with Image.open(folder/"gfx/interface/icons"/path) as icon:
                        icon=icon.resize((80,80),Image.Resampling.LANCZOS)
                        im.paste(icon,(224+j*89,y+4),icon)
        else:
            im.paste(Image.open(folder/"thumbnail.png").resize((400,400)),(0,0))
            lines=CARDS[key]
            for i,line in enumerate(lines):
                d.text((449,200+(i-(len(lines)-1)/2)*72),line,font=font(36),fill=color if i==0 else "white",anchor="lm")
        im.save(OUT/f"{key}.png",optimize=True)
        if key=="buildings":
            im.thumbnail((1000,3350))
            im.save(OUT/"buildings.jpg",quality=87,optimize=True)
            assert (OUT/"buildings.jpg").stat().st_size<1_000_000

def catalog():
    result={}
    for section in (ROOT/"catalog.md").read_text().split("## ")[1:]:
        head,body=section.strip().split("\n",1)
        key,ru=head.split(" | ")
        folder=ROOT/"mods"/("bl_"+key)
        desc=(folder/"descriptor.mod").read_text()
        match=re.search(r'remote_file_id="(\d+)"',desc)
        item=match[1] if match else None
        version=re.search(r'version="([^"]+)"',desc)[1]
        result[key]=(item,version,ru,*body.split("\nEN\n"))
    assert set(result)==set(MODULES)
    return result

def steam(key,image):
    items=catalog()
    item,version,title,ru,en=items[key]
    text=f"[h1]{MODULES[key][0]} • {title}[/h1]\nStellaris 4.6.x | Beyond Limits {version} | Public beta / Открытая бета\n\n[img]{image}[/img]\n"
    for lang,body in [("English",en),("Русский",ru)]:
        text+=f"\n[h2]{lang}[/h2]\n"+body.replace("\n","\n\n")+"\n"
    if key=="buildings":
        from expansion import LINES
        text+="\n"+", ".join("building_"+kind for kind in LINES)+"\n"
        text+="\nCompatibility / Конфликты: building_foundry_3, building_research_lab_3, building_resource_silo, building_fe_lab_2, building_nano_forge, building_fe_silo_2, building_fe_market_2, building_commercial_zone, building_energy_nexus, building_food_processing_center, building_mineral_purification_hub, politician_is_merchant.\n"
    if key not in ("core","debug"):
        text+=f"\n[url={URL}{items['core'][0]}]Settings / Настройки партии[/url]\n"
    text+=f"\n[url={URL}3862577126]Beyond Limits • Collection / Коллекция[/url]\n[url={REPO}]GitHub • Guide / Руководство[/url]\n"
    text+="\nMatch versions and load order in multiplayer. Avoid duplicate local copies. Some branches require DLC.\nВ сети сверяйте версии и порядок загрузки. Отключите локальные дубликаты. Для отдельных веток нужны DLC."
    assert len(text.encode())<8000
    return text

if __name__=="__main__":
    images()
    readme=ROOT/"README.md"
    old=readme.read_text()
    body=old.split("## Что добавляет каждый модуль")[0].split("## Локальная установка")[0]
    body+="## Что добавляет каждый модуль\n\nВ 0.6.0 добавлены 35 веток зданий и четыре экспериментальных модуля. Всего 410 зданий и 180 вариантов иконок оборудования. Цифра показывает уровень, у компьютеров IV цвет различает роли. В таблицах показаны все ступени, по умолчанию доступны первые пять дополнительных уровней.\n\n"
    for key,(item,_,title,ru,_) in catalog().items():
        link=URL+item if item else f"mods/bl_{key}"
        body+=f"### [{title} · {MODULES[key][0]}]({link})\n\n"
        body+=f"![{title}](assets/catalog/{key}.png)\n\n"
        body+="".join("- "+line+"\n" for line in ru.splitlines())+"\n"
    readme.write_text(body+"## Локальная установка"+old.split("## Локальная установка",1)[1])
