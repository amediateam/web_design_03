import Link from "next/link";
export default function NotFound() {
  return <section className="shell hero"><h1>Page not found</h1><p>This route is not in the confirmed migration inventory.</p><Link href="/">Home</Link></section>;
}
