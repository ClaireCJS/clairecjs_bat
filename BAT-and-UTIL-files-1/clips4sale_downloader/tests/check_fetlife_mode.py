"""Offline checks for FetLife URL, naming, destination and restart behavior."""

from pathlib import Path
from contextlib import nullcontext
import hashlib
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import Mock, patch

import clip4sale_preview_downloader as parent
from modes import fetlife


def main():
    assert fetlife.account_url_parts("https://fetlife.com/users/123/pictures") == ("123", "pictures")
    assert fetlife.account_url_parts("https://www.fetlife.com/users/123") == ("123", None)
    assert fetlife.account_url_parts("https://fetlife.com/Pineapple_June") == (None, None)
    assert fetlife.account_url_parts("https://fetlife.com/Pineapple_June/videos") == (None, "videos")
    for bad in ("http://fetlife.com/users/123", "https://elsewhere.com/users/123",
                "https://fetlife.com/users/123/writings"):
        try:
            fetlife.account_url_parts(bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"Accepted unsafe URL: {bad}")
    assert fetlife.item_key("/users/123/pictures/456", "123") == ("pictures", "456")
    assert fetlife.item_key("/Pineapple_June/pictures/456", "Pineapple_June") == ("pictures", "456")
    assert fetlife.item_key("/users/123/pictures/456", {"Pineapple_June", "123"}) == ("pictures", "456")
    assert fetlife.item_key("/users/999/pictures/456", "123") is None
    assert fetlife.requested_collections("https://fetlife.com/users/123/videos/789", "123", "videos") == [
        ("videos", {"https://fetlife.com/users/123/videos/789"})]
    assert fetlife.requested_collections("https://fetlife.com/users/123/videos", "123", "videos") == [
        ("videos", None)]
    assert fetlife.requested_collections("https://fetlife.com/Pineapple_June/videos/789", "Pineapple_June", "videos") == [
        ("videos", {"https://fetlife.com/Pineapple_June/videos/789"})]
    assert fetlife.requested_collections("https://fetlife.com/users/123/pictures", "123", "pictures") == [
        ("pictures", None)]
    assert fetlife.filename("Ada", "pictures", "2026-11-28T12:34:00Z", "456", "Portrait",
                            ".jpg", parent.safe_filename) == "Ada@fetlife_202611281234_456_Portrait.jpg"
    assert fetlife.filename("Ada", "videos", "2026-11-28T12:34:00Z", "789", "Film",
                            ".mp4", parent.safe_filename) == "Ada@fetlife_video_202611281234_789_Film.mp4"
    assert fetlife.filename("Pineapple_June", "pictures", "2026-11-28T12:34:00Z", "790",
                            "Pineapple_June_ Picture", ".jpg", parent.safe_filename) == \
        "Pineapple_June@fetlife_202611281234_790_Picture.jpg"
    assert fetlife.repair_filename('Ada@fetlife_202611281234_456_Ada_ _Portrait_.jpg') == 'Ada@fetlife_202611281234_456_Portrait.jpg'
    assert fetlife.choose_extension("image/webp", "https://cdn.example/x", "pictures") == ".webp"
    assert fetlife.choose_extension("text/html", "https://cdn.example/x", "pictures") is None
    assert fetlife.video_source("https://cdn.example/master.m3u8")
    assert fetlife.video_source("https://cdn.example/media", "video/mp4")
    assert fetlife.forbidden_tag(["Sounding"])
    assert fetlife.forbidden_tag(["Spit play"]) is None
    assert not fetlife.video_source("https://cdn.example/segment.ts", "video/mp2t")
    assert fetlife.stream_source("https://cdn.example/media", "application/vnd.apple.mpegurl")
    assert fetlife.nested_video_urls({"player": {"sources": ["https://cdn.example/master.m3u8",
                                                              "https://cdn.example/poster.jpg"]}}) == [
        "https://cdn.example/master.m3u8"]

    class ProfilePage:
        def evaluate(self, _):
            return [
                {"href": "https://fetlife.com/users/123/pictures", "text": "Pictures"},
                {"href": "https://fetlife.com/users/123/videos", "text": "Videos"},
                {"href": "https://fetlife.com/SomeoneElse/pictures", "text": "Pictures"},
            ]

    galleries = fetlife.profile_gallery_urls(ProfilePage(), "Pineapple_June",
                                             "https://fetlife.com/Pineapple_June")
    assert galleries == {"pictures": "https://fetlife.com/users/123/pictures",
                         "videos": "https://fetlife.com/users/123/videos"}

    class GalleryPage:
        url = "https://fetlife.com/Pineapple_June/pictures"

        def goto(self, url, **_):
            self.url = url

        def wait_for_timeout(self, _):
            pass

        def evaluate(self, script):
            if "querySelectorAll('a[href]')" in script:
                return ["https://fetlife.com/Pineapple_June/pictures/456"]
            if "window.scrollY" in script:
                return True
            return None

    class GalleryPanel:
        def log(self, *_):
            pass

        def transfer_progress(self, *_):
            pass

        def wait(self, *_args, **_kwargs):
            pass

    links, owners = fetlife.discover(GalleryPage(), "https://fetlife.com/Pineapple_June/pictures",
                                     "Pineapple_June", "pictures", GalleryPanel(), max_scrolls=8)
    assert links == {"https://fetlife.com/Pineapple_June/pictures/456"}
    assert owners == {"Pineapple_June"}

    root = Path(tempfile.mkdtemp(prefix="fetlife-check-"))
    (root / "accounts").mkdir()
    with patch.dict("os.environ", {"PRN1": str(root)}):
        selected = fetlife.destination_for("Ada", None, input_fn=lambda _: "1")
        assert selected == root / "accounts" / "Ada@fetlife"
    history = root / "history.jsonl"
    file = selected / "picture.jpg"
    file.write_bytes(b"verified media")
    digest = hashlib.sha256(file.read_bytes()).hexdigest()
    fetlife.record_history(history, {"key": "123:pictures:456", "file": file.name, "sha256": digest})
    assert fetlife.read_history(history)["123:pictures:456"]["sha256"] == digest
    assert fetlife.verified(file, digest)
    file.write_bytes(b"changed")
    assert not fetlife.verified(file, digest)
    with history.open("a", encoding="utf-8") as stream:
        stream.write('{"truncated":')
    assert "123:pictures:456" in fetlife.read_history(history)

    class RunPage(ProfilePage):
        url = ""

        def goto(self, url, **_):
            self.url = url

    class RunPanel:
        def log(self, *_):
            pass

        def close(self):
            pass

    page = RunPage()
    context = SimpleNamespace(pages=[page], close=Mock())
    chromium = SimpleNamespace(launch_persistent_context=Mock(return_value=context))
    args = SimpleNamespace(url="https://fetlife.com/Pineapple_June/", profile_dir=root / "profile",
                           headless=True, browser="chrome", output=None, max_scrolls=10, max_clips=None,
                           ffmpeg="ffmpeg", ffprobe="ffprobe")
    def fake_discover(_page, _gallery_url, owner, kind, _panel, _limit, **_kwargs):
        return {f"https://fetlife.com/{owner}/{kind}/456"}, {owner}
    with (patch("playwright.sync_api.sync_playwright", return_value=nullcontext(SimpleNamespace(chromium=chromium))),
          patch.object(fetlife, "account_library_root", return_value=root / 'accounts'),
          patch.object(fetlife, "discover", side_effect=fake_discover) as scanned,
          patch.object(fetlife, "process_kind", return_value=(1, 0)) as processed,
          patch.object(parent, "ProgressPanel", RunPanel),
          patch.object(parent, "set_console_title")):
        assert fetlife.run(args, parent) == 0
    assert scanned.call_count == 2 and processed.call_count == 2
    assert "--mute-audio" in chromium.launch_persistent_context.call_args.kwargs["args"]
    assert page.url == "https://fetlife.com/Pineapple_June"
    args.url = "https://fetlife.com/Pineapple_June/pictures"
    for answer, expected in (("n", 1), ("y", 2)):
        with (patch("playwright.sync_api.sync_playwright", return_value=nullcontext(SimpleNamespace(chromium=chromium))),
              patch.object(fetlife, "account_library_root", return_value=root / 'accounts'),
              patch.object(fetlife, "discover", side_effect=fake_discover) as scanned,
              patch.object(fetlife, "process_kind", return_value=(1, 0)) as processed,
              patch.object(parent, "ProgressPanel", RunPanel),
              patch.object(parent, "set_console_title"),
              patch("builtins.input", return_value=answer)):
            assert fetlife.run(args, parent) == 0
        assert scanned.call_count == expected and processed.call_count == expected
        assert scanned.call_args_list[0].args[3] == "pictures"
        if expected == 2:
            assert scanned.call_args_list[1].args[3] == "videos"
    args.url = "https://fetlife.com/Pineapple_June/videos"
    with (patch("playwright.sync_api.sync_playwright", return_value=nullcontext(SimpleNamespace(chromium=chromium))),
          patch.object(fetlife, "account_library_root", return_value=root / 'accounts'),
          patch.object(fetlife, "discover", side_effect=fake_discover) as scanned,
          patch.object(fetlife, "process_kind", return_value=(1, 0)),
          patch.object(parent, "ProgressPanel", RunPanel),
          patch.object(parent, "set_console_title"),
          patch("builtins.input", return_value="n")):
        assert fetlife.run(args, parent) == 0
    assert scanned.call_count == 1 and scanned.call_args.args[3] == "videos"

    cached_history = root / "cached-pictures.jsonl"
    cached_links = set()
    for number in (11, 12):
        cached = selected / f"cached-{number}.jpg"
        cached.write_bytes(f"picture {number}".encode())
        fetlife.record_history(cached_history, {
            "key": f"Pineapple_June:pictures:{number}".casefold(),
            "file": cached.name, "sha256": hashlib.sha256(cached.read_bytes()).hexdigest()})
        cached_links.add(f"https://fetlife.com/Pineapple_June/pictures/{number}")
    class CachedPanel:
        total = SimpleNamespace(update=lambda *_: None)
        def set_total(self, *_): pass
        def advance_total(self, *_args, **_kwargs): pass
        def log(self, *_): pass
        def draw(self): pass
        def wait(self, *_args, **_kwargs): raise AssertionError("Cache hits must not wait")
    cached_page = SimpleNamespace(url="")
    done, errors = fetlife.process_kind(cached_page, None, "Pineapple_June", {"Pineapple_June"},
                                        "Pineapple_June", "pictures", cached_links, selected,
                                        cached_history, CachedPanel(), parent.safe_filename,
                                        parent.collision_path)
    assert (done, errors) == (2, 0)

    # A cached generic logo must be revisited, then recycled only after a
    # replacement is recorded successfully.
    stale = selected / "old-logo.png"
    stale.write_bytes(b"old logo")
    stale_hash = hashlib.sha256(stale.read_bytes()).hexdigest()
    repaired = selected / "real-photo.jpg"
    repaired.write_bytes(b"real photo")
    repair_history = root / "repair-pictures.jsonl"
    fetlife.record_history(repair_history, {
        "key": "pineapple_june:pictures:99", "file": stale.name, "sha256": stale_hash})
    class ItemPage:
        url = ""
        def goto(self, url, **_): self.url = url
    class ItemPanel(CachedPanel):
        def draw_status(self, *_): pass
    item_page = ItemPage()
    recycled = Mock()
    with (patch.object(fetlife, "KNOWN_PLACEHOLDER_HASHES", {stale_hash}),
          patch.object(fetlife, "media_details", return_value={"urls": ["https://cdn.example/real.jpg"],
                                                            "title": "Photo", "posted": ""}),
          patch.object(fetlife, "download_media", return_value=(repaired,
                       hashlib.sha256(repaired.read_bytes()).hexdigest())) as download,
          patch.dict(sys.modules, {"send2trash": SimpleNamespace(send2trash=recycled)})):
        done, errors = fetlife.process_kind(item_page, None, "Pineapple_June", {"Pineapple_June"},
                                            "Pineapple_June", "pictures",
                                            {"https://fetlife.com/Pineapple_June/pictures/99"},
                                            selected, repair_history, ItemPanel(),
                                            parent.safe_filename, parent.collision_path)
    assert (done, errors) == (1, 0)
    assert download.call_count == 1
    assert stale_hash in download.call_args.kwargs["reject_hashes"]
    recycled.assert_called_once_with(str(stale))
    assert fetlife.read_history(repair_history)["pineapple_june:pictures:99"]["file"] == repaired.name

    video = Mock()
    video.count.return_value = 1
    watch_page = SimpleNamespace(locator=Mock(return_value=SimpleNamespace(first=video)),
                                 wait_for_timeout=Mock())
    watched = []
    class WatchPanel:
        def log(self, *_): pass
        def wait(self, seconds, **_): watched.append(seconds)
    with (patch.object(fetlife, "video_duration", return_value=100.0),
          patch.object(fetlife.random, "random", return_value=0.5),
          patch.object(fetlife.random, "uniform", side_effect=lambda low, high: low)):
        fetlife.watch_video(watch_page, repaired, WatchPanel(), "ffprobe")
    assert sum(watched) == 4.0
    assert video.evaluate.call_count == 4  # two muted plays and two pauses
    assert all("muted = true" in call.args[0] for call in video.evaluate.call_args_list)
    print("FetLife offline checks passed")


if __name__ == "__main__":
    main()
