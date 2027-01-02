import {
  App,
  applyDocumentTheme,
  applyHostStyleVariables,
} from '@modelcontextprotocol/ext-apps';

const app = new App({ name: 'Typora Launcher', version: '1.0.0' }, {});

const state = {
  view: 'loading', // 'loading' | 'card' | 'panel'
  typoraPath: '',
  typoraExists: false,
  items: [],
  recent: [],
  quickFolders: [],
  browse: null,
  browseFilter: '',
  browseSort: 'newest',
  pathInput: '',
  showSettings: false,
  settingsPathInput: '',
  toast: null,
  busy: false,
};

let toastTimer = null;

function setToast(type, text) {
  state.toast = text ? { type, text } : null;
  if (toastTimer) clearTimeout(toastTimer);
  if (text) {
    toastTimer = setTimeout(() => {
      state.toast = null;
      render();
    }, 4500);
  }
  render();
}

function formatBytes(bytes) {
  if (!bytes || bytes <= 0) return '';
  const units = ['B', 'KB', 'MB', 'GB'];
  let n = bytes;
  let u = 0;
  while (n >= 1024 && u < units.length - 1) {
    n /= 1024;
    u++;
  }
  return `${n >= 10 || u === 0 ? Math.round(n) : n.toFixed(1)} ${units[u]}`;
}

function formatMeta(item) {
  const parts = [];
  if (item.ext) parts.push(item.ext);
  if (item.lineCount) parts.push(`${item.lineCount} lines`);
  if (item.wordCount) parts.push(`${item.wordCount} words`);
  if (item.sizeBytes) parts.push(formatBytes(item.sizeBytes));
  if (!item.exists) parts.push('Not found');
  return parts.join(' · ');
}

function el(tag, attrs = {}, children = []) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v === undefined || v === null || v === false) continue;
    if (k === 'class') node.className = v;
    else if (k === 'text') node.textContent = String(v);
    else if (k === 'html') node.innerHTML = String(v);
    else if (k.startsWith('on') && typeof v === 'function') {
      node.addEventListener(k.slice(2).toLowerCase(), v);
    } else {
      node.setAttribute(k, v === true ? '' : String(v));
    }
  }
  for (const child of Array.isArray(children) ? children : [children]) {
    if (child === null || child === undefined || child === false) continue;
    node.appendChild(typeof child === 'string' ? document.createTextNode(child) : child);
  }
  return node;
}

function iconExternal() {
  return `<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/></svg>`;
}

function iconFolder() {
  return `<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/></svg>`;
}

function iconDoc() {
  return `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/></svg>`;
}

function iconSettings() {
  return `<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9c.26.6.85 1 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>`;
}

async function callTool(name, args = {}) {
  state.busy = true;
  render();
  try {
    return await app.callServerTool({ name, arguments: args });
  } catch (err) {
    setToast('err', err instanceof Error ? err.message : String(err));
    return null;
  } finally {
    state.busy = false;
    render();
  }
}

async function launchPath(targetPath) {
  const res = await callTool('app_launch_typora', { path: targetPath });
  if (!res) return;
  const sc = res.structuredContent || {};
  if (sc.ok) {
    setToast('ok', sc.message || 'Opened in Typora.');
    if (state.view === 'panel') {
      await refreshPanelState(false);
    }
  } else {
    setToast('err', sc.error || 'Could not launch Typora.');
  }
}

async function revealPath(targetPath) {
  const res = await callTool('app_reveal_in_explorer', { path: targetPath });
  if (!res) return;
  const sc = res.structuredContent || {};
  if (sc.ok) {
    setToast('ok', sc.message || 'Revealed in Explorer.');
  } else {
    setToast('err', sc.error || 'Could not reveal in Explorer.');
  }
}

async function browseFolder(dir, sortBy = state.browseSort) {
  const res = await callTool('app_list_markdown', { directory: dir, sortBy });
  if (!res) return;
  const sc = res.structuredContent || {};
  if (sc.ok) {
    state.browse = sc;
    state.browseSort = sortBy;
    state.pathInput = sc.directory;
    render();
  } else {
    setToast('err', sc.error || 'Could not list folder.');
  }
}

async function refreshPanelState(showFeedback = false) {
  const res = await callTool('app_get_state', {});
  if (!res?.structuredContent) return;
  applyPayload(res.structuredContent, false);
  if (showFeedback) setToast('ok', 'Refreshed.');
}

async function saveTyporaPath() {
  const val = state.settingsPathInput.trim();
  if (!val) return;
  const res = await callTool('app_set_typora_path', { path: val });
  const sc = res?.structuredContent || {};
  if (sc.ok) {
    state.typoraPath = sc.typoraPath;
    state.typoraExists = true;
    state.showSettings = false;
    setToast('ok', 'Saved Typora executable path.');
  } else {
    setToast('err', sc.error || 'Invalid Typora path.');
  }
}

