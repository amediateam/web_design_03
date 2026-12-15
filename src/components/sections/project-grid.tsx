import { projects } from "@/features/projects/catalog";
import { ProjectCard } from "@/features/projects/project-card";
export function ProjectGrid() {
  return <section className="shell section" id="work"><h2>Projects</h2><div className="project-grid">{projects.map(project => <ProjectCard key={project.slug} project={project}/>)}</div></section>;
}
