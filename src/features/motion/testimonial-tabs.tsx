"use client";
import { useId, useRef, useState, type KeyboardEvent } from "react";
import { useReducedMotion } from "@/hooks/use-reduced-motion";
import { keyboardSlot, selectSlot, testimonialMotion } from "./testimonial-motion";
// Only selection equivalence is implemented. Keyboard/ARIA are independent accessibility improvements.
export function TestimonialTabs({ count }: { count: number }) {
  const prefix = useId();
  const [selected, setSelected] = useState(0);
  const reduce = useReducedMotion();
  const refs = useRef<(HTMLButtonElement | null)[]>([]);
  const onKey = (e: KeyboardEvent<HTMLButtonElement>, i: number) => {
    const next = keyboardSlot(e.key, i, count);
    if (next === null) return;
    e.preventDefault();
    setSelected(next);
    refs.current[next]?.focus();
  };
  return <div className="testimonial-control" data-motion-preference={reduce ? "reduce" : "no-preference"} data-observed-speed={testimonialMotion.observedSpeedMs} data-recovered-effect={testimonialMotion.implementedEffect}>
    <div className="testimonial-labels" role="tablist" aria-label="Testimonial slots" data-recovery-collection="testimonialTabs">
      {Array.from({ length: count }, (_, i) => <button key={i} ref={el => {refs.current[i] = el}} type="button" role="tab" id={prefix+"-tab-"+i} aria-selected={selected===i} aria-controls={prefix+"-panel-"+i} tabIndex={selected===i?0:-1} data-recovery-item="testimonialTabs" onClick={()=>setSelected(selectSlot(i,count))} onKeyDown={e=>onKey(e,i)}>Tab {i+1} (pending)</button>)}
    </div>
    <div className="testimonial-grid" data-recovery-collection="testimonials">
      {Array.from({ length: count }, (_, i) => <article key={i} id={prefix+"-panel-"+i} role="tabpanel" aria-labelledby={prefix+"-tab-"+i} hidden={selected!==i} data-recovery-item="testimonials" className="content-placeholder" tabIndex={0}><h3>Testimonial {i+1}</h3><p>Content unavailable.</p></article>)}
    </div>
  </div>;
}
