// The renderer host: one look of one pack, drawn from the engine's state into one stream. It knows no device and no
// app. ?token= (the engine's), w, h, fps (the stream, as whoever opened it asked), bg (room, green, clear; default plain).
import { loadLook } from './load.js';
import { run } from './loop.js';
import { Link } from './link.js';

const q = new URLSearchParams(location.search);
const w = +q.get('w') || 256, h = +q.get('h') || 256, fps = +q.get('fps') || 30;
const link = new Link(q.get('token') ?? '');
const pane = document.querySelector('#pane'), out = document.querySelector('#out');
// A small stream is drawn larger and shrunk into the frame, so a 64 x 64 panel gets a smoothed picture, not a jagged one.
const scale = Math.max(1, Math.min(8, Math.ceil(256 / Math.min(w, h)), Math.floor(2048 / Math.max(w, h))));   // never past 2048 on the long side
pane.style.width = w * scale + 'px'; pane.style.height = h * scale + 'px';
out.width = w; out.height = h;
// A host can show this same renderer directly, while still producing frames at
// the requested pixel size. The pane is laid out at the window's size (the renderers follow it), not a
// stream-sized pane stretched with a CSS transform, which shows a 512 px picture blurred to fill the window.
// The stream still composites down to w x h, so its dimensions never change.
if (q.get('preview') === '1') {
  const fit = () => {
    const k = Math.min(innerWidth / w, innerHeight / h), pw = Math.round(w * k), ph = Math.round(h * k);
    Object.assign(pane.style, { position: 'absolute', width: pw + 'px', height: ph + 'px',
      left: (innerWidth - pw) / 2 + 'px', top: (innerHeight - ph) / 2 + 'px' });
  };
  addEventListener('resize', fit); fit();
  // Shown in a window, she follows the pointer and has her framing bar (stage/tools.js).
  import('../stage/tools.js').then(tools => tools.mountTools(q.get('token') ?? '', { bar: q.get('bar') !== '0' }));
}
if (q.get('bg')) document.body.dataset.bg = q.get('bg');

const failed = error => link.status(String(error?.message ?? error?.reason?.message ?? error?.reason ?? error));
addEventListener('error', e => failed(e.error ?? e.message));
addEventListener('unhandledrejection', failed);

try {
  const { character, face, offers } = await loadLook(pane, await link.look());
  if (q.has('accent')) face.setAccent?.(q.get('accent'));
  await link.offers(offers);
  await link.status('');
  run({ character, face, pane, out, fps, link });
} catch (error) { failed(error); }
