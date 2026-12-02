// Adapted from JaegerAI Nexus Pill-Bot, 822a3437d4bb (Apache-2.0).
// Pack supplies appearance; this trusted adapter consumes the common presentation rig.
import {clamp, rgba} from './state.js';
import {mouthShape} from '../kin/jp01.js';
let faceBuffer = null;
function ensureFaceBuffer(size) {
    if (!faceBuffer) {
        faceBuffer = typeof document !== 'undefined' ? document.createElement('canvas') : new OffscreenCanvas(size, size);
    }
    if (faceBuffer.width !== size || faceBuffer.height !== size) {
        faceBuffer.width = size;
        faceBuffer.height = size;
    }
    return faceBuffer;
}
export function paintFeatures(fctx, scale, ox, oy, {featureColor, isObsidian, accent, expr, frame, au, glitchActive, glitchShift, faceTurnX, faceTurnY, geometry}) {
        fctx.save();
        fctx.translate(ox, oy);
        fctx.scale(scale, scale);
        fctx.fillStyle = featureColor;
        fctx.strokeStyle = featureColor;
        fctx.lineCap = 'round';
        fctx.lineJoin = 'round';
        if (isObsidian) {
            fctx.shadowColor = rgba(accent, 0.55);
            fctx.shadowBlur = 10;
        }
        // ── Vertical Pill Eyes ──
        const eyeSpread = geometry.eye_spread;
        const eyeBaseW = expr === 'ping' ? geometry.eye_width * .8 : geometry.eye_width;
        const eyeBaseH = expr === 'ping' ? geometry.eye_height * 68 / 54 : expr === 'bored' ? 8 : geometry.eye_height;
        const duchenneLift = clamp(au?.au6CheekRaise ?? frame.low ?? 0, 0, 1);
        const browFlashBoost = clamp((au?.au2OuterBrowUp ?? 0) * 14, 0, 14);
        const blinkL = clamp(frame.blinkL || 0);
        const blinkR = clamp(frame.blinkR || 0);
        if (glitchActive) {
            // Crisp horizontal scanline glitch-blink (inspired by Reference Image 2 bottom row!)
            const bars = [
                [-eyeSpread - 18 + glitchShift * 0.4, -4, 42, 9],
                [-28 - glitchShift * 0.6, 2, 56, 8],
                [eyeSpread - 24 + glitchShift * 0.5, -6, 44, 9],
                [-eyeSpread + 12, -14, 18, 7],
                [eyeSpread - 10, 8, 16, 7],
            ];
            for (const [bx, by, bw, bh] of bars) {
                fctx.fillRect(bx, by, bw, bh);
            }
        }
        else {
            for (const side of [-1, 1]) {
                const blink = side < 0 ? blinkL : blinkR;
                // 2.5D cylindrical foreshortening: far eye narrows & pulls inward slightly on head turn
                const foreshorten = 1 - Math.abs(faceTurnX) * 0.10;
                const depthBias = 1 + side * faceTurnX * 0.11;
                const ex = side * eyeSpread * foreshorten;
                // Subtle eyebrow-flash vertical rise & asymmetric curiosity
                const asym = clamp(((frame.browR || 0) - (frame.browL || 0)) * side * 5, -6, 6);
                const rawH = (eyeBaseH + browFlashBoost + asym) * (1 - blink * 0.9) * (0.96 + 0.04 * depthBias);
                const eh = Math.max(5, rawH);
                const ew = eyeBaseW * (1 + blink * 0.22) * depthBias;
                const ey = -12 - browFlashBoost * 0.25 + side * faceTurnX * faceTurnY * 4;
                const radius = Math.min(ew * 0.48, eh * 0.48);
                fctx.beginPath();
                fctx.roundRect(ex - ew / 2, ey - eh / 2, ew, eh, radius);
                fctx.fill();
                // Ekman AU6 Duchenne authenticity: genuine warmth gently curves the lower eye edge upward!
                if (duchenneLift > 0.22 && blink < 0.45 && expr !== 'bored' && expr !== 'ping') {
                    fctx.save();
                    fctx.globalCompositeOperation = 'destination-out';
                    fctx.beginPath();
                    fctx.ellipse(ex, ey + eh * 0.62, ew * 0.72, eh * 0.28 * duchenneLift, 0, 0, Math.PI * 2);
                    fctx.fill();
                    fctx.restore();
                }
            }
        }
        // ── Expressive Minimalist Line / D-Mouth + Kokoro 5-Vowel Sync ──
        const vObj = { aa: frame.lipAA, ee: frame.lipEE, ih: frame.lipIH, oh: frame.lipOH, ou: frame.lipOU };
        const ms = mouthShape(vObj, frame.jaw || 0);
        const my = geometry.mouth_y + (expr === 'nonplussed' ? -2 : 0);
        const mx = expr === 'nonplussed' ? 10 : clamp(frame.mouthX || 0, -0.6, 0.6) * 14;
        const lw = 10.5;
        fctx.lineWidth = lw;
        if (expr === 'talk_smile' || expr === 'talk_down' || expr === 'talk_block') {
            const open = clamp(ms.open, 0.12, 1);
            const mw = clamp(32 * ms.width, 20, 56);
            const mh = 8 + open * 36 * (1 - 0.3 * ms.flat);
            if (expr === 'talk_block') {
                // Rounded pill / O-block mouth for oh / ou
                fctx.beginPath();
                fctx.roundRect(mx - mw * 0.44, my - mh * 0.35, mw * 0.88, Math.max(10, mh * 0.86), Math.min(mw * 0.32, mh * 0.38));
                fctx.fill();
            }
            else if (expr === 'talk_down') {
                // Empathetic downward open dome (`DOWN TALK`)
                fctx.beginPath();
                fctx.moveTo(mx - mw * 0.65, my + mh * 0.38);
                fctx.quadraticCurveTo(mx, my - mh * 0.75, mx + mw * 0.65, my + mh * 0.38);
                fctx.closePath();
                fctx.fill();
            }
            else {
                // Warm D-mouth (`SMILE TALK`)
                fctx.beginPath();
                fctx.moveTo(mx - mw * 0.68, my - 3);
                fctx.lineTo(mx + mw * 0.68, my - 3);
                fctx.quadraticCurveTo(mx + mw * 0.52, my + mh, mx, my + mh);
                fctx.quadraticCurveTo(mx - mw * 0.52, my + mh, mx - mw * 0.68, my - 3);
                fctx.closePath();
                fctx.fill();
            }
        }
        else if (expr === 'joy') {
            // Classic filled D-smile (`JOY` from Reference Image 2!)
            const mw = 40;
            const mh = 34;
            fctx.beginPath();
            fctx.moveTo(mx - mw, my - 4);
            fctx.lineTo(mx + mw, my - 4);
            fctx.quadraticCurveTo(mx + mw * 0.82, my + mh, mx, my + mh);
            fctx.quadraticCurveTo(mx - mw * 0.82, my + mh, mx - mw, my - 4);
            fctx.closePath();
            fctx.fill();
        }
        else if (expr === 'smile' || expr === 'default_smile') {
            // Charming soft rounded u-smile (`SMILE` / `DEFAULT SMILE`)
            const mw = expr === 'smile' ? 32 : 22;
            const dip = expr === 'smile' ? 18 : 13;
            fctx.beginPath();
            fctx.moveTo(mx - mw, my - 2);
            fctx.quadraticCurveTo(mx - mw * 0.55, my + dip, mx, my + dip);
            fctx.quadraticCurveTo(mx + mw * 0.55, my + dip, mx + mw, my - 2);
            fctx.stroke();
        }
        else if (expr === 'empathy') {
            // Subtle caring downward arc
            const mw = 26;
            fctx.beginPath();
            fctx.moveTo(mx - mw, my + 8);
            fctx.quadraticCurveTo(mx, my - 6, mx + mw, my + 8);
            fctx.stroke();
        }
        else if (expr === 'nonplussed') {
            // Short offset line (`NON PLUSSED`)
            fctx.beginPath();
            fctx.moveTo(mx - 12, my);
            fctx.lineTo(mx + 12, my);
            fctx.stroke();
        }
        else if (expr === 'ping') {
            // Alert crisp short dash (`PING!`)
            fctx.beginPath();
            fctx.moveTo(mx - 14, my - 2);
            fctx.lineTo(mx + 14, my - 2);
            fctx.stroke();
        }
        else {
            // `neutral` or `bored`: clean centered minimalist bar
            const mw = expr === 'bored' ? 32 : 26;
            fctx.beginPath();
            fctx.moveTo(mx - mw, my);
            fctx.lineTo(mx + mw, my);
            fctx.stroke();
        }
        fctx.restore();
}

export function paintFace(ctx, {k, faceCenterX, faceCenterY, stepPx, faceVisibility, ...features}) {
    // Render face either directly (crisp vector) or quantized through a low-res offscreen pixel grid
    ctx.save();
    ctx.globalAlpha = faceVisibility;
    {
        const bufRes = stepPx >= 3 ? Math.max(24, Math.round(360 / Math.max(1, stepPx * 0.55))) : Math.max(360, Math.ceil(360 * k));
        const buf = ensureFaceBuffer(bufRes);
        const bctx = buf.getContext('2d');
        if (bctx) {
            bctx.clearRect(0, 0, bufRes, bufRes);
            paintFeatures(bctx, bufRes / 360, bufRes / 2, bufRes / 2, features);
            ctx.save();
            ctx.imageSmoothingEnabled = stepPx < 3;
            const drawSize = 360 * k;
            ctx.drawImage(buf, faceCenterX - drawSize / 2, faceCenterY - drawSize / 2, drawSize, drawSize);
            ctx.restore();
        }
    }
    ctx.restore();

}
