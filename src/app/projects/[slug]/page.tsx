import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { getProject, projects } from "@/features/projects/catalog";
type Props = { params: Promise<{ slug: string }> };
export const dynamicParams = false;
export function generateStaticParams() {
  return projects.map(({ slug }) => ({ slug }));
}
export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const project = getProject((await params).slug);
  return { title: project ? project.name + " — recovery preview" : "Not found" };
}
export default async function ProjectPage({ params }: Props) {
  const project = getProject((await params).slug);
  if (!project) notFound();
  return <section className="shell hero case-page"><Link href="/#work">Back to projects</Link><p className="eyebrow">Route observed · content pending</p><h1>{project.name}</h1><p>This route is a placeholder. Original case content and interactions require source evidence.</p></section>;
}
