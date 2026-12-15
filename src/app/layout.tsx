import type { Metadata } from "next";
import type { ReactNode } from "react";
import "./globals.css";
export const metadata:Metadata={title:"Studio — recovery preview",description:"Independent technical migration scaffold",robots:{index:false,follow:false}};
export default function RootLayout({children}:{children:ReactNode}){return <html lang="en"><body data-recovery-v13={process.env.NEXT_PUBLIC_RECOVERY_V13==="1"?"1":undefined}><a className="skip" href="#content">Skip to content</a>{children}</body></html>}
