// Original static config: non-looping Swiper, 600ms cube effect.
// Selection is runtime-observed; exact cube geometry and autoplay remain HOLD.
export const testimonialMotion = { observedSpeedMs: 600, loop: false, effect: "cube", implementedEffect: "none" } as const;
export function selectSlot(index: number, count: number): number {
  if (!Number.isFinite(index) || count < 1) return 0;
  return Math.min(count - 1, Math.max(0, Math.trunc(index)));
}
export function keyboardSlot(key: string, index: number, count: number): number | null {
  switch (key) {
    case "ArrowLeft": return selectSlot(index - 1, count);
    case "ArrowRight": return selectSlot(index + 1, count);
    case "Home": return 0;
    case "End": return selectSlot(count - 1, count);
    default: return null;
  }
}
