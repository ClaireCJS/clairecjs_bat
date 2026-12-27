"""Nonblocking, track-bound SRT timing editor for PAFPlayer."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import ast
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unicodedata
import urllib.request
import uuid


ALIASES = frozenset({'editsrt', 'srtedit', 'esrt', 'srte', 'edsrt', 'srted'})
SRT2LRC_UPDATE_SECONDS = 183 * 24 * 60 * 60
SRT2LRC_GITHUB_URLS = (
    'https://raw.githubusercontent.com/ClaireCJS/clairecjs_bat/main/BAT-and-UTIL-files-1/srt2lrc.py',
    'https://raw.githubusercontent.com/ClaireCJS/clairecjs_bat/main/BAT-and-UTIL-files-2/srt2lrc.py',
)
_SRT2LRC_UPDATE_STARTED = False
_SRT2LRC_UPDATE_LOCK = threading.Lock()

_EDITOR_COLORS = {
    'background': '#090b0f', 'panel': '#101722', 'panel-raised': '#172231',
    'edge': '#405067', 'text': '#e8eef7', 'muted': '#9aa8ba',
    'accent': '#67c9ff', 'accent-dark': '#18344a', 'field': '#0c121a',
    'invalid-bg': '#382125', 'invalid-text': '#ffaaa7',
}


def configure_editor_style(root, ttk):
    """Give the editor the same dark, blue-accented palette as PAFPlayer Web."""
    palette = _EDITOR_COLORS
    style = ttk.Style(root)
    if 'clam' in style.theme_names():
        style.theme_use('clam')
    style.configure('.', font=('Segoe UI', 10), background=palette['background'],
                    foreground=palette['text'])
    style.configure('TFrame', background=palette['background'])
    style.configure('Card.TFrame', background=palette['panel'])
    style.configure('CardInset.TFrame', background=palette['field'])
    style.configure('TLabel', background=palette['background'], foreground=palette['text'])
    style.configure('Card.TLabel', background=palette['panel'], foreground=palette['text'])
    style.configure('Muted.TLabel', background=palette['panel'], foreground=palette['muted'])
    style.configure('Eyebrow.TLabel', background=palette['panel'], foreground=palette['accent'],
                    font=('Segoe UI Semibold', 9))
    style.configure('Hero.TLabel', background=palette['panel'], foreground=palette['text'],
                    font=('Segoe UI Semibold', 16))
    style.configure('Section.TLabel', background=palette['panel'], foreground=palette['text'],
                    font=('Segoe UI Semibold', 11))
    style.configure('Playback.TLabel', background=palette['panel-raised'], foreground=palette['accent'],
                    font=('Segoe UI Semibold', 10), padding=(10, 7))
    style.configure('TNotebook', background=palette['background'], borderwidth=0, tabmargins=(0, 5, 0, 0))
    style.configure('TNotebook.Tab', background=palette['panel-raised'], foreground=palette['muted'],
                    padding=(17, 9), borderwidth=0, font=('Segoe UI Semibold', 10))
    style.map('TNotebook.Tab', background=[('selected', palette['panel'])],
              foreground=[('selected', palette['accent'])], expand=[('selected', (0, 0, 0, 2))])
    style.configure('Treeview', background=palette['field'], fieldbackground=palette['field'],
                    foreground=palette['text'], borderwidth=0, relief='flat', rowheight=34,
                    font=('Segoe UI', 10))
    style.configure('Treeview.Heading', background=palette['panel-raised'], foreground=palette['muted'],
                    borderwidth=0, relief='flat', font=('Segoe UI Semibold', 9), padding=(8, 9))
    style.map('Treeview', background=[('selected', palette['accent-dark'])],
              foreground=[('selected', palette['text'])])
    style.configure('TEntry', fieldbackground=palette['field'], foreground=palette['text'],
                    bordercolor=palette['edge'], lightcolor=palette['edge'], darkcolor=palette['edge'],
                    padding=(9, 8), insertcolor=palette['text'])
    style.configure('Primary.TButton', background=palette['accent'], foreground='#08121b',
                    borderwidth=0, padding=(13, 8), font=('Segoe UI Semibold', 10))
    style.map('Primary.TButton', background=[('pressed', '#42a9df'), ('active', '#8adaff')])
    style.configure('Secondary.TButton', background=palette['panel-raised'], foreground=palette['text'],
                    borderwidth=1, bordercolor=palette['edge'], padding=(11, 7))
    style.map('Secondary.TButton', background=[('pressed', '#26384b'), ('active', '#223247')])
    style.configure('Danger.TButton', background=palette['panel-raised'], foreground=palette['invalid-text'],
                    borderwidth=1, bordercolor=palette['edge'], padding=(11, 7))
    style.configure('Horizontal.TProgressbar', background=palette['accent'], troughcolor=palette['field'],
                    bordercolor=palette['field'], lightcolor=palette['accent'], darkcolor=palette['accent'])
    style.configure('Empty.TLabel', background=palette['field'], foreground=palette['muted'],
                    font=('Segoe UI', 11), padding=12)
    return style

# Runtime freeze of Claire's SRT→LRC algorithm.  The materialized copy is the
# immediately usable baseline; a validated GitHub copy may replace it only
# after the six-month interval expires.
FROZEN_SRT2LRC_SOURCE = r'''"""Frozen Claire SRT-to-LRC converter for PAFPlayer."""
import os
import re

MIN_SECONDS_OF_SILENCE_BETWEEN_LINES_TO_NOT_INSERT_BLANK_LINE = 0.75
SRT_BLOCK_REGEX = re.compile(
    r'(\d+)[^\S\r\n]*[\r\n]+'
    r'(\d{2}:\d{2}:\d{2},\d{3,4})[^\S\r\n]*-->[^\S\r\n]*(\d{2}:\d{2}:\d{2},\d{3,4})[^\S\r\n]*[\r\n]+'
    r'([\s\S]*)'
)

def srt_block_to_irc(block):
    match = SRT_BLOCK_REGEX.search(block)
    if not match:
        return None
    _num, time_start, time_end, content = match.groups()
    return {
        'start': time_start[3:-1].replace(',', '.'),
        'end': time_end[3:-1].replace(',', '.'),
        'content': ' '.join(line for line in content.splitlines()
                            if not line.lstrip().startswith('#')).strip(),
    }

def time_difference(time1, time2):
    minutes1, seconds1 = map(float, time1.split(':'))
    minutes2, seconds2 = map(float, time2.split(':'))
    return abs((minutes2 * 60 + seconds2) - (minutes1 * 60 + seconds1))

def filter_blocks(blocks):
    filtered = []
    for index, block in enumerate(blocks):
        if not block:
            continue
        if block['content'] == '' and index + 1 < len(blocks):
            next_block = blocks[index + 1]
            if next_block and (next_block['start'] == block['start'] or
                               time_difference(block['start'], next_block['start']) <= 1.5):
                continue
        if filtered and filtered[-1]['start'] == block['start'] and filtered[-1]['content']:
            continue
        filtered.append(block)
    return filtered

def srt_file_to_irc(fname, force=False):
    raw_data = open(fname, 'rb').read()
    encoding = 'utf-8-sig'
    try:
        raw_data.decode(encoding)
    except UnicodeDecodeError:
        encoding = 'cp1252'
    text = raw_data.decode(encoding, errors='replace')
    blocks = filter_blocks([srt_block_to_irc(block)
                            for block in text.replace('\r\n', '\n').split('\n\n')])
    output = []
    for index, block in enumerate(blocks):
        if not block or not block['content']:
            continue
        output.append('[{start}]{content}\n'.format(**block))
        is_last = index + 1 == len(blocks)
        if is_last or time_difference(block['end'], blocks[index + 1]['start']) >= MIN_SECONDS_OF_SILENCE_BETWEEN_LINES_TO_NOT_INSERT_BLANK_LINE:
            output.append('[{end}]\n'.format(**block))
    destination = os.path.splitext(fname)[0] + '.lrc'
    if os.path.exists(destination) and not force:
        return
    with open(destination, 'w', encoding='utf-8') as stream:
        stream.write('[Generated by Claire Sawyer’s WhisperAI-based]\n')
        stream.write('[transcription system.]\n')
        stream.write(''.join(output))
'''


def is_editor_command(command):
    return ''.join(str(command or '').casefold().split()) in ALIASES


def _digest_bytes(data):
    return hashlib.sha256(data).hexdigest()


def _collision_backup(path):
    base = path.with_name(
        path.name + datetime.now().strftime('.bak.%Y%m%d%H%M.replaced-by-chatgpt.bak')
    )
    candidate = base
    index = 0
    while candidate.exists():
        index += 1
        candidate = base.with_name(base.stem + f' ({index})' + base.suffix)
    return candidate


def _verified_replace(path, data):
    """Publish bytes atomically, preserving a verified sibling backup."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    original_hash = None
    if path.exists():
        original_hash = digest(path)
        backup = _collision_backup(path)
        with path.open('rb') as source, backup.open('xb') as destination:
            shutil.copyfileobj(source, destination)
            destination.flush(); os.fsync(destination.fileno())
        if digest(backup) != original_hash or digest(path) != original_hash:
            raise OSError(f'Could not verify replacement backup: {backup}')
    stage = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    with stage.open('xb') as stream:
        stream.write(data); stream.flush(); os.fsync(stream.fileno())
    if _digest_bytes(stage.read_bytes()) != _digest_bytes(data):
        raise OSError(f'Could not verify staged file: {stage}')
    if original_hash is not None:
        if digest(path) != original_hash:
            raise OSError(f'File changed before replacement: {path}')
        os.replace(stage, path)
    else:
        os.link(stage, path)
        try:
            from send2trash import send2trash
            send2trash(str(stage))
        except Exception:
            pass
    return path


