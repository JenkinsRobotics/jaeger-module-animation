// One named action, on whatever this body can do with it: a pose on a posable skeleton, an eye reaction on a screen
// face, a full-body move, or the nearest small gesture. From JaegerAvatar app/web/app.js (act, ON_DISPLAY, SMALLER).
import { MOVES } from '../motion.js';
import { REACTIONS } from '../eyes.js';

const ON_DISPLAY = { spin: 'roll', dance: 'groove', hop: 'wake', celebrate: 'sparkle', clap: 'blink', bow: 'doze', point: 'sideeye' };
const SMALLER = { spin: 'tilt', dance: 'bounce', hop: 'bounce', celebrate: 'bounce', clap: 'nod', bow: 'nod', heart: 'tilt', point: 'nod', sideeye: 'tilt',
  sparkle: 'bounce', roll: 'tilt', peek: 'tilt', doze: 'nod', groove: 'bounce', wake: 'bounce', blink: 'nod' };

export function act(rig, face, character, name) {
  if (face.poses?.includes(name)) return face.pose(name);
  if (character.led && (REACTIONS[name] || ON_DISPLAY[name])) rig.react(REACTIONS[name] ? name : ON_DISPLAY[name]);
  else if (character.moves && MOVES[name]) rig.move(name);
  else rig.gesture(SMALLER[name] ?? name);
}
