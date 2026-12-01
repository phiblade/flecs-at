"""Check that every generated Flecs function has a documented public binding."""
from pathlib import Path
import re

root = Path(__file__).resolve().parents[1]
src = root / "src"
native = set(re.findall(r"^function (ecs_\w+)\(", (src / "raw.at").read_text(), re.M))
exports = {}
for line in (src / "index.at").read_text().splitlines():
    if line.startswith("import "):
        for entry in line[7:].split(", "):
            target, _, alias = entry.partition(" as ")
            name = alias or target.split(".")[-1]
            if name in exports:
                raise SystemExit(f"duplicate public name: {name}")
            exports[name] = target

rows = re.findall(r"^\| `(ecs_\w+)` \| `(\w+)(\??)` \|", (root / "API.md").read_text(), re.M)
documented = {symbol for symbol, name, suffix in rows}
if documented != native or len(rows) != len(native):
    raise SystemExit(f"coverage differs from raw.at: {sorted(documented ^ native)}")
if len({name for symbol, name, suffix in rows}) != len(rows):
    raise SystemExit("two native operations share one public entry")
for symbol, name, suffix in rows:
    target = exports.get(name, "")
    if "." not in target:
        raise SystemExit(f"{symbol}: missing public entry {name}")
    module, member = target.split(".")
    if module == "raw":
        if member != symbol or suffix:
            raise SystemExit(f"{name}: wrong alias or checked declaration")
    else:
        source = (src / f"{module}.at").read_text()
        body = re.search(rf"^function {member}\(.*?(?=^function |^structure |\Z)", source, re.M | re.S)
        if not body or f"raw.{symbol}(" not in body.group():
            raise SystemExit(f"{module}.{member} no longer calls {symbol}")
print(f"{len(rows)} Flecs operations covered")
