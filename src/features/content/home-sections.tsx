import { structure } from "./structure";
import { CollectionPlaceholder } from "@/components/content/collection-placeholder";
import { StudioIntro } from "@/components/sections/studio-intro";
import { ProjectGrid } from "@/components/sections/project-grid";
export function HomeSections(){const c=structure.home.collections;return <>
<div data-recovery-section="hero"><StudioIntro/></div>
<section className="shell section" data-recovery-section="partners"><h2>Partners</h2><p className="content-hold">Identity and logos pending verification.</p><CollectionPlaceholder name="partners" count={c.partners} kind="logo"/></section>
<section className="shell section" data-recovery-section="about"><h2>Studio</h2><p className="content-hold">Studio description pending rights clearance.</p><div id="team"><h3>Team</h3><CollectionPlaceholder name="team" count={c.team} kind="portrait"/></div></section>
<section data-recovery-section="cases"><ProjectGrid/><div className="shell"><p className="content-hold">Observed portfolio slots; assignment to case routes remains unverified.</p><CollectionPlaceholder name="projects" count={c.projects} kind="image"/></div></section>
<section className="shell section" data-recovery-section="testimonials" id="testimonials"><h2>Testimonials</h2><p className="content-hold">Original testimonials and identities withheld. Slider behavior HOLD.</p><ol className="testimonial-labels" data-recovery-collection="testimonialTabs">{Array.from({length:c.testimonialTabs},(_,i)=><li key={i} data-recovery-item="testimonialTabs">Tab {i+1} (pending)</li>)}</ol><div className="testimonial-grid" data-recovery-collection="testimonials">{Array.from({length:c.testimonials},(_,i)=><article key={i} data-recovery-item="testimonials" className="content-placeholder"><h3>Testimonial {i+1}</h3><p>Content unavailable.</p></article>)}</div></section>
</>}
