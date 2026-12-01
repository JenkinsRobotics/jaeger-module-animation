// The page's four calls to the engine that serves it: the look to draw, the state to show, frames out, and how it is going.
export class Link {
  constructor(token) { this.token = encodeURIComponent(token); this.busy = false; }
  url(path, more = '') { return `${path}?token=${this.token}${more}`; }
  async look() { const r = await fetch(this.url('/look.json')); if (!r.ok) throw new Error('The engine did not give a look to draw'); return r.json(); }
  // avatar-state/v1 plus `readers`: how many are reading the stream. Null when the engine cannot be reached.
  async state() { try { const r = await fetch(this.url('/state'), { cache: 'no-store' }); return r.ok ? await r.json() : null; } catch { return null; } }
  offers(offers) { return this.send('/offers', JSON.stringify(offers)); }
  status(text) { return this.send('/status', text); }
  // One frame in flight: a slow engine drops frames here, it does not queue them.
  async frame(w, h, rgba) {
    if (this.busy) return;
    this.busy = true;
    try { await this.send('/frame', rgba, `&w=${w}&h=${h}`); } finally { this.busy = false; }
  }
  async send(path, body, more = '') { try { await fetch(this.url(path, more), { method: 'POST', body }); } catch { /* the engine has gone; the next state poll says so */ } }
}
