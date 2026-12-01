// The frame loop: state in, one drawn and composited frame out, at the stream's rate. A timer, not requestAnimationFrame:
// this page is usually not on screen, and a browser stops animation frames for a page nobody sees.
import { Rig } from '../rig.js';
import { apply } from './state.js';
import { act } from './acts.js';
import { composite } from './composite.js';
import { frame } from './framing.js';

const BACKGROUNDS = { green: '#00b140' };

export function run({ character, face, pane, out, fps, link }) {
  const rig = new Rig(), seen = {}, step = 1000 / fps;
  rig.energy = character.pack.profiles.find(p => p.id === character.profileId)?.dynamics ?? 1;
  const doAct = name => act(rig, face, character, name);
  let state = null, asking = false, last = performance.now(), due = last, failing = '';
  const ask = async () => { if (asking) return; asking = true; state = await link.state() ?? state; asking = false; };
  const tick = () => {
    const now = performance.now(), dt = Math.min(0.05, (now - last) / 1000); last = now;
    ask();
    try {
      if (state?.readers) {                      // with nobody reading, nothing is drawn
        apply(rig, state, seen, doAct, () => face.stop?.());
        rig.tick(dt);
        const zoom = frame(face, pane, state.view);   // how whoever is watching has chosen to see her
        const W = pane.clientWidth, H = pane.clientHeight;
        if (!face.gl) { const c = face.c; if (c.width !== W || c.height !== H) { c.width = W; c.height = H; } }
        face.draw(rig, W, H, dt);
        if (!link.busy) link.frame(out.width, out.height, composite(pane, out, BACKGROUNDS[document.body.dataset.bg], zoom));
        if (failing) { failing = ''; link.status(''); }
      }
    } catch (error) {                            // one bad frame is reported and the next is tried: the stream does not freeze
      if (failing !== String(error)) link.status(failing = String(error));
    } finally {
      due += step; if (due < performance.now()) due = performance.now();   // keeps the rate over time; after a stall it starts again from now
      setTimeout(tick, Math.max(0, due - performance.now()));
    }
  };
  tick();
  return rig;
}
