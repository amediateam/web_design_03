import Link from "next/link";
import type { Project } from "./catalog";
import { projectPath } from "@/lib/routes";
export function ProjectCard({ project }: { project: Project }) {
  return <article className="project-card"><p className="eyebrow">Observed route</p><h3>{project.name}</h3><Link href={projectPath(project.slug)}>Open migration preview</Link></article>;
}
