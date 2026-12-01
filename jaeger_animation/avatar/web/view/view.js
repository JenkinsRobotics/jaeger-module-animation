// A stream, shown: the plainest reader of a channel. It reads the same wire frames a robot's display driver does
// (8 bytes: width, height, frame number; then RGB rows) and paints them, pixel for pixel. ?token= is the body's.
import { frames } from './frames.js';
import { mountTools } from '../stage/tools.js';

const screen = document.querySelector('#screen'), note = document.querySelector('#note'), g = screen.getContext('2d');
const token = encodeURIComponent(new URLSearchParams(location.search).get('token') ?? '');
let shown = 0, since = performance.now();
mountTools(new URLSearchParams(location.search).get('token') ?? '');   // she follows the pointer; the bar sets her framing

for await (const { width, height, rgb } of frames(`/stream?token=${token}`)) {
  if (!width) continue;                              // no picture yet
  if (screen.width !== width || screen.height !== height) { screen.width = width; screen.height = height; screen.style.aspectRatio = `${width} / ${height}`; }
  const image = g.createImageData(width, height), px = image.data;
  for (let i = 0, o = 0; i < rgb.length; i += 3, o += 4) { px[o] = rgb[i]; px[o + 1] = rgb[i + 1]; px[o + 2] = rgb[i + 2]; px[o + 3] = 255; }
  g.putImageData(image, 0, 0);
  if (shown === 0) note.textContent = `${width} × ${height} · Live`;
  if (++shown % 30 === 0) { const now = performance.now(); note.textContent = `${width} × ${height} · ${Math.round(30000 / (now - since))} fps`; since = now; }
}
note.textContent = 'The stream ended.';
