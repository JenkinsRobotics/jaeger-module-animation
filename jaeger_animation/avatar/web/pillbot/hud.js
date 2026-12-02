// Adapted from JaegerAI Nexus Pill-Bot, 822a3437d4bb (Apache-2.0).
// Pack supplies appearance; this trusted adapter consumes the common presentation rig.
import {rgba} from './state.js';
export function paintHud(ctx, {state, hudEnv, isObsidian, accent, k, shellW, shellH, t}) {
    // 5b. Extensible Pill-Bot LED Body HUD Overlay (clock, status, metric, timer, checkpoint)
    if (state.hud && hudEnv.active && hudEnv.alpha > 0.005) {
        const hud = state.hud;
        const a = hudEnv.alpha;
        const hudCol = hud.accent ?? (isObsidian ? accent : state.isLight ? [22, 48, 84] : accent);
        const ledInk = isObsidian ? [232, 250, 255] : state.isLight ? [15, 29, 48] : [18, 36, 56];
        const glowCol = isObsidian ? hudCol : state.isLight ? [45, 118, 210] : hudCol;
        ctx.save();
        ctx.globalAlpha = a;
        // Subtle frosted LED display wash & micro-scanlines inside the curved capsule shell
        const wash = ctx.createRadialGradient(0, -14 * k, 12 * k, 0, -14 * k, shellW * 0.58);
        wash.addColorStop(0, rgba(glowCol, isObsidian ? 0.22 : 0.14));
        wash.addColorStop(1, rgba(glowCol, 0));
        ctx.fillStyle = wash;
        ctx.fillRect(-shellW * 0.52, -shellH * 0.52, shellW * 1.04, shellH * 1.04);
        // Delicate LED dot-matrix scanlines across the active display zone
        ctx.fillStyle = rgba(glowCol, isObsidian ? 0.09 : 0.06);
        for (let sy = -shellH * 0.24; sy <= shellH * 0.22; sy += 9 * k) {
            ctx.fillRect(-shellW * 0.44, sy, shellW * 0.88, 1.5 * k);
        }
        const slideY = (1 - a) * 14 * k;
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        // Top eyebrow label (e.g. "LOCAL TIME", "CHECKPOINT", "STATUS")
        if (hud.title) {
            ctx.font = `700 ${Math.round(18 * k)}px ui-monospace, SFMono-Regular, Menlo, monospace`;
            ctx.fillStyle = rgba(glowCol, isObsidian ? 0.92 : 0.86);
            ctx.shadowColor = rgba(glowCol, 0.55);
            ctx.shadowBlur = 10 * k;
            ctx.fillText(hud.title.toUpperCase(), 0, -76 * k + slideY);
        }
        // Primary LED readout (auto-sized for crispness; gently pulsing colon on clock)
        const rawVal = hud.value || '';
        const displayVal = hud.kind === 'clock' && Math.floor(t * 2) % 2 === 1
            ? rawVal.replace(':', ' ')
            : rawVal;
        const baseFontPx = rawVal.length <= 5 ? 88 : rawVal.length <= 8 ? 64 : rawVal.length <= 13 ? 46 : 34;
        const unitPx = Math.round(baseFontPx * 0.34);
        ctx.shadowColor = rgba(glowCol, isObsidian ? 0.85 : 0.42);
        ctx.shadowBlur = (isObsidian ? 22 : 12) * k;
        ctx.fillStyle = rgba(ledInk, 0.98);
        ctx.font = `700 ${Math.round(baseFontPx * k)}px ui-monospace, SFMono-Regular, Menlo, monospace`;
        if (hud.unit) {
            const valMetrics = ctx.measureText(rawVal);
            ctx.font = `700 ${Math.round(unitPx * k)}px ui-monospace, SFMono-Regular, Menlo, monospace`;
            const unitMetrics = ctx.measureText(hud.unit);
            const gap = 8 * k;
            const totalW = valMetrics.width + gap + unitMetrics.width;
            const valX = -totalW / 2 + valMetrics.width / 2;
            const unitX = totalW / 2 - unitMetrics.width / 2;
            ctx.font = `700 ${Math.round(baseFontPx * k)}px ui-monospace, SFMono-Regular, Menlo, monospace`;
            ctx.fillText(displayVal, valX, -8 * k + slideY);
            ctx.font = `700 ${Math.round(unitPx * k)}px ui-monospace, SFMono-Regular, Menlo, monospace`;
            ctx.fillStyle = rgba(glowCol, 0.95);
            ctx.fillText(hud.unit, unitX, (baseFontPx * 0.14 - 8) * k + slideY);
        }
        else {
            ctx.fillText(displayVal, 0, -8 * k + slideY);
        }
        // Subtitle detail line (e.g. "Mon, Nov 30 · PST")
        if (hud.detail) {
            ctx.shadowBlur = 6 * k;
            ctx.font = `500 ${Math.round(21 * k)}px -apple-system, BlinkMacSystemFont, "SF Pro Text", sans-serif`;
            ctx.fillStyle = rgba(ledInk, isObsidian ? 0.78 : 0.74);
            ctx.fillText(hud.detail, 0, 56 * k + slideY);
        }
        // Hairline LED fade-timer progress bar above the lower chin dot
        const barW = 148 * k;
        const barH = 3.5 * k;
        const barY = 92 * k + slideY;
        ctx.shadowBlur = 0;
        ctx.fillStyle = rgba(glowCol, 0.22);
        ctx.beginPath();
        ctx.roundRect(-barW / 2, barY, barW, barH, barH / 2);
        ctx.fill();
        const remainW = Math.max(0, barW * (1 - hudEnv.progress));
        if (remainW > 1) {
            ctx.fillStyle = rgba(glowCol, 0.88);
            ctx.shadowColor = rgba(glowCol, 0.65);
            ctx.shadowBlur = 8 * k;
            ctx.beginPath();
            ctx.roundRect(-barW / 2, barY, remainW, barH, barH / 2);
            ctx.fill();
        }
        ctx.restore();
    }
}
