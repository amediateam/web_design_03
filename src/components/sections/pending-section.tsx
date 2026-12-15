export function PendingSection({ id, title }: { id: string; title: string }) {
  return <section className="shell section" id={id}><h2>{title}</h2><p className="pending">Content and interaction recovery pending.</p></section>;
}
