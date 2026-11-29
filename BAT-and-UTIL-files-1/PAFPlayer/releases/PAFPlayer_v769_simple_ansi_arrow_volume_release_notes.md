# PAFPlayer V769 — simple-mode arrow volume input

## What changed

- The console key reader now understands ANSI/VT arrow sequences (`ESC [ A/B/C/D`) as well as the legacy Windows extended-key codes.
- Up and Down continue to adjust volume by 5%; Shift+Up and Shift+Down retain their 20% steps. Modified CSI arrow sequences preserve Ctrl/Alt/Shift semantics.
- A standalone Escape remains an Escape action when no sequence follows.

## Validation

Static Python syntax and active/versioned runnable parity were checked. No interactive Windows console session was available for a live keypress check.
