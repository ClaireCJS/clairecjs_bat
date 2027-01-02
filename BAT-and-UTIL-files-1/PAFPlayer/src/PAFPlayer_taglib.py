"""Thread-safe ctypes wrapper around TagLib 2.x C API (tag_c.dll).

Replaces Mutagen for metadata reads/writes, embedded artwork, ReplayGain
fallback, millisecond duration reconciliation, raw ID3v2 frame inspection, and
V32 embedded lyric tags without GPL dependencies in PAFPlayer.

Memory safety:
- Global TagLib string tracking is disabled (taglib_set_string_management_enabled(0)).
- Every handle and heap allocation returned by TagLib is released in try/finally.
- Binary picture payloads use c_void_p + ctypes.string_at so embedded NUL bytes
  are preserved byte-for-byte.
- Windows paths use taglib_file_new_wchar for full Unicode and emoji support.
"""
from __future__ import annotations

import contextlib
import ctypes
from datetime import datetime
import hashlib
import math
import os
from pathlib import Path
import shutil
import threading


MAX_ARTWORK_BYTES = 50 * 1024 * 1024
WRITABLE_TAG_KEYS = ("title", "artist", "album", "date", "genre", "tracknumber")
ARTWORK_WRITABLE_SUFFIXES = frozenset({
    ".mp3", ".flac", ".mp4", ".m4a", ".m4b", ".m4p", ".alac",
    ".ogg", ".oga", ".opus",
})

_TAGLIB_LOCK = threading.RLock()
_TAGLIB_HANDLE: ctypes.CDLL | None = None
_TAGLIB_LOADED_PATH: Path | None = None

_TAGLIB_VARIANT_STRING = 7
_TAGLIB_VARIANT_BYTEVECTOR = 9
_TAGLIB_ID3V2_UTF8 = 3


class _TagLibFile(ctypes.Structure):
    pass


class _TagLibAudioProperties(ctypes.Structure):
    pass


class _TagLibVariantValue(ctypes.Union):
    _fields_ = [
        ("stringValue", ctypes.c_char_p),
        ("byteVectorValue", ctypes.c_void_p),
        ("stringListValue", ctypes.POINTER(ctypes.c_char_p)),
        ("boolValue", ctypes.c_int),
        ("intValue", ctypes.c_int),
        ("uIntValue", ctypes.c_uint),
        ("longLongValue", ctypes.c_longlong),
        ("uLongLongValue", ctypes.c_ulonglong),
        ("doubleValue", ctypes.c_double),
    ]


class _TagLibVariant(ctypes.Structure):
    _fields_ = [
        ("type", ctypes.c_int),
        ("size", ctypes.c_uint),
        ("value", _TagLibVariantValue),
    ]


class _TagLibComplexPropertyAttribute(ctypes.Structure):
    _fields_ = [
        ("key", ctypes.c_char_p),
        ("value", _TagLibVariant),
    ]


class _TagLibPictureData(ctypes.Structure):
    _fields_ = [
        ("mimeType", ctypes.c_char_p),
        ("description", ctypes.c_char_p),
        ("pictureType", ctypes.c_char_p),
        ("data", ctypes.c_void_p),
        ("size", ctypes.c_uint),
    ]


_FILE_PTR = ctypes.POINTER(_TagLibFile)
_PROPS_PTR = ctypes.POINTER(_TagLibAudioProperties)
_ATTR_PTR = ctypes.POINTER(_TagLibComplexPropertyAttribute)
_ATTR_PTR_PTR = ctypes.POINTER(_ATTR_PTR)
_ATTR_PTR_PTR_PTR = ctypes.POINTER(_ATTR_PTR_PTR)


def _app_root() -> Path:
    appdir = Path(__file__.split("::", 1)[0]).resolve().parent
    if appdir.name == "src":
        appdir = appdir.parent
    return appdir


