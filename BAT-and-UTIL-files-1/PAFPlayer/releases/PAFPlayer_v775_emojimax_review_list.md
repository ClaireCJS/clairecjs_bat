# PAFPlayer V775 — Emojimaxx review list

**Date:** November 28, 2026  
**Active runnable:** `PAFPlayer.py`

## Changes

- Use `⬜` for square.
- Remove the requested misleading substitutions, including confusion/confusing, knowing, performance, badly, cares, contain, safety, lower, hovering, tramps, raw, flipping, rested, leaves, oxygen, standing, traveling, solid, slut, worse, happiness, checkout, takes, gigantic, sitting/sittin', sticky, picking, proud, flaring, contacts, doctor, nurse, shining/shinin', crossing, safe, meth, fucked, smash, junkie, and dark.
- Leave singular and plural weekday names literal.
- Leave a broad curated set of common first names literal, including `Carolos`. Preserve mappings only for clear emoji words such as Rose, Daisy, Lily, Robin, and Olive.
- Use `🌟` for feature and repeat it twice for features by default. The default count for other recognized plural repetitions is also two; `--plural-emoji-count=N` still overrides it from 1 through 12.
- Render `loved` as the love emoji plus `d`, and `dancing` as the dance emoji plus `ing`.
- Keep judge mapped to `👩‍⚖️` and train mapped to `🚂`.

## Review coverage

The V775 resolver blocks the rejected words and first-name set before exact, suffix, or plural resolution. This prevents an old imported dictionary entry from reintroducing a rejected output.
