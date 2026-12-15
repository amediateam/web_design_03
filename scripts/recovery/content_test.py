import unittest
from content_audit import inspect_html,make_graph,srcset_values,css_urls
import tinycss2
class TestContent(unittest.TestCase):
    def test_graph(self):
        a,e,add=make_graph()
        r=inspect_html(b'<section class="section-x"><div class="w-dyn-list"><div class="w-dyn-item"><img src="a.jpg" srcset="a.jpg 320w, b.jpg 640w" alt="not public" /></div></div><video muted loop poster="p.jpg"><source src="v.mp4"></video></section>',"https://example.com/",add)
        self.assertEqual(r["anchors"]["w-dyn-item"],1)
        self.assertEqual(len(a),4)
        self.assertEqual(len(e),5)
        self.assertNotIn("not public",str(r))
        self.assertNotIn("a.jpg",str(a))
        self.assertEqual(r["responsive"]["srcset"],1)
        self.assertEqual(r["video_attributes"]["muted"],1)
        self.assertTrue(all(n["parent"] is None or n["parent"]<n["id"] for n in r["nodes"]))
    def test_css(self):
        self.assertEqual(list(css_urls(tinycss2.parse_component_value_list('x{background:url("a.png")} @font-face{src:url(f.woff2)}'))),["a.png","f.woff2"])
    def test_srcset(self):
        self.assertEqual(srcset_values("a.jpg 1x,b.jpg 2x"),[("a.jpg","1x"),("b.jpg","2x")])
        self.assertEqual(srcset_values("data:image/png;base64,abc"),[])
if __name__=="__main__":unittest.main()
