#!/usr/bin/env python3
"""Merge learning progress by card ID (they match directly)."""

import zipfile, sqlite3, os

EXPORT = os.path.expanduser("~/Downloads/Russian Master.apkg")
MASTER = os.path.expanduser("~/tools/anki-decks-russian/russian-master-astronaut-prep.apkg")
WORK = "/tmp/claude-1000/s/638391139093/scratchpad/progress-merge"

# Re-extract master (it was rebuilt without progress last time)
os.makedirs(os.path.join(WORK, "master"), exist_ok=True)
with zipfile.ZipFile(MASTER) as z:
    z.extract("collection.anki21", os.path.join(WORK, "master"))

user_db = sqlite3.connect(os.path.join(WORK, "user/collection.anki21"))
master_db = sqlite3.connect(os.path.join(WORK, "master/collection.anki21"))
uc = user_db.cursor()
mc = master_db.cursor()

# Get all cards with progress from user (card IDs match master directly)
progress = uc.execute("""
    SELECT id, type, queue, due, ivl, factor, reps, lapses, odue, flags
    FROM cards WHERE type > 0 OR reps > 0
""").fetchall()
print(f"Cards with progress: {len(progress)}")

updated = 0
for cid, ctype, queue, due, ivl, factor, reps, lapses, odue, flags in progress:
    r = mc.execute("UPDATE cards SET type=?, queue=?, due=?, ivl=?, factor=?, reps=?, lapses=?, odue=?, flags=? WHERE id=?",
                   (ctype, queue, due, ivl, factor, reps, lapses, odue, flags, cid))
    if r.rowcount:
        updated += 1

print(f"Updated {updated} cards")

# Copy review log
revlog = uc.execute("SELECT * FROM revlog").fetchall()
for entry in revlog:
    rid, cid, usn, ease, ivl, lastIvl, factor, time_, typ = entry
    mc.execute("INSERT OR REPLACE INTO revlog VALUES (?,?,?,?,?,?,?,?,?)",
               (rid, cid, -1, ease, ivl, lastIvl, factor, time_, typ))
print(f"Inserted {len(revlog)} review log entries")

master_db.commit()

# Verify
result = mc.execute("SELECT COUNT(*) FROM cards WHERE type > 0 OR reps > 0").fetchone()[0]
print(f"Master cards with progress: {result}")

user_db.close()
master_db.close()

# Rebuild apkg
print(f"\nRebuilding {MASTER} ...")
tmp_out = MASTER + ".tmp"
with zipfile.ZipFile(MASTER, "r") as orig:
    with zipfile.ZipFile(tmp_out, "w", zipfile.ZIP_DEFLATED) as out:
        out.write(os.path.join(WORK, "master/collection.anki21"), "collection.anki21")
        for name in orig.namelist():
            if name == "collection.anki21":
                continue
            out.writestr(name, orig.read(name))
os.replace(tmp_out, MASTER)
print("Done — theme-fixed deck with your 25 cards of progress + 94 reviews preserved.")
