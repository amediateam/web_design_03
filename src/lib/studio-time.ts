// Independently written; IANA zones confirmed in AST V2. Formatting remains provisional.
export const studioZones = [
  { id: "time-barcelona", label: "Barcelona", zone: "Europe/Madrid" },
  { id: "time-belgrade", label: "Belgrade", zone: "Europe/Belgrade" },
] as const;
export function formatStudioTime(date: Date, zone: string): string {
  return new Intl.DateTimeFormat("en-GB", { timeZone: zone, hour: "2-digit", minute: "2-digit", hourCycle: "h23" }).format(date);
}
