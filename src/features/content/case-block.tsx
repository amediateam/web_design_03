import Link from "next/link";
import { MediaPlaceholder } from "@/components/content/media-placeholder";
import type { CaseBlock } from "./structure";
export function CaseContentBlock({block}: {block:CaseBlock}){const {kind,node}=block;if(kind==="hero")return null;return <section className={"shell case-content-block case-block-"+kind} data-recovery-case-block={kind} data-source-node={node}>
{kind==="image"||kind==="video"||kind==="cover"?<MediaPlaceholder kind={kind} label={"Case "+kind+" slot"}/>:kind==="related"?<><h2>Related projects</h2><p className="content-hold">Original recommendations pending verification.</p><Link href="/#work">View known routes</Link></>:kind==="footer"?<><h2>Contact section</h2><p className="content-hold">Original content and integrations withheld.</p></>:<><h2>{kind==="highlight"?"Case highlight":"Case details"}</h2><p className="content-hold">Original content pending rights clearance.</p></>}
</section>}
