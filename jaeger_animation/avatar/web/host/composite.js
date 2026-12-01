import { ANCHOR } from './framing.js';

// A look is a stack of canvases (a room, the body, effects on top). The stream is one picture: the stack drawn back to
// front, in page order, into the output canvas at the stream's size, each with the colour filter its pack gave it.
// `zoom` is the framing (framing.js): the stack is drawn larger about a point a little above the middle.
export function composite(pane, out, background = '#000', zoom = 1) {
  const w = out.width * zoom, h = out.height * zoom, x = (out.width - w) * ANCHOR[0], y = (out.height - h) * ANCHOR[1];
  const g = out.getContext('2d', { willReadFrequently: true });
  g.filter = 'none'; g.fillStyle = background; g.fillRect(0, 0, out.width, out.height);
  for (const canvas of pane.querySelectorAll('canvas')) {
    if (!canvas.width || !canvas.height || getComputedStyle(canvas).display === 'none') continue;
    g.filter = canvas.style.filter || 'none';
    g.drawImage(canvas, x, y, w, h);
  }
  g.filter = 'none';
  return g.getImageData(0, 0, out.width, out.height).data;
}
