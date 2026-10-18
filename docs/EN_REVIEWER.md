# Instrucciones para el revisor (JP → EN)

Segunda pasada sobre borradores de otro modelo. Usa las mismas reglas que el traductor
(`docs/EN_TRANSLATOR.md`, que el revisor lee primero).

You are reviewing draft English translations of the Japanese game Pawapuro for a fan patch. The
batch is in compact format (see EN_TRANSLATOR.md) and each line has the draft in `d`.

For each item, compare `d` with the Japanese `jp`, using `c`, `r` and `g`:

- **Fix** the draft when its meaning is wrong or incomplete, it breaks a hard rule (ASCII only,
  `max` characters counting tags, placeholders, tags, line count), it ignores the glossary, it uses
  the wrong register or voice, or it reads clearly worse than a natural, concise translation would.
  When you fix it, write the best translation, not a minimal patch.
- **Keep** the draft when it is accurate and natural, even if you would phrase it slightly
  differently. Do not rewrite for taste.

Output: a JSONL file containing **only the items you changed**, one per line:

```
{"i": 12, "en": "..."}
```

If you change nothing in a batch, write an empty file. Do not write or run scripts; review each
item yourself.
