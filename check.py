"""Static checks against a local PC Stellaris installation; does not run the game."""
import argparse
from pathlib import Path
import re
import struct
from build import generate, ROOT, MODULES, strings, mark



def check_building_progression(base, scripts):
    values = dict(re.findall(r"(?m)^@(\w+)\s*=\s*(\d+)",read_dir(base/"scripted_variables")))
    parents = dict(lab="research_lab_3",forge="foundry_3",felab="fe_lab_2",
                   feforge="nano_forge",silo="resource_silo",fesilo="fe_silo_2")
    vanilla = read_dir(base/"buildings")
    for branch,parent in parents.items():
        def stats(body):
            if branch.endswith("silo"):
                return [sum(map(int,re.findall(r"\bcountry_resource_max_add\s*=\s*(\d+)",body)))]
            job = "researchers" if branch.endswith("lab") else "foundry"
            amount = re.search(rf"script\s*=\s*jobs/{job}_add\s+AMOUNT\s*=\s*(@?\w+)",body)[1]
            result = [int(values[amount[1:]] if amount.startswith("@") else amount)]
            if branch.startswith("fe"):
                produced = re.search(r"produces\s*=\s*\{([^{}]+)\}",body)[1]
                resources = ("alloys",) if job=="foundry" else ("physics_research","society_research","engineering_research")
                result.extend(int(re.search(rf"{key}\s*=\s*(\d+)",produced)[1]) for key in resources)
            return result
        original = re.search(rf"(?ms)^building_{parent}\s*=\s*\{{.*?^}}",vanilla)[0]
        prev = stats(original)
        for i in range(1,11):
            body = re.search(rf"(?ms)^building_bl_{branch}_{i} = .*?^}}",scripts)[0]
            current = stats(body)
            assert all(a>b for a,b in zip(current,prev,strict=True)),(branch,i,prev,current)
            assert body.count("script = jobs/fe_automation")==original.count("script = jobs/fe_automation")
            if branch=="silo":
                assert "civic_machine_obsessional_directive" in body and "country_resource_max_consumer_goods_add = 5000" in body
            if branch=="fesilo":
                assert int(re.search(r"country_resource_max_minor_artifacts_add = (\d+)",body)[1])==1000+500*i
            if branch=="feforge":
                assert "planet_structures_upkeep_mult = -0.05" in body
            prev = current
    print("Verified jobs, production and storage across all 60 building upgrades.")


