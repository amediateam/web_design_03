import type { Metadata } from "next";
import type { ReactNode } from "react";
import { SiteHeader } from "@/components/layout/site-header";
import { SiteFooter } from "@/components/layout/site-footer";
import "./globals.css";
export const metadata: Metadata = {
  title: "Studio — recovery preview",
  description: "Independent technical migration scaffold",
  robots: { index: false, follow: false },
};
export default function RootLayout({ children }: { children: ReactNode }) {
  return <html lang="en"><body><a className="skip" href="#content">Skip to content</a><SiteHeader/><main id="content">{children}</main><SiteFooter/></body></html>;
}