async function clearRecent() {
  const res = await callTool('app_clear_recent', {});
  if (res?.structuredContent?.ok) {
    state.recent = [];
    setToast('ok', 'Cleared recent Markdown files.');
  }
}

function applyPayload(sc, resetBrowse = true) {
  if (!sc || typeof sc !== 'object') return;
  if (sc.view) state.view = sc.view;
  if (sc.typoraPath !== undefined) {
    state.typoraPath = sc.typoraPath;
    state.settingsPathInput = sc.typoraPath;
  }
  if (sc.typoraExists !== undefined) state.typoraExists = Boolean(sc.typoraExists);
  if (Array.isArray(sc.items)) state.items = sc.items;
  if (Array.isArray(sc.recent)) state.recent = sc.recent;
  if (Array.isArray(sc.quickFolders)) state.quickFolders = sc.quickFolders;
  if (resetBrowse && sc.browse !== undefined) {
    state.browse = sc.browse;
    if (sc.browse?.directory) state.pathInput = sc.browse.directory;
  }
  if (sc.launchResult) {
    setToast(sc.launchResult.ok ? 'ok' : 'err', sc.launchResult.ok ? sc.launchResult.message : sc.launchResult.error);
  }
  render();
}

function renderBadge(item, small = false) {
  return el('div', { class: small ? 'doc-badge sm' : 'doc-badge' }, [
    small ? null : el('span', { html: iconDoc() }),
    el('span', { text: item.isDirectory ? 'DIR' : item.ext || 'MD' }),
  ]);
}

function renderCardView() {
  const wrap = el('div', { class: 'root inline-mode' });

  if (state.toast) {
    wrap.appendChild(el('div', { class: `toast ${state.toast.type}`, text: state.toast.text }));
  }

  for (const item of state.items) {
    const card = el('div', { class: 'card' });
    const row = el('div', { class: 'inline-item' });

    row.appendChild(renderBadge(item, false));

    const meta = el('div', { class: 'item-meta' });
    const nameRow = el('div', { class: 'item-name-row' }, [
      el('div', { class: 'item-name', text: item.name, title: item.path }),
      item.heading && item.heading.toLowerCase() !== item.name.replace(/\.[^.]+$/, '').toLowerCase()
        ? el('div', { class: 'item-heading', text: `— ${item.heading}`, title: item.heading })
        : null,
    ]);
    meta.appendChild(nameRow);
    meta.appendChild(el('div', { class: 'item-sub', text: formatMeta(item) }));
    if (item.snippet) {
      meta.appendChild(el('div', { class: 'item-snippet', text: item.snippet, title: item.snippet }));
    }
    meta.appendChild(el('div', { class: 'item-path', text: item.path, title: item.path }));

    const actions = el('div', { class: 'btn-row' });
    actions.appendChild(
      el(
        'button',
        {
          class: 'primary',
          disabled: !item.exists || !state.typoraExists || state.busy,
          onClick: () => launchPath(item.path),
        },
        [el('span', { html: iconExternal() }), item.isDirectory ? 'Open Folder in Typora' : 'Open in Typora'],
      ),
    );
    actions.appendChild(
      el(
        'button',
        {
          disabled: !item.exists || state.busy,
          onClick: () => revealPath(item.path),
          title: 'Show in Windows File Explorer',
        },
        [el('span', { html: iconFolder() }), 'Explorer'],
      ),
    );

    meta.appendChild(actions);
    row.appendChild(meta);
    card.appendChild(row);
    wrap.appendChild(card);
  }

  if (!state.typoraExists) {
    wrap.appendChild(
      el('div', {
        class: 'toast err',
        text: `Typora not found at ${state.typoraPath}. Open the Typora side panel to set its path.`,
      }),
    );
  }

  return wrap;
}

