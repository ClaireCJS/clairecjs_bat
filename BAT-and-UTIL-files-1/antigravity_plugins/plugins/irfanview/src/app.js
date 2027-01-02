import {
  App,
  applyDocumentTheme,
  applyHostStyleVariables,
} from '@modelcontextprotocol/ext-apps';

const app = new App({ name: 'IrfanView Launcher', version: '1.0.0' }, {});

const state = {
  view: 'loading', // 'loading' | 'card' | 'panel'
  irfanviewPath: '',
  irfanviewExists: false,
  items: [],
  recent: [],
  quickFolders: [],
  browse: null,
  browseFilter: '',
  browseSort: 'newest',
  pathInput: '',
  showSettings: false,
  settingsPathInput: '',
  toast: null, // { type: 'ok'|'err'|'info', text: string }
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
  if (item.width && item.height) parts.push(`${item.width} × ${item.height}`);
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

function iconGrid() {
  return `<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/></svg>`;
}

function iconFolder() {
  return `<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/></svg>`;
}

function iconImage() {
  return `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><polyline points="21 15 16 10 5 21"/></svg>`;
}

function iconSettings() {
  return `<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9c.26.6.85 1 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>`;
}

async function callTool(name, args = {}) {
  state.busy = true;
  render();
  try {
    const res = await app.callServerTool({ name, arguments: args });
    return res;
  } catch (err) {
    setToast('err', err instanceof Error ? err.message : String(err));
    return null;
  } finally {
    state.busy = false;
    render();
  }
}

async function launchPath(targetPath, mode = 'view') {
  const res = await callTool('app_launch_irfanview', { path: targetPath, mode });
  if (!res) return;
  const sc = res.structuredContent || {};
  if (sc.ok) {
    setToast('ok', sc.message || 'Opened in IrfanView.');
    if (state.view === 'panel') {
      await refreshPanelState(false);
    }
  } else {
    setToast('err', sc.error || 'Could not launch IrfanView.');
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
  const res = await callTool('app_list_images', { directory: dir, sortBy });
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

async function saveIrfanViewPath() {
  const val = state.settingsPathInput.trim();
  if (!val) return;
  const res = await callTool('app_set_irfanview_path', { path: val });
  const sc = res?.structuredContent || {};
  if (sc.ok) {
    state.irfanviewPath = sc.irfanviewPath;
    state.irfanviewExists = true;
    state.showSettings = false;
    setToast('ok', 'Saved IrfanView executable path.');
  } else {
    setToast('err', sc.error || 'Invalid IrfanView path.');
  }
}

async function clearRecent() {
  const res = await callTool('app_clear_recent', {});
  if (res?.structuredContent?.ok) {
    state.recent = [];
    setToast('ok', 'Cleared recent images.');
  }
}

function applyPayload(sc, resetBrowse = true) {
  if (!sc || typeof sc !== 'object') return;
  if (sc.view) state.view = sc.view;
  if (sc.irfanviewPath !== undefined) {
    state.irfanviewPath = sc.irfanviewPath;
    state.settingsPathInput = sc.irfanviewPath;
  }
  if (sc.irfanviewExists !== undefined) state.irfanviewExists = Boolean(sc.irfanviewExists);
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

function renderThumb(item, small = false) {
  const box = el('div', { class: small ? 'thumb-box sm' : 'thumb-box' });
  if (item.thumbnailDataUrl) {
    box.appendChild(el('img', { src: item.thumbnailDataUrl, alt: item.name || 'image' }));
  } else {
    box.appendChild(el('span', { class: 'ext-badge', text: item.ext || 'IMG' }));
  }
  return box;
}

function renderCardView() {
  const wrap = el('div', { class: 'root inline-mode' });

  if (state.toast) {
    wrap.appendChild(el('div', { class: `toast ${state.toast.type}`, text: state.toast.text }));
  }

  for (const item of state.items) {
    const card = el('div', { class: 'card' });
    const row = el('div', { class: 'inline-item' });

    row.appendChild(renderThumb(item, false));

    const meta = el('div', { class: 'item-meta' });
    meta.appendChild(el('div', { class: 'item-name', text: item.name, title: item.path }));
    meta.appendChild(el('div', { class: 'item-sub', text: formatMeta(item) }));
    meta.appendChild(el('div', { class: 'item-path', text: item.path, title: item.path }));

    const actions = el('div', { class: 'btn-row' });
    actions.appendChild(
      el(
        'button',
        {
          class: 'primary',
          disabled: !item.exists || !state.irfanviewExists || state.busy,
          onClick: () => launchPath(item.path, item.isDirectory ? 'thumbs' : 'view'),
        },
        [el('span', { html: iconExternal() }), item.isDirectory ? 'Open Folder in IrfanView' : 'Open in IrfanView'],
      ),
    );
    if (!item.isDirectory) {
      actions.appendChild(
        el(
          'button',
          {
            disabled: !item.exists || !state.irfanviewExists || state.busy,
            onClick: () => launchPath(item.path, 'thumbs'),
            title: 'Open folder thumbnails in IrfanView',
          },
          [el('span', { html: iconGrid() }), 'Thumbnails'],
        ),
      );
      actions.appendChild(
        el(
          'button',
          {
            disabled: !item.exists || !state.irfanviewExists || state.busy,
            onClick: () => launchPath(item.path, 'fullscreen'),
            title: 'Open in IrfanView fullscreen mode',
          },
          'Fullscreen',
        ),
      );
    }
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

  if (!state.irfanviewExists) {
    wrap.appendChild(
      el('div', {
        class: 'toast err',
        text: `IrfanView not found at ${state.irfanviewPath}. Open the IrfanView side panel to set its path.`,
      }),
    );
  }

  return wrap;
}

function renderPanelView() {
  const wrap = el('div', { class: 'root' });

  // Header
  const header = el('div', { class: 'header' }, [
    el('div', { class: 'brand' }, [
      el('div', { class: 'brand-icon', html: iconImage() }),
      el('div', { class: 'brand-title', text: 'IrfanView Launcher' }),
    ]),
    el('div', { class: 'header-actions' }, [
      el('span', {
        class: state.irfanviewExists ? 'status-dot' : 'status-dot missing',
        text: state.irfanviewExists ? 'Ready' : 'Not found',
        title: state.irfanviewPath,
      }),
      el(
        'button',
        {
          class: 'ghost sm',
          title: 'Configure IrfanView path',
          onClick: () => {
            state.showSettings = !state.showSettings;
            render();
          },
        },
        [el('span', { html: iconSettings() })],
      ),
    ]),
  ]);
  wrap.appendChild(header);

  if (state.toast) {
    wrap.appendChild(el('div', { class: `toast ${state.toast.type}`, text: state.toast.text }));
  }

  // Quick open + settings card
  const openCard = el('div', { class: 'card' });
  const input = el('input', {
    type: 'text',
    placeholder: 'Paste an image or folder path (e.g. C:\\Users\\...\\photo.png)',
    value: state.pathInput,
    onInput: (e) => {
      state.pathInput = e.target.value;
    },
    onKeydown: (e) => {
      if (e.key === 'Enter' && state.pathInput.trim()) {
        launchPath(state.pathInput.trim(), 'view');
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
          disabled: !state.irfanviewExists || state.busy,
          onClick: () => launchPath(state.pathInput.trim(), 'view'),
        },
        [el('span', { html: iconExternal() }), 'Open'],
      ),
      el(
        'button',
        {
          disabled: !state.irfanviewExists || state.busy,
          onClick: () => launchPath(state.pathInput.trim(), 'thumbs'),
          title: 'Open in IrfanView Thumbnails',
        },
        [el('span', { html: iconGrid() }), 'Thumbs'],
      ),
      el(
        'button',
        {
          disabled: state.busy,
          onClick: () => {
            if (state.pathInput.trim()) browseFolder(state.pathInput.trim());
          },
          title: 'Browse images in this folder',
        },
        [el('span', { html: iconFolder() }), 'Browse'],
      ),
    ]),
  );

  // Quick folders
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

  // Settings drawer
  if (state.showSettings || !state.irfanviewExists) {
    const sInput = el('input', {
      type: 'text',
      value: state.settingsPathInput,
      placeholder: 'Path to i_view64.exe or i_view32.exe',
      onInput: (e) => {
        state.settingsPathInput = e.target.value;
      },
    });
    openCard.appendChild(
      el('div', { class: 'settings-box' }, [
        el('div', { class: 'section-title', text: 'IrfanView Executable Path' }),
        el('div', { class: 'input-row' }, [
          sInput,
          el('button', { class: 'primary sm', onClick: saveIrfanViewPath }, 'Save'),
        ]),
        el('div', { class: 'hint', text: `Current: ${state.irfanviewPath || '(none)'}` }),
      ]),
    );
  }
  wrap.appendChild(openCard);

  // Folder Browser section
  if (state.browse) {
    const b = state.browse;
    const browserCard = el('div', { class: 'card' });

    browserCard.appendChild(
      el('div', { class: 'section-head' }, [
        el('div', {
          class: 'section-title',
          text: `Folder (${b.totalImages} image${b.totalImages === 1 ? '' : 's'})`,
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
              disabled: !state.irfanviewExists || state.busy,
              onClick: () => launchPath(b.directory, 'thumbs'),
            },
            [el('span', { html: iconGrid() }), 'All in Thumbs'],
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

    // Subfolders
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

    // Filter input
    if (b.images.length > 6) {
      browserCard.appendChild(
        el('input', {
          type: 'text',
          placeholder: 'Filter images by filename...',
          value: state.browseFilter,
          onInput: (e) => {
            state.browseFilter = e.target.value;
            render();
          },
        }),
      );
    }

    const q = state.browseFilter.trim().toLowerCase();
    const visibleImages = q
      ? b.images.filter((img) => img.name.toLowerCase().includes(q))
      : b.images;

    if (visibleImages.length === 0) {
      browserCard.appendChild(el('div', { class: 'empty', text: 'No matching images in this folder.' }));
    } else {
      const grid = el('div', { class: 'browse-grid' });
      for (const img of visibleImages) {
        const gcard = el('div', { class: 'grid-card' });
        const thumb = el('div', { class: 'grid-thumb' });
        if (img.thumbnailDataUrl) {
          thumb.appendChild(el('img', { src: img.thumbnailDataUrl, alt: img.name }));
        } else {
          thumb.appendChild(el('span', { class: 'ext-badge', text: img.ext }));
        }
        gcard.appendChild(thumb);
        gcard.appendChild(el('div', { class: 'item-name', text: img.name, title: img.path }));
        gcard.appendChild(el('div', { class: 'item-sub', text: formatMeta(img) }));
        gcard.appendChild(
          el('div', { class: 'grid-actions' }, [
            el(
              'button',
              {
                class: 'primary sm',
                disabled: !state.irfanviewExists || state.busy,
                onClick: () => launchPath(img.path, 'view'),
              },
              'Open',
            ),
            el(
              'button',
              {
                class: 'sm',
                title: 'Reveal in Explorer',
                onClick: () => revealPath(img.path),
              },
              [el('span', { html: iconFolder() })],
            ),
          ]),
        );
        grid.appendChild(gcard);
      }
      browserCard.appendChild(grid);
    }

    wrap.appendChild(browserCard);
  }

  // Recent Images section
  const recentCard = el('div', { class: 'card' });
  recentCard.appendChild(
    el('div', { class: 'section-head' }, [
      el('div', { class: 'section-title', text: 'Recent Images' }),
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
        text: 'No recent images yet. Click a quick folder above, paste a path, or use /irfanview in chat.',
      }),
    );
  } else {
    const list = el('div', { class: 'list' });
    for (const item of state.recent) {
      list.appendChild(
        el('div', { class: 'list-row' }, [
          renderThumb(item, true),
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
                disabled: !item.exists || !state.irfanviewExists || state.busy,
                onClick: () => launchPath(item.path, item.isDirectory ? 'thumbs' : 'view'),
              },
              'Open',
            ),
            el(
              'button',
              {
                class: 'sm',
                disabled: !item.exists || !state.irfanviewExists || state.busy,
                title: 'Open folder in IrfanView Thumbnails',
                onClick: () => launchPath(item.path, 'thumbs'),
              },
              [el('span', { html: iconGrid() })],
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
    root.appendChild(el('div', { class: 'root' }, [el('div', { class: 'empty', text: 'Loading IrfanView Launcher...' })]));
  }
}

// Register handlers BEFORE connect() so no host notification is missed.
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

  // Fallback if opened without an initial tool result yet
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
