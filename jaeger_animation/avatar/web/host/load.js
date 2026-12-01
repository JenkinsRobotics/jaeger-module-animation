// A look, from the pack data the engine hands over, to a renderer drawing in the pane.
import { can } from './framing.js';
import { charactersFromPacks } from '../pack-library.js';
import { controlsOf } from '../controls.js';
import { MOVES } from '../motion.js';
import { FACES } from '../kin/jp01.js';
import { RENDERER, fromPack, styledFace } from '../kin/styles.js';

// A screen look: another character's face style, put on this screen body's display (as JaegerAvatar's app.js `wear` does).
function wear(face, look) {
  if (look.renderer !== RENDERER) throw new Error(`${look.name}'s screen look was made for ${look.renderer}; this renderer draws ${RENDERER}`);
  if (!face.stage) throw new Error('A screen look needs a body with a screen');
  FACES['look:' + look.id] ??= styledFace(fromPack(look.style, look.name));
  face.stage.faceStyle = 'look:' + look.id;
}

export async function loadLook(pane, pack) {
  const [character] = charactersFromPacks([pack]);
  if (!character) throw new Error(`${pack.id} has no look this page can draw`);
  const face = character.make(pane.querySelector('canvas'), pane.querySelector('.ov'));
  if (face.stage) face.stage.faceStyle = character.rep.defaults?.face;
  if (pack.wear) wear(face, pack.wear);
  // A model that will not load is an error to report, not a blank stage to stream. VRM rejects; a KIN stage resolves false.
  if (face.loaded?.then && (await face.loaded) === false) throw new Error(face.stage?.loadError || 'The model did not load');
  // A three.js stage starts its GPU renderer in the background; the look is ready when that has started (or said why not).
  for (let waited = 0; face.stage && !face.stage.gpuReady && !face.stage.loadError && waited < 15000; waited += 50) await new Promise(r => setTimeout(r, 50));
  if (face.stage?.loadError) throw new Error(face.stage.loadError);
  const renderer = face.stage?.api ?? face.api ?? (face.gl ? 'webgl' : 'canvas');   // what draws this look: webgpu, webgl, or a 2D canvas
  const offers = controlsOf(character.rep, { led: character.led, moves: character.moves ? Object.keys(MOVES) : [], poses: face.poses ?? [] });
  return { character, face, offers: { ...offers, renderer, view: can(face) } };
}