def taglib_dll_candidates() -> list[Path]:
    """Return ordered search locations for the standalone TagLib tag_c.dll."""
    candidates: list[Path] = []
    override = os.environ.get("PAFPLAYER_TAGLIB_DLL")
    if override:
        candidates.append(Path(override))
    appdir = _app_root()
    candidates.append(appdir / "runtime" / "DLLs" / "tag_c.dll")
    candidates.append(appdir / "runtime" / "support" / "taglib" / "tag_c.dll")
    if os.name == "nt":
        local = os.environ.get("LOCALAPPDATA")
        if local:
            candidates.append(Path(local) / "PAFPlayer" / "support" / "taglib" / "tag_c.dll")
    return candidates


def _configure_bindings(lib: ctypes.CDLL) -> None:
    lib.taglib_set_strings_unicode.argtypes = [ctypes.c_int]
    lib.taglib_set_strings_unicode.restype = None

    lib.taglib_set_string_management_enabled.argtypes = [ctypes.c_int]
    lib.taglib_set_string_management_enabled.restype = None

    lib.taglib_free.argtypes = [ctypes.c_void_p]
    lib.taglib_free.restype = None

    lib.taglib_id3v2_set_default_text_encoding.argtypes = [ctypes.c_int]
    lib.taglib_id3v2_set_default_text_encoding.restype = None

    lib.taglib_file_new.argtypes = [ctypes.c_char_p]
    lib.taglib_file_new.restype = _FILE_PTR

    if hasattr(lib, "taglib_file_new_wchar"):
        lib.taglib_file_new_wchar.argtypes = [ctypes.c_wchar_p]
        lib.taglib_file_new_wchar.restype = _FILE_PTR

    lib.taglib_file_free.argtypes = [_FILE_PTR]
    lib.taglib_file_free.restype = None

    lib.taglib_file_is_valid.argtypes = [_FILE_PTR]
    lib.taglib_file_is_valid.restype = ctypes.c_int

    lib.taglib_file_audioproperties.argtypes = [_FILE_PTR]
    lib.taglib_file_audioproperties.restype = _PROPS_PTR

    lib.taglib_file_save.argtypes = [_FILE_PTR]
    lib.taglib_file_save.restype = ctypes.c_int

    lib.taglib_audioproperties_length.argtypes = [_PROPS_PTR]
    lib.taglib_audioproperties_length.restype = ctypes.c_int

    lib.taglib_audioproperties_bitrate.argtypes = [_PROPS_PTR]
    lib.taglib_audioproperties_bitrate.restype = ctypes.c_int

    lib.taglib_audioproperties_samplerate.argtypes = [_PROPS_PTR]
    lib.taglib_audioproperties_samplerate.restype = ctypes.c_int

    lib.taglib_audioproperties_channels.argtypes = [_PROPS_PTR]
    lib.taglib_audioproperties_channels.restype = ctypes.c_int

    lib.taglib_property_keys.argtypes = [_FILE_PTR]
    lib.taglib_property_keys.restype = ctypes.POINTER(ctypes.c_char_p)

    lib.taglib_property_get.argtypes = [_FILE_PTR, ctypes.c_char_p]
    lib.taglib_property_get.restype = ctypes.POINTER(ctypes.c_char_p)

    lib.taglib_property_set.argtypes = [_FILE_PTR, ctypes.c_char_p, ctypes.c_char_p]
    lib.taglib_property_set.restype = None

    lib.taglib_property_free.argtypes = [ctypes.POINTER(ctypes.c_char_p)]
    lib.taglib_property_free.restype = None

    lib.taglib_complex_property_keys.argtypes = [_FILE_PTR]
    lib.taglib_complex_property_keys.restype = ctypes.POINTER(ctypes.c_char_p)

    lib.taglib_complex_property_get.argtypes = [_FILE_PTR, ctypes.c_char_p]
    lib.taglib_complex_property_get.restype = _ATTR_PTR_PTR_PTR

    lib.taglib_complex_property_set.argtypes = [_FILE_PTR, ctypes.c_char_p, _ATTR_PTR_PTR]
    lib.taglib_complex_property_set.restype = ctypes.c_int

    lib.taglib_picture_from_complex_property.argtypes = [
        _ATTR_PTR_PTR_PTR,
        ctypes.POINTER(_TagLibPictureData),
    ]
    lib.taglib_picture_from_complex_property.restype = None

    lib.taglib_complex_property_free_keys.argtypes = [ctypes.POINTER(ctypes.c_char_p)]
    lib.taglib_complex_property_free_keys.restype = None

    lib.taglib_complex_property_free.argtypes = [_ATTR_PTR_PTR_PTR]
    lib.taglib_complex_property_free.restype = None

    # Optional PAFPlayer extension entrypoints (absent if user swaps in stock upstream tag_c.dll).
    if hasattr(lib, "paf_taglib_duration_ms"):
        lib.paf_taglib_duration_ms.argtypes = [_FILE_PTR]
        lib.paf_taglib_duration_ms.restype = ctypes.c_int

    if hasattr(lib, "paf_taglib_id3v2_frames"):
        lib.paf_taglib_id3v2_frames.argtypes = [_FILE_PTR]
        lib.paf_taglib_id3v2_frames.restype = ctypes.POINTER(ctypes.c_char_p)

    if hasattr(lib, "paf_taglib_read_lyrics"):
        lib.paf_taglib_read_lyrics.argtypes = [
            _FILE_PTR,
            ctypes.POINTER(ctypes.c_void_p),
            ctypes.POINTER(ctypes.c_void_p),
            ctypes.POINTER(ctypes.c_void_p),
        ]
        lib.paf_taglib_read_lyrics.restype = ctypes.c_int

    if hasattr(lib, "paf_taglib_write_lyrics"):
        lib.paf_taglib_write_lyrics.argtypes = [
            _FILE_PTR,
            ctypes.c_char_p,
            ctypes.c_char_p,
            ctypes.c_char_p,
            ctypes.c_int,
        ]
        lib.paf_taglib_write_lyrics.restype = ctypes.c_int

    if hasattr(lib, "paf_taglib_replaygain_items"):
        lib.paf_taglib_replaygain_items.argtypes = [_FILE_PTR]
        lib.paf_taglib_replaygain_items.restype = ctypes.POINTER(ctypes.c_char_p)


