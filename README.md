# Russian Anki Deck — Astronaut Prep

A comprehensive Russian language Anki deck built for astronaut candidacy preparation. 9,800+ notes covering everyday vocabulary through ISS technical terminology, with native-quality TTS audio on every card.

## What's in the deck

| Sub-deck | Cards | Description |
|----------|-------|-------------|
| 1-Alphabet | 39 | Cyrillic letters with pronunciation guides |
| 2-EE Vocab | 9 | Electrical engineering basics (Russian context) |
| 3-Space ISS | 6 | Core ISS/space terminology |
| 4-Sentences | 500 | A1 conversational sentences |
| 5-Frequency 9200 | ~18,400 | Top 9,200 Russian words by frequency (bidirectional) |
| 7-Technical | 136 | EE, control systems, ISS systems, biomed, embedded/comms, cosmonaut commands (bidirectional) |

**Total: ~19,080 cards from 9,817 notes.**

## Audio

Every card has Russian TTS audio generated with [Piper](https://github.com/rhasspy/piper) (MIT license) using the `ru_RU-irina-medium` voice model. Audio is freely redistributable.

## SRS preset

The deck includes a baked-in preset ("Astronaut Russian"):
- 25 new cards/day
- Learning steps: 1m → 10m → 1d
- Graduating interval: 2 days
- Easy interval: 4 days
- Maximum reviews: 9999/day
- Leech threshold: 5 lapses

FSRS is recommended but must be enabled client-side in Anki (Deck Options → FSRS toggle).

## Install

1. Download the `.apkg` from [Releases](../../releases)
2. Open Anki → File → Import → select the file
3. The deck, sub-decks, and preset import automatically
4. (Optional) Enable FSRS in Deck Options

## Sources & attribution

This deck was assembled from multiple sources. All original content has been transformed — vocabulary lists were merged, deduplicated, and reorganized; all audio was regenerated with open-source TTS to avoid redistribution issues.

### Vocabulary sources

- **Frequency word list (9,200 words):** Derived from [9197 cards - Russian Frequency Deck](https://ankiweb.net/shared/info/1234567890) on AnkiWeb. Original deck by Wikipedia frequency analysis. Word list, English translations, and example sentences used under fair use for educational purposes; original Yandex TTS audio was **not** redistributed — all audio regenerated with Piper TTS.

- **A1 sentences (500):** Sourced from openly available Russian A1 conversational materials and language-learning corpora.

- **Technical vocabulary (136 cards):** Original content compiled for this project. Categories: control systems, advanced EE, ISS systems, biomedical engineering, embedded/communications, cosmonaut commands. Terms cross-referenced against NASA/Roscosmos technical documentation and ISS crew training materials.

- **Alphabet (39 cards):** Standard Cyrillic alphabet with pronunciation descriptions. Pronunciation guides referenced [Russian For Everyone](https://www.russianforeveryone.com/) (not redistributed).

### Audio

All audio in this release is generated with:
- **Engine:** [Piper TTS](https://github.com/rhasspy/piper) v2023.11.14-2 (MIT license)
- **Voice:** [ru_RU-irina-medium](https://huggingface.co/rhasspy/piper-voices/tree/v1.0.0/ru/ru_RU/irina/medium) (MIT license)
- **Format:** MP3, 64 kbps, 22050 Hz

No audio from the original source decks (Yandex TTS, russianforeveryone.com, Google TTS) is included in this release.

### Tools

- Deck assembly and TTS generation scripts in [`scripts/`](scripts/)
- Built with Python, SQLite (Anki collection format), Piper TTS, FFmpeg

## Build from source

```bash
# Requires: python3, piper (with ru_RU-irina-medium model), ffmpeg
python3 scripts/regenerate-tts.py
```

## License

- **Deck structure, technical vocabulary, and build scripts:** MIT
- **Audio files:** MIT (Piper TTS output)
- **Source vocabulary and translations:** See attribution above

## Related

This deck is part of [astronaut-prep](https://github.com/lardahle/astronaut-prep), a public repo tracking astronaut candidacy preparation.
