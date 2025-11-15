"""
Attempt to make files writable and remove the inner folder safely.
Run from repo root; expects inner folder at './Ecose_UI-main'.
"""

import os
import shutil
from pathlib import Path
import stat

ROOT = Path.cwd()
INNER = ROOT / "Ecose_UI-main"

if not INNER.exists():
    print(f"Inner folder not found at: {INNER}")
    raise SystemExit(1)

errors = []

# Walk and make writable
for root, dirs, files in os.walk(INNER):
    for name in files:
        p = Path(root) / name
        try:
            p.chmod(stat.S_IWRITE)
        except Exception as e:
            errors.append((str(p), str(e)))
    for name in dirs:
        p = Path(root) / name
        try:
            p.chmod(stat.S_IWRITE)
        except Exception as e:
            errors.append((str(p), str(e)))

# Try to remove
try:
    shutil.rmtree(INNER)
    print(f"Removed inner folder: {INNER}")
except Exception as e:
    print(f"Failed to remove inner folder: {e}")
    errors.append((str(INNER), str(e)))

if errors:
    print("Errors (sample up to 50):")
    for p, e in errors[:50]:
        print(f"  {p}: {e}")
else:
    print("No errors encountered")

print("Done.")
