"use client";
import { useCurrentMinute } from "@/hooks/use-current-minute";
import { formatStudioTime, studioZones } from "@/lib/studio-time";
// TODO: inferred from build — clock formatting and visual placement are provisional.
export function StudioClocks() {
  const minute = useCurrentMinute();
  return <div className="studio-clocks" aria-label="Studio local times">
    {studioZones.map(({ id, label, zone }) => <div key={id} className="studio-clock">
      <span>{label}</span><time id={id}>{minute === null ? "–:–" : formatStudioTime(new Date(minute * 60000), zone)}</time>
    </div>)}
  </div>;
}
