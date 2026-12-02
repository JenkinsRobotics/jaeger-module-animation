// Adapted from JaegerAI Nexus Pill-Bot, 822a3437d4bb (Apache-2.0).
// Pack supplies appearance; this trusted adapter consumes the common presentation rig.
export const clamp = (v, lo = 0, hi = 1) => Math.max(lo, Math.min(hi, Number.isFinite(v) ? v : lo));
export const mix = (a, b, u) => a + (b - a) * u;
/**
 * Compute target Z-depth in simulated 3D perspective space:
 *  - Negative (-0.24..0): stepped comfortably back in the depth field (full body visible)
 *  - Zero (0.0): balanced general-use full-body presence
 *  - Positive (+0.28..+0.45): playful lean-in up close to the user's glass!
 */
export function computeTargetDepthZ(frame, framing = 'auto', pointerNear = false) {
    if (framing === 'full')
        return -0.12;
    if (framing === 'close')
        return 0.32;
    // Dynamic 'auto' living perspective: sweet-spot full-body presence (~68-72% stage height) with playful lean-ins
    const emotion = frame.emotion || 'neutral';
    const au2 = frame.affect?.au.au2OuterBrowUp ?? 0;
    let z = 0.0;
    // Playful lean-in toward the screen on joy, greeting eyebrow-flash, surprise, excitement, or cursor curiosity
    if (emotion === 'joy' || emotion === 'excited' || emotion === 'love' || emotion === 'laughing') {
        z += 0.24;
    }
    else if (emotion === 'surprised' || au2 > 0.28) {
        z += 0.20;
    }
    else if (frame.mode === 'thinking' || emotion === 'thinking' || frame.affect?.objective === 'deliberate') {
        z -= 0.14; // thoughtful slight step-back while contemplating
    }
    else if (emotion === 'sleepy') {
        z -= 0.12;
    }
    // Forward lean from spring Rig gestures or playful pointer proximity
    z += clamp(frame.lean || 0, -0.35, 0.45) * 0.36;
    if (pointerNear)
        z += 0.14;
    return clamp(z, -0.28, 0.36);
}
/** Smooth cubic ease-in-out fade envelope for temporary LED body HUD overlays. */
export function computeHudEnvelope(elapsedMs, durationMs = 5200) {
    const dur = Math.max(1200, Number.isFinite(durationMs) ? durationMs : 5200);
    if (!Number.isFinite(elapsedMs) || elapsedMs < 0 || elapsedMs >= dur) {
        return { active: false, alpha: 0, progress: elapsedMs >= dur ? 1 : 0 };
    }
    const fadeIn = Math.min(620, dur * 0.2);
    const fadeOut = Math.min(860, dur * 0.26);
    let alpha = 1;
    if (elapsedMs < fadeIn) {
        const u = elapsedMs / fadeIn;
        alpha = 1 - (1 - u) ** 3;
    }
    else if (elapsedMs > dur - fadeOut) {
        const u = (dur - elapsedMs) / fadeOut;
        alpha = 1 - (1 - u) ** 3;
    }
    return { active: true, alpha: clamp(alpha, 0, 1), progress: clamp(elapsedMs / dur, 0, 1) };
}
/** Build a live local digital clock HUD overlay payload from the host system clock. */
export function createLocalClockHud(id, durationMs = 5200, now = new Date()) {
    const hours24 = now.getHours();
    const h12 = hours24 % 12 || 12;
    const mins = String(now.getMinutes()).padStart(2, '0');
    const unit = hours24 >= 12 ? 'PM' : 'AM';
    const datePart = now.toLocaleDateString(undefined, { weekday: 'short', month: 'short', day: 'numeric' });
    const tzMatch = now.toLocaleTimeString(undefined, { timeZoneName: 'short' }).match(/([A-Z]{2,5})$/);
    const tz = tzMatch ? ` · ${tzMatch[1]}` : '';
    return {
        id,
        kind: 'clock',
        title: 'LOCAL TIME',
        value: `${h12}:${mins}`,
        unit,
        detail: `${datePart}${tz}`,
        startedAt: typeof performance !== 'undefined' ? performance.now() : Date.now(),
        durationMs,
    };
}
function parseRgb(val, fallback) {
    if (Array.isArray(val) && val.length >= 3 && val.every(x => typeof x === 'number' && Number.isFinite(x))) {
        return [clamp(val[0], 0, 255), clamp(val[1], 0, 255), clamp(val[2], 0, 255)];
    }
    return fallback;
}
export function rgba(c, a = 1) {
    return `rgba(${Math.round(c[0])},${Math.round(c[1])},${Math.round(c[2])},${clamp(a)})`;
}
/** Resolve built-in defaults merged with any user ~/.jaeger/look.json style overrides. */
export function resolvePillBotTheme(style) {
    const s = style || {};
    const rawMode = String(s.shell_mode ?? s.shellMode ?? 'auto').toLowerCase();
    const shellMode = rawMode === 'ceramic' || rawMode === 'pearl' || rawMode === 'obsidian' ? rawMode : 'auto';
    const rawFraming = String(s.framing ?? 'auto').toLowerCase();
    const framing = rawFraming === 'full' || rawFraming === 'close' ? rawFraming : 'auto';
    const accent = parseRgb(s.tint ?? s.accent_color ?? s.accentColor, [95, 224, 208]);
    const secondary = parseRgb(s.accent ?? s.secondary_accent, [129, 140, 248]);
    const shellColor = Array.isArray(s.shell_color ?? s.shellColor)
        ? parseRgb(s.shell_color ?? s.shellColor, [238, 246, 255])
        : undefined;
    const eyeColor = Array.isArray(s.eye_color ?? s.eyeColor)
        ? parseRgb(s.eye_color ?? s.eyeColor, [14, 22, 34])
        : undefined;
    return {
        shellMode,
        framing,
        shellColor,
        eyeColor,
        accentColor: accent,
        secondaryAccent: secondary,
        pixelDensity: clamp(Number(s.pixel_density ?? s.pixelDensity ?? 0.35), 0, 1),
        waveform: s.waveform !== false,
        glitchDegradation: s.glitch_degradation !== false && s.glitchDegradation !== false,
    };
}
/** Determine the cleanest minimalist expression archetype from live Rig + AffectEngine + speech state. */
export function classifyPillBotExpression(frame) {
    const affect = frame.affect;
    const valence = affect?.valence ?? frame.smile * 0.6;
    const au2 = affect?.au.au2OuterBrowUp ?? 0;
    const au5 = affect?.au.au5UpperLidUp ?? 0;
    const emotion = frame.emotion || 'neutral';
    const speechOpen = Math.max(frame.jaw || 0, frame.lipAA || 0, frame.lipOH || 0, frame.lipOU || 0, frame.lipEE || 0, frame.lipIH || 0);
    if (speechOpen > 0.14) {
        if (valence < -0.15 || emotion === 'sad' || emotion === 'angry')
            return 'talk_down';
        if ((frame.lipOH || 0) + (frame.lipOU || 0) > (frame.lipAA || 0) + (frame.lipEE || 0) + 0.12)
            return 'talk_block';
        return 'talk_smile';
    }
    if (emotion === 'surprised' || emotion === 'scared' || au2 > 0.34 || au5 > 0.42)
        return 'ping';
    if (emotion === 'joy' || emotion === 'laughing' || emotion === 'excited')
        return 'joy';
    if (emotion === 'sleepy')
        return 'bored';
    if (emotion === 'confused' || emotion === 'thinking' || affect?.objective === 'deliberate')
        return 'nonplussed';
    if (emotion === 'sad' || emotion === 'angry' || affect?.objective === 'empathize' || affect?.objective === 'co_regulate') {
        return 'empathy';
    }
    if (valence > 0.35 || emotion === 'love')
        return 'smile';
    if (valence > 0.08)
        return 'default_smile';
    return 'neutral';
}
/** Compute effective pixel block size (0 = smooth vector, 4..18 = subtle micro-LED -> chunky degraded pixels). */
export function computePixelGridStep(theme, frame, state) {
    const baseStep = theme.pixelDensity > 0.05 ? Math.round(mix(3, 14, theme.pixelDensity)) : 0;
    if (!theme.glitchDegradation) {
        return { stepPx: baseStep, glitchActive: false, glitchShift: 0 };
    }
    const thinking = frame.mode === 'thinking';
    const degraded = Boolean(state.degraded);
    const offline = Boolean(state.offline);
    // Subtle deterministic glitch-blink window: ~130 ms pulse every ~5.5 s when thinking/degraded, faster when offline.
    const period = offline ? 2.4 : degraded ? 4.2 : thinking ? 6.4 : 0;
    const phase = period > 0 ? state.t % period : 99;
    const glitchActive = period > 0 && phase < 0.15;
    const glitchShift = glitchActive ? Math.sin(state.t * 95) * (offline ? 14 : 8) : 0;
    let extra = 0;
    if (offline)
        extra = 10;
    else if (degraded)
        extra = 5;
    else if (glitchActive)
        extra = 6;
    return { stepPx: Math.min(20, baseStep + extra), glitchActive, glitchShift };
}