def check_progression(base):
    vanilla = base/"component_templates"
    variables = read_dir(base/"scripted_variables") + "\n" + (vanilla/"00_utilities_reactors.txt").read_text()
    values = dict(re.findall(r"(?m)^@(\w+)\s*=\s*([\d.]+)", variables))
    drives = (vanilla/"00_utilities_thrusters.txt").read_text()
    parts = {}
    for mod in ("systems","weapons"):
        script = read_dir(ROOT/"mods"/f"bl_{mod}"/"common/component_templates")
        for key, body in re.findall(r'(?ms)^    key = "(BL_\w+)"(.*?^})',script):
            parts[key] = body
            kind, level = key.split("_")[-2:]
            for title in strings[mod][key]:
                assert mark(kind.lower(),int(level)) in title and not re.search(r"\d",title),title

    def number(body, field, default=None):
        match = re.search(rf"\b{field}\s*=\s*(-?[\d.]+)",body)
        if not match and default is not None:
            return default
        assert match, field
        return float(match[1])

    def increasing(family, field, start, ratio=None, offset=0):
        prev = start
        for level in range(1,11):
            key = f"BL_{family}_{level}"
            value = number(parts[key],field)
            assert value > prev, (key,field,value,prev)
            if ratio:
                assert abs((value+offset)/(prev+offset)-ratio)<0.006,(key,field,value,prev)
            prev = value

    for hull in ("CORVETTE","DESTROYER","CRUISER","BATTLESHIP","TITAN","COLOSSUS"):
        parent = ("" if hull=="CORVETTE" else hull+"_")+"SHIP_THRUSTER_5"
        body = re.search(rf'(?ms)key = "{parent}"(.*?^}})',drives)[1]
        for field in ("ship_base_speed_mult","ship_evasion_add"):
            increasing(hull+"_DRIVE",field,number(body,field,0),1.12 if field=="ship_base_speed_mult" else None,1)
        rule = re.search(r"ship_uses_\w+ = yes",body)[0]
        assert rule in parts[f"BL_{hull}_DRIVE_1"]
    for hull in ("corvette","destroyer","cruiser","battleship","titan","juggernaut","platform","colossus","ion_cannon"):
        variable = {"colossus":"colossus_power","ion_cannon":"battleship_reactor_power_6"}.get(hull,hull+"_reactor_power_6")
        increasing(hull.upper()+"_REACTOR","power",float(values[variable]),1.30)
    for size in ("SMALL","MEDIUM","LARGE"):
        for kind,stat,level in [("ARMOR","armor",6),("SHIELD","shield",6),("PSISHIELD","shield",7)]:
            increasing(size+"_"+kind,"ship_"+stat+"_add",float(values[f"{stat}_{size[0]}{level}"]),1.27)
    rows = {row[0]:row for row in (line.split(";") for line in (vanilla/"weapon_components.csv").read_text().splitlines())}
    weapons = {"EXTRA_LARGE_ARC":"ARC_EMITTER_2","LARGE_PSIARC":"PSIONIC_LIGHTNING",
               "TORPEDO_PSITORP":"PSIONIC_TORPEDO","EXTRA_LARGE_LANCE":"ENERGY_LANCE_2",
               "LARGE_ARTILLERY":"KINETIC_ARTILLERY_2","SMALL_MISSILE":"MISSILE_5",
               "TORPEDO_TORPEDO":"TORPEDO_3","POINT_DEFENCE_PD":"POINT_DEFENCE_3"}
    for size in ("SMALL","MEDIUM","LARGE"):
        weapons[size+"_LASER"]=size+"_GAMMA_LASER"
        weapons[size+"_GAUSS"]=size+"_MASS_DRIVER_5"
    for family,parent in weapons.items():
        row = rows[parent]
        baseline = (float(row[3])+float(row[4]))/float(row[12])
        previous = baseline
        for level in range(1,11):
            body = parts[f"BL_{family}_{level}"]
            damage = (number(body,"min")+number(body,"max"))/number(body,"total_fire_time")
            assert damage>previous, (family,level)
            assert abs(damage-baseline*1.3**level)<=1/float(row[12])+1e-6,(family,level)
            previous = damage
            for idx,field in enumerate(("range","accuracy","tracking"),13):
                assert number(body,field)>=float(row[idx]),(family,field)
    decisions=read_dir(ROOT/"mods/bl_worlds/common/decisions")
    for branch,limits in (("ring",[20]),("expand",[50,80])):
        for amount in ([1,2,5,10] if branch=="ring" else [1,2,5,10,25]):
            body=re.search(rf"(?ms)^decision_bl_{branch}_{amount} = (.*?^}})",decisions)[1]
            assert [int(n)+amount for n in re.findall(r"planet_size <= (\d+)",body)]==limits
    print("Verified hull-specific drives, reactor output, defenses, weapon stats, tier labels and expansion limits.")


def read_dir(path):
    return "\n".join(p.read_text(encoding="utf-8-sig", errors="replace") for p in path.glob("*.txt"))


