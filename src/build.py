"""Build index.html from the content files.  Run:  python src/build.py"""
import html, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from c1_basics import BASICS
from c2_apis import APIS
from c3_async import ASYNC
from c4_data import DATA
from c5_designs import DESIGNS
from c6_bonus import BONUS

ROOT = pathlib.Path(__file__).resolve().parent.parent
PL = "PLlvkTvW25FtjlM61SIOcLS05SfwoYgMit"
PARTS = [
    ("p1", "Part I", "Foundations", "L1 – L5", BASICS),
    ("p2", "Part II", "APIs & Protocols", "L6 – L13", APIS),
    ("p3", "Part III", "Async Communication & Messaging", "L14 – L19", ASYNC),
    ("p4", "Part IV", "Databases & Distributed Data", "L20 – L24", DATA),
    ("p5", "Part V", "Building Blocks & Real Designs", "L25 – L33", DESIGNS),
    ("p6", "Part VI", "Bonus Videos", "OAuth, PKCE, Proxy, Indexing, Circuit Breaker, BookMyShow, Crash Course", BONUS),
]
esc = html.escape


def section(v):
    yt = (f'<a class="yt" href="https://www.youtube.com/watch?v={v["yt"]}" target="_blank" rel="noopener">Watch video ↗</a>'
          if v.get("yt") else "")
    rem = "".join(f"<li>{r}</li>" for r in v["remember"])
    return f'''
<section class="video" id="{v["id"]}">
  <header>
    <p class="kicker">{esc(v["n"])}</p>
    <h2>{esc(v["title"])}</h2>
    <p class="meta">{yt}<label class="done"><input type="checkbox" data-id="{v["id"]}"> Revised</label></p>
    <p class="oneline">{v["oneline"]}</p>
  </header>
  {v["body"]}
  <aside class="remember"><h4>Remember for interviews</h4><ul>{rem}</ul></aside>
</section>'''


nav, body, total = [], [], 0
for pid, plabel, pname, rng, vids in PARTS:
    total += len(vids)
    items = "".join(
        f'<li><a href="#{v["id"]}" data-id="{v["id"]}"><span class="n">{esc(v["n"].split(" ")[0])}</span>{esc(v["title"])}</a></li>'
        for v in vids)
    nav.append(f'<div class="navpart"><p class="navhead">{plabel} · {esc(pname)}</p><ol>{items}</ol></div>')
    body.append(f'<div class="part" id="{pid}"><p class="kicker">{plabel} · {esc(rng)}</p><h1 class="parttitle">{esc(pname)}</h1>'
                f'<p class="partmeta">{len(vids)} videos</p></div>')
    body += [section(v) for v in vids]

tpl = (ROOT / "src" / "template.html").read_text(encoding="utf-8")
out = (tpl.replace("{{NAV}}", "".join(nav)).replace("{{BODY}}", "".join(body))
          .replace("{{TOTAL}}", str(total)).replace("{{PL}}", PL))
(ROOT / "index.html").write_text(out, encoding="utf-8")
print("built index.html with", total, "sections,", len(out) // 1024, "KB")