def load_taglib() -> ctypes.CDLL:
    """Load TagLib 2.x tag_c.dll from private runtime storage with exact bindings."""
    global _TAGLIB_HANDLE, _TAGLIB_LOADED_PATH
    with _TAGLIB_LOCK:
        if _TAGLIB_HANDLE is not None:
            return _TAGLIB_HANDLE
        candidates = taglib_dll_candidates()
        for candidate in candidates:
            if candidate.is_file():
                try:
                    lib = ctypes.CDLL(str(candidate))
                except OSError as exc:
                    raise RuntimeError(
                        f"Found TagLib library at {candidate} but failed to load it: {exc}. "
                        "Rebuild with 'python tools/build_taglib_dll.py' (64-bit Windows)."
                    ) from exc
                _configure_bindings(lib)
                lib.taglib_set_strings_unicode(1)
                lib.taglib_set_string_management_enabled(0)
                lib.taglib_id3v2_set_default_text_encoding(_TAGLIB_ID3V2_UTF8)
                _TAGLIB_HANDLE = lib
                _TAGLIB_LOADED_PATH = candidate
                return lib
        searched = "\n  - ".join(str(p) for p in candidates)
        raise RuntimeError(
            "Missing TagLib metadata library (tag_c.dll). Searched:\n"
            f"  - {searched}\n"
            "Run 'python tools/build_taglib_dll.py' to build the pinned TagLib 2.x DLL "
            "into runtime/support/taglib/tag_c.dll, or rebuild the private runtime."
        )


def loaded_taglib_path() -> Path | None:
    """Return the path of the loaded tag_c.dll, if already initialized."""
    with _TAGLIB_LOCK:
        return _TAGLIB_LOADED_PATH


