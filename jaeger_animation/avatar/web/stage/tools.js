// What a person watching the avatar can do from her window: she follows the pointer with her eyes, and a small bar
// sets the framing (turn, whole body, closer). Used by the stream viewer and by the renderer page when it is shown
// directly. Both only tell the engine (POST /pointer, POST /view): the look itself is drawn where it always is.
const SENT_EVERY_MS = 80;
const TURNS = [[0, 'F', 'Front'], [0.65, '¾', 'Three-quarter'], [1.5708, 'S', 'Side'], [3.14159, 'B', 'Back']];

export function mountTools(token, { bar: shown = true } = {}) {   // shown false: the app around the page has framing buttons of its own
  const at = (path, more = '') => `${path}?token=${encodeURIComponent(token)}${more}`;
  const post = (path, body) => fetch(at(path), { method: 'POST', body: JSON.stringify(body) }).catch(() => undefined);
  document.head.append(Object.assign(document.createElement('link'), { rel: 'stylesheet', href: new URL('./tools.css', import.meta.url).href }));

  // Her eyes follow the pointer while it moves over the window, and return to rest when it leaves.
  let last = 0, waiting = null;
  const point = (x, y) => { last = performance.now(); post('/pointer', { x, y }); };
  addEventListener('pointermove', e => {
    const x = e.clientX / innerWidth * 2 - 1, y = -(e.clientY / innerHeight * 2 - 1);   // up is positive, as the rig looks
    clearTimeout(waiting);
    const due = SENT_EVERY_MS - (performance.now() - last);
    if (due <= 0) point(x, y); else waiting = setTimeout(() => point(x, y), due);
  });
  document.documentElement.addEventListener('pointerleave', () => { clearTimeout(waiting); point(0, 0); });

  // The framing bar. Its buttons are what this look can do; a look that cannot turn has no turn buttons.
  const bar = Object.assign(document.createElement('div'), { className: 'stage-tools', role: 'group', ariaLabel: 'Framing' });
  if (shown) document.body.append(bar);
  let view = null;
  const button = (label, title, pressed, onclick) => Object.assign(document.createElement('button'), { type: 'button', textContent: label, title, ariaLabel: title, ariaPressed: String(pressed), onclick });
  const set = change => { view = { ...view, ...change }; draw(); post('/view', change); };
  const draw = () => {
    if (!view) return bar.replaceChildren();
    const can = view.can ?? {};
    bar.replaceChildren(
      ...(can.turn ? TURNS.map(([turn, label, title]) => button(label, title + ' view', Math.abs(view.turn - turn) < 0.01, () => set({ turn }))) : []),
      ...(can.full ? [button('Full', 'Whole body', view.full, () => set({ full: !view.full }))] : []),
      button('−', 'Further away', false, () => set({ zoom: Math.max(1, +(view.zoom - 0.25).toFixed(2)) })),
      button('+', 'Closer', false, () => set({ zoom: Math.min(4, +(view.zoom + 0.25).toFixed(2)) })));
  };
  const ask = async () => {
    try {
      const state = await (await fetch(at('/state'), { cache: 'no-store' })).json();
      if (JSON.stringify(state.view ?? null) !== JSON.stringify(view)) { view = state.view ?? null; draw(); }
    } catch { /* the engine has gone; the page says so elsewhere */ }
  };
  ask(); setInterval(ask, 1500);
}
