import urllib.request
import urllib.error
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None
opener=urllib.request.build_opener(NoRedirect())
cases = [
    ("/",200,"Technical migration preview"),
    ("/projects/elmento",200,"Elmento"),
    ("/projects/gotbit",200,"Gotbit"),
    ("/projects/reso",200,"RESO"),
    ("/projects/not-a-confirmed-project",404,"Page not found"),
    ("/old-home",404,"Page not found"),
    ("/highlights",307,"Relate_Highlights.pdf"),
    ("/web3",307,"Relate%20Web3.pdf"),
]
for path,expected,needle in cases:
    try:
        response=opener.open("http://127.0.0.1:3000"+path,timeout=15)
    except urllib.error.HTTPError as error:
        response=error
    with response:
        actual=response.code
        content=response.headers.get("Location","") if actual in (307,308) else response.read().decode("utf-8","replace")
        assert actual==expected,(path,actual,expected)
        assert needle in content,(path,needle)
    print("PASS",path,actual)

with urllib.request.urlopen("http://127.0.0.1:3000/",timeout=15) as response:
    html=response.read().decode("utf-8")
    assert 'id="time-barcelona"' in html and 'id="time-belgrade"' in html
    print("PASS clock SSR markers")