def _verified_audio_backup(path: Path) -> Path:
    path = Path(path)
    backup = path.with_name(
        path.name + datetime.now().strftime(".bak.%Y%m%d%H%M.replaced-by-chatgpt.bak")
    )
    base = backup
    i = 0
    while True:
        try:
            with path.open("rb") as source, backup.open("xb") as target:
                shutil.copyfileobj(source, target, 1024 * 1024)
            break
        except FileExistsError:
            i += 1
            backup = base.with_name(base.name[:-4] + f" ({i}).bak")
    shutil.copystat(path, backup)

    def digest(file: Path) -> bytes:
        h = hashlib.sha256()
        with file.open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                h.update(block)
        return h.digest()

    if digest(path) != digest(backup):
        raise OSError("Backup verification failed; media was not changed")
    return backup


def _decode_cstr(raw: bytes | None) -> str:
    if not raw:
        return ""
    return raw.decode("utf-8", errors="replace")


def _drain_string_array(lib: ctypes.CDLL, ptr) -> list[str]:
    if not ptr:
        return []
    try:
        items: list[str] = []
        index = 0
        while True:
            value = ptr[index]
            if value is None:
                break
            items.append(_decode_cstr(value))
            index += 1
        return items
    finally:
        lib.taglib_property_free(ptr)


def _drain_owned_cstr(lib: ctypes.CDLL, ptr: ctypes.c_void_p) -> str:
    if not ptr.value:
        return ""
    try:
        raw = ctypes.cast(ptr, ctypes.c_char_p).value
        return _decode_cstr(raw)
    finally:
        lib.taglib_free(ptr)


@contextlib.contextmanager
def _open_file(path: Path | str):
    lib = load_taglib()
    target = Path(path)
    with _TAGLIB_LOCK:
        try:
            if not target.is_file() or target.stat().st_size == 0:
                yield lib, None
                return
        except OSError:
            yield lib, None
            return
        if os.name == "nt" and hasattr(lib, "taglib_file_new_wchar"):
            handle = lib.taglib_file_new_wchar(os.fspath(target))
        else:
            handle = lib.taglib_file_new(os.fsencode(target))
        try:
            if not handle or not lib.taglib_file_is_valid(handle):
                yield lib, None
            elif target.suffix.casefold() in (".mp3", ".mp2"):
                props = lib.taglib_file_audioproperties(handle)
                if not props or (
                    lib.taglib_audioproperties_samplerate(props) <= 0
                    and lib.taglib_audioproperties_bitrate(props) <= 0
                    and lib.taglib_audioproperties_channels(props) <= 0
                ):
                    yield lib, None
                else:
                    yield lib, handle
            else:
                yield lib, handle
        finally:
            if handle:
                lib.taglib_file_free(handle)


def _get_property_first(lib: ctypes.CDLL, handle, key: str) -> str:
    values = _drain_string_array(lib, lib.taglib_property_get(handle, key.encode("utf-8")))
    return values[0].strip() if values else ""


def read_properties(path: Path | str) -> dict[str, list[str]]:
    """Read all TagLib PropertyMap entries as {UPPER_KEY: [values...]}."""
    result: dict[str, list[str]] = {}
    with _open_file(path) as (lib, handle):
        if handle is None:
            return result
        keys = _drain_string_array(lib, lib.taglib_property_keys(handle))
        for key in keys:
            values = _drain_string_array(lib, lib.taglib_property_get(handle, key.encode("utf-8")))
            if values:
                result[key] = values
    return result


def read_basic_tags(path: Path | str) -> tuple[dict[str, str], float | None] | None:
    """Return ({title, artist, album, date, genre, tracknumber}, duration_seconds) or None."""
    with _open_file(path) as (lib, handle):
        if handle is None:
            return None
        tags = {key: _get_property_first(lib, handle, key.upper()) for key in WRITABLE_TAG_KEYS}
        duration: float | None = None
        if hasattr(lib, "paf_taglib_duration_ms"):
            ms = int(lib.paf_taglib_duration_ms(handle))
            if ms > 0:
                duration = ms / 1000.0
        else:
            props = lib.taglib_file_audioproperties(handle)
            if props:
                seconds = int(lib.taglib_audioproperties_length(props))
                if seconds >= 0:
                    duration = float(seconds)
        return tags, duration


