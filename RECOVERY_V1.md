# RELATE — RECOVERY V1.0
Status: PARTIAL / source acquisition HOLD. Original https://www.relate.studio/; target Next.js App Router. Original framework not assumed. Webflow CDN and Webflow partner profile indicate Webflow; React/Vite/React Router unconfirmed.

## Evidence
- https://www.relate.studio/ — navigation/contact, portfolio, studio/team, projects, testimonials, footer.
- https://www.relate.studio/projects/elmento
- https://www.relate.studio/projects/gotbit
- https://www.relate.studio/projects/reso
- https://webflow.com/@relatestudio — corroborating platform evidence, not proof of runtime.
- Local curl: DNS resolution failed; web text retrieval worked. No raw bundle read locally.
- Baseline commit 475c724a9616976eac9a3bad201dad34b3aa3154; bootstrap run 49465300416 successful.

## Inventory
Run python3 scripts/recovery/inventory.py. It records bounded public HTML/asset discovery, SHA-256, candidate import edges, map headers/comments/adjacent names, validation and embedded source counts. A candidate import is not a proven module edge. A 200 HTML fallback is not a map. No original code or source content is written to this public repository by the audit. Raw source recovery requires actual input and appropriate redistribution rights. Never publish secrets.
## Target structure (proposed, not recovered)
src/app/page.tsx, src/app/projects/[slug]/page.tsx, src/components/layout, src/components/sections, src/features/projects, src/hooks, src/lib, src/services, src/styles. Use Next route splitting; do not invent original React Router, APIs or env keys. Missing behavior remains HOLD.
## Gates
- HTML source acquisition, script graph, source maps, module boundaries, original UI behavior, visual parity, full route coverage: HOLD.
- Original source map extraction only after a valid map and source content are confirmed.
- No public deployment. Preserve main baseline.

## Verified acquisition — run 49466374983
7 URL attempts, 19 asset attempts, 16 map attempts (one duplicate valid Swiper map). 16 assets HTTP 200. One unique valid v3 map, Swiper (102 sources, 102 embedded contents). No original application map. Webflow data attributes on four HTML routes; webpack signatures in three Webflow chunks. GSAP, ScrollTrigger, InertiaPlugin, Three.js r128, Swiper 8, Lenis, jQuery, imagesloaded, SplitType and PureCounter asset references. 120042-byte animations-footer resource is a priority for deeper static/behavior analysis. Full metadata from workflow stdout is retained in docs/recovery/evidence-inventory-v1.json. /highlights and /web3 resolve to PDF assets; /old-home returns 404. Redirect targets confirmed independently through public retrieval; local redirects use temporary 307 (original redirect status unknown).
## CI findings
Run 49466374983: inventory PASS, baseline typecheck failed missing generated LayoutProps. Run 49466485861: inventory PASS, lint and TypeScript PASS, build failed dynamicParams incompatible with default cacheComponents. Correction: conventional config cacheComponents=false; explicit next typegen before tsc; local HTTP smoke tests. Correction must pass CI before closing. ESLint 10 peer warnings remain under review.
## Implementation status
Independent Next.js scaffold includes four observed routes, separate layout and sections, project catalog, routing utility and neutral styles. No original module transcribed; hooks/services intentionally reserved. All visual and interaction parity remains HOLD. Original code not published to public repo.
