"""
Restore .git backups created by flatten script: move any
files matching "*.backup_from_inner_*" whose original path is inside
`.git/` back to their original locations.

Run from repository root:
  C:/Users/shrey/anaconda3/python.exe scripts/restore_git_backups.py
"""

import os
from pathlib import Path
import shutil

ROOT = Path.cwd()
pattern = ".backup_from_inner_"
restored = []
errors = []

for root, dirs, files in os.walk(ROOT):
    for f in files:
        if pattern in f:
            backup_path = Path(root) / f
            # Determine original path (remove suffix)
            suffix_index = f.find(pattern)
            orig_name = f[:suffix_index]
            orig_path = Path(root) / orig_name
            # Only operate if original path is in a .git directory
            if ".git" in str(orig_path).split(os.sep):
                try:
                    # If orig_path exists, remove it first to allow restore
                    if orig_path.exists():
                        try:
                            orig_path.unlink()
                        except Exception:
                            # try to remove file-like (could be non-file)
                            try:
                                if orig_path.is_dir():
                                    shutil.rmtree(orig_path)
                                else:
                                    orig_path.unlink()
                            except Exception:
                                pass
                    shutil.move(str(backup_path), str(orig_path))
                    restored.append((str(backup_path), str(orig_path)))
                except Exception as e:
                    errors.append((str(backup_path), str(e)))

print("Restore .git backups summary:")
print(f"Backups restored: {len(restored)}")
for b, o in restored[:50]:
    print(f"  {b} -> {o}")
if errors:
    print("\nErrors:")
    for b, e in errors[:50]:
        print(f"  {b}: {e}")
else:
    print("No errors detected.")

print("Done.")
