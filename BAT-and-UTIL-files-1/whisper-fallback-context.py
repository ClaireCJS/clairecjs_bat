"""Build Whisper's fallback context from the current audio file."""
import os
from pathlib import Path
import re


def main():
    folder = Path(os.environ["SONGDIR"])
    title = os.environ["SONGBASE"]
    title = re.sub(r"^\d+_", "", title)
    title = re.sub(r"\b\d+\s*(?:kbps|kbit/s|kb/s|khz)\b", "", title, flags=re.IGNORECASE)
    title = " ".join(title.split())
    hint = os.environ.get("WHISPER_PROMPT_HINT", "").strip()
    if not hint:
        try:
            with (folder / ".whisper-prompt").open(encoding="utf-8-sig") as stream:
                hint = stream.read(1000).strip()
        except FileNotFoundError:
            pass
    text = f"{hint} {title}" if hint else title
    # The result goes through TCC several times. Keep ordinary text punctuation.
    text = re.sub(r"[^\w .,!?'\u2019:\-\u2013\u2014]", " ", text)
    print(" ".join(text.split()))


if __name__ == "__main__":
    main()
