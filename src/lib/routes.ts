export function projectPath(slug: string): string {
  return "/projects/" + encodeURIComponent(slug);
}
