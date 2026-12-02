// Adapted from JaegerAI Nexus Pill-Bot, 822a3437d4bb (Apache-2.0).
// Pack supplies appearance; this trusted adapter consumes the common presentation rig.
import {clamp, mix, rgba, computeTargetDepthZ, classifyPillBotExpression, computePixelGridStep, computeHudEnvelope} from './state.js';
import {paintFace} from './face.js';
import {paintHud} from './hud.js';
import {paintWave} from './wave.js';
export function paintPillBot(ctx, frame, theme, state) {
    const W = ctx.canvas.width;
    const H = ctx.canvas.height;
    const aspect = H > 0 ? W / H : 1;
    const isWideStage = aspect > 1.35;
    const kBase = Math.min(W, H) / 1024;
    const t = state.t;
    // Simulated 3D perspective camera depth (spring-smoothed in Stage.tsx, or instant target fallback)
    const framingMode = state.framing ?? theme.framing ?? 'auto';
    const depthZ = clamp(state.depthZ !== undefined ? state.depthZ : computeTargetDepthZ(frame, framingMode, Boolean(state.pointerNear)), -0.35, 0.48);
    // Perspective projection scale: commanding sweet-spot presence (~68-72% stage height) at z=0, playfully close at z=+0.3
    const basePresence = isWideStage ? 1.14 : 1.02;
    const perspScale = basePresence / (1 - depthZ * 0.56);
    const k = kBase * perspScale;
    // 1. Resolve dark/light shell palette dynamically on every frame (instant Light/Dark mode auto-switching!)
    //    Light mode -> sculpted cool-white frosted ceramic; Dark mode -> smoked obsidian/slate with luminous rim glow.
    const effectiveShell = theme.shellMode === 'auto' ? (state.isLight ? 'ceramic' : 'obsidian') : theme.shellMode;
    const isObsidian = effectiveShell === 'obsidian';
    // Blend character accent with live PAD tint from AffectEngine/Rig
    const rigRgb = [
        clamp(frame.tintR ?? 0.37) * 255,
        clamp(frame.tintG ?? 0.88) * 255,
        clamp(frame.tintB ?? 0.82) * 255,
    ];
    const accent = [
        mix(theme.accentColor[0], rigRgb[0], 0.32),
        mix(theme.accentColor[1], rigRgb[1], 0.32),
        mix(theme.accentColor[2], rigRgb[2], 0.32),
    ];
    const secondary = theme.secondaryAccent;
    const arousal = frame.affect?.arousal ?? 0.28;
    const valence = frame.affect?.valence ?? 0.14;
    const au = frame.affect?.au;
    // 2. Ambient PAD-Affect 3D Depth Field (replaces flat #000 black)
    ctx.clearRect(0, 0, W, H);
    const maxDim = Math.max(W, H);
    const bg = ctx.createRadialGradient(W * 0.5, H * 0.44, maxDim * 0.04, W * 0.5, H * 0.5, maxDim * 0.72);
    if (state.isLight) {
        bg.addColorStop(0, `rgba(${Math.round(mix(244, accent[0], 0.14))},${Math.round(mix(248, accent[1], 0.14))},${Math.round(mix(254, accent[2], 0.14))},1)`);
        bg.addColorStop(0.55, '#e8eef6');
        bg.addColorStop(1, '#dce4ef');
    }
    else {
        bg.addColorStop(0, rgba(accent, 0.14 + arousal * 0.08 + Math.max(0, depthZ) * 0.08));
        bg.addColorStop(0.45, '#0b121e');
        bg.addColorStop(1, '#05080f');
    }
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, W, H);
    // Subtle 3D perspective studio floor glow so you feel Pill-Bot stepping back & forth in real space
    const floorY = H * (isWideStage ? 0.84 : 0.76);
    const floorGlow = ctx.createRadialGradient(W * 0.5, floorY, maxDim * 0.02, W * 0.5, floorY, maxDim * 0.42);
    floorGlow.addColorStop(0, rgba(accent, state.isLight ? 0.09 : 0.11));
    floorGlow.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = floorGlow;
    ctx.fillRect(0, floorY - maxDim * 0.25, W, maxDim * 0.5);
    // Subtle breathing ambient halo behind the capsule (scales with depth proximity)
    const speakEnergy = clamp(Math.max(frame.jaw || 0, (frame.energy || 0) * 1.15));
    const haloR = (310 + (frame.breath || 0) * 10 + speakEnergy * 24) * k;
    const haloY = H * (isWideStage ? 0.45 : 0.44);
    const halo = ctx.createRadialGradient(W * 0.5, haloY, haloR * 0.18, W * 0.5, haloY, haloR * 1.24);
    halo.addColorStop(0, rgba(accent, (state.isLight ? 0.16 : 0.24) + speakEnergy * 0.14 + Math.max(0, depthZ) * 0.12));
    halo.addColorStop(0.6, rgba(secondary, state.isLight ? 0.06 : 0.08));
    halo.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = halo;
    ctx.fillRect(0, 0, W, H);
    // 3. Capsule / Pill-Bot 2.5D Transform (breathing, nod, openness head tilt, parallax & playful Z-depth glide)
    const yaw = clamp(frame.yaw || 0, -0.7, 0.7);
    const pitch = clamp(frame.pitch || 0, -0.55, 0.55);
    const hoverY = (frame.breath || 0) * 10 * k;
    const headDx = yaw * 26 * k;
    const depthOffsetY = depthZ * (isWideStage ? 64 : 44) * kBase; // playful lean-in peeks up close to the glass
    const headDy = (-pitch * 18 - (frame.lift || 0) * 12 + (frame.crouch || 0) * 14) * k + hoverY + depthOffsetY;
    const headRoll = clamp(frame.roll || 0, -0.45, 0.45) * 0.24;
    const cx = W * 0.5 + headDx;
    const cy = H * (isWideStage ? 0.45 : 0.43) + headDy;
    const shellW = theme.geometry.shell_width * k;
    const shellH = theme.geometry.shell_height * k; // slightly taller sculpted capsule body so stepping back reveals more of its silhouette
    const shellR = shellW * 0.5;
    // Soft studio ground shadow underneath the floating capsule (shrinks when stepping back, softens when leaning close)
    ctx.save();
    const shadowY = Math.min(H * 0.92, cy + shellH * 0.56);
    const shadowScale = clamp(1 - depthZ * 0.35, 0.6, 1.25);
    const shadowAlpha = clamp((state.isLight ? 0.18 : 0.50) * (1 - Math.max(0, depthZ) * 0.55), 0.06, 0.52);
    const shadowX = cx - yaw * 14 * k;
    const shadowGrad = ctx.createRadialGradient(shadowX, shadowY, 10 * k, shadowX, shadowY, shellW * 0.54 * shadowScale);
    shadowGrad.addColorStop(0, state.isLight ? `rgba(30,45,68,${shadowAlpha})` : `rgba(0,0,0,${shadowAlpha})`);
    shadowGrad.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = shadowGrad;
    ctx.beginPath();
    ctx.ellipse(shadowX, shadowY, shellW * 0.52 * shadowScale, 30 * k * shadowScale, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
    // 4. Sculpted 3D Capsule Shell
    ctx.save();
    ctx.translate(cx, cy);
    ctx.rotate(headRoll);
    const drawShellPath = (inset = 0) => {
        const w = shellW - inset * 2;
        const h = shellH - inset * 2;
        const r = Math.min(w * 0.5, shellR - inset);
        ctx.beginPath();
        ctx.roundRect(-w / 2, -h / 2, w, h, [r, r, r * 0.88, r * 0.88]);
    };
    // Outer rim glow (subtle luminous edge in dark mode, clean ceramic definition in light mode)
    ctx.save();
    drawShellPath(0);
    ctx.shadowColor = rgba(accent, state.isLight ? 0.22 : 0.46 + speakEnergy * 0.24);
    ctx.shadowBlur = (state.isLight ? 24 : 38 + speakEnergy * 18) * k;
    // Spherical 3D shading gradient (light source slightly upper-left, matching Reference Images 2 & 3)
    const shellGrad = ctx.createRadialGradient(-shellW * 0.16, -shellH * 0.24, shellW * 0.06, 0, shellH * 0.06, shellH * 0.78);
    if (isObsidian) {
        const base = theme.shellColor ?? [32, 42, 58];
        shellGrad.addColorStop(0, rgba([mix(base[0], 110, 0.45), mix(base[1], 130, 0.45), mix(base[2], 155, 0.45)], 0.98));
        shellGrad.addColorStop(0.55, rgba(base, 0.98));
        shellGrad.addColorStop(1, 'rgba(10,14,22,1)');
    }
    else if (effectiveShell === 'ceramic') {
        const base = theme.shellColor ?? [246, 250, 255];
        shellGrad.addColorStop(0, '#ffffff');
        shellGrad.addColorStop(0.52, rgba(base, 1));
        shellGrad.addColorStop(0.84, '#cdd9e6');
        shellGrad.addColorStop(1, '#aebfcc');
    }
    else {
        // Luminous frosted pearl-glass shell (pops beautifully on dark mode!)
        const base = theme.shellColor ?? [234, 245, 255];
        shellGrad.addColorStop(0, '#f8fcff');
        shellGrad.addColorStop(0.45, rgba(base, 0.98));
        shellGrad.addColorStop(0.8, `rgba(${Math.round(mix(165, accent[0], 0.22))},${Math.round(mix(192, accent[1], 0.22))},${Math.round(mix(218, accent[2], 0.22))},0.97)`);
        shellGrad.addColorStop(1, `rgba(${Math.round(mix(96, accent[0], 0.25))},${Math.round(mix(124, accent[1], 0.25))},${Math.round(mix(154, accent[2], 0.25))},0.98)`);
    }
    ctx.fillStyle = shellGrad;
    ctx.fill();
    ctx.restore();
    // Clip interior features strictly inside the capsule shell
    ctx.save();
    drawShellPath(6 * k);
    ctx.clip();
    // Subtle frosted inner ambient reflection along lower rim & side edges
    const rimGrad = ctx.createLinearGradient(0, -shellH * 0.5, 0, shellH * 0.5);
    rimGrad.addColorStop(0, isObsidian ? 'rgba(255,255,255,0.10)' : 'rgba(255,255,255,0.42)');
    rimGrad.addColorStop(0.35, 'rgba(255,255,255,0)');
    rimGrad.addColorStop(0.85, rgba(accent, isObsidian ? 0.14 : 0.12));
    rimGrad.addColorStop(1, rgba(accent, isObsidian ? 0.26 : 0.22));
    ctx.fillStyle = rimGrad;
    ctx.fillRect(-shellW / 2, -shellH / 2, shellW, shellH);
    // Subtle curved top glass highlight crescent (glides across the 3D dome with yaw/pitch & brightens when leaning close)
    ctx.save();
    const specAlpha = (isObsidian ? 0.08 : 0.52) + Math.max(0, depthZ) * (isObsidian ? 0.06 : 0.12);
    ctx.fillStyle = `rgba(255,255,255,${clamp(specAlpha, 0.04, 0.72)})`;
    ctx.beginPath();
    ctx.ellipse(-shellW * 0.14 - yaw * 28 * k, -shellH * 0.34 + pitch * 14 * k, shellW * 0.24, shellH * 0.062, -0.22 + yaw * 0.18, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
    // Subtle fine holographic scan-grid inside the face display area (adds tactile depth like Image 3)
    if (theme.pixelDensity > 0.1) {
        ctx.save();
        ctx.strokeStyle = isObsidian ? rgba(accent, 0.05) : 'rgba(20,40,68,0.035)';
        ctx.lineWidth = 1;
        const grid = Math.max(8, Math.round(14 * k));
        ctx.beginPath();
        for (let x = -shellW / 2; x <= shellW / 2; x += grid) {
            ctx.moveTo(x, -shellH / 2);
            ctx.lineTo(x, shellH / 2);
        }
        for (let y = -shellH / 2; y <= shellH / 2; y += grid) {
            ctx.moveTo(-shellW / 2, y);
            ctx.lineTo(shellW / 2, y);
        }
        ctx.stroke();
        ctx.restore();
    }
    // 5. Minimalist Expressive Face (Eyes + Mouth) with Optional Pixel Quantization & Glitch-Blinks
    const expr = classifyPillBotExpression(frame);
    const { stepPx, glitchActive, glitchShift } = computePixelGridStep(theme, frame, state);
    const featureColor = isObsidian
        ? rgba(theme.eyeColor ?? accent, 0.96)
        : rgba(theme.eyeColor ?? [14, 22, 34], 0.94);
    // 2.5D cylindrical face shift: combines gaze + head yaw/pitch so features wrap naturally around the curved shell
    const faceTurnX = clamp((frame.gazeX || 0) * 0.65 + yaw * 0.65, -1, 1);
    const faceTurnY = clamp(-(frame.gazeY || 0) * 0.65 - pitch * 0.55, -1, 1);
    const gazeX = faceTurnX * 38 * k;
    const gazeY = faceTurnY * 24 * k;
    const faceCenterX = gazeX;
    const faceCenterY = -36 * k + gazeY;
    const hudNow = state.nowMs ?? (typeof performance !== 'undefined' ? performance.now() : t * 1000);
    const hudEnv = state.hud ? computeHudEnvelope(hudNow - state.hud.startedAt, state.hud.durationMs) : { active: false, alpha: 0, progress: 0 };
    const faceVisibility = hudEnv.active ? clamp(1 - hudEnv.alpha * 0.88, 0.12, 1) : 1;
    paintFace(ctx, {k, faceCenterX, faceCenterY, stepPx, faceVisibility, featureColor, isObsidian, accent, expr, frame, au, glitchActive, glitchShift, faceTurnX, faceTurnY, geometry: theme.geometry});

    paintHud(ctx, {state, hudEnv, isObsidian, accent, k, shellW, shellH, t});

    // Minimal subtle micro-badge mark near lower capsule chin (tasteful Jenkins/Jaeger pulse dot)
    ctx.save();
    const pulseA = 0.28 + 0.25 * (0.5 + 0.5 * Math.sin(t * (frame.mode === 'thinking' ? 4.2 : 1.6))) + speakEnergy * 0.35 + hudEnv.alpha * 0.3;
    ctx.fillStyle = rgba(accent, pulseA);
    ctx.shadowColor = rgba(accent, 0.7);
    ctx.shadowBlur = 10 * k;
    ctx.beginPath();
    ctx.arc(0, shellH * 0.34, 5.5 * k, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
    ctx.restore(); // end shell clip
    // Crisp outer glass rim stroke
    ctx.save();
    drawShellPath(1 * k);
    ctx.strokeStyle = isObsidian
        ? rgba(accent, 0.52 + speakEnergy * 0.28 + hudEnv.alpha * 0.32)
        : state.isLight
            ? rgba(hudEnv.active ? [56, 130, 224] : [130, 152, 178], 0.42 + hudEnv.alpha * 0.34)
            : rgba(accent, 0.45 + speakEnergy * 0.3 + hudEnv.alpha * 0.32);
    ctx.lineWidth = (3.2 + hudEnv.alpha * 1.4) * k;
    ctx.stroke();
    ctx.restore();
    ctx.restore(); // end shell transform
    paintWave(ctx, {theme, H, W, cy, shellH, kBase, frame, speakEnergy, t, state, secondary, accent});
    return accent;
}
