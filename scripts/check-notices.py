"""Check the reviewed lock inventory and the exact notices shipped to users."""

import re
import sys
import tarfile
import zipfile
from pathlib import Path

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib

version = sys.argv[1]
audit = Path("docs/THIRD_PARTY_LICENSE_AUDIT.md")
lock = tomllib.loads(Path("uv.lock").read_text(encoding="utf-8"))
locked = {(p["name"], p["version"]) for p in lock["package"] if p["name"] != "fabulae"}
inventory = audit.read_text(encoding="utf-8").partition("## Dependency inventory")[2]
reviewed = set()
for row in inventory.strip().splitlines()[2:]:  # Skip the table header and divider.
    cells = [cell.strip() for cell in row.strip().removeprefix("|").removesuffix("|").split("|")]
    if len(cells) != 4 or not all(cells) or cells[3] != "Compatible":
        sys.exit(f"Invalid inventory row in {audit}: {row}")
    name, release, _, _ = cells
    reviewed.add((re.sub(r"[-_.]+", "-", name.lower()), release))
if locked != reviewed:
    sys.exit(f"Update {audit}: missing {sorted(locked - reviewed)}, stale {sorted(reviewed - locked)}")

base = f"fabulae-{version}"
with zipfile.ZipFile(f"dist/{base}-py3-none-any.whl") as wheel, tarfile.open(f"dist/{base}.tar.gz") as sdist:
    for path in (Path("LICENSE"), audit):
        expected = path.read_bytes()
        if wheel.read(f"{base}.dist-info/licenses/{path}") != expected:
            sys.exit(f"Wheel does not match {path}")
        source = sdist.extractfile(f"{base}/{path}")
        if source is None or source.read() != expected:
            sys.exit(f"Source distribution does not match {path}")
