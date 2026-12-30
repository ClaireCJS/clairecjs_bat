"""Per-monitor desktop artwork layout and Windows wallpaper access."""
from __future__ import annotations

import ctypes
from ctypes import wintypes
import io
import math
import uuid


ROLES = ('cover', 'back', 'disc', 'inlay', 'any', 'none')
LAYOUTS = ('fit', 'width', 'height', 'stretch', 'actual')
EDGES = ('extend', 'mirror', 'blur', 'solid')
TILING = ('other', 'main', 'all', 'none')
DEFAULTS = {
    'order': ['cover', 'back', 'disc', 'inlay'],
    'layout': 'fit', 'scale': 1.0, 'edge': 'extend', 'tiling': 'other',
    'checkerboard': True, 'crop': 'alternate', 'distribution': 'ranked',
    'saturation': 100, 'brightness': 100, 'opacity': 100,
}
MAX_ART = 16
# Bound composition costs even when the source or an HTTP request is unusually large.
MAX_PIXELS = 34_000_000


def preferences(raw=None):
    raw = raw if isinstance(raw, dict) else {}
    result = dict(DEFAULTS)
    for key, choices in (
        ('layout', LAYOUTS), ('edge', EDGES), ('tiling', TILING),
        ('crop', ('alternate', 'center', 'start', 'end')),
        ('distribution', ('ranked', 'same')),
    ):
        if raw.get(key) in choices:
            result[key] = raw[key]
    order = raw.get('order')
    result['order'] = list(DEFAULTS['order'])
    if isinstance(order, list) and len(order) == 4 and all(role in ROLES for role in order):
        result['order'] = list(order)
    if type(raw.get('checkerboard')) is bool:
        result['checkerboard'] = raw['checkerboard']
    for key, low, high in (('scale', .001, 10), ('brightness', 0, 200),
                           ('saturation', 0, 200), ('opacity', 0, 100)):
        try:
            value = float(raw[key])
            if math.isfinite(value):
                result[key] = max(low, min(high, value))
        except (KeyError, TypeError, ValueError, OverflowError):
            pass
    return result


def prepare_gallery(named, variants, config):
    """Decode each distinct picture once, in the configured lead-art order."""
    from PIL import Image, ImageEnhance, ImageOps

    ordered, gallery, seen = [], [], set()
    preferred = [named.get(role) for role in config['order'] if role != 'none']
    for data in (*preferred, *variants[:MAX_ART]):
        if not data or data in seen or len(gallery) >= MAX_ART:
            continue
        seen.add(data)
        try:
            with Image.open(io.BytesIO(data)) as image:
                if image.width * image.height > MAX_PIXELS:
                    continue
                art = ImageOps.exif_transpose(image).convert('RGB')
                art.thumbnail((4096, 4096), Image.Resampling.LANCZOS)
                if config['saturation'] != 100:
                    art = ImageEnhance.Color(art).enhance(config['saturation'] / 100)
                if config['brightness'] != 100:
                    art = ImageEnhance.Brightness(art).enhance(config['brightness'] / 100)
        except (OSError, ValueError, Image.DecompressionBombError):
            continue
        if data in preferred:
            ordered.append(len(gallery))
        gallery.append(art)
    if 'none' not in config['order'] or not ordered:
        ordered.extend(index for index in range(len(gallery)) if index not in ordered)
    return gallery, ordered