function renderPanelView() {
  const wrap = el('div', { class: 'root' });

  wrap.appendChild(
    el('div', { class: 'header' }, [
      el('div', { class: 'brand' }, [
        el('div', { class: 'brand-icon', html: iconDoc() }),
        el('div', { class: 'brand-title', text: 'Typora Launcher' }),
      ]),
      el('div', { class: 'header-actions' }, [
        el('span', {
          class: state.typoraExists ? 'status-dot' : 'status-dot missing',
          text: state.typoraExists ? 'Ready' : 'Not found',
          title: state.typoraPath,
        }),
        el(
          'button',
          {
            class: 'ghost sm',
            title: 'Configure Typora path',
            onClick: () => {
              state.showSettings = !state.showSettings;
              render();
            },
          },
          [el('span', { html: iconSettings() })],
        ),
      ]),
    ]),
  );

  if (state.toast) {
    wrap.appendChild(el('div', { class: `toast ${state.toast.type}`, text: state.toast.text }));
  }

  const openCard = el('div', { class: 'card' });
  const input = el('input', {
    type: 'text',
    placeholder: 'Paste a Markdown file or folder path (e.g. C:\\...\\README.md)',
    value: state.pathInput,
    onInput: (e) => {
      state.pathInput = e.target.value;
    },
    onKeydown: (e) => {
      if (e.key === 'Enter' && state.pathInput.trim()) {
        launchPath(state.pathInput.trim());
      }
    },
  });

  openCard.appendChild(
    el('div', { class: 'input-row' }, [
      input,
      el(
        'button',
        {
          class: 'primary',
          disabled: !state.typoraExists || state.busy,
          onClick: () => launchPath(state.pathInput.trim()),
        },
        [el('span', { html: iconExternal() }), 'Open'],
      ),
      el(
        'button',
        {
          disabled: state.busy,
          onClick: () => {
            if (state.pathInput.trim()) browseFolder(state.pathInput.trim());
          },
          title: 'Browse Markdown files in this folder',
        },
        [el('span', { html: iconFolder() }), 'Browse'],
      ),
    ]),
  );

  if (state.quickFolders.length > 0) {
    const pills = el('div', { class: 'pills' });
    for (const folder of state.quickFolders) {
      const isActive =
        state.browse?.directory &&
        state.browse.directory.toLowerCase() === folder.path.toLowerCase();
      pills.appendChild(
        el('button', {
          class: isActive ? 'pill active' : 'pill',
          text: folder.label,
          title: folder.path,
          onClick: () => browseFolder(folder.path),
        }),
      );
    }
    openCard.appendChild(pills);
  }

  if (state.showSettings || !state.typoraExists) {
    const sInput = el('input', {
      type: 'text',
      value: state.settingsPathInput,
      placeholder: 'Path to Typora.exe',
      onInput: (e) => {
        state.settingsPathInput = e.target.value;
      },
    });
    openCard.appendChild(
      el('div', { class: 'settings-box' }, [
        el('div', { class: 'section-title', text: 'Typora Executable Path' }),
        el('div', { class: 'input-row' }, [
          sInput,
          el('button', { class: 'primary sm', onClick: saveTyporaPath }, 'Save'),
        ]),
        el('div', { class: 'hint', text: `Current: ${state.typoraPath || '(none)'}` }),
      ]),
    );
  }
  wrap.appendChild(openCard);

  // Folder Browser
  if (state.browse) {
    const b = state.browse;
    const browserCard = el('div', { class: 'card' });

    browserCard.appendChild(
      el('div', { class: 'section-head' }, [
        el('div', {
          class: 'section-title',
          text: `Folder (${b.totalFiles} Markdown file${b.totalFiles === 1 ? '' : 's'})`,
        }),
        el('div', { class: 'header-actions' }, [
          b.parentDirectory
            ? el('button', { class: 'sm', onClick: () => browseFolder(b.parentDirectory) }, '↑ Up')
            : null,
          el(
            'button',
            {
              class: 'sm',
              onClick: () => browseFolder(b.directory, state.browseSort === 'newest' ? 'name' : 'newest'),
            },
            state.browseSort === 'newest' ? 'Sort: Newest' : 'Sort: Name',
          ),
          el(
            'button',
            {
              class: 'sm primary',
              disabled: !state.typoraExists || state.busy,
              onClick: () => launchPath(b.directory),
            },
            'Open Folder',
          ),
          el(
            'button',
            {
              class: 'ghost sm',
              onClick: () => {
                state.browse = null;
                render();
              },
            },
            '✕',
          ),
        ]),
      ]),
    );

    browserCard.appendChild(el('div', { class: 'item-path', text: b.directory, title: b.directory }));

    if (b.subfolders && b.subfolders.length > 0) {
      const subPills = el('div', { class: 'pills' });
      for (const sf of b.subfolders) {
        subPills.appendChild(
          el('button', {
            class: 'pill',
            text: `📁 ${sf.name}`,
            title: sf.path,
            onClick: () => browseFolder(sf.path),
          }),
        );
      }
      browserCard.appendChild(subPills);
    }

    if (b.files.length > 6) {
      browserCard.appendChild(
        el('input', {
          type: 'text',
          placeholder: 'Filter Markdown files...',
          value: state.browseFilter,
          onInput: (e) => {
            state.browseFilter = e.target.value;
            render();
          },
        }),
      );
    }

    const q = state.browseFilter.trim().toLowerCase();
    const visibleFiles = q
      ? b.files.filter(
          (f) =>
            f.name.toLowerCase().includes(q) ||
            (f.heading && f.heading.toLowerCase().includes(q)),
        )
      : b.files;

    if (visibleFiles.length === 0) {
      browserCard.appendChild(el('div', { class: 'empty', text: 'No matching Markdown files in this folder.' }));
    } else {
      const list = el('div', { class: 'list' });
      for (const file of visibleFiles) {
        list.appendChild(
          el('div', { class: 'list-row' }, [
            renderBadge(file, true),
            el('div', { class: 'item-meta' }, [
              el('div', { class: 'item-name', text: file.name, title: file.path }),
              el('div', { class: 'item-sub', text: formatMeta(file) }),
              file.heading ? el('div', { class: 'item-snippet', text: file.heading }) : null,
            ]),
            el('div', { class: 'row-actions' }, [
              el(
                'button',
                {
                  class: 'primary sm',
                  disabled: !state.typoraExists || state.busy,
                  onClick: () => launchPath(file.path),
                },
                'Open',
              ),
              el(
                'button',
                {
                  class: 'sm',
                  title: 'Reveal in Explorer',
                  onClick: () => revealPath(file.path),
                },
                [el('span', { html: iconFolder() })],
              ),
            ]),
          ]),
        );
      }
      browserCard.appendChild(list);
    }

    wrap.appendChild(browserCard);
  }

  // Recent Markdown files
  const recentCard = el('div', { class: 'card' });
  recentCard.appendChild(
    el('div', { class: 'section-head' }, [
      el('div', { class: 'section-title', text: 'Recent Markdown Files' }),
      el('div', { class: 'header-actions' }, [
        el('button', { class: 'ghost sm', onClick: () => refreshPanelState(true) }, 'Refresh'),
        state.recent.length > 0
          ? el('button', { class: 'ghost sm', onClick: clearRecent }, 'Clear')
          : null,
      ]),
    ]),
  );

  if (state.recent.length === 0) {
    recentCard.appendChild(
      el('div', {
        class: 'empty',
        text: 'No recent Markdown files yet. Pick a folder above, paste a path, or use /typora in chat.',
      }),
    );
  } else {
    const list = el('div', { class: 'list' });
    for (const item of state.recent) {
      list.appendChild(
        el('div', { class: 'list-row' }, [
          renderBadge(item, true),
          el('div', { class: 'item-meta' }, [
            el('div', { class: 'item-name', text: item.name, title: item.path }),
            el('div', { class: 'item-sub', text: formatMeta(item) }),
            el('div', { class: 'item-path', text: item.path, title: item.path }),
          ]),
          el('div', { class: 'row-actions' }, [
            el(
              'button',
              {
                class: 'primary sm',
                disabled: !item.exists || !state.typoraExists || state.busy,
                onClick: () => launchPath(item.path),
              },
              'Open',
            ),
            el(
              'button',
              {
                class: 'sm',
                disabled: !item.exists || state.busy,
                title: 'Reveal in Explorer',
                onClick: () => revealPath(item.path),
              },
              [el('span', { html: iconFolder() })],
            ),
          ]),
        ]),
      );
    }
    recentCard.appendChild(list);
  }
  wrap.appendChild(recentCard);

  return wrap;
}

