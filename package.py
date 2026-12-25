"""Create a portable archive without user settings, logs or local launcher paths."""
from zipfile import ZipFile, ZIP_DEFLATED
from scaffold import ROOT


if __name__ == "__main__":
    with ZipFile(ROOT / "Beyond-Limits.zip", "w", ZIP_DEFLATED) as archive:
        for name in ("MODS.MD", "RELEASE.md", "scaffold.py", "build.py", "expansion.py", "monitor.py", "check.py", "tier_atlas.py", "leader_icons.py", "covers.py", "workshop.py"):
            archive.write(ROOT / name, name)
        for group in ("buildings", "components"):
            for path in sorted((ROOT/"assets/vanilla-inspired"/group).glob("*.png")):
                archive.write(path,path.relative_to(ROOT))
        for path in sorted((ROOT / "mods").rglob("*")):
            if path.is_file() and path.suffix in {".txt", ".mod", ".yml", ".gfx", ".gui", ".png", ".dds"}:
                archive.write(path, path.relative_to(ROOT))
