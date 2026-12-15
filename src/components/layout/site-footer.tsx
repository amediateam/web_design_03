import { site } from "@/config/site";
// TODO: inferred from build — external booking and messaging integrations remain disabled.
export function SiteFooter() {
  return <footer className="shell footer" id="contact"><h2>Contact</h2><p>Integration pending verification. No messages or requests are sent.</p><a href={site.reference}>Reference website</a></footer>;
}
