import { useEffect, useRef, useState } from "react";
import { downsample, encodeWav, joinChunks } from "./wav.js";

export const recordingSupported =
  typeof window !== "undefined" &&
  !!navigator.mediaDevices?.getUserMedia &&
  !!(window.AudioContext || window.webkitAudioContext);

/**
 * Records the microphone as a 16 kHz WAV.
 *   const rec = useRecorder({ maxSeconds: 30, onStop: (wavBlob, seconds) => ... });
 *   rec.start(); rec.stop();  rec.recording, rec.seconds, rec.level (0–1), rec.error
 * Recording stops by itself at maxSeconds.
 */
export function useRecorder({ maxSeconds = 60, onStop }) {
  const [recording, setRecording] = useState(false);
  const [seconds, setSeconds] = useState(0);
  const [level, setLevel] = useState(0);
  const [error, setError] = useState("");
  const live = useRef(null); // { stream, ctx, node, chunks, timer, started }
  const onStopRef = useRef(onStop);
  onStopRef.current = onStop;

  useEffect(() => () => cleanup(), []);

  function cleanup() {
    const s = live.current;
    if (!s) return null;
    live.current = null;
    clearInterval(s.timer);
    s.node.disconnect();
    s.source.disconnect();
    s.stream.getTracks().forEach((t) => t.stop());
    s.ctx.close().catch(() => {});
    return s;
  }

  async function start() {
    if (live.current) return;
    setError("");
    let stream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({
        audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true },
      });
    } catch (e) {
      setError(
        e?.name === "NotAllowedError"
          ? "Microphone access is blocked. Allow it from the icon in your browser's address bar."
          : "Couldn't open the microphone."
      );
      return;
    }
    const Ctx = window.AudioContext || window.webkitAudioContext;
    const ctx = new Ctx();
    const source = ctx.createMediaStreamSource(stream);
    // ScriptProcessor is old but works in every browser without extra files.
    const node = ctx.createScriptProcessor(4096, 1, 1);
    const chunks = [];
    node.onaudioprocess = (e) => {
      const data = e.inputBuffer.getChannelData(0);
      chunks.push(new Float32Array(data));
      let peak = 0;
      for (let i = 0; i < data.length; i += 16) peak = Math.max(peak, Math.abs(data[i]));
      setLevel(Math.min(1, peak * 1.6));
    };
    source.connect(node);
    node.connect(ctx.destination);

    const started = Date.now();
    const timer = setInterval(() => {
      const s = (Date.now() - started) / 1000;
      setSeconds(s);
      if (s >= maxSeconds) stop();
    }, 200);

    live.current = { stream, ctx, source, node, chunks, timer, started };
    setSeconds(0);
    setRecording(true);
  }

  function stop() {
    const s = cleanup();
    setRecording(false);
    setLevel(0);
    if (!s) return;
    const samples = downsample(joinChunks(s.chunks), s.ctx.sampleRate);
    const blob = new Blob([encodeWav(samples)], { type: "audio/wav" });
    const secs = (Date.now() - s.started) / 1000;
    onStopRef.current?.(blob, secs);
  }

  return { supported: recordingSupported, recording, seconds, level, error, start, stop };
}

export function formatTime(s) {
  const m = Math.floor(s / 60);
  const sec = Math.floor(s % 60);
  return `${m}:${String(sec).padStart(2, "0")}`;
}
