import { structure } from "./structure";
import { CollectionPlaceholder } from "@/components/content/collection-placeholder";
import { StudioIntro } from "@/components/sections/studio-intro";
import { ProjectGrid } from "@/components/sections/project-grid";
import { TestimonialTabs } from "@/features/motion/testimonial-tabs";
import { ScenePreview } from "@/features/scene/scene-preview";
import { SpherePreview } from "@/features/scene/sphere-preview";
import { SphereMotionPreview } from "@/features/scene/sphere-motion-preview";
export function HomeSections(){const c=structure.home.collections;return <>
<div className="recovery-hero" data-recovery-section="hero">{process.env.NEXT_PUBLIC_RECOVERY_V13==="1"?<SphereMotionPreview/>:process.env.NEXT_PUBLIC_RECOVERY_SPHERE==="1"?<SpherePreview/>:<ScenePreview/>}<StudioIntro/></div>
<section className="shell section" data-recovery-section="partners"><h2>Partners</h2><p className="content-hold">Identity and logos pending verification.</p><CollectionPlaceholder name="partners" count={c.partners} kind="logo"/></section>
<section className="shell section" data-recovery-section="about"><h2>Studio</h2><p className="content-hold">Studio description pending rights clearance.</p><div id="team"><h3>Team</h3><CollectionPlaceholder name="team" count={c.team} kind="portrait"/></div></section>
<section data-recovery-section="cases"><ProjectGrid/><div className="shell"><p className="content-hold">Observed portfolio slots; assignment to case routes remains unverified.</p><CollectionPlaceholder name="projects" count={c.projects} kind="image"/></div></section>
<section className="shell section" data-recovery-section="testimonials" id="testimonials"><h2>Testimonials</h2><p className="content-hold">Original testimonials and identities withheld. Slider behavior HOLD.</p><TestimonialTabs count={c.testimonials}/></section>
</>}
