// Turn raw microphone samples into a small 16 kHz mono WAV file (the format the backend reads).

export const WAV_RATE = 16000;

/** Average neighbouring samples down to 16 kHz (input is usually 44.1 or 48 kHz). */
export function downsample(samples, inRate, outRate = WAV_RATE) {
  if (inRate <= outRate) return samples;
  const ratio = inRate / outRate;
  const out = new Float32Array(Math.floor(samples.length / ratio));
  let pos = 0;
  for (let i = 0; i < out.length; i++) {
    const end = Math.min(Math.round((i + 1) * ratio), samples.length);
    let sum = 0;
    let n = 0;
    for (; pos < end; pos++) {
      sum += samples[pos];
      n++;
    }
    out[i] = n ? sum / n : 0;
  }
  return out;
}

/** 16-bit PCM WAV bytes. */
export function encodeWav(samples, rate = WAV_RATE) {
  const buffer = new ArrayBuffer(44 + samples.length * 2);
  const v = new DataView(buffer);
  const str = (o, s) => [...s].forEach((c, i) => v.setUint8(o + i, c.charCodeAt(0)));
  str(0, "RIFF");
  v.setUint32(4, 36 + samples.length * 2, true);
  str(8, "WAVE");
  str(12, "fmt ");
  v.setUint32(16, 16, true); // fmt chunk size
  v.setUint16(20, 1, true); // PCM
  v.setUint16(22, 1, true); // mono
  v.setUint32(24, rate, true);
  v.setUint32(28, rate * 2, true); // byte rate
  v.setUint16(32, 2, true); // block align
  v.setUint16(34, 16, true); // bits per sample
  str(36, "data");
  v.setUint32(40, samples.length * 2, true);
  for (let i = 0; i < samples.length; i++) {
    const s = Math.max(-1, Math.min(1, samples[i]));
    v.setInt16(44 + i * 2, s < 0 ? s * 0x8000 : s * 0x7fff, true);
  }
  return buffer;
}

export function joinChunks(chunks) {
  const total = chunks.reduce((n, c) => n + c.length, 0);
  const out = new Float32Array(total);
  let offset = 0;
  for (const c of chunks) {
    out.set(c, offset);
    offset += c.length;
  }
  return out;
}