def _valid_srt2lrc_source(data):
    if not data or len(data) > 512 * 1024:
        return False
    try:
        text = data.decode('utf-8-sig')
        tree = ast.parse(text)
    except (UnicodeError, SyntaxError):
        return False
    return any(
        isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name == 'srt_file_to_irc'
        for node in tree.body
    )


def _download_srt2lrc(url):
    request = urllib.request.Request(url, headers={'User-Agent': 'PAFPlayer-srt2lrc-updater'})
    with urllib.request.urlopen(request, timeout=8) as response:
        return response.read(512 * 1024 + 1)


def _update_runtime_srt2lrc(tool, fetcher=None, now=None):
    """Try Claire's two published repository paths; retain the freeze on error."""
    fetch = fetcher or _download_srt2lrc
    checked_at = time.time() if now is None else float(now)
    try:
        for url in SRT2LRC_GITHUB_URLS:
            try:
                candidate = fetch(url)
            except Exception:
                continue
            if not _valid_srt2lrc_source(candidate):
                continue
            if _digest_bytes(candidate) != digest(tool):
                _verified_replace(tool, candidate)
            return True
        return False
    finally:
        # The mtime is the six-month check lease. A failed network check also
        # consumes this interval, preventing every editor open from retrying.
        try:
            os.utime(tool, (checked_at, checked_at))
        except OSError:
            pass


