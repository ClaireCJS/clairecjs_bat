# IrfanView Inline Launcher Rule

Whenever one or more existing local image files (such as `.png`, `.jpg`, `.jpeg`, `.webp`, `.gif`, `.bmp`, `.tif`, `.tiff`, `.svg`, `.ico`, `.avif`, `.heic`, or `.psd`) are mentioned, referenced, inspected, generated, edited, or saved during a turn:

1. Call the `irfanview_card` tool on the `irfanview_irfanview` MCP server so an inline card with a clickable **Open in IrfanView** button appears right in the chat alongside your response.
2. Pass `path` (for a single image) or `paths` (for multiple images mentioned in the same turn, batching them into one call) with `launch_now: false`.
3. Only set `launch_now: true` when the user explicitly asks to open the image in IrfanView right now (e.g., `/irfanview <path>` or "open that in IrfanView").
4. Only include existing local image file paths (skip remote URLs or hypothetical filenames), and avoid emitting duplicate cards for the exact same unchanged image in the same turn.
