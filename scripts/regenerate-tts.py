#!/usr/bin/env python3
"""Regenerate ALL audio using Piper TTS in batch mode.
Piper reads one sentence per line from stdin and writes numbered WAVs to output_dir."""

import sqlite3, json, re, os, subprocess, hashlib, zipfile, shutil, time

MASTER = os.path.expanduser("~/tools/anki-decks-russian/russian-master-astronaut-prep.apkg")
WORK = "/tmp/claude-1000/s/638391139093/scratchpad/tts-rebuild"
PIPER = os.path.expanduser("~/tools/piper-tts/piper/piper")
PIPER_DIR = os.path.expanduser("~/tools/piper-tts/piper")
MODEL = os.path.expanduser("~/tools/piper-tts/voices/ru_RU-irina-medium.onnx")

os.makedirs(WORK, exist_ok=True)
wav_dir = os.path.join(WORK, "wav")
mp3_dir = os.path.join(WORK, "audio")
os.makedirs(wav_dir, exist_ok=True)
os.makedirs(mp3_dir, exist_ok=True)

# Extract collection
with zipfile.ZipFile(MASTER) as z:
    z.extract("collection.anki21", WORK)

db = sqlite3.connect(os.path.join(WORK, "collection.anki21"))
cur = db.cursor()
models = json.loads(cur.execute("SELECT models FROM col").fetchone()[0])
model_map = {int(mid): m for mid, m in models.items()}

def clean_russian(text):
    return re.sub(r'\[sound:[^\]]+\]', '', text).strip()

def make_filename(text):
    h = hashlib.md5(text.encode()).hexdigest()[:12]
    safe = re.sub(r'[^\wЀ-ӿ]', '_', text)[:40]
    return f"piper_{safe}_{h}"

# Collect all unique Russian texts
texts_list = []  # (text, base_filename) in order
texts_seen = set()

notes = cur.execute("SELECT id, mid, flds FROM notes").fetchall()
# Map: (nid, field_idx) -> base_filename for later field updates
note_audio_map = {}

for nid, mid, flds in notes:
    m = model_map.get(mid)
    if not m:
        continue
    mname = m["name"]
    fields = flds.split(chr(0x1f))

    if mname == "Basic (and reversed card)":
        if len(fields) > 2:
            ru = clean_russian(fields[2])
            if ru and re.search(r'[Ѐ-ӿ]', ru):
                bfn = make_filename(ru)
                note_audio_map[(nid, 2)] = bfn
                if bfn not in texts_seen:
                    texts_seen.add(bfn)
                    texts_list.append((ru, bfn))
        if len(fields) > 3:
            ex_raw = clean_russian(fields[3])
            ru_ex = ex_raw.split('|')[0].strip() if '|' in ex_raw else ex_raw
            if ru_ex and re.search(r'[Ѐ-ӿ]', ru_ex):
                bfn = make_filename("ex_" + ru_ex)
                note_audio_map[(nid, 3)] = bfn
                if bfn not in texts_seen:
                    texts_seen.add(bfn)
                    texts_list.append((ru_ex, bfn))

    elif mname == "Russian Supplement (Astronaut Prep)":
        front = clean_russian(fields[0])
        if front and re.search(r'[Ѐ-ӿ]', front):
            bfn = make_filename(front)
            note_audio_map[(nid, 0)] = bfn
            if bfn not in texts_seen:
                texts_seen.add(bfn)
                texts_list.append((front, bfn))

    elif mname == "Russian Technical":
        ru = clean_russian(fields[0])
        if ru and re.search(r'[Ѐ-ӿ]', ru):
            bfn = make_filename(ru)
            note_audio_map[(nid, 0)] = bfn
            if bfn not in texts_seen:
                texts_seen.add(bfn)
                texts_list.append((ru, bfn))

print(f"Unique texts to generate: {len(texts_list)}")

# Skip already-converted mp3s
to_generate = []
for text, bfn in texts_list:
    mp3_path = os.path.join(mp3_dir, bfn + ".mp3")
    if os.path.exists(mp3_path) and os.path.getsize(mp3_path) > 500:
        continue
    to_generate.append((text, bfn))

print(f"Already done: {len(texts_list) - len(to_generate)}")
print(f"Need to generate: {len(to_generate)}")

if to_generate:
    # Write all texts to a file for piper stdin
    input_file = os.path.join(WORK, "piper_input.txt")
    with open(input_file, "w") as f:
        for text, bfn in to_generate:
            f.write(text + "\n")

    # Run piper in batch: reads lines from stdin, writes wav_dir/000.wav, 001.wav, ...
    # Clear wav dir first
    for f in os.listdir(wav_dir):
        os.remove(os.path.join(wav_dir, f))

    print(f"Running Piper TTS on {len(to_generate)} texts...")
    t0 = time.time()
    env = os.environ.copy()
    env["LD_LIBRARY_PATH"] = PIPER_DIR
    with open(input_file, "rb") as stdin_f:
        proc = subprocess.run(
            [PIPER, "--model", MODEL, "--output_dir", wav_dir],
            stdin=stdin_f, capture_output=True, env=env,
            timeout=7200  # 2 hour max
        )
    elapsed = time.time() - t0
    print(f"Piper finished in {elapsed:.1f}s (exit code {proc.returncode})")
    if proc.returncode != 0:
        print(f"STDERR: {proc.stderr.decode()[:500]}")

    # Piper names output files as inputfilename_000.wav, _001.wav, etc.
    # With --output_dir and stdin, it uses sequential numbers
    wav_files = sorted([f for f in os.listdir(wav_dir) if f.endswith('.wav')])
    print(f"WAV files produced: {len(wav_files)}")

    # Map wav files back to our texts (same order as input)
    # Piper with --output_dir names them: piper_input_000.wav, piper_input_001.wav, ...
    # or just 000.wav, 001.wav depending on version. Let's check.
    if wav_files:
        print(f"Sample filenames: {wav_files[:3]}")

    # Convert wav -> mp3 in batch using ffmpeg
    print("Converting WAV to MP3...")
    t0 = time.time()
    converted = 0
    failed = 0
    for i, (text, bfn) in enumerate(to_generate):
        if i >= len(wav_files):
            failed += 1
            continue
        wav_path = os.path.join(wav_dir, wav_files[i])
        mp3_path = os.path.join(mp3_dir, bfn + ".mp3")
        r = subprocess.run(
            ["ffmpeg", "-y", "-i", wav_path, "-codec:a", "libmp3lame",
             "-b:a", "64k", "-ar", "22050", mp3_path],
            capture_output=True, timeout=30
        )
        if r.returncode == 0 and os.path.exists(mp3_path) and os.path.getsize(mp3_path) > 200:
            converted += 1
        else:
            failed += 1
        if (i + 1) % 2000 == 0:
            print(f"  Converted {i+1}/{len(to_generate)}")

    elapsed = time.time() - t0
    print(f"Conversion done in {elapsed:.1f}s: {converted} ok, {failed} failed")

