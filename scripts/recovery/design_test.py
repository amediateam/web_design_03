import unittest
from design_static import summarize_css,summarize_dom
class DesignTests(unittest.TestCase):
    def test_css_tree(self):
        a=summarize_css(':root{--x:1px} @media (max-width: 600px){.card{display:grid;gap:2px}}')
        self.assertEqual(a["rules"],2)
        self.assertEqual(a["declarations"],3)
        self.assertEqual(a["custom_properties"]["--x"],1)
        self.assertEqual(a["layout"]["grid"],1)
        self.assertEqual(a["media"]["(max-width: 600px)"],1)
    def test_font(self):
        a=summarize_css('@font-face{font-family:Example;src:url(example.woff2);font-weight:400}')
        self.assertEqual(a["fonts"][0]["font-family"],"Example")
        self.assertTrue(a["fonts"][0]["src_present"])
    def test_dom(self):
        a=summarize_dom(b'<main><h1 class="title">Private text</h1><img src="x"></main>')
        self.assertEqual(a["landmarks"]["h1"],1)
        self.assertEqual(a["landmarks"]["img"],1)
        self.assertNotIn("Private text",str(a))
        self.assertTrue(all(x["parent"] is None or x["parent"]<x["id"] for x in a["rows"]))
if __name__=="__main__":unittest.main()