def ensure_runtime_srt2lrc(runtime_root=None, now=None, fetcher=None,
                           start_update=True):
    """Materialize the frozen converter and schedule a six-month GitHub check."""
    global _SRT2LRC_UPDATE_STARTED
    if runtime_root is None:
        from PAFPlayer_runtime_paths import runtime_root as application_runtime_root
        runtime_root = application_runtime_root()
    tool = Path(runtime_root) / 'tools' / 'srt2lrc.py'
    frozen = FROZEN_SRT2LRC_SOURCE.encode('utf-8')
    if not tool.is_file():
        _verified_replace(tool, frozen)
    elif not _valid_srt2lrc_source(tool.read_bytes()):
        _verified_replace(tool, frozen)
    current_time = time.time() if now is None else float(now)
    due = current_time - tool.stat().st_mtime >= SRT2LRC_UPDATE_SECONDS
    if due and start_update:
        with _SRT2LRC_UPDATE_LOCK:
            if not _SRT2LRC_UPDATE_STARTED:
                _SRT2LRC_UPDATE_STARTED = True
                threading.Thread(
                    target=_update_runtime_srt2lrc,
                    args=(tool, fetcher, current_time),
                    name='paf-srt2lrc-six-month-update',
                    daemon=True,
                ).start()
    return tool


def regenerate_lrc_from_srt(srt_path, runtime_root=None, python_executable=None):
    """Run the frozen/updated converter in isolation and safely publish one LRC."""
    source = Path(srt_path)
    if source.suffix.casefold() != '.srt' or not source.is_file():
        raise ValueError('LRC regeneration requires a saved .srt file')
    # Use one stable tool for this conversion. If the six-month lease is due,
    # schedule the update only after the current subprocess has finished.
    tool = ensure_runtime_srt2lrc(runtime_root, start_update=False)
    staging = Path(tempfile.mkdtemp(prefix='paf-converter-'))
    try:
        staged_srt = staging / 'input.srt'
        shutil.copy2(source, staged_srt)
        harness = (
            "import importlib.util,sys,types;"
            "\ntry:\n import chardet\nexcept ImportError:\n"
            " m=types.ModuleType('chardet');m.detect=lambda data:{'encoding':None};sys.modules['chardet']=m\n"
            "spec=importlib.util.spec_from_file_location('paf_frozen_srt2lrc',sys.argv[1]);"
            "m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);"
            "m.srt_file_to_irc(sys.argv[2],True)"
        )
        result = subprocess.run(
            [python_executable or sys.executable, '-I', '-c', harness,
             str(tool), str(staged_srt)],
            cwd=staging,
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
        )
        staged_lrc = staging / 'input.lrc'
        if result.returncode or not staged_lrc.is_file() or not staged_lrc.stat().st_size:
            detail = (result.stderr or result.stdout or 'converter produced no LRC').strip()
            raise RuntimeError(f'srt2lrc failed: {detail[:1000]}')
        target = source.with_suffix('.lrc')
        _verified_replace(target, staged_lrc.read_bytes())
        return target
    finally:
        try:
            ensure_runtime_srt2lrc(runtime_root, start_update=True)
        except Exception:
            pass
        try:
            from send2trash import send2trash
            send2trash(str(staging))
        except Exception:
            pass


_STAMP = re.compile(r'^(\d{2,}):(\d{2}):(\d{2}),(\d{3})$')
_TIMING = re.compile(r'^\s*(\d{2,}:\d{2}:\d{2},\d{3})\s*-->\s*(\d{2,}:\d{2}:\d{2},\d{3})\s*$')


def parse_stamp(value):
    match = _STAMP.fullmatch(str(value).strip())
    if not match:
        raise ValueError('Use timestamps like 00:01:23,456')
    hours, minutes, seconds, millis = map(int, match.groups())
    if minutes >= 60 or seconds >= 60:
        raise ValueError('Minutes and seconds must be less than 60')
    return hours * 3600 + minutes * 60 + seconds + millis / 1000


def format_stamp(seconds):
    value = round(float(seconds) * 1000)
    if value < 0:
        raise ValueError('Time cannot be negative')
    hours, rest = divmod(value, 3600000)
    minutes, rest = divmod(rest, 60000)
    seconds, millis = divmod(rest, 1000)
    return f'{hours:02d}:{minutes:02d}:{seconds:02d},{millis:03d}'


@dataclass
class Cue:
    start: float | None
    end: float | None
    text: str
    end_kind: str = 'explicit'

    @property
    def invalid_interval(self):
        return (self.start is not None and self.end is not None
                and round(self.end * 1000) <= round(self.start * 1000))


class CueValidationError(ValueError):
    def __init__(self, index, detail):
        super().__init__(f'Cue {index + 1} {detail}')
        self.index = index


class SrtCues(list):
    """Editable cues plus standalone comments anchored to the following cue."""
    def __init__(self):
        super().__init__()
        self.comment_blocks = []


