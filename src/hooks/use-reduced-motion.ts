"use client";
import { useSyncExternalStore } from "react";
const query = "(prefers-reduced-motion: reduce)";
function subscribe(change: () => void) {
  const mq = window.matchMedia(query);
  mq.addEventListener("change", change);
  return () => mq.removeEventListener("change", change);
}
function snapshot() { return window.matchMedia(query).matches; }
function serverSnapshot() { return true; } // Safe default before hydration.
export function useReducedMotion() {
  return useSyncExternalStore(subscribe, snapshot, serverSnapshot);
}
