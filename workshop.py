"""Offline checks for local Workshop sources. Never uploads or edits files."""
import re
import struct
from scaffold import ROOT, MODULES


def check():
    ids = {}
    versions = set()
    for key, (title, _) in MODULES.items():
        mod = ROOT / "mods" / f"bl_{key}"
        descriptor = (mod/"descriptor.mod").read_text(encoding="utf-8-sig")
        def field(name):
            values = re.findall(rf'(?m)^\s*{name}\s*=\s*"([^"]*)"', descriptor)
            if len(values)!=1 or not values[0]:
                raise ValueError(f"{mod}: invalid {name}")
            return values[0]
        versions.add(field("version"))
        if field("name") != f"Beyond Limits: {title}" or field("supported_version") != "4.6.*":
            raise ValueError(f"{mod}: check name and game version")
        if re.search(r"(?m)^\s*(path|archive|replace_path)\s*=",descriptor):
            raise ValueError(f"{mod}: unexpected path directive")
        item = "unpublished"
        if re.search(r"(?m)^\s*remote_file_id\s*=",descriptor):
            item = field("remote_file_id")
            if not re.fullmatch("[1-9][0-9]*",item) or item in ids:
                raise ValueError(f"{mod}: invalid or duplicate Workshop ID {item}")
            ids[item] = key
        if field("picture") != "thumbnail.png":
            raise ValueError(f"{mod}: check picture")
        png = (mod/"thumbnail.png").read_bytes()
        if not png.startswith(b"\x89PNG\r\n\x1a\n") or len(png)>=1024**2:
            raise ValueError(f"{mod}: expected PNG below 1 MiB")
        w,h = struct.unpack_from(">II",png,16)
        if w!=h or not w:
            raise ValueError(f"{mod}: expected square thumbnail")
        allowed = {"common":{".txt"}, "events":{".txt"}, "gfx":{".dds"},
                   "interface":{".gfx",".gui"}, "localisation":{".yml"}}
        for path in mod.rglob("*"):
            rel = path.relative_to(mod)
            if path.is_symlink() or any(part.startswith(".") for part in rel.parts):
                raise ValueError(f"Unexpected Workshop path: {path}")
            if path.is_file() and str(rel) not in {"descriptor.mod","thumbnail.png"}:
                if path.suffix not in allowed.get(rel.parts[0],set()):
                    raise ValueError(f"Unexpected Workshop file: {path}")
        if key!="debug":
            for lang in ("russian","english"):
                text=(mod/"localisation"/lang/f"bl_{key}_l_{lang}.yml").read_text(encoding="utf-8")
                if not text.startswith("\ufeffl_"+lang+":"):
                    raise ValueError(f"{mod}: check {lang} encoding or header")
        print(f"{mod.name:20} {w}x{h}  {item}")
    if len(versions)!=1:
        raise ValueError(f"Inconsistent versions: {versions}")
    print(f"{len(MODULES)} modules, version {versions.pop()}, {len(ids)} recorded IDs")


if __name__=="__main__":
    check()
