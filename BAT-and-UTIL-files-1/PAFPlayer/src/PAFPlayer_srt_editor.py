"""Nonblocking, track-bound SRT timing editor for PAFPlayer."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import hashlib
import os
from pathlib import Path
import re
import threading
import unicodedata
import uuid


ALIASES = frozenset({'editsrt', 'srtedit', 'esrt', 'srte', 'edsrt', 'srted'})


def is_editor_command(command):
    return ''.join(str(command or '').casefold().split()) in ALIASES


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


def parse_srt(text):
    text = text.lstrip('\ufeff').replace('\r\n', '\n').replace('\r', '\n')
    if not text.strip():
        return []
    cues = []
    for number, block in enumerate(re.split(r'\n[ \t]*\n+', text.strip()), 1):
        lines = block.split('\n')
        if lines and lines[0].strip().isdigit():
            lines = lines[1:]
        match = _TIMING.fullmatch(lines[0]) if lines else None
        if not match or len(lines) < 2 or not '\n'.join(lines[1:]).strip():
            raise ValueError(f'Cue {number} is malformed or has unsupported SRT timing/settings. The file was not changed.')
        start, end = map(parse_stamp, match.groups())
        if end <= start:
            raise ValueError(f'Cue {number} ends at or before its start. The file was not changed.')
        cues.append(Cue(start, end, '\n'.join(lines[1:])))
    return cues


def serialize_srt(cues, newline='\r\n'):
    blocks = []
    for index, cue in enumerate(cues, 1):
        if (cue.start is None or cue.end is None or cue.end <= cue.start
                or round(cue.end * 1000) <= round(cue.start * 1000)):
            raise ValueError(f'Cue {index} needs a start and an end later than its start.')
        text = cue.text.replace('\r\n', '\n').replace('\r', '\n').strip()
        if not text or re.search(r'\n[ \t]*\n', text):
            raise ValueError(f'Cue {index} needs text without blank lines inside the cue.')
        blocks.append(f'{index}\n{format_stamp(cue.start)} --> {format_stamp(cue.end)}\n{text}')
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


def save_srt(path, data, expected_hash=None, overwrite=False):
    """Create a verified sibling backup and atomically replace; preserve collisions."""
    path = Path(path)
    if path.suffix.casefold() != '.srt':
        raise ValueError('Choose an .srt file.')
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


def open_editor(audio_path, clock, reference_loader, duration=None, on_error=None, on_saved=None):
    """Start Tk on its own thread; `clock` returns None once this track ends."""
    def run():
        try:
            _window(Path(audio_path), clock, reference_loader, duration, on_saved)
        except Exception as exc:
            if on_error:
                on_error(exc)
    thread = threading.Thread(target=run, name='paf-srt-editor', daemon=True)
    thread.start()
    return thread


def _window(audio_path, clock, reference_loader, duration, on_saved=None):
    import tkinter as tk
    from tkinter import ttk, messagebox, filedialog, simpledialog

    root = tk.Tk()
    root.withdraw()
    root.title('PAFPlayer — SRT Editor')
    root.geometry('880x680')
    root.minsize(600, 460)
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
    if len(choices) > 1:
        listing = '\n'.join(f'{i+1}. {path.name}' for i, path in enumerate(choices))
        choice = simpledialog.askinteger('Choose SRT', 'Multiple matching SRT files:\n' + listing + '\n\nFile number:',
                                         parent=root, minvalue=1, maxvalue=len(choices))
        if choice is None:
            root.destroy(); return
        path = choices[choice - 1]
    elif choices:
        path = choices[0]
    else:
        path = audio_path.with_suffix('.srt')
        if not messagebox.askyesno('Create SRT?', f'No SRT was found for {audio_path.name}.\nCreate {path.name}?', parent=root):
            root.destroy(); return
    source_hash = None
    newline = '\r\n'
    try:
        if path.exists():
            data = path.read_bytes()
            text = data.decode('utf-8-sig')
            newline = '\r\n' if b'\r\n' in data else '\n'
            cues = parse_srt(text)
            source_hash = hashlib.sha256(data).hexdigest()
        else:
            cues = []
    except (OSError, UnicodeError, ValueError) as exc:
        messagebox.showerror('Cannot open SRT', f'{exc}\n\nThe original file was not changed.', parent=root)
        root.destroy(); return
    session = TimingSession(cues, duration)
    dirty = False
    loading = False
    selected = None
    reference = []
    status = tk.StringVar(value='F6 marks a start; F7 optionally marks its end.')
    title = tk.StringVar()
    playback = tk.StringVar()
    active = tk.StringVar(value='Active cue: none')
    tk.Label(root, textvariable=title, anchor='w', justify='left').pack(fill='x', padx=10, pady=(8, 0))
    tk.Label(root, textvariable=playback, anchor='w').pack(fill='x', padx=10)
    tk.Label(root, textvariable=active, anchor='w').pack(fill='x', padx=10)
    tabs = ttk.Notebook(root); tabs.pack(fill='both', expand=True, padx=10, pady=5)
    editor = ttk.Frame(tabs); ref_tab = ttk.Frame(tabs)
    tabs.add(editor, text='SRT Editor'); tabs.add(ref_tab, text='Lyrics Reference')
    table_frame = ttk.Frame(editor); table_frame.pack(fill='both', expand=True)
    table = ttk.Treeview(table_frame, columns=('start', 'end', 'text'), show='headings', selectmode='browse', height=10)
    for col, label, width in [('start', 'Start', 130), ('end', 'End', 160), ('text', 'Lyric', 470)]:
        table.heading(col, text=label); table.column(col, width=width, stretch=col == 'text')
    scroll = ttk.Scrollbar(table_frame, orient='vertical', command=table.yview)
    table.configure(yscrollcommand=scroll.set); scroll.pack(side='right', fill='y'); table.pack(side='left', fill='both', expand=True)
    fields = ttk.Frame(editor); fields.pack(fill='both', pady=5)
    ttk.Label(fields, text='Start').grid(row=0, column=0, sticky='w')
    start_var = tk.StringVar(); end_var = tk.StringVar()
    ttk.Entry(fields, textvariable=start_var, width=17).grid(row=0, column=1, sticky='w', padx=4)
    ttk.Label(fields, text='End').grid(row=0, column=2, sticky='w')
    ttk.Entry(fields, textvariable=end_var, width=17).grid(row=0, column=3, sticky='w', padx=4)
    ttk.Label(fields, text='Text').grid(row=1, column=0, sticky='nw')
    text_box = tk.Text(fields, height=3, wrap='word', undo=True)
    text_box.grid(row=1, column=1, columnspan=3, sticky='nsew', padx=4, pady=3)
    fields.columnconfigure(3, weight=1)
    buttons = ttk.Frame(editor); buttons.pack(fill='x')
    ref_text = tk.Text(ref_tab, wrap='word', state='disabled')
    ref_scroll = ttk.Scrollbar(ref_tab, orient='vertical', command=ref_text.yview)
    ref_text.configure(yscrollcommand=ref_scroll.set); ref_scroll.pack(side='right', fill='y'); ref_text.pack(side='left', fill='both', expand=True)

    def set_title():
        title.set(f'Track: {audio_path.name}\nSRT: {path}' + ('  • Unsaved changes' if dirty else ''))
    def mark_dirty():
        nonlocal dirty
        dirty = True; set_title()
    def refresh(row=None):
        nonlocal loading, selected
        loading = True
        table.delete(*table.get_children())
        for i, cue in enumerate(cues):
            end = format_stamp(cue.end) if cue.end is not None else ''
            if cue.end_kind != 'explicit' and end: end += ' (' + cue.end_kind + ')'
            table.insert('', 'end', iid=str(i), values=(format_stamp(cue.start) if cue.start is not None else '', end, cue.text.replace('\n', ' / ')))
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
    def apply_fields():
        if selected is None or not 0 <= selected < len(cues): return
        cue = cues[selected]
        start = parse_stamp(start_var.get()) if start_var.get().strip() else None
        end = parse_stamp(end_var.get()) if end_var.get().strip() else None
        if start is not None and end is not None and end <= start:
            raise ValueError('End must be later than start.')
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
            destination = path
            if save_as:
                chosen = filedialog.asksaveasfilename(parent=root, initialdir=str(path.parent), initialfile=path.name,
                                                      defaultextension='.srt', filetypes=[('SRT subtitles', '*.srt')], confirmoverwrite=False)
                if not chosen: return False
                destination = Path(chosen)
            same = os.path.normcase(os.path.abspath(destination)) == os.path.normcase(os.path.abspath(path))
            exists = destination.exists()
            if exists and (not same or source_hash is None):
                if not messagebox.askyesno('Replace SRT?', f'Replace {destination}? A verified backup will be created.', parent=root): return False
            data = serialize_srt(cues, newline).encode('utf-8')
            source_hash = save_srt(destination, data, expected_hash=source_hash if same else None, overwrite=exists)
            path = destination; dirty = False; set_title(); status.set('Saved ' + str(path)); refresh(selected)
            if on_saved is not None:
                on_saved(path, data.decode('utf-8'))
            return True
        except (OSError, ValueError, RuntimeError) as exc:
            messagebox.showerror('Cannot save SRT', str(exc), parent=root); return False
    def close():
        if dirty:
            answer = messagebox.askyesnocancel('Unsaved SRT', 'Save changes before closing?', parent=root)
            if answer is None or (answer and not save()): return
        root.destroy()
    for label, command in [('Add cue', add), ('Delete cue', delete), ('Add reference lines', import_reference),
                           ('Save', save), ('Save As…', lambda: save(True))]:
        ttk.Button(buttons, text=label, command=command).pack(side='left', padx=3)
    ttk.Label(root, textvariable=status, anchor='w').pack(fill='x', padx=10, pady=6)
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
        playback.set('Playback: ' + (format_stamp(pos) if pos is not None else 'track ended or changed — timing disabled'))
        root.after(100, tick)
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
    set_title(); refresh(0 if cues else None); root.deiconify(); tick(); poll_reference(); root.mainloop()
