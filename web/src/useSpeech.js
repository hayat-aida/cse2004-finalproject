import { useEffect, useRef, useState } from "react";

// The browser's built-in speech recognition (Chrome, Edge, Safari; not Firefox).
// In Chrome the audio is sent to Google's servers to be recognized.
const Recognition = typeof window !== "undefined" && (window.SpeechRecognition || window.webkitSpeechRecognition);

// No browser recognizes Harari, so Harari uses the Amharic recognizer: it writes
// Ge'ez script and the sounds are close, but expect mistakes.
export const SPEECH_LANG = { en: "en-US", am: "am-ET", har: "am-ET" };

const ERRORS = {
  "not-allowed": "Microphone access is blocked. Allow it from the icon in your browser's address bar.",
  "service-not-allowed": "Microphone access is blocked. Allow it from the icon in your browser's address bar.",
  "no-speech": "Didn't catch anything. Tap the mic and try again.",
  "audio-capture": "No microphone was found.",
  network: "Voice input needs an internet connection.",
  "language-not-supported": "This browser can't recognize that language. Try Chrome.",
};

/**
 * useSpeech({ lang, onText, onDone })
 *  - onText(text): called while you speak, with the words so far
 *  - onDone(text): called once when you stop, with the final words
 */
export function useSpeech({ lang, onText, onDone }) {
  const [listening, setListening] = useState(false);
  const [error, setError] = useState("");
  const recRef = useRef(null);

  useEffect(() => () => recRef.current?.abort(), []);

  function start() {
    if (!Recognition || recRef.current) return;
    const rec = new Recognition();
    rec.lang = lang;
    rec.interimResults = true;
    rec.continuous = false; // stops by itself after a pause

    let finalText = "";
    rec.onresult = (e) => {
      let interim = "";
      for (let i = e.resultIndex; i < e.results.length; i++) {
        const t = e.results[i][0].transcript;
        if (e.results[i].isFinal) finalText += t;
        else interim += t;
      }
      onText((finalText + interim).trim());
    };
    rec.onerror = (e) => {
      if (e.error !== "aborted") setError(ERRORS[e.error] || "Voice input stopped unexpectedly. Try again.");
    };
    rec.onend = () => {
      recRef.current = null;
      setListening(false);
      if (finalText.trim()) onDone(finalText.trim());
    };

    recRef.current = rec;
    setError("");
    setListening(true);
    try {
      rec.start();
    } catch {
      recRef.current = null;
      setListening(false);
      setError("Couldn't start voice input. Try again.");
    }
  }

  function stop() {
    recRef.current?.stop();
  }

  return { supported: Boolean(Recognition), listening, error, start, stop };
}