def duration_seconds(path: Path | str) -> float | None:
    """Return TagLib duration in seconds (sub-second precision when extension is present)."""
    with _open_file(path) as (lib, handle):
        if handle is None:
            return None
        if hasattr(lib, "paf_taglib_duration_ms"):
            ms = int(lib.paf_taglib_duration_ms(handle))
            if ms > 0 and math.isfinite(ms):
                return ms / 1000.0
        props = lib.taglib_file_audioproperties(handle)
        if not props:
            return None
        seconds = int(lib.taglib_audioproperties_length(props))
        return float(seconds) if seconds > 0 else None


def metadata_display(path: Path | str) -> tuple[str, str]:
    """Read optional ARTIST/TITLE and duration; retain filename when tags are absent."""
    name = Path(path).name
    try:
        with _open_file(path) as (lib, handle):
            if handle is None:
                return name, "--:--"
            artist = _get_property_first(lib, handle, "ARTIST")
            title = _get_property_first(lib, handle, "TITLE")
            label = f"{artist} - {title}" if artist and title else (title or name)
            props = lib.taglib_file_audioproperties(handle)
            seconds = int(lib.taglib_audioproperties_length(props)) if props else -1
            return label, (f"{seconds // 60}:{seconds % 60:02}" if seconds >= 0 else "--:--")
    except Exception:
        return name, "--:--"


def metadata_extra(path: Path | str, last_played=None) -> dict[str, str]:
    """Read DATE (preserving full strings like '2026-12-31'), ALBUM, GENRE."""
    target = Path(path)
    result = {
        "year": "",
        "album": "",
        "folder": str(target.parent),
        "genre": "",
        "last_played": "—",
    }
    try:
        with _open_file(target) as (lib, handle):
            if handle is not None:
                result["year"] = _get_property_first(lib, handle, "DATE")
                result["album"] = _get_property_first(lib, handle, "ALBUM")
                result["genre"] = _get_property_first(lib, handle, "GENRE")
    except Exception:
        pass
    if last_played:
        try:
            stamp = last_played(target)
            result["last_played"] = (
                "Loading" if stamp is None
                else datetime.fromtimestamp(stamp).strftime("%Y-%m-%d %I:%M %p") if stamp > 0
                else "Never"
            )
        except Exception:
            result["last_played"] = "Unavailable"
    return result


def write_audio_tags(path: Path | str, values: dict[str, object]) -> Path:
    """Verify a unique sibling backup before writing/clearing tags via TagLib."""
    target = Path(path)
    for key in values:
        if key not in WRITABLE_TAG_KEYS:
            raise ValueError("Unsupported tag")
    with _open_file(target) as (lib, handle):
        if handle is None:
            raise ValueError("This audio format does not support editing tags")
        backup = _verified_audio_backup(target)
        for key, raw_value in values.items():
            prop = key.upper().encode("utf-8")
            text = str(raw_value).strip()
            if text:
                lib.taglib_property_set(handle, prop, text.encode("utf-8"))
            else:
                lib.taglib_property_set(handle, prop, None)
        if not lib.taglib_file_save(handle):
            raise OSError(f"TagLib failed to save tags to {target.name}")
        return backup