def check(game):
    import build
    build.GAME = game
    base = game / "common"
    vanilla = set(re.findall(r"(?m)^(tech_\w+)\s*=", read_dir(base / "technology")))
    triggers = set(re.findall(r"(?m)^(\w+)\s*=", read_dir(base / "scripted_triggers")))
    icons = {p.stem for p in (game / "gfx/interface/icons/technologies").glob("*.dds")}
    ship_icons = set(re.findall(r"GFX_ship_part_\w+", read_dir(base / "component_templates")))
    assert vanilla and triggers and icons and ship_icons, "Invalid game directory"
    output = dict(generate())
    assert not list((ROOT/'mods').rglob('*.shader')), 'Remove obsolete BL shaders'
    for path, text in output.items():
        assert path.read_bytes() == text.encode(), f"Rebuild {path}"
    total = {}
    ship_textures = set()
    for mod in MODULES:
        folder = ROOT / "mods" / ("bl_" + mod)
        assert (folder / "descriptor.mod").is_file()
        scripts = []
        for path in folder.rglob("*.txt"):
            text = path.read_text(encoding="utf-8-sig")
            assert mod == "debug" or path in output, f"Unexpected file: {path}"
            depth = 0
            for line in text.splitlines():
                assert line.count('"') % 2 == 0, (path, line)
                for c in line:
                    depth += (c == "{") - (c == "}")
                    assert depth >= 0, path
            assert depth == 0, path
            scripts.append(text)
        s = "\n".join(scripts)
        assert scripts
        techs = re.findall(r"(?m)^(tech_bl_\w+) = ", s)
        components = re.findall(r'(?m)^    key = "(\w+)"', s)
        sets = set(re.findall(r'component_set = \{ key = "(\w+)"', s))
        buildings = re.findall(r"(?m)^(building_bl_\w+) =", s)
        decisions = re.findall(r"(?m)^(decision_bl_\w+) =", s)
        for label, keys in (("technologies", techs), ("components", components),
                            ("buildings", buildings), ("decisions", decisions)):
            assert len(keys) == len(set(keys))
            total[label] = total.get(label, 0) + len(keys)
            for key in keys:
                assert key in strings[mod] and key+"_desc" in strings[mod], key
        if mod != "debug":
            for values in strings[mod].values():
                assert len(values) == 2 and all(v and '"' not in v for v in values)
        missing = set(re.findall(r"\btech_\w+", s)) - vanilla - set(techs)
        assert not missing, missing
        gfx = "\n".join(p.read_text() for p in (folder/"interface").glob("*.gfx"))
        generated = set(re.findall(r'name = "(GFX_\w+)"',gfx))
        for texture in set(re.findall(r'texturefile = "([^"]+)"',gfx)):
            if '/ship_parts/' in texture:
                data=(folder/texture).read_bytes()
                assert data[:4]==b'DDS ' and struct.unpack_from('<II',data,12)==(58,58),texture
                assert len(data)==128+58*58*4 and min(data[131::4])==0 and max(data[131::4])==255,texture
                assert data[128:] not in ship_textures,texture
                ship_textures.add(data[128:])
            else:
                assert (game/texture).is_file(),texture
        assert 'effectFile' not in gfx
        if mod=='administration':
            assert 'GFX_bl_hub_0_build_icon' in generated and 'bl_hub_reserved' not in s
            assert strings[mod]['bl_hub_0']==strings[mod]['bl_hub_5']
        if mod=='core':
            pages = dict(re.findall(r'(?ms)^    id = bl_core\.(\d+)\n(.*?)^}',s))
            assert set(re.findall(r'id = bl_core\.(\d+)',s))==pages.keys()
            for page,body in pages.items():
                assert ('name = bl_close' if page=='1' else 'name = bl_back') in body
            for page in range(4,9):
                assert f'id = bl_core.{page+20} ' in pages[str(page)]
                assert f'id = bl_core.{page} ' in pages[str(page+20)]
                for number in (page,page+20):
                    assert pages[str(number)].count('name = bl_inherit_')==1
                    assert pages[str(number)].count('_limit_')==5
            assert set(re.findall(r'(?:title|text) = (bl_\w+)',s)) <= strings[mod].keys()
            for group in set(build.TIER_GROUPS.values()):
                for i in range(1,11):
                    body=s.split(f'name = bl_{group}_limit_{i}\n')[1].split('country_event')[0]
                    assert re.findall(rf'set_global_flag = bl_allow_{group}_(\d+)',body)==list(map(str,range(2,i+1)))
                    assert f'set_global_flag = bl_custom_{group}' in body
                    assert f'text = bl_{group}_current_{i} ' in s
            for preset in ('short','long','reset'):
                body=s.split(f'name = bl_{preset}\n')[1].split('country_event')[0]
                for flag in set(re.findall(r'set_global_flag = (bl_\w+)',s)):
                    assert f'remove_global_flag = {flag} ' in body,flag
        if mod in ('worlds','districts'):
            for level in range(1,4):
                body=s.split(f'decision_bl_{mod}_space_{level} = {{')[1].split('allow =')[0]
                assert re.findall(r'has_global_flag = bl_slots_(\d)',body)==['2','4'][:level-1]
        if mod in build.TIER_GROUPS:
            group=build.TIER_GROUPS[mod]
            for i in range(2,11):
                assert f'has_global_flag = bl_allow_{group}_{i}' in s
        assert not set(re.findall(r"GFX_(?:ship_part_|bl_)\w+", s)) - ship_icons - generated
        for kind in re.findall(r"icon = ((?:tech|building|decision)_bl_\w+)\b", s):
            category = {"tech":"technologies","building":"buildings","decision":"decisions"}[kind.split("_")[0]]
            path = folder/"gfx/interface/icons"/category/(kind+".dds")
            assert path.is_file() or "GFX_"+kind in generated or (game/path.relative_to(folder)).is_file(),path
        assert not set(re.findall(r"icon = (tech_\w+)", s)) - icons - set(techs)
        for key in re.findall(r"(?m)^(bl_\w+) = \{",read_dir(folder/"common/megastructures")):
            assert key+"_DESC" in strings[mod]
            assert "GFX_"+key+"_outliner_icon" in generated
        if mod == "systems":
            cpu = [c for c in components if "_COMPUTER_" in c]
            assert len(cpu) == 10 and all(c.endswith("_1") for c in cpu)
        if mod == "buildings":
            check_building_progression(base,s)
            assert s.count("upgrades = { building_bl_") == len(buildings)
            assert s.count("can_build = no") >= len(buildings)
            textures=set()
            for key in buildings:
                body=re.search(rf"(?ms)^{key} = (.*?^}})",s)[1]
                assert re.search(rf"(?m)^\s*icon = {key}$",body),key
                path=folder/"gfx/interface/icons/buildings"/(key+".dds")
                data=path.read_bytes()
                assert data[:4]==b"DDS " and struct.unpack_from("<II",data,12)==(78,78),path
                assert struct.unpack_from("<I",data,88)[0]==32 and len(data)==128+78*78*4,path
                assert data[128:] not in textures, f"Duplicate building icon: {key}"
                textures.add(data[128:])
        if mod == "administration":
            assert s.count("levels = 10")==3
            assert re.findall(r"empire_size_penalty_mult = (-[\d.]+)",s)==["-0.10","-0.20","-0.30","-0.40","-0.50"]
            assert s.count("upgrade_from = { bl_hub_")==5
            assert s.count("is_megastructure_type = bl_hub_")==6
        if mod in ("districts","worlds"):
            assert "add_modifier =" not in s
        assert not set(re.findall(r"\b(ship_uses_\w+|planet_is_\w+|country_uses_bio_ships)\b", s)) - triggers
        assert not set(re.findall(r'upgrades_to = "(\w+)"', s)) - set(components)
        assert not set(re.findall(r'upgrades = \{ (\w+)', s)) - set(buildings)
        assert not set(re.findall(r'component_set = "(BL_\w+)"', s)) - sets
        assert not set(re.findall(r'\bname = (bl_\w+)', s)) - set(strings[mod])
        for script in re.findall(r"script = (jobs/\w+)", s):
            assert (base / "inline_scripts" / (script + ".txt")).is_file(), script
    assert len(ship_textures)==180
    check_progression(base)
    print(total, "localisation keys:", sum(map(len, strings.values())))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    check(parser.parse_args().game)
