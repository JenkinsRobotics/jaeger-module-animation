// A look, from the pack data the engine hands over, to a renderer drawing in the pane.
import { charactersFromPacks } from '../pack-library.js';
import { controlsOf } from '../controls.js';
import { MOVES } from '../motion.js';

export async function loadLook(pane, pack) {
  const [character] = charactersFromPacks([pack]);
  if (!character) throw new Error(`${pack.id} has no look this page can draw`);
  const face = character.make(pane.querySelector('canvas'), pane.querySelector('.ov'));
  if (face.stage) face.stage.faceStyle = character.rep.defaults?.face;
  // A model that will not load is an error to report, not a blank stage to stream. VRM rejects; a KIN stage resolves false.
  if (face.loaded?.then && (await face.loaded) === false) throw new Error(face.stage?.loadError || 'The model did not load');
  const offers = controlsOf(character.rep, { led: character.led, moves: character.moves ? Object.keys(MOVES) : [], poses: face.poses ?? [] });
  return { character, face, offers };
}
