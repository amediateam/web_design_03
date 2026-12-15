"use client";
import { useSyncExternalStore } from "react";
const minuteNow = () => Math.floor(Date.now() / 60000);
const serverMinute = (): number | null => null;
function subscribe(onChange: () => void) {
  const timer = window.setInterval(onChange, 1000);
  window.addEventListener("focus", onChange);
  document.addEventListener("visibilitychange", onChange);
  return () => {
    window.clearInterval(timer);
    window.removeEventListener("focus", onChange);
    document.removeEventListener("visibilitychange", onChange);
  };
}
// Snapshot is stable for the current minute and deterministic during hydration.
export function useCurrentMinute(): number | null {
  return useSyncExternalStore<number | null>(subscribe, minuteNow, serverMinute);
}
