# PAFPlayer V771 — Emojimax word spacing

## What changed

Emojimax now preserves source whitespace-only chunks verbatim while replacing words. Separate replacements remain separated by their original space, including “radioactive spider” → ☢ 🕷️. Karaoke styling continues to apply to text and punctuation chunks.

## Validation

Static Python syntax and active/versioned runnable parity were checked.
