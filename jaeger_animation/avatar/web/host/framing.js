// Framing: how the look is seen, as whoever is watching chose. Not the character's state (that is avatar-control/v1):
// the same performance, turned, shown full length, or closer.
//   view = { turn: radians (0 front, 1.5708 side, 3.14159 back), full: whole body, zoom: 1 .. 4 }
// A body that can turn has `turnTo`; one that can show its whole length has `fullLock`. Zoom works for every look.
export const can = face => ({ turn: typeof face.turnTo === 'number', full: 'fullLock' in face });

export const ANCHOR = [0.5, 0.42];        // what stays put when zooming: a little above the middle, where a face is

/** Apply the view to the renderer and the pane; returns the zoom, for the frame that goes to the stream. */
export function frame(face, pane, view) {
  if (!view) return 1;
  if (typeof face.turnTo === 'number' && Number.isFinite(view.turn)) face.turnTo = view.turn;
  if ('fullLock' in face) face.fullLock = !!view.full;
  const zoom = Math.min(4, Math.max(1, +view.zoom || 1));
  pane.style.setProperty('--zoom', zoom);   // the pane shown directly in a window is zoomed the same way as the stream
  return zoom;
}
