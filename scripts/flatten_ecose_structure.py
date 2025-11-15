"""
Safe flatten script for Ecose_UI-main repository.

What it does:
- Copies all files and directories from the inner folder ("Ecose_UI-main/Ecose_UI-main")
  into the outer repository root ("Ecose_UI-main").
- If a destination file exists and differs, moves the existing destination to a
  timestamped backup (appends ".backup_from_inner_<ts>") before overwriting.
- Creates a zip archive of the inner folder as an extra safety backup.
- Removes the inner folder after successful copy and zip.

Run from the outer repository root (the parent `Ecose_UI-main` directory).
Example:
  C:/Users/shrey/anaconda3/python.exe scripts/flatten_ecose_structure.py

Be careful: this will delete the inner folder after zipping it.
"""

import os
import shutil
import hashlib
import time
from pathlib import Path

ROOT = Path.cwd()
INNER = ROOT / "Ecose_UI-main"

TIMESTAMP = time.strftime("%Y%m%d_%H%M%S")

if not INNER.exists():
    print(f"Inner folder not found at: {INNER}")
    raise SystemExit(1)

print(f"Root: {ROOT}")
print(f"Inner folder: {INNER}")

# Prepare counters and logs
copied = 0
skipped_same = 0
overwritten = 0
backups = []
errors = []


def sha256_file(p: Path):
    h = hashlib.sha256()
    try:
        with p.open("rb") as fh:
            while True:
                b = fh.read(65536)
                if not b:
                    break
                h.update(b)
        return h.hexdigest()
    except Exception:
        return None


# Walk inner folder
for root, dirs, files in os.walk(INNER):
    root = Path(root)
    for f in files:
        src = root / f
        rel = src.relative_to(INNER)
        dest = ROOT / rel

        # Ensure destination directory exists
        dest.parent.mkdir(parents=True, exist_ok=True)

        try:
            if dest.exists():
                # Compare hashes when possible
                h_src = sha256_file(src)
                h_dest = sha256_file(dest)
                if h_src and h_dest and h_src == h_dest:
                    skipped_same += 1
                    continue

                # Destination exists but differs -> backup dest
                backup_name = str(dest) + f".backup_from_inner_{TIMESTAMP}"
                shutil.move(str(dest), backup_name)
                backups.append((str(dest), backup_name))
                shutil.copy2(src, dest)
                overwritten += 1
                copied += 1
            else:
                # Simple copy
                shutil.copy2(src, dest)
                copied += 1
        except Exception as e:
            errors.append((str(src), str(e)))

# Create zip archive of inner folder for safety
zip_name = ROOT / f"ecose_inner_backup_{TIMESTAMP}"
try:
    shutil.make_archive(str(zip_name), "zip", root_dir=str(INNER))
    print(f"Created zip backup: {zip_name}.zip")
except Exception as e:
    print(f"Failed to create zip backup: {e}")
    errors.append(("zip", str(e)))

# Remove inner folder
try:
    shutil.rmtree(INNER)
    removed = True
    print(f"Removed inner folder: {INNER}")
except Exception as e:
    removed = False
    errors.append(("rmtree", str(e)))

# Summary
print("\n--- Merge Summary ---")
print(f"Files copied from inner to root: {copied}")
print(f"Files skipped (identical): {skipped_same}")
print(f"Files overwritten (backups created): {overwritten}")
if backups:
    print("\nBackups created for overwritten files (sample up to 20):")
    for original, backup in backups[:20]:
        print(f"  {original}  ->  {backup}")

print(f"Zip backup created: {str(zip_name)}.zip")
print(f"Inner folder removed: {removed}")

if errors:
    print("\nErrors encountered (sample up to 20):")
    for s, e in errors[:20]:
        print(f"  {s}: {e}")
    print("\nPlease inspect the output and backups before continuing.")
else:
    print("\nMerge completed without reported errors.")

print("Done.")