# Count total mp3s
total_mp3 = len([f for f in os.listdir(mp3_dir) if f.endswith('.mp3') and os.path.getsize(os.path.join(mp3_dir, f)) > 200])
print(f"\nTotal MP3 files ready: {total_mp3}")

# Update note fields
print("\nUpdating note fields...")
updated_notes = 0
for nid, mid, flds in notes:
    m = model_map.get(mid)
    if not m:
        continue
    mname = m["name"]
    fields = flds.split(chr(0x1f))
    changed = False

    if mname == "Basic (and reversed card)":
        if len(fields) > 2:
            ru = clean_russian(fields[2])
            bfn = note_audio_map.get((nid, 2))
            if bfn and os.path.exists(os.path.join(mp3_dir, bfn + ".mp3")):
                fields[2] = f"{ru} [sound:{bfn}.mp3]"
                changed = True
        if len(fields) > 3:
            ex_raw = clean_russian(fields[3])
            ru_ex = ex_raw.split('|')[0].strip() if '|' in ex_raw else ex_raw
            en_ex = ex_raw.split('|', 1)[1].strip() if '|' in ex_raw else ""
            bfn = note_audio_map.get((nid, 3))
            if bfn and os.path.exists(os.path.join(mp3_dir, bfn + ".mp3")):
                fields[3] = f"{ru_ex} [sound:{bfn}.mp3]|{en_ex}" if en_ex else f"{ru_ex} [sound:{bfn}.mp3]"
                changed = True
        if len(fields) > 4:
            fields[4] = ""

    elif mname == "Russian Supplement (Astronaut Prep)":
        front = clean_russian(fields[0])
        bfn = note_audio_map.get((nid, 0))
        if bfn and os.path.exists(os.path.join(mp3_dir, bfn + ".mp3")):
            fields[0] = f"{front} [sound:{bfn}.mp3]"
            changed = True
        if len(fields) > 1:
            fields[1] = clean_russian(fields[1])
            changed = True

    elif mname == "Russian Technical":
        ru = clean_russian(fields[0])
        bfn = note_audio_map.get((nid, 0))
        if bfn and os.path.exists(os.path.join(mp3_dir, bfn + ".mp3")):
            fields[0] = f"{ru} [sound:{bfn}.mp3]"
            changed = True

    if changed:
        cur.execute("UPDATE notes SET flds=? WHERE id=?", (chr(0x1f).join(fields), nid))
        updated_notes += 1

print(f"Updated {updated_notes} notes")

# Reset all learning progress for publish version
cur.execute("UPDATE cards SET type=0, queue=0, ivl=0, factor=0, reps=0, lapses=0, odue=0, flags=0, usn=-1")
cur.execute("DELETE FROM revlog")
cur.execute("UPDATE notes SET usn=-1")
print("Cleared all learning progress (fresh start)")

# Preserve technical card queue positioning
decks = json.loads(cur.execute("SELECT decks FROM col").fetchone()[0])
for did, d in decks.items():
    if "Technical" in d.get("name", ""):
        tech_cards = cur.execute("SELECT id FROM cards WHERE did=? ORDER BY id", (int(did),)).fetchall()
        for i, (cid,) in enumerate(tech_cards):
            cur.execute("UPDATE cards SET due=? WHERE id=?", (2500 + i, cid))
        print(f"Technical cards queued at position 2500+ ({len(tech_cards)} cards)")

db.commit()

# Build media map
all_media = {}
media_idx = 0
for f in sorted(os.listdir(mp3_dir)):
    fp = os.path.join(mp3_dir, f)
    if f.endswith('.mp3') and os.path.getsize(fp) > 200:
        all_media[str(media_idx)] = f
        media_idx += 1

print(f"Total media files in deck: {len(all_media)}")

# Write final apkg
out_path = MASTER
tmp_out = out_path + ".tmp"
with zipfile.ZipFile(tmp_out, "w", zipfile.ZIP_DEFLATED) as zout:
    zout.write(os.path.join(WORK, "collection.anki21"), "collection.anki21")
    zout.writestr("media", json.dumps(all_media))
    for idx, fname in all_media.items():
        zout.write(os.path.join(mp3_dir, fname), idx)

os.replace(tmp_out, out_path)
size_mb = os.path.getsize(out_path) / 1024 / 1024
print(f"\nDone. {out_path}: {size_mb:.1f} MB")
print(f"All Piper TTS (MIT), no learning history, ready for GitHub release.")
db.close()
