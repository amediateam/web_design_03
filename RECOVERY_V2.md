# RECOVERY V2.0 — Deep Webpack & Custom Script
Status: IN_PROGRESS / HOLD original runtime parity.
Base: 7a42655850416f7b9b739eed82d23e605c6e09d9.
Prior Actions 49466637397: inventory and baseline jobs PASS (npm ci, lint, typegen, tsc, build, smoke).
Inputs: RECOVERY_V1.md, docs/recovery/evidence-inventory-v1.json. Five exact resource URLs and expected SHA-256, four HTML inline script sets. No source publication; AST metadata only. Never execute downloaded JavaScript in the analysis process.
AST parser: Espree resolved from locked ESLint dependency. Factory IDs restricted to numeric properties of a webpackChunk push registration. Require edges are candidates (factory parameter 3, simple shadowing exclusion, not full scope analysis); dynamic .e calls are candidates. Names/selectors/library calls are syntactic evidence, not runtime proof. Offsets refer to decoded script unit UTF-16 indices, not byte offsets. For wrapped text/inline scripts unit indices are local. Unknown syntax or digest drift is HOLD. No original code transcribed.
Next: inspect actual AST results and reconcile implementation with observed evidence. No public deployment.
