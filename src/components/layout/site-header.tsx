"use client";
import Link from "next/link";
import {useEffect,useId,useRef,useState} from "react";
import {site} from "@/config/site";
const links=[{href:"/#work",label:"Work"},{href:"/#team",label:"Team"},{href:"/#contact",label:"Contact"}] as const;
export function SiteHeader(){
  const dialog=useRef<HTMLDialogElement>(null);
  const toggle=useRef<HTMLButtonElement>(null);
  const [open,setOpen]=useState(false);
  const id=useId();
  // Native modal close, focus restoration and Escape are independent accessibility decisions.
  const close=()=>dialog.current?.close();
  useEffect(()=>{
    const mq=window.matchMedia("(max-width: 479px)");
    const onChange=()=>{if(!mq.matches)dialog.current?.close()};
    mq.addEventListener("change",onChange);
    return()=>mq.removeEventListener("change",onChange);
  },[]);
  const openMenu=()=>{const d=dialog.current;if(d&&!d.open){d.showModal();setOpen(true)}};
  return <header className="shell header"><Link href="/" className="brand">{site.previewName}</Link>
    <nav className="desktop-navigation" aria-label="Main navigation">{links.map(l=><Link key={l.href} href={l.href}>{l.label}</Link>)}</nav>
    <button ref={toggle} className="mobile-nav-toggle" type="button" aria-controls={id} aria-expanded={open} aria-haspopup="dialog" onClick={openMenu}>Menu</button>
    <dialog ref={dialog} id={id} className="mobile-navigation" aria-label="Mobile navigation" onClose={()=>{setOpen(false);if(window.matchMedia("(max-width: 479px)").matches)toggle.current?.focus()}}>
      <button type="button" className="mobile-nav-close" onClick={close}>Close</button>
      <nav aria-label="Mobile navigation links">{links.map(l=><Link key={l.href} href={l.href} onClick={close}>{l.label}</Link>)}</nav>
    </dialog>
  </header>
}
