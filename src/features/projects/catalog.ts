export type Project = Readonly<{ slug: string; name: string; status: "route-observed"; }>;
export const projects: readonly Project[] = [
  { slug: "elmento", name: "Elmento", status: "route-observed" },
  { slug: "gotbit", name: "Gotbit", status: "route-observed" },
  { slug: "reso", name: "RESO", status: "route-observed" },
];
export function getProject(slug: string): Project | undefined {
  return projects.find(project => project.slug === slug);
}
