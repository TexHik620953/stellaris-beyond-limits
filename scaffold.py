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
}


def create(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--register", type=Path, help="Stellaris user mod directory")
    args = parser.parse_args()
    for key, (title, folder) in MODULES.items():
        mod = ROOT / "mods" / f"bl_{key}"
        descriptor = mod / "descriptor.mod"
        create(descriptor, f'version="0.5.1"\npicture="thumbnail.png"\ntags={{ "Gameplay" }}\n'
               f'name="Beyond Limits: {title}"\nsupported_version="4.6.*"\n')
        if args.register:
            create(args.register / f"{mod.name}.mod",
                   descriptor.read_text(encoding="utf-8").rstrip()
                   + f'\npath="{mod.as_posix()}"\n')