def parse_srt(text, *, allow_invalid_timing=False):
    text = text.lstrip('\ufeff').replace('\r\n', '\n').replace('\r', '\n')
    cues = SrtCues()
    pending_comments = []
    if not text.strip(): return cues
    for block in re.split(r'\n[ \t]*\n+', text.strip()):
        lines = block.split('\n')
        # Comments are recognized only before cue numbering/timing. A lyric
        # line beginning with # after its timestamp remains literal cue text.
        prefix = []
        while lines and lines[0].lstrip().startswith('#'):
            prefix.append(lines.pop(0))
        if prefix: pending_comments.append('\n'.join(prefix))
        if not lines: continue
        if lines[0].strip().isdigit(): lines = lines[1:]
        match = _TIMING.fullmatch(lines[0]) if lines else None
        number = len(cues)+1
        if not match or len(lines) < 2 or not '\n'.join(lines[1:]).strip():
            raise ValueError(f'Cue {number} is malformed or has unsupported SRT timing/settings.')
        start, end = map(parse_stamp, match.groups())
        cue = Cue(start, end, '\n'.join(lines[1:]))
        if cue.invalid_interval and not allow_invalid_timing:
            raise ValueError(f'Cue {number} ends at or before its start.')
        for comment in pending_comments: cues.comment_blocks.append((cue, comment))
        pending_comments.clear()
        cues.append(cue)
    for comment in pending_comments: cues.comment_blocks.append((None, comment))
    return cues


def serialize_srt(cues, newline='\r\n'):
    comments = getattr(cues, 'comment_blocks', [])
    # Keep comments even when their original cue is deleted.
    blocks = [text for anchor, text in comments if anchor is not None and not any(anchor is cue for cue in cues)]
    for index, cue in enumerate(cues):
        if cue.start is None or cue.end is None or cue.invalid_interval:
            raise CueValidationError(index, 'needs a start and an end later than its start.')
        text = cue.text.replace('\r\n', '\n').replace('\r', '\n').strip()
        if not text or re.search(r'\n[ \t]*\n', text):
            raise CueValidationError(index, 'needs text without blank lines inside the cue.')
        blocks.extend(comment for anchor, comment in comments if anchor is cue)
        blocks.append(f'{index + 1}\n{format_stamp(cue.start)} --> {format_stamp(cue.end)}\n{text}')
    blocks.extend(comment for anchor, comment in comments if anchor is None)
    return ('\n\n'.join(blocks) + ('\n' if blocks else '')).replace('\n', newline)


class TimingSession:
    def __init__(self, cues, duration=None):
        self.cues = cues
        self.duration = duration
        self.active = None
        self.needs_end = False

    def start(self, index, position):
        position = max(0.0, float(position))
        if not 0 <= index < len(self.cues):
            raise ValueError('Select a cue first.')
        if self.active is not None and self.needs_end and self.active != index:
            previous = self.cues[self.active]
            if position <= previous.start:
                raise ValueError('The next start must be after the previous start. Seek forward or set its end manually.')
            previous.end, previous.end_kind = position, 'inferred'
        cue = self.cues[index]
        cue.start = position
        # Provisional end is editable; another F6 replaces it when F7 is skipped.
        cue.end = max(position + .001, float(self.duration or 0))
        cue.end_kind = 'provisional'
        self.active, self.needs_end = index, True
        return min(index + 1, len(self.cues) - 1)

    def end(self, position):
        if self.active is None or not self.needs_end:
            raise ValueError('Press F6 to start a cue before marking its end.')
        cue = self.cues[self.active]
        if position <= cue.start:
            raise ValueError('The end must be later than the cue start.')
        cue.end, cue.end_kind, self.needs_end = float(position), 'explicit', False


def candidates(audio_path):
    audio = Path(audio_path)
    stem = unicodedata.normalize('NFC', audio.stem).casefold()
    try:
        return sorted((p for p in audio.parent.iterdir() if p.is_file() and p.suffix.casefold() == '.srt'
                       and unicodedata.normalize('NFC', p.stem).casefold() == stem), key=lambda p: p.name.casefold())
    except OSError:
        return []


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _save_text_file(path, data, expected_hash=None, overwrite=False, suffix='.srt'):
    """Create a verified sibling backup and atomically replace UTF text."""
    path = Path(path)
    if path.suffix.casefold() != suffix:
        raise ValueError(f'Choose a {suffix} file.')
    path.parent.mkdir(parents=True, exist_ok=True)
    existing = path.exists()
    if existing and not overwrite:
        raise FileExistsError(f'{path} already exists.')
    if existing:
        original_hash = digest(path)
        if expected_hash is not None and original_hash != expected_hash:
            raise RuntimeError('The SRT changed on disk. Save As another file to preserve both versions.')
        base = path.with_name(path.name + datetime.now().strftime('.bak.%Y%m%d%H%M.replaced-by-chatgpt.bak'))
        backup = base
        n = 0
        while True:
            try:
                with path.open('rb') as src, backup.open('xb') as out:
                    while True:
                        chunk = src.read(1024 * 1024)
                        if not chunk:
                            break
                        out.write(chunk)
                    out.flush(); os.fsync(out.fileno())
                break
            except FileExistsError:
                n += 1
                backup = base.with_name(base.stem + f' ({n})' + base.suffix)
        if digest(backup) != original_hash or digest(path) != original_hash:
            raise RuntimeError(f'Backup or source verification failed; original was not replaced. Backup: {backup}')
    stage = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    with stage.open('xb') as out:
        out.write(data); out.flush(); os.fsync(out.fileno())
    if existing:
        if digest(path) != original_hash:
            raise RuntimeError(f'SRT changed while saving; original was not replaced. Staged copy: {stage}')
        os.replace(stage, path)
    else:
        # Linking is an atomic create-if-absent. Keep the staging file if it fails.
        os.link(stage, path)
        # Do not permanently delete the staging file; move it to the Recycle Bin.
        try:
            from send2trash import send2trash
            send2trash(str(stage))
        except Exception:
            pass
    return digest(path)