def read_audio_art(path: Path | str, *, prefer_front_cover: bool = True) -> tuple[bytes | None, str | None]:
    """Return embedded cover bytes and MIME type via TagLib Complex Property API."""
    with _open_file(path) as (lib, handle):
        if handle is None:
            return None, None
        props = lib.taglib_complex_property_get(handle, b"PICTURE")
        if not props:
            return None, None
        try:
            candidates: list[tuple[int, bytes, str]] = []
            prop_index = 0
            while props[prop_index]:
                attrs = props[prop_index]
                data_bytes: bytes | None = None
                mime = "image/jpeg"
                pic_type = ""
                attr_index = 0
                while attrs[attr_index]:
                    attr = attrs[attr_index].contents
                    key = _decode_cstr(attr.key)
                    val = attr.value
                    if val.type == _TAGLIB_VARIANT_BYTEVECTOR and key == "data":
                        if val.value.byteVectorValue and val.size > 0:
                            data_bytes = ctypes.string_at(val.value.byteVectorValue, val.size)
                    elif val.type == _TAGLIB_VARIANT_STRING:
                        text = _decode_cstr(val.value.stringValue)
                        if key == "mimeType" and text:
                            mime = text
                        elif key == "pictureType":
                            pic_type = text
                    attr_index += 1
                if data_bytes:
                    priority = 0 if (prefer_front_cover and pic_type.strip().casefold() == "front cover") else 1
                    candidates.append((priority, data_bytes, mime))
                prop_index += 1
            if not candidates:
                return None, None
            candidates.sort(key=lambda item: item[0])
            return candidates[0][1], candidates[0][2]
        finally:
            lib.taglib_complex_property_free(props)


def write_audio_art(path: Path | str, data: bytes, mime: str) -> Path:
    """Replace embedded cover art via TagLib Complex Property API (zero duplicates)."""
    target = Path(path)
    if not data or len(data) > MAX_ARTWORK_BYTES:
        raise ValueError("Choose an image smaller than 50 MB")
    if target.suffix.casefold() not in ARTWORK_WRITABLE_SUFFIXES:
        raise ValueError("Embedded artwork replacement is not supported for this audio format")
    mime_text = str(mime or "image/jpeg").strip() or "image/jpeg"
    with _open_file(target) as (lib, handle):
        if handle is None:
            raise ValueError("This audio format does not support embedded artwork")
        backup = _verified_audio_backup(target)
        # Keep every buffer and C string alive across the C call.
        data_buf = ctypes.create_string_buffer(data, len(data))
        mime_buf = ctypes.create_string_buffer(mime_text.encode("utf-8"))
        desc_buf = ctypes.create_string_buffer(b"Cover")
        type_buf = ctypes.create_string_buffer(b"Front Cover")

        attrs = (_TagLibComplexPropertyAttribute * 4)()
        attrs[0].key = b"data"
        attrs[0].value.type = _TAGLIB_VARIANT_BYTEVECTOR
        attrs[0].value.size = len(data)
        attrs[0].value.value.byteVectorValue = ctypes.cast(data_buf, ctypes.c_void_p).value

        attrs[1].key = b"mimeType"
        attrs[1].value.type = _TAGLIB_VARIANT_STRING
        attrs[1].value.size = 0
        attrs[1].value.value.stringValue = ctypes.cast(mime_buf, ctypes.c_char_p)

        attrs[2].key = b"description"
        attrs[2].value.type = _TAGLIB_VARIANT_STRING
        attrs[2].value.size = 0
        attrs[2].value.value.stringValue = ctypes.cast(desc_buf, ctypes.c_char_p)

        attrs[3].key = b"pictureType"
        attrs[3].value.type = _TAGLIB_VARIANT_STRING
        attrs[3].value.size = 0
        attrs[3].value.value.stringValue = ctypes.cast(type_buf, ctypes.c_char_p)

        attr_ptrs = (_ATTR_PTR * 5)(
            ctypes.pointer(attrs[0]),
            ctypes.pointer(attrs[1]),
            ctypes.pointer(attrs[2]),
            ctypes.pointer(attrs[3]),
            None,
        )
        ok = lib.taglib_complex_property_set(handle, b"PICTURE", attr_ptrs)
        if not ok:
            raise ValueError("Embedded artwork replacement is not supported for this audio format")
        if not lib.taglib_file_save(handle):
            raise OSError(f"TagLib failed to save embedded artwork to {target.name}")
        return backup


