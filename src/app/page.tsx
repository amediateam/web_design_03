import { StudioIntro } from "@/components/sections/studio-intro";
import { ProjectGrid } from "@/components/sections/project-grid";
import { PendingSection } from "@/components/sections/pending-section";
export default function HomePage() {
  return <><StudioIntro/><ProjectGrid/><PendingSection id="team" title="Team"/><PendingSection id="testimonials" title="Testimonials"/></>;
}
