// The wire frames of a channel, one at a time, from its address: {width, height, number, rgb}.
export async function* frames(url) {
  const reader = (await fetch(url)).body.getReader();
  let held = new Uint8Array(0);
  const need = async n => {                           // gather n bytes across however the network cut them up
    while (held.length < n) {
      const { done, value } = await reader.read();
      if (done) return null;
      const joined = new Uint8Array(held.length + value.length); joined.set(held); joined.set(value, held.length); held = joined;
    }
    const part = held.slice(0, n); held = held.slice(n); return part;
  };
  for (;;) {
    const head = await need(8); if (!head) return;
    const v = new DataView(head.buffer), width = v.getUint16(0, true), height = v.getUint16(2, true), number = v.getUint32(4, true);
    const rgb = await need(width * height * 3); if (!rgb) return;
    yield { width, height, number, rgb };
  }
}
