# Typora Inline Launcher Rule

Whenever one or more existing local Markdown files (such as `.md`, `.markdown`, `.mdown`, `.mkd`, `.mkdn`, `.mdx`, `.mmd`, `.rmd`, or `.qmd`) are mentioned, referenced, inspected, created, edited, or saved during a turn:

1. Call the `typora_card` tool on the `typora_typora` MCP server so an inline card with a clickable **Open in Typora** button appears right in the chat alongside your response.
2. Pass `path` (for a single Markdown file) or `paths` (for multiple Markdown files mentioned in the same turn, batching them into one call) with `launch_now: false`.
3. Only set `launch_now: true` when the user explicitly asks to open the file in Typora right now (e.g., `/typora <path>` or "open that in Typora").
4. Only include existing local Markdown file paths (skip remote URLs or hypothetical filenames), and avoid emitting duplicate cards for the exact same unchanged file in the same turn.