def save_srt(path, data, expected_hash=None, overwrite=False):
    return _save_text_file(path, data, expected_hash, overwrite, '.srt')


def save_plain_lyrics(path, data, expected_hash=None, overwrite=False):
    return _save_text_file(path, data, expected_hash, overwrite, '.txt')


def open_editor(audio_path, clock, reference_loader, duration=None, on_error=None,
                on_saved=None, fallback_lyrics=None):
    """Start Tk on its own thread; `clock` returns None once this track ends."""
    def run():
        try:
            _window(Path(audio_path), clock, reference_loader, duration, on_saved,
                    fallback_lyrics)
        except Exception as exc:
            if on_error:
                on_error(exc)
    thread = threading.Thread(target=run, name='paf-srt-editor', daemon=True)
    thread.start()
    return thread


def _window(audio_path, clock, reference_loader, duration, on_saved=None,
            fallback_lyrics=None):
    import tkinter as tk
    from tkinter import ttk, messagebox, filedialog, simpledialog

    root = tk.Tk()
    root.withdraw()
    root.title('PAFPlayer — SRT Editor')
    root.geometry('1040x760')
    root.minsize(760, 560)
    palette = _EDITOR_COLORS
    style = configure_editor_style(root, ttk)
    root.configure(background=palette['background'])
    def report_callback_error(kind, value, trace):
        messagebox.showerror('SRT editor error', str(value), parent=root)
    root.report_callback_exception = report_callback_error
    def cancel_timers(event):
        if event.widget is not root:
            return
        try:
            for timer_id in root.tk.call('after', 'info'):
                root.after_cancel(timer_id)
        except tk.TclError:
            pass
    root.bind('<Destroy>', cancel_timers, add='+')
    choices = candidates(audio_path)
    plain_mode = False
    if len(choices) > 1:
        listing = '\n'.join(f'{i+1}. {path.name}' for i, path in enumerate(choices))
        choice = simpledialog.askinteger('Choose SRT', 'Multiple matching SRT files:\n' + listing + '\n\nFile number:',
                                         parent=root, minvalue=1, maxvalue=len(choices))
        if choice is None:
            root.destroy(); return
        path = choices[choice - 1]
    elif choices:
        path = choices[0]
    elif fallback_lyrics is not None:
        path, fallback_text = fallback_lyrics
        path = Path(path)
        plain_mode = True
    else:
        path = audio_path.with_suffix('.srt')
        if not messagebox.askyesno('Create SRT?', f'No SRT was found for {audio_path.name}.\nCreate {path.name}?', parent=root):
            root.destroy(); return
    source_hash = None
    newline = '\r\n'
    try:
        if plain_mode:
            if path.exists():
                data = path.read_bytes()
                text = data.decode('utf-8-sig')
                newline = '\r\n' if b'\r\n' in data else '\n'
                source_hash = hashlib.sha256(data).hexdigest()
            else:
                text = str(fallback_text or '')
            cues = [Cue(None, None, line) for line in text.splitlines() if line.strip()]
        elif path.exists():
            data = path.read_bytes()
            text = data.decode('utf-8-sig')
            newline = '\r\n' if b'\r\n' in data else '\n'
            cues = parse_srt(text, allow_invalid_timing=True)
            source_hash = hashlib.sha256(data).hexdigest()
        else:
            cues = []
    except (OSError, UnicodeError, ValueError) as exc:
        messagebox.showerror('Cannot open SRT', f'{exc}\n\nOriginal SRT preserved.', parent=root)
        root.destroy(); return
    session = TimingSession(cues, duration)
    dirty = False
    loading = False
    selected = None
    reference = []
    status = tk.StringVar(value=(
        'Plain-lyrics mode: edit text only; timestamp controls are unavailable.'
        if plain_mode else 'F6 marks a start. F7 can mark its end.'
    ))
    title = tk.StringVar()
    file_detail = tk.StringVar()
    playback = tk.StringVar()
    active = tk.StringVar(value='Active cue: none')
    header = ttk.Frame(root, style='Card.TFrame', padding=(18, 15))
    header.pack(fill='x', padx=16, pady=(14, 9))
    heading = ttk.Frame(header, style='Card.TFrame')
    heading.grid(row=0, column=0, sticky='ew')
    ttk.Label(heading, text='LYRICS  /  TIMING', style='Eyebrow.TLabel').pack(anchor='w')
    ttk.Label(heading, textvariable=title, style='Hero.TLabel').pack(anchor='w', pady=(3, 1))
    ttk.Label(heading, textvariable=file_detail, style='Muted.TLabel').pack(anchor='w')
    header.columnconfigure(0, weight=1)
    now_playing = ttk.Frame(root, style='Card.TFrame', padding=(14, 10))
    now_playing.pack(fill='x', padx=16, pady=(0, 8))
    ttk.Label(now_playing, text='PLAYBACK', style='Eyebrow.TLabel').grid(row=0, column=0, sticky='w')
    ttk.Label(now_playing, textvariable=playback, style='Playback.TLabel').grid(row=0, column=1, sticky='e', padx=(10, 0))
    progress = ttk.Progressbar(now_playing, mode='determinate', maximum=100, length=180)
    progress.grid(row=0, column=2, sticky='ew', padx=(12, 10))
    ttk.Label(now_playing, textvariable=active, style='Muted.TLabel').grid(row=0, column=3, sticky='e')
    now_playing.columnconfigure(2, weight=1)

    footer = ttk.Frame(root, style='Card.TFrame', padding=(12, 8))
    footer.pack(side='bottom', fill='x', padx=16, pady=(7, 13))
    ttk.Label(footer, textvariable=status, style='Card.TLabel').pack(side='left', fill='x', expand=True)
    ttk.Label(footer, text='F6  Start    F7  End    Ctrl+S  Save', style='Muted.TLabel').pack(side='right', padx=(8, 2))

    tabs = ttk.Notebook(root); tabs.pack(fill='both', expand=True, padx=16, pady=(0, 2))
    editor = ttk.Frame(tabs, style='Card.TFrame', padding=12)
    ref_tab = ttk.Frame(tabs, style='Card.TFrame', padding=12)
    tabs.add(editor, text='Lyrics Editor' if plain_mode else 'SRT Editor')
    tabs.add(ref_tab, text='Lyrics Reference')
    timing_warning = tk.StringVar()
    cue_summary = tk.StringVar()
    warning = ttk.Label(editor, textvariable=timing_warning, foreground=palette['invalid-text'],
                        background=palette['invalid-bg'], wraplength=760, padding=(10, 8))
    cue_bar = ttk.Frame(editor, style='Card.TFrame')
    cue_bar.pack(fill='x', pady=(1, 8))
    ttk.Label(cue_bar, text='CUES', style='Eyebrow.TLabel').pack(side='left')
    ttk.Label(cue_bar, textvariable=cue_summary, style='Muted.TLabel').pack(side='left', padx=(10, 0))
    table_card = ttk.Frame(editor, style='CardInset.TFrame', padding=1)
    table_card.pack(fill='both', expand=True)
    table_frame = ttk.Frame(table_card, style='CardInset.TFrame'); table_frame.pack(fill='both', expand=True)
    table = ttk.Treeview(table_frame, columns=('start', 'end', 'text', 'cue'),
                         displaycolumns=('cue', 'start', 'end', 'text'), show='headings', selectmode='browse', height=10)
    for col, label, width, anchor in [('cue', 'NO.', 54, 'center'), ('start', 'START', 150, 'w'),
                                      ('end', 'END', 165, 'w'), ('text', 'LYRIC TEXT', 520, 'w')]:
        table.heading(col, text=label, anchor=anchor)
        table.column(col, width=width, minwidth=48 if col == 'cue' else 100,
                     stretch=col == 'text', anchor=anchor)
    table.tag_configure('zebra', background='#111a25')
    table.tag_configure('active-cue', background='#17344a', foreground=palette['accent'])
    table.tag_configure('invalid-timing', background=palette['invalid-bg'], foreground=palette['invalid-text'])
    scroll = ttk.Scrollbar(table_frame, orient='vertical', command=table.yview)
    table.configure(yscrollcommand=scroll.set); scroll.pack(side='right', fill='y'); table.pack(side='left', fill='both', expand=True)
    empty_hint = ttk.Label(table_frame, text='No cues yet\nAdd a cue to start building the subtitles',
                           style='Empty.TLabel', justify='center')
    empty_hint.place(relx=.5, rely=.5, anchor='center')

    fields = ttk.Frame(editor, style='Card.TFrame', padding=(2, 12, 2, 2))
    fields.pack(fill='x', pady=(9, 1))
    ttk.Label(fields, text='START TIME', style='Eyebrow.TLabel').grid(row=0, column=0, sticky='w', padx=(1, 8))
    start_var = tk.StringVar(); end_var = tk.StringVar()
    start_entry = ttk.Entry(fields, textvariable=start_var, width=18)
    start_entry.grid(row=0, column=1, sticky='ew', padx=(0, 14), pady=(5, 8))
    ttk.Label(fields, text='END TIME', style='Eyebrow.TLabel').grid(row=0, column=2, sticky='w', padx=(0, 8))
    end_entry = ttk.Entry(fields, textvariable=end_var, width=18)
    end_entry.grid(row=0, column=3, sticky='ew', padx=(0, 14), pady=(5, 8))
    if plain_mode:
        start_entry.configure(state='disabled')
        end_entry.configure(state='disabled')
    ttk.Label(fields, text='LYRIC TEXT', style='Eyebrow.TLabel').grid(row=1, column=0, sticky='nw', padx=(1, 8))
    text_box = tk.Text(fields, height=4, wrap='word', undo=True, relief='flat', borderwidth=0,
                       background=palette['field'], foreground=palette['text'], insertbackground=palette['text'],
                       selectbackground=palette['accent-dark'], selectforeground=palette['text'],
                       font=('Segoe UI', 11), padx=10, pady=9, highlightthickness=1,
                       highlightbackground=palette['edge'], highlightcolor=palette['accent'])
    text_box.grid(row=1, column=1, columnspan=3, sticky='ew', padx=(0, 1), pady=(4, 3))
    fields.columnconfigure(1, weight=1); fields.columnconfigure(3, weight=1)
    buttons = ttk.Frame(editor, style='Card.TFrame', padding=(0, 10, 0, 1))
    buttons.pack(fill='x')
    ref_text = tk.Text(ref_tab, wrap='word', state='disabled', relief='flat', borderwidth=0,
                       background=palette['field'], foreground=palette['text'],
                       font=('Segoe UI', 11), padx=14, pady=12,
                       highlightthickness=1, highlightbackground=palette['edge'])
    ref_scroll = ttk.Scrollbar(ref_tab, orient='vertical', command=ref_text.yview)
    ref_text.configure(yscrollcommand=ref_scroll.set); ref_scroll.pack(side='right', fill='y'); ref_text.pack(side='left', fill='both', expand=True)

    def set_title():
        title.set(audio_path.name + ('  •  Unsaved changes' if dirty else ''))
        kind = 'Plain lyrics' if plain_mode else 'SRT subtitles'
        file_detail.set(f'{kind}  ·  {path}')
        root.title(('● ' if dirty else '') + audio_path.name + ' — PAFPlayer SRT Editor')
    def mark_dirty():
        nonlocal dirty
        dirty = True; set_title()
    def refresh(row=None):
        nonlocal loading, selected
        loading = True
        table.delete(*table.get_children())
        invalid_count = 0
        for i, cue in enumerate(cues):
            invalid = False if plain_mode else cue.invalid_interval
            invalid_count += invalid
            end = format_stamp(cue.end) if cue.end is not None else ''
            end_kind = 'invalid' if invalid else cue.end_kind
            if end_kind != 'explicit' and end: end += ' (' + end_kind + ')'
            table.insert('', 'end', iid=str(i),
                         values=(format_stamp(cue.start) if cue.start is not None and not plain_mode else '', end,
                                 cue.text.replace('\n', ' / '), i + 1),
                         tags=cue_row_tags(i))
        cue_summary.set(f'{len(cues):,} ' + ('cue' if len(cues) == 1 else 'cues') + '  ·  Select a row to edit')
        if cues:
            empty_hint.place_forget()
        else:
            empty_hint.place(relx=.5, rely=.5, anchor='center')
        if plain_mode:
            warning.pack_forget()
        elif invalid_count:
            timing_warning.set('1 cue needs a later end time before saving.' if invalid_count == 1 else
                               f'{invalid_count} cues need later end times before saving.')
            warning.pack(fill='x', pady=(0, 8), before=cue_bar)
        else:
            warning.pack_forget()
        if row is not None and 0 <= row < len(cues):
            selected = row; table.selection_set(str(row)); table.focus(str(row)); table.see(str(row))
            cue = cues[row]
            start_var.set(format_stamp(cue.start) if cue.start is not None else '')
            end_var.set(format_stamp(cue.end) if cue.end is not None else '')
            text_box.delete('1.0', 'end'); text_box.insert('1.0', cue.text)
        else:
            selected = None; start_var.set(''); end_var.set(''); text_box.delete('1.0', 'end')
        text_box.edit_modified(False)
        active.set('Active cue: ' + (str(session.active + 1) if session.active is not None else 'none'))
        loading = False
    def cue_row_tags(index):
        tags = []
        if index % 2:
            tags.append('zebra')
        if session.active == index:
            tags.append('active-cue')
        if not plain_mode and cues[index].invalid_interval:
            tags.append('invalid-timing')
        return tuple(tags)
    def apply_fields():
        if selected is None or not 0 <= selected < len(cues): return
        cue = cues[selected]
        start = None if plain_mode else (parse_stamp(start_var.get()) if start_var.get().strip() else None)
        end = None if plain_mode else (parse_stamp(end_var.get()) if end_var.get().strip() else None)
        text = text_box.get('1.0', 'end-1c')
        if (start, end, text) != (cue.start, cue.end, cue.text):
            if end != cue.end:
                cue.end_kind = 'explicit'
                if session.active == selected: session.needs_end = False
            cue.start, cue.end, cue.text = start, end, text
            mark_dirty()
    def select_row(event=None):
        if loading: return
        new = table.selection()
        if not new: return
        if int(new[0]) == selected: return
        try:
            apply_fields()
        except ValueError as exc:
            messagebox.showerror('Invalid cue', str(exc), parent=root)
            refresh(selected); return
        refresh(int(new[0]))
    table.bind('<<TreeviewSelect>>', select_row)
    def edit_changed(*args):
        if not loading and selected is not None: mark_dirty()
    start_var.trace_add('write', edit_changed); end_var.trace_add('write', edit_changed)
    def text_changed(event=None):
        if text_box.edit_modified():
            edit_changed(); text_box.edit_modified(False)
    text_box.bind('<<Modified>>', text_changed)
    def add():
        try: apply_fields()
        except ValueError as exc: messagebox.showerror('Invalid cue', str(exc), parent=root); return
        index = len(cues) if selected is None else selected + 1
        cues.insert(index, Cue(None, None, ''))
        if session.active is not None and index <= session.active: session.active += 1
        mark_dirty(); refresh(index); text_box.focus_set()
    def delete():
        if selected is None: return
        index = selected; cues.pop(index)
        if session.active == index: session.active, session.needs_end = None, False
        elif session.active is not None and session.active > index: session.active -= 1
        mark_dirty(); refresh(min(index, len(cues)-1) if cues else None)
    def import_reference():
        if not reference: messagebox.showinfo('Lyrics Reference', 'No reference lyrics were found.', parent=root); return
        try: apply_fields()
        except ValueError as exc: messagebox.showerror('Invalid cue', str(exc), parent=root); return
        cues.extend(Cue(None, None, line) for line in reference)
        mark_dirty(); refresh(selected if selected is not None else 0)
    def stamp(is_start):
        try:
            if plain_mode:
                raise ValueError('Timestamp marking is unavailable in plain-lyrics mode.')
            apply_fields()
            pos = clock()
            if pos is None: raise ValueError('The original track is no longer playing. Timing is disabled; your edits can still be saved.')
            if is_start:
                if selected is None: raise ValueError('Select a cue first.')
                new = session.start(selected, pos)
            else:
                session.end(pos); new = selected
            mark_dirty(); refresh(new)
            status.set(('Start' if is_start else 'End') + ' marked at ' + format_stamp(pos))
        except (ValueError, OSError) as exc:
            status.set(str(exc)); root.bell()
        return 'break'
    def save(save_as=False):
        nonlocal path, source_hash, dirty
        try:
            apply_fields()
            data = (
                (newline.join(cue.text for cue in cues if cue.text.strip()) + newline).encode('utf-8')
                if plain_mode else serialize_srt(cues, newline).encode('utf-8')
            )
            destination = path
            if save_as:
                chosen = filedialog.asksaveasfilename(parent=root, initialdir=str(path.parent), initialfile=path.name,
                                                      defaultextension='.txt' if plain_mode else '.srt',
                                                      filetypes=[('Plain lyrics', '*.txt')] if plain_mode else [('SRT subtitles', '*.srt')],
                                                      confirmoverwrite=False)
                if not chosen: return False
                destination = Path(chosen)
            same = os.path.normcase(os.path.abspath(destination)) == os.path.normcase(os.path.abspath(path))
            exists = destination.exists()
            if exists and (not same or source_hash is None):
                if not messagebox.askyesno('Replace SRT?', f'Replace {destination}? A verified backup will be created.', parent=root): return False
            saver = save_plain_lyrics if plain_mode else save_srt
            source_hash = saver(destination, data, expected_hash=source_hash if same else None, overwrite=exists)
            path = destination; dirty = False; set_title(); status.set('Saved ' + str(path)); refresh(selected)
            if on_saved is not None:
                try:
                    saved_detail = on_saved(path, data.decode('utf-8'))
                    if saved_detail:
                        status.set('Saved ' + str(path) + ' · ' + str(saved_detail))
                except Exception as exc:
                    messagebox.showwarning(
                        'Lyrics saved; companion update failed',
                        f'{path} was saved successfully.\n\n{exc}',
                        parent=root,
                    )
            return True
        except CueValidationError as exc:
            tabs.select(editor)
            refresh(exc.index)
            messagebox.showerror('Cannot save lyrics', str(exc), parent=root)
            return False
        except (OSError, ValueError, RuntimeError) as exc:
            messagebox.showerror('Cannot save lyrics', str(exc), parent=root); return False
    def close():
        if dirty:
            answer = messagebox.askyesnocancel('Unsaved SRT', 'Save changes before closing?', parent=root)
            if answer is None or (answer and not save()): return
        root.destroy()
    for label, command, button_style in [
            ('Add cue', add, 'Secondary.TButton'),
            ('Delete cue', delete, 'Danger.TButton'),
            ('Add reference lines', import_reference, 'Secondary.TButton'),
            ('Save As…', lambda: save(True), 'Secondary.TButton'),
            ('Save', save, 'Primary.TButton')]:
        ttk.Button(buttons, text=label, command=command, style=button_style).pack(side='left', padx=(0, 8))
    def change_tab(event):
        step = -1 if event.state & 1 else 1
        tabs.select((tabs.index(tabs.select()) + step) % 2)
        return 'break'
    # Run editor shortcuts before Text/Notebook class bindings so Ctrl+Tab
    # switches exactly once even while a text field or the tab bar has focus.
    root.bind_class('PafSrtKeys', '<Control-Tab>', change_tab)
    root.bind_class('PafSrtKeys', '<Control-Shift-Tab>', change_tab)
    root.bind_class('PafSrtKeys', '<F6>', lambda event: stamp(True))
    root.bind_class('PafSrtKeys', '<F7>', lambda event: stamp(False))
    root.bind_class('PafSrtKeys', '<Control-s>', lambda event: (save(), 'break')[1])
    root.bind_class('PafSrtKeys', '<Control-Shift-S>', lambda event: (save(True), 'break')[1])
    def install_shortcuts(widget):
        widget.bindtags(('PafSrtKeys',) + widget.bindtags())
        for child in widget.winfo_children(): install_shortcuts(child)
    install_shortcuts(root)
    root.protocol('WM_DELETE_WINDOW', close)
    def tick():
        try:
            pos = clock()
        except Exception:
            pos = None
        duration_value = float(duration or 0)
        if pos is not None:
            elapsed = format_stamp(pos)
            playback.set(elapsed + (f'  /  {format_stamp(duration_value)}' if duration_value > 0 else '  ·  LIVE'))
            progress.configure(value=max(0, min(100, 100 * pos / duration_value)) if duration_value > 0 else 0)
        else:
            playback.set('TRACK ENDED  ·  Timing disabled')
            progress.configure(value=0)
        root.after(200, tick)
    # Loading metadata may involve disk/probe work; do it away from Tk and playback.
    from queue import Queue, Empty
    loaded = Queue()
    def fetch_reference():
        try: loaded.put((True, [str(row[2]) for row in reference_loader(audio_path)]))
        except Exception as exc: loaded.put((False, str(exc)))
    def poll_reference():
        try: ok, result = loaded.get_nowait()
        except Empty: root.after(150, poll_reference); return
        reference[:] = result if ok else []
        ref_text.configure(state='normal'); ref_text.insert('1.0', '\n'.join(reference) if ok and reference else ('No lyrics found.' if ok else 'Could not load lyrics: ' + result)); ref_text.configure(state='disabled')
    threading.Thread(target=fetch_reference, daemon=True, name='paf-srt-reference').start()
    first_invalid = next((i for i, cue in enumerate(cues) if cue.invalid_interval), 0 if cues else None)
    set_title(); refresh(first_invalid); root.deiconify(); tick(); poll_reference(); root.mainloop()
