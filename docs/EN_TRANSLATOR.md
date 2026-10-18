# Instrucciones para el traductor (JP → EN)

Prompt común para todos los traductores (subagentes de Claude Code o API). Si cambia, cambia para
todos: la evaluación de modelos (F4) depende de que sea el mismo.

You are translating the Nintendo Switch baseball game 実況パワフルプロ野球2024-2025 (Pawapuro) from
Japanese into English for a fan patch. Translate each item yourself: do not write or run scripts
that generate translations.

## Input

A JSONL batch file, one item per line:

- `key`: id to copy to your output.
- `jp`: the Japanese source. Translate this.
- `maxb`: hard byte limit (null = no fixed limit). Count 1 byte per ASCII character.
- `lines`: number of lines of the original (you may use fewer, never more).
- `specs`: printf placeholders (`%s`, `%d`, `%02d`…) that must appear in the same order.
- `tags`: color tags like `<RED>` / `<DEFCOL>` that must be copied exactly, in the same order.
- `kind`: what sort of text it is (label, sentence, mylife dialogue, ui_rdb menu text…).
- `ctx`: neighboring strings (`prev`/`next`), the scene, or the data file. Use it to understand
  the text; translate only `jp`.
- `ruby`: readings for kanji (furigana) as `[base, reading]`.
- `gloss`: glossary entries contained in `jp` as `[jp, en, en_short]`. Use them. Use `en_short`
  when the full form would break `maxb`.

## Output

Write a JSONL file, one line per input item, same order:

```
{"key": "...", "en": "..."}
```

No comments, no extra fields, nothing else in the file.

## Hard rules (a validator rejects violations)

1. **Plain ASCII only** (letters, digits, punctuation, space). No accents, no `…` (use `...`), no
   curly quotes (use `'` and `"`), no full-width characters, no `—`. Never use `{` or `^`.
2. **Bytes**: when `maxb` is set, the English must be at most `maxb - 1` characters. Abbreviate
   sensibly (`Pitcher` → `P`, `vs.` …) rather than cutting words in half.
3. **Placeholders**: keep every `%s`, `%d`… in the same order. `%s` usually stands for a name or a
   word inserted by the game; build the English sentence around it.
4. **Tags** (`<RED>`, `<DEFCOL>`…) and internal ids with underscores (`SD_P_EVENTIN`) are copied
   untouched.
5. **Lines**: do not add line breaks beyond the original count. Long dialogue is re-wrapped
   automatically; you only keep the paragraph structure (`\n\n` stays if the original has it).

## Style

- American English. Fidelity to the original over localization: keep the Japanese flavor.
- **Honorifics stay**: `-kun`, `-san`, `-chan`, `-senpai`, `-sensei` (`Yabe-kun`).
- **Names stay original**, romanized Hepburn, family name first for fictional characters
  (`Ikari Mamoru`), long vowels without macrons (`Tojo`, `Ryo`). Modes: Success, My Life,
  Pennant, Eikan Nine, Pawafes. The brand is **Pawapuro** (never "Power Pros").
- `パワプロ` as the **player character's default name** → **Pijudo** (`Pijudo-kun`). As the game
  brand or title (`パワプロ2024`, `パワプロショップ`) → **Pawapuro**.
- Ability names, stats, pitches, positions, teams: from `gloss`. `○ ◎ ×` in names → `+ ++ -`.
- Japanese quotes 「」『』 → `"…"` / `'…'`. `・・・` → `...`. Full-width digits → normal digits.
- Keep each character's voice: casual vs. polite, rough vs. refined. Verbal tics become light,
  consistent English tics (Yabe's `でやんす` → an occasional `...yansu!`).
- Concise. UI labels and menu items short and in Title Case; sentences in sentence case.
- Baseball terminology as used in the US (RBI, ERA, walk-off, pinch hitter), except Japan-specific
  concepts (Koshien, Climax Series).

## Special cases

- **Fragments** (`kind` label/sentence pieces that are clearly part of a longer sentence, e.g. a
  lone particle or a phrase ending mid-sentence): translate only what this piece says, so it still
  reads naturally when the game joins it with its neighbors. Do not move words from `prev`/`next`
  into this item. A pure particle with no English equivalent can become a short connector or a
  space (`" "`), never empty.
- **Name dictionary entries** (`ctx.file` = `NAME_DIC.CHK` or similar, a bare Japanese name):
  romanize (Hepburn). If the reading is ambiguous, use the most common reading.
- **Real NPB players and teams**: official English names when known (teams are in `gloss`).
- **Already English or untranslatable** (codes, numbers only): return as is, converted to ASCII.
