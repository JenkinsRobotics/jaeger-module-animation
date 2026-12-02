// Adapted from JaegerAI Nexus Pill-Bot, 822a3437d4bb (Apache-2.0).
// Pack supplies appearance; this trusted adapter consumes the common presentation rig.
import {rgba} from './state.js';
import {waveLine} from '../kin/jp01.js';
export function paintWave(ctx, {theme, H, W, cy, shellH, kBase, frame, speakEnergy, t, state, secondary, accent}) {
    // 6. Live Dual-Layer Harmonic Translation Voice Wave underneath the Pill-Bot (responsive to any aspect ratio)
    if (theme.waveform) {
        const waveY = Math.min(H * 0.87, Math.max(H * 0.72, cy + shellH * 0.56));
        const waveW = Math.min(W * 0.74, 560 * kBase);
        const isThinking = frame.mode === 'thinking';
        const baseAmp = speakEnergy > 0.025 ? 0.14 + speakEnergy * 0.92 : isThinking ? 0.14 : 0.045;
        const vObj = { aa: frame.lipAA, ee: frame.lipEE, ih: frame.lipIH, oh: frame.lipOH, ou: frame.lipOU };
        const pts = waveLine(vObj, Math.max(frame.jaw || 0, baseAmp * 0.75), t, 76);
        ctx.save();
        ctx.lineCap = 'round';
        ctx.lineJoin = 'round';
        // Secondary harmonic wave (synthetic signal layer — offset phase, softer secondary accent)
        ctx.beginPath();
        for (let i = 0; i < pts.length; i++) {
            const u = i / (pts.length - 1);
            const env = Math.sin(Math.PI * u) ** 1.6;
            const synthY = Math.sin(u * Math.PI * 6 - t * 6.5) * 0.55 * env * baseAmp * 54 * kBase;
            const x = W * 0.5 + (u - 0.5) * waveW;
            const y = waveY + synthY;
            if (i === 0)
                ctx.moveTo(x, y);
            else
                ctx.lineTo(x, y);
        }
        ctx.strokeStyle = rgba(secondary, (state.isLight ? 0.34 : 0.42) * (0.45 + speakEnergy * 0.55));
        ctx.lineWidth = 4.2 * kBase;
        ctx.shadowColor = rgba(secondary, 0.45);
        ctx.shadowBlur = 12 * kBase;
        ctx.stroke();
        // Primary translated voice wave (soft outer glow + crisp core)
        const layers = [
            [10 * kBase, 18 * kBase, state.isLight ? 0.24 : 0.34],
            [3.8 * kBase, 7 * kBase, state.isLight ? 0.88 : 0.96],
        ];
        for (const [lineW, blur, alpha] of layers) {
            ctx.beginPath();
            for (let i = 0; i < pts.length; i++) {
                const [nx, ny] = pts[i];
                const x = W * 0.5 + nx * waveW * 0.85;
                const y = waveY + ny * 60 * kBase;
                if (i === 0)
                    ctx.moveTo(x, y);
                else
                    ctx.lineTo(x, y);
            }
            ctx.strokeStyle = rgba(accent, alpha * (speakEnergy > 0.025 || isThinking ? 1 : 0.5));
            ctx.lineWidth = lineW;
            ctx.shadowColor = rgba(accent, 0.75);
            ctx.shadowBlur = blur;
            ctx.stroke();
        }
        ctx.restore();
    }
}
