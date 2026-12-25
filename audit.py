"""Developer-only regression report against a local Stellaris installation."""
import argparse
import re
import sys
from collections import defaultdict
from itertools import combinations
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from PIL import Image
import build
import check
import workshop


def buildings(game):
    common=game/"common"
    variables=dict(re.findall(r"(?m)^@(\w+)\s*=\s*([+-]?[\d.]+)",check.read_dir(common/"scripted_variables")))
    def definitions(text):
        return dict(re.findall(r"(?ms)^building_(\w+)\s*=\s*(\{.*?^})",re.sub(r"(?m)#.*","",text)))
    originals=definitions(check.read_dir(common/"buildings"))
    files=build.ROOT/"mods/bl_buildings/common/buildings"
    links=definitions((files/"zz_bl_links.txt").read_text())
    children=definitions((files/"bl_buildings.txt").read_text())
    def stats(body):
        result=defaultdict(list)
        fields=r"AMOUNT|\w+_(?:mult|add)|planet_orbital_bombardment_damage"
        def collect(text,pattern):
            for k,v in re.findall(rf"\b({pattern})\s*=\s*(@\w+|[+-]?[\d.]+)(?=\s|}})",text):
                if v.startswith("@"):
                    if v[1:] not in variables:
                        result[k].append(v)
                        continue
                    v=variables[v[1:]]
                result[k].append(float(v))
        collect(body,fields)
        for block in re.findall(r"\bproduces\s*=\s*\{((?:[^{}]|\{[^{}]*\})*)}",body):
            collect(block,r"\w+")
        return result
    assert len(links)==41
    visited=set()
    for parent,body in links.items():
        branch=re.search(r"upgrades\s*=\s*\{[^}]*building_bl_(\w+)_1\b",body)[1]
        prev=originals[parent]
        for tier in range(1,11):
            key=f"bl_{branch}_{tier}"
            assert key not in visited,key
            visited.add(key)
            child=children[key]
            a,b=stats(prev),stats(child)
            increases=[]
            for field,old in a.items():
                new=b[field]
                if tier==1 and branch in ("feforge","felab","fesilo") and field in (
                    "planet_building_build_speed_mult","planet_decision_enact_speed_mult"):
                    # These vanilla effects apply exclusively to Wilderness, excluded by BL.
                    assert "is_wilderness_empire = yes" in prev
                    continue
                if branch=="silo" and field in ("country_resource_max_add","situation_nomad_economy_max_progress_add"):
                    old=[sum(old)]
                assert len(new)>=len(old),(key,field,old,new)
                for x,y in zip(old,new):
                    if x==y:continue
                    assert isinstance(x,float) and isinstance(y,float),(key,field,x,y)
                    assert (y<x if x<0 else y>x),(key,field,x,y)
                    increases.append(field)
            assert increases,f"{key} has no measurable improvement"
            assert prev.count("jobs/fe_automation")==child.count("jobs/fe_automation"),key
            if branch in build.LINES:
                for block in ("convert_to","destroy_trigger","planet_limit","building_sets"):
                    assert prev.count(block+" =")==child.count(block+" ="),(key,block)
            prev=child
    assert visited==set(children)
    return "41 vanilla parents → 410 upgrades; numeric bonuses, jobs, automation and production"


def artwork():
    images={}
    for path in (build.ROOT/"assets/vanilla-inspired/buildings").glob("*.png"):
        with Image.open(path) as im:
            images[path.stem]=np.asarray(im.convert("RGBA").resize((50,50)),dtype=float)
    assert len(images)==41
    for a,b in combinations(images,2):
        assert np.abs(images[a]-images[b]).mean()>=13,(a,b)
    return "41 base images; 820 pairwise similarity checks"


def logs(path):
    unexpected=[]
    missing_mods=0
    for line in path.read_text(errors="replace").splitlines():
        if "already exists" in line and ("zz_bl_links.txt" in line or "zz_bl_market.txt" in line):continue
        if "zz_bl_yards.txt" in line and re.search(r"key: (titan|colossus|juggernaut)_(potential|possible)_construction already exists, using the one at",line):continue
        if "Could not find item in store backend." in line:continue
        if "Could not find files for mod:" in line and "/workshop/content/281990/" in line:
            missing_mods+=1
            continue
        if line.strip():unexpected.append(line)
    assert not unexpected,f"{len(unexpected)} unexpected lines: "+"; ".join(unexpected[:5])
    return ("No unexpected script errors (known overrides and offline store warning excluded); "
            f"{missing_mods} missing Workshop paths reported by launcher")


def archive(path):
    with ZipFile(path) as z:
        assert z.testzip() is None
        files={p.relative_to(build.ROOT).as_posix():p for p in (build.ROOT/"mods").rglob("*") if p.is_file()}
        assert {n for n in z.namelist() if n.startswith("mods/")}==files.keys()
        for name,p in files.items():
            assert z.read(name)==p.read_bytes(),name
    return f"{len(files)} mod files match the working tree"


if __name__=="__main__":
    if not __debug__:sys.exit("Run without -O")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--log",type=Path)
    parser.add_argument("--zip",type=Path)
    parser.add_argument("--report",type=Path,default=Path("AUDIT.md"))
    args=parser.parse_args()
    game=build.GAME
    tasks=[("Scripts",lambda:check.check(game)),("Workshop",workshop.check),
           ("Progression",lambda:buildings(game)),("Icons",artwork)]
    if args.log:tasks.append(("Game log",lambda:logs(args.log)))
    if args.zip:tasks.append(("Archive",lambda:archive(args.zip)))
    lines=["# Beyond Limits · Compatibility report","",
           "Source: local Stellaris installation. Only selected numeric effects are compared.",
           "The report checks the loaded files, not Steam ownership or active playsets.",""]
    failed=False
    for label,fn in tasks:
        try:
            result=fn()
            lines.append(f"- PASS · {label}: {result or 'OK'}")
        except Exception as err:
            failed=True
            lines.append(f"- FAIL · {label}: {err!r}")
    lines.extend(["","DLC files (installation does not guarantee activation):"])
    for name in ("The Machine Age","Overlord","Galactic Paragons","Utopia"):
        found=any(f'"{name}"' in p.read_text(errors="ignore") for p in (game/"dlc").glob("*/*.dlc"))
        lines.append(f"- {name}: {'present' if found else 'not detected'}")
    lines.extend(["","Static checks do not establish AI choices, UI layout or multiplayer stability."])
    args.report.write_text("\n".join(lines)+"\n")
    print("\n".join(lines))
    sys.exit(int(failed))
