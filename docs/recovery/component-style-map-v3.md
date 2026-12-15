# Component style map V3
| Original evidence target | Local target | Status |
|---|---|---|
| html, body | html, body | measured scaling/theme subset; home foreground intentionally differs |
| h1 (case) | .case-page h1 | typography and width mapped; content/position HOLD |
| h2 (home) | .hero h1 | approximate role mapping only, semantic heading intentionally retained |
| #time-barcelona | #time-barcelona | line-height/tracking subset, font/position HOLD |
| .new-header-wrapper | .header | HOLD geometry/animation |
| .small-menu | no equivalent | HOLD |
| .team-wrapper | #team | placeholder HOLD |
| .section-testimonials | #testimonials | placeholder HOLD |
| .section-footer | .footer | geometry/media HOLD |
| canvas | no equivalent | HOLD |
| .cases_media-wrap | no equivalent | HOLD |
| p | .hero p | provisional readability floor |
Home body color is not mapped exactly (white-on-white computed root is not a usable text default for scaffold). Layout grid columns and gutters are provisional choices. Font binaries absent. Original DOM structural full metadata is in the static run artifact; persisted route summaries and parent/depth records are metadata, not source HTML.
