"""Check that every generated Flecs function has a documented public binding."""
from pathlib import Path
import re

root = Path(__file__).resolve().parents[1]
src = root / "src"
native = set(re.findall(r"^(ecs_\w+) := \(", (src / "raw.at").read_text(), re.M))
exports = {}
source = re.sub(r"#.*", "", (src / "index.at").read_text())
for statement in re.split(r"(?=^\S)", source, flags=re.M):
    if not statement.startswith("import "):
        continue
    module, colon, members = " ".join(statement[7:].split()).partition(":")
    entries = members.split(",") if colon else [module]
    for entry in entries:
        entry = entry.strip()
        if not entry:
            continue
        target, _, alias = entry.partition(" as ")
        name = alias or target.split(".")[-1]
        if name in exports:
            raise SystemExit(f"duplicate public name: {name}")
        exports[name] = f"{module}.{target}" if colon else target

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
