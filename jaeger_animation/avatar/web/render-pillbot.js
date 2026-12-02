// Nexus Pill-Bot on the shared avatar rig and stream; no assistant or audio engine.
import {paintPillBot} from './pillbot/paint.js';
import {paintFace} from './pillbot/face.js';
import {paintHud} from './pillbot/hud.js';
import {clamp, rgba, resolvePillBotTheme, computeTargetDepthZ, classifyPillBotExpression,
  computePixelGridStep, computeHudEnvelope, createLocalClockHud} from './pillbot/state.js';

export class PillBot {
  constructor(canvas, rep) {
    this.c = canvas;
    this.ctx = canvas.getContext('2d');
    this.mode = rep.preset;
    this.fullLock = false;
    this.poses = [];
    this.accent = rep.defaults?.accent;
    this.loaded = fetch(rep.asset).then(async r => {
      if (!r.ok) throw Error('Cannot load Pill-Bot rig');
      this.asset = await r.json();
      if (this.asset.schema !== 'capsule-face-rig/v1') throw Error('Unsupported capsule rig');
      this.poses = Object.keys(this.asset.actions);
      this.stop();
    });
  }
  setAccent(value) {
    if (/^#[0-9a-f]{6}$/i.test(value || '')) this.accent = value;
  }
  stop() { this.overrides = {}; this.hud = null; this.depth = 0; }
  pose(name) {
    const action = this.asset?.actions[name];
    if (!action) return;
    if (action.kind === 'clock') this.hud = createLocalClockHud(1, action.duration_ms);
    else if (action.kind === 'style') Object.assign(this.overrides, action.style);
    else if (action.kind === 'reset') this.stop();
  }
  draw(rig, w, h, dt) {
    if (!this.asset) return;
    const frame = {...rig.out, emotion: rig.emotion, mode: rig.voice ? 'speaking' : rig.emotion === 'thinking' ? 'thinking' : 'idle'};
    const theme = resolvePillBotTheme({...this.asset.style, ...this.asset.variants[this.mode], ...this.overrides});
    theme.geometry = this.asset.geometry;
    if (/^#[0-9a-f]{6}$/i.test(this.accent || '')) {
      theme.accentColor = [1, 3, 5].map(i => parseInt(this.accent.slice(i, i + 2), 16));
      // At rest use the chosen accent exactly. Emotional tint still follows the common rig.
      if (rig.emotion === 'neutral') [frame.tintR, frame.tintG, frame.tintB] = theme.accentColor.map(n => n / 255);
    }
    const framing = this.fullLock ? 'full' : theme.framing;
    this.depth += (computeTargetDepthZ(frame, framing) - this.depth) * (1 - Math.exp(-Math.max(0, dt) * 5));
    const nowMs = performance.now();
    const state = {t: rig.t, nowMs, isLight: theme.shellMode === 'ceramic', hud: this.hud, depthZ: this.depth, framing};
    if (this.hud && !computeHudEnvelope(nowMs - this.hud.startedAt, this.hud.durationMs).active) this.hud = null;
    if (this.mode !== 'screen') return paintPillBot(this.ctx, frame, theme, state);

    // The same face painter, without its capsule or ambient stage, for physical screens.
    const ctx = this.ctx, k = Math.min(w, h) / 360, accent = theme.accentColor;
    const hudEnv = state.hud ? computeHudEnvelope(nowMs - state.hud.startedAt, state.hud.durationMs) : {alpha: 0};
    ctx.fillStyle = '#000'; ctx.fillRect(0, 0, w, h);
    paintFace(ctx, {k, faceCenterX: w / 2, faceCenterY: h * .44, faceVisibility: 1 - hudEnv.alpha * .88,
      ...computePixelGridStep(theme, frame, state), featureColor: rgba(theme.eyeColor ?? accent, 1),
      isObsidian: true, accent, expr: classifyPillBotExpression(frame), frame, au: frame.affect?.au,
      faceTurnX: clamp(frame.gazeX, -1, 1), faceTurnY: clamp(frame.gazeY, -1, 1), geometry: theme.geometry});
    ctx.save(); ctx.translate(w / 2, h / 2);
    paintHud(ctx, {state, hudEnv, isObsidian: true, accent, k: k * .7, shellW: w, shellH: h, t: rig.t});
    ctx.restore();
  }
}
