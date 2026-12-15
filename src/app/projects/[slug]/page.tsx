import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { getProject, projects } from "@/features/projects/catalog";
import { structure, type CaseSlug } from "@/features/content/structure";
import { CaseContentBlock } from "@/features/content/case-block";
type Props={params:Promise<{slug:string}>};
export const dynamicParams=false;
export function generateStaticParams(){return projects.map(({slug})=>({slug}))}
export async function generateMetadata({params}:Props):Promise<Metadata>{const project=getProject((await params).slug);return {title:project?project.name+" — recovery preview":"Not found"}}
export default async function ProjectPage({params}:Props){const project=getProject((await params).slug);if(!project)notFound();const blocks=structure.cases[project.slug as CaseSlug];return <main id="content" data-case-slug={project.slug}><section className="shell hero case-page" data-recovery-case-block="hero" data-source-node={blocks[0].node}><Link href="/#work">Back to projects</Link><p className="eyebrow">Route observed · content pending</p><h1>{project.name}</h1><p>This route is a structural reconstruction. Original case content and interactions require source evidence.</p></section>{blocks.slice(1).map(block=><CaseContentBlock key={block.node} block={block}/>)}</main>}
