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
