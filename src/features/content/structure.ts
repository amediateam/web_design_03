// Source: V4 static public DOM metadata. No original media or prose.
export const structure = {
  "home": {
    "sections": [
      "hero",
      "partners",
      "about",
      "cases",
      "testimonials",
      "footer"
    ],
    "collections": {
      "partners": 13,
      "team": 22,
      "projects": 16,
      "testimonials": 4,
      "testimonialTabs": 4
    }
  },
  "cases": {
    "elmento": [
      {
        "node": 82,
        "kind": "hero",
        "zoomCandidate": false
      },
      {
        "node": 98,
        "kind": "cover",
        "zoomCandidate": false
      },
      {
        "node": 104,
        "kind": "text",
        "zoomCandidate": false
      },
      {
        "node": 107,
        "kind": "highlight",
        "zoomCandidate": false
      },
      {
        "node": 110,
        "kind": "image",
        "zoomCandidate": true
      },
      {
        "node": 113,
        "kind": "text",
        "zoomCandidate": false
      },
      {
        "node": 116,
        "kind": "image",
        "zoomCandidate": false
      },
      {
        "node": 133,
        "kind": "image",
        "zoomCandidate": false
      },
      {
        "node": 137,
        "kind": "text",
        "zoomCandidate": false
      },
      {
        "node": 140,
        "kind": "image",
        "zoomCandidate": false
      },
      {
        "node": 149,
        "kind": "text",
        "zoomCandidate": false
      },
      {
        "node": 152,
        "kind": "image",
        "zoomCandidate": true
      },
      {
        "node": 155,
        "kind": "video",
        "zoomCandidate": false
      },
      {
        "node": 161,
        "kind": "image",
        "zoomCandidate": true
      },
      {
        "node": 164,
        "kind": "text",
        "zoomCandidate": false
      },
      {
        "node": 167,
        "kind": "video",
        "zoomCandidate": false
      },
      {
        "node": 173,
        "kind": "text",
        "zoomCandidate": false
      },
      {
        "node": 176,
        "kind": "video",
        "zoomCandidate": false
      },
      {
        "node": 182,
        "kind": "text",
        "zoomCandidate": false
      },
      {
        "node": 184,
        "kind": "image",
        "zoomCandidate": true
      },
      {
        "node": 187,
        "kind": "image",
        "zoomCandidate": false
      },
      {
        "node": 192,
        "kind": "text",
        "zoomCandidate": false
      },
      {
        "node": 194,
        "kind": "image",
        "zoomCandidate": true
      },
      {
        "node": 197,
        "kind": "image",
        "zoomCandidate": false
      },
      {
        "node": 202,
        "kind": "text",
        "zoomCandidate": false
      },
      {
        "node": 204,
        "kind": "image",
        "zoomCandidate": true
      },
      {
        "node": 207,
        "kind": "image",
        "zoomCandidate": false
      },
      {
        "node": 212,
        "kind": "text",
        "zoomCandidate": false
      },
      {
        "node": 215,
        "kind": "image",
        "zoomCandidate": true
      },
      {
        "node": 218,
        "kind": "image",
        "zoomCandidate": true
      },
      {
        "node": 221,
        "kind": "highlight",
        "zoomCandidate": false
      },
      {
        "node": 235,
        "kind": "related",
        "zoomCandidate": false
      },
      {
        "node": 265,
        "kind": "footer",
        "zoomCandidate": false
      }
    ],
    "gotbit": [
      {
        "node": 82,
        "kind": "hero",
        "zoomCandidate": false
      },
      {
        "node": 87,
        "kind": "image",
        "zoomCandidate": false
      },
      {
        "node": 90,
        "kind": "text",
        "zoomCandidate": false
      },
      {
        "node": 103,
        "kind": "highlight",
        "zoomCandidate": false
      },
      {
        "node": 106,
        "kind": "text",
        "zoomCandidate": false
      },
      {
        "node": 120,
        "kind": "image",
        "zoomCandidate": false
      },
      {
        "node": 124,
        "kind": "image",
        "zoomCandidate": false
      }
    ],
    "reso": [
      {
        "node": 82,
        "kind": "hero",
        "zoomCandidate": false
      },
      {
        "node": 98,
        "kind": "cover",
        "zoomCandidate": false
      },
      {
        "node": 104,
        "kind": "text",
        "zoomCandidate": false
      },
      {
        "node": 114,
        "kind": "highlight",
        "zoomCandidate": false
      },
      {
        "node": 117,
        "kind": "text",
        "zoomCandidate": false
      },
      {
        "node": 130,
        "kind": "text",
        "zoomCandidate": false
      },
      {
        "node": 146,
        "kind": "text",
        "zoomCandidate": false
      },
      {
        "node": 159,
        "kind": "text",
        "zoomCandidate": false
      },
      {
        "node": 161,
        "kind": "image",
        "zoomCandidate": false
      },
      {
        "node": 164,
        "kind": "text",
        "zoomCandidate": false
      },
      {
        "node": 166,
        "kind": "image",
        "zoomCandidate": false
      },
      {
        "node": 169,
        "kind": "text",
        "zoomCandidate": false
      },
      {
        "node": 171,
        "kind": "image",
        "zoomCandidate": false
      },
      {
        "node": 174,
        "kind": "text",
        "zoomCandidate": false
      },
      {
        "node": 191,
        "kind": "highlight",
        "zoomCandidate": false
      },
      {
        "node": 204,
        "kind": "highlight",
        "zoomCandidate": false
      },
      {
        "node": 214,
        "kind": "related",
        "zoomCandidate": false
      },
      {
        "node": 240,
        "kind": "footer",
        "zoomCandidate": false
      }
    ]
  }
} as const;
export type CaseSlug = keyof typeof structure.cases;
export type CaseBlock = (typeof structure.cases)[CaseSlug][number];
