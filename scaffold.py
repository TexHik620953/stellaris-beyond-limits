"""Create missing Workshop source files and local launcher descriptors."""
from pathlib import Path
import argparse

ROOT = Path(__file__).resolve().parent
MODULES = {
    "core": ("Settings", "edicts"),
    "weapons": ("Weapons", "component_templates"),
    "systems": ("Ship Systems", "component_templates"),
    "buildings": ("Buildings", "buildings"),
    "districts": ("Districts", "districts"),
    "worlds": ("Planetary Engineering", "decisions"),
    "fleets": ("Fleets", "static_modifiers"),
    "stations": ("Starbases", "starbase_levels"),
    "mega": ("Megastructures", "megastructures"),
    "research": ("Repeatable Research", "technology"),
    "administration": ("Administration", "megastructures"),
    "debug": ("Tick Monitor", "on_actions"),
    "leaders": ("Leaders", "defines"),
    "rings": ("Orbital Infrastructure", "starbase_buildings"),
    "traditions": ("Traditions", "defines"),
    "sections": ("Ship Sections", "section_templates"),
}


def create(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_text(text, encoding="utf-8")


def leader_defines(cap):
    if cap not in (20,30,50):
        raise ValueError(cap)
    levels=" ".join(map(str,[*range(1,11),*range(12,cap+1,2)]))
    return f"""NGameplay = {{
    LEADER_BASE_SKILL_CAP = {cap}
    LEADER_MAX_SKILL_CAP = {cap}
    LEADER_TRAIT_SELECTION_LEVELS = {{ {levels} }}
}}"""


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--register", type=Path, help="Stellaris user mod directory")
    parser.add_argument("--leader-cap",choices=(20,30,50),type=int,
                        help="Create a local startup override in --register; 20 removes the override")
    args = parser.parse_args()
    if args.leader_cap is not None:
        if not args.register:
            parser.error("--leader-cap requires --register")
        folder=args.register/"bl_local_leader_cap"
        desc=folder.with_suffix(".mod")
        if desc.exists() and str(folder.resolve().as_posix()) not in desc.read_text():
            parser.error("Launcher descriptor already points to another installation")
        defines=folder/"common/defines/zz_bl_local_cap.txt"
        if args.leader_cap==20:
            if desc.exists():
                defines.unlink(missing_ok=True)
                (folder/"descriptor.mod").unlink(missing_ok=True)
                desc.unlink()
        else:
            defines.parent.mkdir(parents=True,exist_ok=True)
            defines.write_text(leader_defines(args.leader_cap)+"\n")
            text=f'name="BL: Local leader cap {args.leader_cap}"\nsupported_version="4.6.*"\n'
            (folder/"descriptor.mod").write_text(text)
            desc.write_text(text+f'path="{folder.resolve().as_posix()}"\n')
        raise SystemExit(0)
    for key, (title, folder) in MODULES.items():
        mod = ROOT / "mods" / f"bl_{key}"
        descriptor = mod / "descriptor.mod"
        create(descriptor, f'version="0.6.1"\npicture="thumbnail.png"\ntags={{ "Gameplay" }}\n'
               f'name="Beyond Limits: {title}"\nsupported_version="4.6.*"\n')
        if args.register:
            create(args.register / f"{mod.name}.mod",
                   descriptor.read_text(encoding="utf-8").rstrip()
                   + f'\npath="{mod.as_posix()}"\n')