def read_replaygain_items(path: Path | str) -> list[tuple[str, str]]:
    """Return raw (key, value) metadata pairs for ReplayGain fallback extraction."""
    with _open_file(path) as (lib, handle):
        if handle is None:
            return []
        if hasattr(lib, "paf_taglib_replaygain_items"):
            flat = _drain_string_array(lib, lib.paf_taglib_replaygain_items(handle))
            return [(flat[i], flat[i + 1]) for i in range(0, len(flat) - 1, 2)]
        pairs: list[tuple[str, str]] = []
        keys = _drain_string_array(lib, lib.taglib_property_keys(handle))
        for key in keys:
            values = _drain_string_array(lib, lib.taglib_property_get(handle, key.encode("utf-8")))
            if values:
                pairs.append((key, values[0]))
        return pairs


def read_id3v2_frames(path: Path | str) -> list[tuple[str, str, str, str, str]]:
    """Return (display_key, frame_id, value_or_bytes, mime, desc) for MP3 ID3v2 frames."""
    with _open_file(path) as (lib, handle):
        if handle is None or not hasattr(lib, "paf_taglib_id3v2_frames"):
            return []
        flat = _drain_string_array(lib, lib.paf_taglib_id3v2_frames(handle))
        return [
            (flat[i], flat[i + 1], flat[i + 2], flat[i + 3], flat[i + 4])
            for i in range(0, len(flat) - 4, 5)
        ]


def read_embedded_lyrics(path: Path | str) -> dict[str, str]:
    """Read V32 plain/timed embedded lyric tags via TagLib."""
    result = {"plain": "", "timed": "", "format": ""}
    with _open_file(path) as (lib, handle):
        if handle is None:
            return {}
        if hasattr(lib, "paf_taglib_read_lyrics"):
            plain_ptr = ctypes.c_void_p()
            timed_ptr = ctypes.c_void_p()
            fmt_ptr = ctypes.c_void_p()
            ok = lib.paf_taglib_read_lyrics(
                handle,
                ctypes.byref(plain_ptr),
                ctypes.byref(timed_ptr),
                ctypes.byref(fmt_ptr),
            )
            plain = _drain_owned_cstr(lib, plain_ptr)
            timed = _drain_owned_cstr(lib, timed_ptr)
            fmt = _drain_owned_cstr(lib, fmt_ptr)
            if not ok:
                return {}
            result["plain"] = plain
            result["timed"] = timed
            result["format"] = fmt
            return result
        # Fallback for stock upstream tag_c.dll replacement.
        for key, out_key in (
            ("LYRICS", "plain"),
            ("SYNCEDLYRICS", "timed"),
            ("PAF_TIMED_LYRICS_FORMAT", "format"),
        ):
            result[out_key] = _get_property_first(lib, handle, key)
        return result


def write_embedded_lyrics(
    path: Path | str,
    plain: str | None,
    timed: str | None,
    timed_format: str | None,
    *,
    save_id3v23: bool = True,
) -> Path:
    """Write V32 plain/timed embedded lyric tags after creating a verified backup."""
    target = Path(path)
    with _open_file(target) as (lib, handle):
        if handle is None:
            raise RuntimeError(f"TagLib does not recognize {target.suffix or 'this audio format'}")
        backup = _verified_audio_backup(target)
        if hasattr(lib, "paf_taglib_write_lyrics"):
            plain_b = None if plain is None else plain.encode("utf-8")
            timed_b = None if timed is None else timed.encode("utf-8")
            fmt_b = None if timed_format is None else timed_format.encode("utf-8")
            ok = lib.paf_taglib_write_lyrics(handle, plain_b, timed_b, fmt_b, 1 if save_id3v23 else 0)
            if not ok:
                raise OSError(f"TagLib failed to write embedded lyrics to {target.name}")
            return backup
        for key, value in (
            ("LYRICS", plain),
            ("SYNCEDLYRICS", timed),
            ("PAF_TIMED_LYRICS_FORMAT", timed_format),
        ):
            if value is not None:
                lib.taglib_property_set(handle, key.encode("utf-8"), value.encode("utf-8"))
        if not lib.taglib_file_save(handle):
            raise OSError(f"TagLib failed to save embedded lyrics to {target.name}")
        return backup