function render() {
  const root = document.getElementById('app');
  if (!root) return;
  root.innerHTML = '';
  if (state.view === 'card') {
    root.appendChild(renderCardView());
  } else if (state.view === 'panel') {
    root.appendChild(renderPanelView());
  } else {
    root.appendChild(el('div', { class: 'root' }, [el('div', { class: 'empty', text: 'Loading Typora Launcher...' })]));
  }
}

app.ontoolinput = () => {
  if (state.view === 'loading') render();
};

app.ontoolresult = (result) => {
  if (result?.structuredContent) {
    applyPayload(result.structuredContent, true);
  }
};

app.onhostcontextchanged = (ctx) => {
  if (ctx?.theme) applyDocumentTheme(ctx.theme);
  if (ctx?.styles?.variables) applyHostStyleVariables(ctx.styles.variables);
};

async function init() {
  render();
  await app.connect();
  const ctx = app.getHostContext();
  if (ctx?.theme) applyDocumentTheme(ctx.theme);
  if (ctx?.styles?.variables) applyHostStyleVariables(ctx.styles.variables);

  if (state.view === 'loading') {
    setTimeout(async () => {
      if (state.view === 'loading') {
        await refreshPanelState(false);
      }
    }, 350);
  }
}

init().catch((err) => {
  state.view = 'panel';
  setToast('err', `Init failed: ${err instanceof Error ? err.message : String(err)}`);
});
