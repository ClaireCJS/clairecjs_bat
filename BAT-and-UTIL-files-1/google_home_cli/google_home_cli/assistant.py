"""Google Assistant SDK text-command execution wrapper."""

from __future__ import annotations

from dataclasses import dataclass
from html.parser import HTMLParser
import os
import re
from typing import Any


class AssistantError(RuntimeError):
    """Raised when sending a command to Google Assistant fails."""


@dataclass(frozen=True)
class AssistantResult:
    """Structured response returned by Google Assistant."""

    text: str | None
    html: str | None
    audio_bytes: int


class _VisibleTextExtractor(HTMLParser):
    """Extract visible text from Assistant screen_out HTML cards."""

    _SKIP_TAGS = {"script", "style", "head", "noscript"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._skip_depth = 0
        self._parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag_l = tag.lower()
        if tag_l in self._SKIP_TAGS:
            self._skip_depth += 1
        elif self._skip_depth == 0 and tag_l in {"br", "div", "p", "li", "tr", "h1", "h2", "h3"}:
            self._parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        tag_l = tag.lower()
        if tag_l in self._SKIP_TAGS and self._skip_depth > 0:
            self._skip_depth -= 1
        elif self._skip_depth == 0 and tag_l in {"div", "p", "li", "tr"}:
            self._parts.append("\n")

    def handle_data(self, data: str) -> None:
        if self._skip_depth == 0:
            self._parts.append(data)

    def get_text(self) -> str:
        raw = "".join(self._parts)
        # Normalize narrow/non-breaking spaces returned by Google cards.
        raw = raw.replace("\u202f", " ").replace("\xa0", " ")
        lines = []
        for line in raw.splitlines():
            collapsed = re.sub(r"[ \t]+", " ", line).strip()
            if collapsed and (not lines or lines[-1] != collapsed):
                lines.append(collapsed)
        return "\n".join(lines).strip()


def extract_text_from_html(html: str | None) -> str | None:
    """Return readable text extracted from Assistant HTML, or None if empty."""
    if not html:
        return None
    extractor = _VisibleTextExtractor()
    extractor.feed(html)
    extractor.close()
    text = extractor.get_text()
    return text or None


def default_lang() -> str:
    return os.environ.get("GOOGLE_HOME_LANG", "en-US")


def default_device_model_id() -> str:
    return os.environ.get("GOOGLE_HOME_DEVICE_MODEL_ID", "default")


def default_device_id() -> str:
    return os.environ.get("GOOGLE_HOME_DEVICE_ID", "default")


def _decode_html(raw_html: bytes | str | None) -> str | None:
    if raw_html is None:
        return None
    if isinstance(raw_html, bytes):
        return raw_html.decode("utf-8", errors="replace")
    return raw_html


def send_command(
    credentials: Any,
    query: str,
    *,
    language_code: str = "en-US",
    device_model_id: str = "default",
    device_id: str = "default",
    display: bool = True,
    audio_out: bool = False,
) -> AssistantResult:
    """Send a semantic text command via gassist_text and return the result."""
    from gassist_text import TextAssistant
    import grpc

    try:
        with TextAssistant(
            credentials,
            language_code=language_code,
            device_model_id=device_model_id,
            device_id=device_id,
            display=display,
            audio_out=audio_out,
        ) as assistant:
            text_resp, html_resp, audio_resp = assistant.assist(query)
    except grpc.RpcError as exc:
        code = exc.code() if hasattr(exc, "code") else "UNKNOWN"
        details = exc.details() if hasattr(exc, "details") else str(exc)
        raise AssistantError(f"Google Assistant gRPC error ({code}): {details}") from exc
    except Exception as exc:
        raise AssistantError(f"Google Assistant request failed: {exc}") from exc

    decoded_html = _decode_html(html_resp)
    final_text = text_resp if text_resp else extract_text_from_html(decoded_html)
    return AssistantResult(
        text=final_text,
        html=decoded_html,
        audio_bytes=len(audio_resp) if audio_resp else 0,
    )
