"""Offline checks for direct Clips4Sale clip selection and history identity."""

from types import SimpleNamespace
from unittest.mock import patch

import clip4sale_preview_downloader as app


class Page:
    def evaluate(self, script, *args):
        if script == "window.__remixContext || {}":
            return {"clipId": 456, "studioId": 123, "title": "One preview",
                    "studioName": "Example Studio", "category_name": "Cuckolding"}
        raise AssertionError(f"Unexpected browser evaluation: {script}")


class Panel:
    def __init__(self):
        self.messages = []

    def log(self, text):
        self.messages.append(text)


def main():
    url = "https://www.clips4sale.com/studio/123/456/one-preview"
    scope = app.listing_scope(url)
    assert (scope.kind, scope.key, scope.studio_id, scope.category_id) == (
        "clip", "clip:123:456", "123", "456")
    assert app.listing_scope("https://www.clips4sale.com/studio/123/example").key == "studio:123"
    assert app.listing_scope("https://www.clips4sale.com/studio/123/example/Cat99-cuckolding").key == \
        "studio:123:category:99"
    args = SimpleNamespace(headless=False, pause_before_scrape=False,
                           studio_name=None, category_name=None)
    with patch.object(app, "goto") as goto:
        clips, studio, category = app.discover_single_clip(Page(), url, args, Panel())
    goto.assert_called_once()
    assert len(clips) == 1 and clips[0].id == "456" and clips[0].url == url
    assert studio == "Example Studio" and category == "All Categories"
    assert app.clip_category_name(category, clips[0].raw) == "Cuckolding"
    print("Direct Clips4Sale clip checks passed")


if __name__ == "__main__":
    main()