def art_placement(ranked, index, count, config):
    """Use each priority once before repeating and spread crops of repeated art."""
    if config['distribution'] == 'same':
        ranked = ranked[:1]
    slot = index % len(ranked)
    occurrences = 1 + (count - 1 - slot) // len(ranked)
    alignment = {'start': 0., 'end': 1., 'center': .5}.get(config['crop'])
    if alignment is None:
        alignment = (index // len(ranked)) / (occurrences - 1) if occurrences > 1 else .5
    return ranked[slot], alignment


def _repeat_layer(pattern, size):
    from PIL import Image
    width, height = size
    result = Image.new('RGB', size)
    result.paste(pattern, (0, 0))
    filled_width = min(width, pattern.width)
    filled_height = min(height, pattern.height)
    while filled_width < width:
        span = min(filled_width, width - filled_width)
        result.paste(result.crop((0, 0, span, filled_height)), (filled_width, 0))
        filled_width += span
    while filled_height < height:
        span = min(filled_height, height - filled_height)
        result.paste(result.crop((0, 0, width, span)), (0, filled_height))
        filled_height += span
    return result


def _mirror_edges(image, before, after, vertical=False):
    from PIL import Image, ImageOps
    if not before and not after:
        return image
    if vertical:
        axis = Image.Transpose.TRANSPOSE
        return _mirror_edges(image.transpose(axis), before, after).transpose(axis)
    width, height = image.size
    period = Image.new('RGB', (2 * width, height))
    period.paste(image, (0, 0))
    period.paste(ImageOps.mirror(image), (width, 0))
    shift = (-before) % period.width
    if shift:
        rotated = Image.new('RGB', period.size)
        rotated.paste(period.crop((shift, 0, period.width, height)), (0, 0))
        rotated.paste(period.crop((0, 0, shift, height)), (period.width - shift, 0))
        period = rotated
    return _repeat_layer(period, (before + width + after, height))


def render_wallpaper(gallery, ranked, size, index, count, config):
    """Compose one bitmap at monitor size and crop in source coordinates."""
    from PIL import Image, ImageFilter, ImageOps

    width, height = size
    if min(size) < 1 or width * height > MAX_PIXELS:
        raise ValueError('Wallpaper resolution is out of range')
    if not ranked:
        return None
    main_index, anchor = art_placement(ranked, index, count, config)
    main = gallery[main_index]
    x_ratio, y_ratio = width / main.width, height / main.height
    factors = {'fit': (min(x_ratio, y_ratio),) * 2, 'width': (x_ratio,) * 2,
               'height': (y_ratio,) * 2, 'stretch': (x_ratio, y_ratio), 'actual': (1, 1)}
    sx, sy = factors[config['layout']]
    dw = max(1, round(main.width * sx * config['scale']))
    dh = max(1, round(main.height * sy * config['scale']))
    left = round((width - dw) * (anchor if dw > width else .5))
    top = round((height - dh) * (anchor if dh > height else .5))
    x1, y1, x2, y2 = max(0, left), max(0, top), min(width, left + dw), min(height, top + dh)
    source_box = ((x1 - left) * main.width / dw, (y1 - top) * main.height / dh,
                  min(main.width, (x2 - left) * main.width / dw),
                  min(main.height, (y2 - top) * main.height / dh))
    visible = main.resize((x2 - x1, y2 - y1), Image.Resampling.LANCZOS, box=source_box)
    canvas = Image.new('RGB', size)
    if (x1, y1, x2, y2) != (0, 0, width, height):
        if config['edge'] == 'blur':
            small = ImageOps.fit(main, (max(1, width // 16), max(1, height // 16)))
            canvas = small.filter(ImageFilter.GaussianBlur(5)).resize(size, Image.Resampling.BILINEAR)
        elif config['edge'] == 'mirror':
            band = _mirror_edges(visible, x1, width - x2)
            canvas = _mirror_edges(band, y1, height - y2, vertical=True)
        elif config['edge'] == 'extend':
            band = Image.new('RGB', (width, visible.height))
            band.paste(visible, (x1, 0))
            for start, span, edge in ((0, x1, 0), (x2, width - x2, visible.width - 1)):
                if span:
                    strip = visible.crop((edge, 0, edge + 1, visible.height))
                    band.paste(strip.resize((span, visible.height)), (start, 0))
            canvas.paste(band, (0, y1))
            for start, span, edge in ((0, y1, 0), (y2, height - y2, band.height - 1)):
                if span:
                    strip = band.crop((0, edge, width, edge + 1))
                    canvas.paste(strip.resize((width, span)), (0, start))
        tiles = {
            'other': [art for n, art in enumerate(gallery) if n != main_index],
            'main': [main], 'all': gallery, 'none': [],
        }[config['tiling']]
        gaps = ((0, 0, x1, height), (x2, 0, width, height),
                (x1, 0, x2, y1), (x1, y2, x2, height))
        for n, (a, b, c, d) in enumerate(gaps):
            if not tiles or c <= a or d <= b:
                continue
            limit = max(1, min(size) // 3)
            if config['tiling'] in ('main', 'all') and config['scale'] < 1:
                limit = min(limit, max(dw, dh))
            tile = min(c - a, d - b, limit)
            columns, rows = (c - a) // tile, (d - b) // tile
            offset_x, offset_y = (c - a - columns * tile) // 2, (d - b - rows * tile) // 2
            if columns * rows > 256:
                # Small square tiles can fill the whole gap with a repeated block.
                period = len(tiles)
                square = [ImageOps.fit(art, (tile, tile)) for art in tiles]
                block = Image.new('RGB', (min(columns, period) * tile, min(rows, period) * tile))
                for row in range(min(rows, period)):
                    for col in range(min(columns, period)):
                        shift = row if config['checkerboard'] else row * columns
                        block.paste(square[(n + shift + col) % period], (col * tile, row * tile))
                canvas.paste(_repeat_layer(block, (columns * tile, rows * tile)), (a + offset_x, b + offset_y))
                continue
            thumbnails = [ImageOps.contain(art, (tile, tile), Image.Resampling.LANCZOS) for art in tiles]
            for row in range(rows):
                for col in range(columns):
                    shift = row if config['checkerboard'] else row * columns
                    thumb = thumbnails[(n + shift + col) % len(thumbnails)]
                    canvas.paste(thumb, (a + offset_x + col * tile + (tile - thumb.width) // 2,
                                         b + offset_y + row * tile + (tile - thumb.height) // 2))
    canvas.paste(visible, (x1, y1))
    if config['opacity'] != 100:
        canvas = Image.blend(Image.new('RGB', size), canvas, config['opacity'] / 100)
    output = io.BytesIO()
    canvas.save(output, format='BMP')
    return output.getvalue()


class DesktopWallpaper:
    """Small IDesktopWallpaper binding. Each use stays in its own COM apartment."""

    def __enter__(self):
        self.ole = ctypes.WinDLL('ole32')
        self.ole.CoInitializeEx.argtypes = (ctypes.c_void_p, wintypes.DWORD)
        self.ole.CoInitializeEx.restype = ctypes.c_long
        result = self.ole.CoInitializeEx(None, 2)
        # A host that already chose MTA still has an initialized apartment.
        self.uninitialize = result >= 0
        if result & 0xffffffff != 0x80010106:
            self._check(result, 'initialize COM')
        self.pointer = ctypes.c_void_p()
        try:
            self.ole.CoCreateInstance.argtypes = (ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD,
                                                  ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p))
            self.ole.CoCreateInstance.restype = ctypes.c_long
            class_id = ctypes.create_string_buffer(uuid.UUID('c2cf3110-460e-4fc1-b9d0-8a1c0c9cc4bd').bytes_le)
            interface_id = ctypes.create_string_buffer(uuid.UUID('b92b56a9-8b55-4e14-9a89-0199bbb6f93b').bytes_le)
            self._check(self.ole.CoCreateInstance(class_id, None, 23, interface_id,
                                                 ctypes.byref(self.pointer)), 'open desktop wallpaper')
            self.table = ctypes.cast(self.pointer, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
            self.ole.CoTaskMemFree.argtypes = (ctypes.c_void_p,)
            self.ole.CoTaskMemFree.restype = None
        except BaseException:
            if self.uninitialize:
                self.ole.CoUninitialize()
            raise
        return self

    def __exit__(self, *_):
        self._release(self.pointer)
        if self.uninitialize:
            self.ole.CoUninitialize()

    @staticmethod
    def _check(result, action):
        if result < 0:
            raise OSError(f'Could not {action} (Windows error 0x{result & 0xffffffff:08X})')

    def _call(self, slot, action, types, *args):
        return self._com(self.pointer, slot, action, types, *args)

    @classmethod
    def _com(cls, pointer, slot, action, types, *args):
        table = ctypes.cast(pointer, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
        function = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, *types)(table[slot])
        result = function(pointer, *args)
        cls._check(result, action)
        return result

    @staticmethod
    def _release(pointer):
        table = ctypes.cast(pointer, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
        ctypes.WINFUNCTYPE(wintypes.ULONG, ctypes.c_void_p)(table[2])(pointer)

    def _text(self, slot, argtype, argument, action):
        output = ctypes.c_void_p()
        try:
            self._call(slot, action, (argtype, ctypes.POINTER(ctypes.c_void_p)),
                       argument, ctypes.byref(output))
            return ctypes.wstring_at(output.value) if output.value else ''
        finally:
            if output.value:
                self.ole.CoTaskMemFree(output)

    def monitors(self):
        count = wintypes.UINT()
        self._call(6, 'count wallpaper monitors', (ctypes.POINTER(wintypes.UINT),), ctypes.byref(count))
        active = []
        for index in range(count.value):
            name = self._text(5, wintypes.UINT, index, 'identify wallpaper monitor')
            rect = wintypes.RECT()
            result = self._call(7, 'read monitor geometry', (wintypes.LPCWSTR, ctypes.POINTER(wintypes.RECT)),
                                name, ctypes.byref(rect))
            if result == 0 and rect.right > rect.left and rect.bottom > rect.top:
                active.append((name, rect.left, rect.top, rect.right - rect.left, rect.bottom - rect.top))
        # Primary desktop origin first, then physical left-to-right order.
        return tuple(sorted(active, key=lambda item: (item[1:3] != (0, 0), item[1], item[2], item[0])))

    def get(self, monitor):
        return self._text(4, wintypes.LPCWSTR, monitor, 'read monitor wallpaper')

    def set(self, monitor, path):
        self._call(3, 'set monitor wallpaper', (wintypes.LPCWSTR, wintypes.LPCWSTR), monitor, path)

    def position(self):
        value = ctypes.c_int()
        self._call(11, 'read wallpaper positioning', (ctypes.POINTER(ctypes.c_int),), ctypes.byref(value))
        return value.value

    def set_position(self, value):
        self._call(10, 'set wallpaper positioning', (ctypes.c_int,), value)

    def status(self):
        status = wintypes.DWORD()
        self._call(17, 'read wallpaper status', (ctypes.POINTER(wintypes.DWORD),), ctypes.byref(status))
        return status.value

    def enabled(self):
        return bool(self.status() & 1)

    def slideshow(self):
        """Save the Shell item list, shuffle setting, and interval as plain data."""
        if not self.status() & 2:
            return None
        items = ctypes.c_void_p()
        pointer_out = ctypes.POINTER(ctypes.c_void_p)
        self._call(13, 'read wallpaper slideshow', (pointer_out,), ctypes.byref(items))
        if not items.value:
            raise OSError('Windows returned an empty slideshow reference')
        names = []
        try:
            count = wintypes.DWORD()
            # IShellItemArray::GetCount and GetItemAt.
            self._com(items, 7, 'count slideshow items', (ctypes.POINTER(wintypes.DWORD),), ctypes.byref(count))
            for index in range(count.value):
                item, name = ctypes.c_void_p(), ctypes.c_void_p()
                self._com(items, 8, 'read slideshow item', (wintypes.DWORD, pointer_out), index, ctypes.byref(item))
                try:
                    # IShellItem::GetDisplayName, SIGDN_DESKTOPABSOLUTEPARSING.
                    self._com(item, 5, 'read slideshow item name', (wintypes.DWORD, pointer_out),
                              0x80028000, ctypes.byref(name))
                    if name.value:
                        names.append(ctypes.wstring_at(name.value))
                finally:
                    self._release(item)
                    self.ole.CoTaskMemFree(name)
        finally:
            self._release(items)
        if not names:
            raise OSError('Windows returned no slideshow items')
        options, interval = wintypes.DWORD(), wintypes.UINT()
        self._call(15, 'read slideshow options', (ctypes.POINTER(wintypes.DWORD), ctypes.POINTER(wintypes.UINT)),
                   ctypes.byref(options), ctypes.byref(interval))
        return {'items': names, 'options': options.value, 'interval': interval.value}

    def set_slideshow(self, saved):
        shell = ctypes.WinDLL('shell32')
        pointer_out = ctypes.POINTER(ctypes.c_void_p)
        parse = shell.SHParseDisplayName
        parse.argtypes = (wintypes.LPCWSTR, ctypes.c_void_p, pointer_out, wintypes.DWORD, ctypes.c_void_p)
        parse.restype = ctypes.c_long
        create = shell.SHCreateShellItemArrayFromIDLists
        create.argtypes = (wintypes.UINT, pointer_out, pointer_out)
        create.restype = ctypes.c_long
        ids = (ctypes.c_void_p * len(saved['items']))()
        result = ctypes.c_void_p()
        try:
            for index, name in enumerate(saved['items']):
                item = ctypes.c_void_p()
                self._check(parse(name, None, ctypes.byref(item), 0, None), 'find slideshow item')
                ids[index] = item.value
            self._check(create(len(ids), ids, ctypes.byref(result)), 'rebuild wallpaper slideshow')
            self._call(12, 'restore wallpaper slideshow', (ctypes.c_void_p,), result)
            self._call(14, 'restore slideshow options', (wintypes.DWORD, wintypes.UINT),
                       saved['options'], saved['interval'])
        finally:
            if result.value:
                self._release(result)
            for item in ids:
                self.ole.CoTaskMemFree(item)

    def enable(self, enabled):
        self._call(18, 'set wallpaper visibility', (wintypes.BOOL,), enabled)

