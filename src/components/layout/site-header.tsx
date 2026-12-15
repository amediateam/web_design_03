import Link from "next/link";
import { site } from "@/config/site";
// TODO: inferred from build — navigation grouping and layout are provisional.
export function SiteHeader() {
  return <header className="shell header"><Link href="/" className="brand">{site.previewName}</Link><nav aria-label="Main navigation"><Link href="/#work">Work</Link><Link href="/#team">Team</Link><Link href="/#contact">Contact</Link></nav></header>;
}
