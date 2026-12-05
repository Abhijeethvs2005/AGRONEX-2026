let activeStopCallback = null;

/**
 * Ensure only one voice playback runs at a time across the entire AGRONEX UI.
 */
export function registerActiveAudio(stopCallback) {
  if (activeStopCallback && activeStopCallback !== stopCallback) {
    try {
      activeStopCallback();
    } catch {
      // ignore cleanup errors
    }
  }
  activeStopCallback = stopCallback;
}

export function clearActiveAudio(stopCallback) {
  if (activeStopCallback === stopCallback) {
    activeStopCallback = null;
  }
}

export function stopAllAudio() {
  if (activeStopCallback) {
    try {
      activeStopCallback();
    } catch {
      // ignore cleanup errors
    }
    activeStopCallback = null;
  }
  if (typeof window !== "undefined" && window.speechSynthesis) {
    window.speechSynthesis.cancel();
  }
}
