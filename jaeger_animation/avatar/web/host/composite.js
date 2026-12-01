// A look is a stack of canvases (a room, the body, effects on top). The stream is one picture: the stack drawn back to
// front, in page order, into the output canvas at the stream's size, each with the colour filter its pack gave it.
export function composite(pane, out, background = '#000') {
  const g = out.getContext('2d', { willReadFrequently: true });
  g.filter = 'none'; g.fillStyle = background; g.fillRect(0, 0, out.width, out.height);
  for (const canvas of pane.querySelectorAll('canvas')) {
    if (!canvas.width || !canvas.height || getComputedStyle(canvas).display === 'none') continue;
    g.filter = canvas.style.filter || 'none';
    g.drawImage(canvas, 0, 0, out.width, out.height);
  }
  g.filter = 'none';
  return g.getImageData(0, 0, out.width, out.height).data;
}
