#!/usr/bin/env python3
"""Strip hardcoded background/color from Russian Anki deck card templates.
Let Anki's native theme (light/dark/e-paper) control appearance."""

import sqlite3
import json
import shutil
import sys

SRC = os.path.expanduser("~/tools/anki-decks-russian/russian-master-astronaut-prep.apkg")
WORK = "/tmp/claude-1000/s/638391139093/scratchpad/anki-style-fix"

import os, zipfile
os.makedirs(WORK, exist_ok=True)

# Extract
with zipfile.ZipFile(SRC) as z:
    z.extract("collection.anki21", WORK)
    # Keep media map
    try:
        z.extract("media", WORK)
    except KeyError:
        pass

db = sqlite3.connect(os.path.join(WORK, "collection.anki21"))
cur = db.cursor()

models = json.loads(cur.execute("SELECT models FROM col").fetchone()[0])

for mid, m in models.items():
    name = m["name"]
    old_css = m.get("css", "")

    if name == "Basic (and reversed card)":
        # Remove hardcoded colors, keep layout
        m["css"] = ".card {\n  font-family: arial;\n  font-size: 20px;\n  text-align: center;\n}\n"
        print(f"[{name}] stripped hardcoded black/white")

    elif name == "Russian Supplement (Astronaut Prep)":
        # Remove dark background, keep font
        m["css"] = ".card {\n  font-family: sans-serif;\n  font-size: 20px;\n  text-align: center;\n}\n"
        print(f"[{name}] stripped dark background #1a1a2e")

    elif name == "Russian Technical":
        # Remove GitHub-dark background, keep font
        m["css"] = ".card {\n  font-family: sans-serif;\n  font-size: 20px;\n  text-align: center;\n}\n"
        print(f"[{name}] stripped dark background #0d1117")

    else:
        print(f"[{name}] no changes")

cur.execute("UPDATE col SET models = ?", (json.dumps(models),))
db.commit()

# Verify
models2 = json.loads(cur.execute("SELECT models FROM col").fetchone()[0])
for mid, m in models2.items():
    print(f"  {m['name']}: css = {m['css']!r}")
db.close()

# Rebuild apkg (zip with collection.anki21 + media files)
import tempfile
out_path = SRC  # overwrite in place

# We need all media files from the original
print(f"\nRebuilding {out_path} ...")
with zipfile.ZipFile(SRC, "r") as orig:
    member_names = orig.namelist()

# Create new zip in temp, then move
tmp_out = out_path + ".tmp"
with zipfile.ZipFile(SRC, "r") as orig:
    with zipfile.ZipFile(tmp_out, "w", zipfile.ZIP_DEFLATED) as out:
        # Write updated collection
        out.write(os.path.join(WORK, "collection.anki21"), "collection.anki21")
        # Copy everything else from original
        for name in orig.namelist():
            if name == "collection.anki21":
                continue
            out.writestr(name, orig.read(name))

os.replace(tmp_out, out_path)
print(f"Done. {out_path} updated with theme-neutral styling.")
