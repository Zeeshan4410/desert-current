"""Writes the latest edition from news.json into index.html, so the news is
already in the page when it opens, and checks the Arabic and Urdu texts. Run after every change to news.json."""
import datetime, html, json, pathlib, re
from strings import texts

here = pathlib.Path(__file__).parent
E = json.loads((here / "news.json").read_text(encoding="utf-8"))["editions"][0]
x = lambda v: html.escape(str(v), quote=True)
SECTIONS = [("world", "World", "Prices and big changes"), ("gcc", "GCC", "Qatar's neighbours"),
            ("qatar", "Qatar", "News at home"), ("ai", "AI in energy", "New tools and research"),
            ("next", "What's next", "Technology to watch"),
            ("career", "Career watch", "Jobs, pay and skills: Qatar first, then the world")]

def day(d, long=False):
    if not re.match(r"\d{4}-\d\d-\d\d", d or ""):
        return ""
    v = datetime.date.fromisoformat(d[:10])
    return f"{v:%A}, {v.day} {v:%B %Y}" if long else f"{v.day} {v:%b}"

def link(s):
    if not s:
        return ""
    when = day(s.get("date"))
    label = f'<bdi>{x(s.get("name") or "")}</bdi>' + (f', <bdi class="d">{when}</bdi>' if when else "")
    url = s.get("url") or ""
    return f'<a href="{x(url)}" target="_blank" rel="noopener">{label}</a>' if re.match(r"https?://", url) else label

def sources(items):
    return '<p class="s">' + " · ".join(link(s) for s in items or []) + "</p>"

def story(s):
    tag = " · ".join(p for p in (s.get("tag"), "Older news" if s.get("background") else "") if p)
    why = f'<p class="y"><b>Why it matters: </b>{x(s["why"])}</p>' if s.get("why") else ""
    return (f'<article>{f"""<p class="t">{x(tag)}</p>""" if tag else ""}<h3>{x(s["title"])}</h3>'
            f'<p>{x(s["summary"])}</p>{why}{sources(s.get("sources"))}</article>')

def chart(c):
    if not c:
        return ""
    top = max(b["value"] for b in c["bars"])
    rows = "".join(f'<div class="bar{" hi" if b.get("highlight") else ""}"><span>{x(b["label"])}</span>'
                   f'<i style="width:{b["value"] / top * 100:.4g}%"></i>'
                   f'<span>{x(c.get("prefix") or "")}{x(b["value"])}{x(c.get("suffix") or "")}</span></div>' for b in c["bars"])
    note = x(c["note"]) + " " if c.get("note") else ""
    return f'<h2>{x(c["title"])}</h2>{rows}<p class="s">{note}{link(c.get("source"))}</p>'

def skill(q):
    if not q:
        return ""
    top = "Skill of the week: " + q["topic"] if q.get("topic") else "Skill to build now"
    r, paper = q.get("paper"), ""
    if r:
        limit = f'<p><b>Keep in mind: </b>{x(r["limit"])}</p>' if r.get("limit") else ""
        paper = (f'<div class="paper"><p><b>What research says: </b>{x(r["finding"])}</p>{limit}'
                 f'<p class="s">Read the paper: {link(r["source"])}</p></div>')
    steps = "".join(f"<li>{x(s)}</li>" for s in q["steps"])
    title = ("Today's lesson: " if q.get("topic") else "") + q["title"]
    return f'<div id="skill"><p class="s">{x(top)}</p><h3>{x(title)}</h3><ol>{steps}</ol>{paper}</div>'

def section(key, name, sub):
    body = (f'<section class="w sec" id="{key}"><div><h2>{x(name)}</h2><p class="s">{x(sub)}</p></div>'
            f'<div class="g">{"".join(story(s) for s in E["sections"].get(key) or [])}</div>'
            f'{skill(E.get("skill")) if key == "career" else ""}</section>')
    return f'<div class="band">{body}</div>' if key == "career" else body

parts = {
    "pick": f'<option value="0">Latest: {datetime.date.fromisoformat(E["date"]):%a} {day(E["date"])}</option>',
    "stamp": day(E["date"], True), "head": x(E["headline"]), "stand": x(E["standfirst"]),
    "lead": "".join(f"<p>{x(p)}</p>" for p in E["lead"]["paras"]) + sources(E["lead"]["sources"]),
    "nums": "".join(f'<div class="n"><span>{x(n["label"])}</span><strong>{x(n["value"])}</strong>'
                    f'<span class="s">{link(n["source"])}</span><span class="s">{x(n["change"])}</span></div>' for n in E["numbers"]),
    "chart": chart(E.get("chart")), "secs": "".join(section(*s) for s in SECTIONS),
}
page = (here / "index.html").read_text(encoding="utf-8")
for name, value in parts.items():
    page, count = re.subn(rf"<!--b:{name}-->.*?<!--/b-->", lambda _: f"<!--b:{name}-->{value}<!--/b-->", page, flags=re.S)
    assert count == 1, f"marker {name} found {count} times"
(here / "index.html").write_text(page, encoding="utf-8")
print("index.html now holds", E["date"], "-", E["headline"])

# ar.json and ur.json hold {"English text": "translation"} for every text on the page.
need = texts(json.loads((here / "news.json").read_text(encoding="utf-8"))["editions"])
digits = lambda s: sorted(v.strip(".,") for v in re.findall(r"\d[\d.,]*", s))
for code in ("ar", "ur"):
    path = here / f"{code}.json"
    have = json.loads(path.read_text(encoding="utf-8"))
    path.write_text(json.dumps({s: have[s] for s in need if have.get(s)}, ensure_ascii=False, indent=1), encoding="utf-8")
    missing = [s for s in need if not have.get(s)]
    wrong = [s for s in need if have.get(s) and digits(s) != digits(have[s])]
    print(f"{code}: {len(need) - len(missing)} of {len(need)} translated")
    for s in missing:
        print("  MISSING:", s)
    for s in wrong:
        print("  NUMBERS DIFFER:", s, "->", have[s])
