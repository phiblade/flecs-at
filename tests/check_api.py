"""Check that every generated Flecs function has a documented public binding."""
from pathlib import Path
import re

root = Path(__file__).resolve().parents[1]
src = root / "src"
native = set(re.findall(r"^(ecs_\w+) := \(", (src / "raw.at").read_text(), re.M))
exports = {}
source = (src / "root.at").read_text()
for name, target in re.findall(r"^alias (\w+) = (\w+\.\w+)$", source, re.M):
    if name in exports:
        raise SystemExit(f"duplicate public name: {name}")
    exports[name] = target

rows = re.findall(r"^\| `(ecs_\w+)` \| `(\w+)([?!]?)` \|", (root / "API.md").read_text(), re.M)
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
        body = re.search(rf"^{re.escape(member)} := \(.*?(?=^\w|\Z)", source, re.M | re.S)
        calls_native = body and f"raw.{symbol}(" in body.group()
        if body and not calls_native:
            # Checked component operations delegate through the dispatch frame.
            forwarded = re.search(r"(?:dispatch|delivery)\.(\w+)\(", body.group())
            if forwarded:
                impl = (src / "dispatch.at").read_text()
                adapter = re.search(rf"^{forwarded[1]} := .*?(?=^\w|\Z)", impl, re.M | re.S)
                calls_native = adapter and f"raw.{symbol}(" in adapter.group()
        if not calls_native:
            raise SystemExit(f"{module}.{member} no longer calls {symbol}")
print(f"{len(rows)} Flecs operations covered")
