import { MediaPlaceholder } from "./media-placeholder";
type Props = { name: string; count: number; kind: "logo"|"portrait"|"image" };
export function CollectionPlaceholder({name,count,kind}:Props){return <ul className={"recovery-collection collection-"+name} data-recovery-collection={name}>{Array.from({length:count},(_,i)=><li key={i} data-recovery-item={name}><MediaPlaceholder kind={kind} label={name+" slot "+(i+1)}/><span>{name} slot {i+1}</span></li>)}</ul>}
