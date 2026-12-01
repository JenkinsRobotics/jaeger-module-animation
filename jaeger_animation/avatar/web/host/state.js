// avatar-state/v1 (the engine's controller) onto the rig. The state is the truth at this moment: whatever it says now
// is applied, so ten changes between two frames leave the last one and nothing queues.
// `seen` is this page's memory of what it has already acted on: {session, reaction, act, stop, gaze}.

// Optional normalized vowel weights keep older jaw-only producers compatible.
export const mouth = state => state.speaking ? { open: state.jaw, wide: state.wide ?? 0, round: state.round ?? 0, teeth: state.teeth ?? 0, energy: state.jaw, pitch: 0, shut: state.shut ?? 0, tuck: state.tuck ?? 0, vowels: Object.values(state.vowels??{}).some(v=>v>0) ? state.vowels : undefined } : null;

export function apply(rig, state, seen, act, stop = () => {}) {
  if (state.session !== seen.session) Object.assign(seen, { session: state.session, reaction: state.reaction_seq ?? 0, act: state.act_seq ?? 0, stop: state.stop_seq ?? 0, gaze: '' });
  if (state.stop_seq && state.stop_seq !== seen.stop) { seen.stop = state.stop_seq; stop(); rig.stopMove(); rig.setEmotion('neutral'); rig.look(0, 0); }
  if (state.emotion !== rig.emotion) rig.setEmotion(state.emotion);
  if (state.reaction && state.reaction_seq !== seen.reaction) { seen.reaction = state.reaction_seq; act(state.reaction); }
  if (state.act && state.act_seq !== seen.act) { seen.act = state.act_seq; act(state.act); }
  const gaze = (state.gaze ?? [0, 0]).join();
  if (gaze !== seen.gaze) { seen.gaze = gaze; rig.look(...(state.gaze ?? [0, 0])); }
  rig.voice = mouth(state);
}
