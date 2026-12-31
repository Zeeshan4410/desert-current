"""Desert Current builder.
  python3 build.py            check every place, then write the newest World edition into index.html
  python3 build.py qatar      check one place only (index.html is not touched)
News lives in news/<place>.json, its translations in news/<place>.ar.json and news/<place>.ur.json."""
import datetime, html, json, pathlib, re, sys
from strings import texts

PLACES = ["world", "gcc", "europe", "asia", "pakistan", "china", "qatar", "australia", "usa", "india"]
KEEP = 7  # days kept per place
here = pathlib.Path(__file__).parent
news = here / "news"
load = lambda p: json.loads(p.read_text(encoding="utf-8"))
save = lambda p, v: p.write_text(json.dumps(v, ensure_ascii=False, indent=1), encoding="utf-8")
COUNTS = {"news": (3, 4), "projects": (2, 4), "ai": (2, 3), "next": (2, 3), "career": (3, 5)}
digits = lambda s: sorted(v.strip(".,") for v in re.findall(r"\d[\d.,]*", s))

def problems(e, place):
    """Everything wrong with an edition, in plain words."""
    out = []
    def src(s, where):
        if not s or not s.get("name") or not re.match(r"https?://", s.get("url") or ""):
            out.append(f"{where}: source needs name and url")
        d = (s or {}).get("date")
        if d and not re.fullmatch(r"\d{4}-\d\d-\d\d", d):
            out.append(f"{where}: bad date {d}")
        elif d and d > e["date"]:
            out.append(f"{where}: source date is in the future")
    for k in ("date", "updated", "headline", "standfirst", "lead", "numbers", "chart", "sections", "skill"):
        if k not in e:
            return [f"missing key {k}"]
    if e.get("place") != place:
        out.append("place is wrong")
    if len(e["headline"].split()) > 8:
        out.append("headline is over 8 words")
    if len(e["lead"]["paras"]) != 2 or not e["lead"]["sources"]:
        out.append("lead needs 2 paras and a source")
    for s in e["lead"]["sources"]:
        src(s, "lead")
    if len(e["numbers"]) != 4:
        out.append("numbers must be 4")
    for n in e["numbers"]:
        src(n.get("source"), "number " + n["label"])
        if re.search(r"[a-z]{4,}", n["value"]):
            out.append("number value holds an English word: " + n["value"])
        if len(n["label"]) > 42 or len(n["value"]) > 13 or len((n.get("change") or "").split()) > 6:
            out.append("number too long: " + n["label"])
    c = e["chart"]
    if c:
        src(c.get("source"), "chart")
        if not 2 <= len(c["bars"]) <= 6 or any(len(b["label"]) > 16 for b in c["bars"]):
            out.append("chart needs 2-6 bars with labels of at most 16 letters")
        if any(not isinstance(b["value"], (int, float)) or b["value"] < 0 for b in c["bars"]):
            out.append("chart values must be plain numbers")
    if list(e["sections"]) != list(COUNTS):
        out.append(f"sections must be {list(COUNTS)} in this order")
        return out
    limit = (datetime.date.fromisoformat(e["date"]) - datetime.timedelta(days=30)).isoformat()
    seen = set()
    for k, (lo, hi) in COUNTS.items():
        if not lo <= len(e["sections"][k]) <= hi:
            out.append(f"{k}: {lo}-{hi} stories, found {len(e['sections'][k])}")
        for s in e["sections"][k]:
            w = f"{k} / {s.get('title')}"
            if not s.get("sources"):
                out.append(w + ": no source")
            for r in s.get("sources") or []:
                src(r, w)
            if not s.get("why") or not s.get("summary"):
                out.append(w + ": needs summary and why")
            if len(s["title"].split()) > 8:
                out.append(w + ": title over 8 words")
            if len(s["summary"].split()) > 48 or len((s.get("why") or "").split()) > 40:
                out.append(w + ": too long")
            if s["title"] in seen:
                out.append(w + ": title used twice")
            seen.add(s["title"])
            dates = [r["date"] for r in s.get("sources") or [] if r.get("date")]
            if dates and max(dates) < limit and not s.get("background"):
                out.append(w + ": older than 30 days, needs background true")
            if k in ("next", "career") and not s.get("tag"):
                out.append(w + ": needs a tag")
    q = e["skill"]
    if not q.get("topic") or not q.get("title") or len(q.get("steps") or []) != 3:
        out.append("skill needs topic, title and 3 steps")
    if q.get("paper"):
        src(q["paper"].get("source"), "paper")
        if not q["paper"].get("finding") or not q["paper"].get("limit"):
            out.append("paper needs finding and limit")
    return out

def check(place):
    path = news / f"{place}.json"
    editions = load(path)["editions"][:KEEP]
    save(path, {"editions": editions})
    bad = problems(editions[0], place)
    print(f"{place}: {editions[0]['date']} - {editions[0]['headline']}")
    for b in bad:
        print("  PROBLEM:", b)
    need = texts(editions)
    for code in ("ar", "ur"):
        p = news / f"{place}.{code}.json"
        have = load(p) if p.exists() else {}
        save(p, {s: have[s] for s in need if have.get(s)})
        missing = [s for s in need if not have.get(s)]
        wrong = [s for s in need if have.get(s) and digits(s) != digits(have[s])]
        print(f"  {code}: {len(need) - len(missing)} of {len(need)} translated")
        for s in missing:
            print("  MISSING:", s)
        for s in wrong:
            print("  NUMBERS DIFFER:", s, "->", have[s])
        bad += missing + wrong
    return bad

chosen = [a for a in sys.argv[1:] if a in PLACES]
if chosen:
    sys.exit(1 if any([check(p) for p in chosen]) else 0)
bad = [b for p in PLACES if (news / f"{p}.json").exists() for b in check(p)]
absent = [p for p in PLACES if not (news / f"{p}.json").exists()]
if absent:
    print("NO FILE FOR:", ", ".join(absent))

E = load(news / "world.json")["editions"][0]
x = lambda v: html.escape(str(v), quote=True)
SECTIONS = [("news", "Main news", "The biggest changes around the world"), ("projects", "Projects", "What is being built around the world"),
            ("ai", "AI in energy", "New tools and power demand around the world"), ("next", "What's next", "Technology to watch around the world"),
            ("career", "Career watch", "Jobs, pay and skills around the world")]

def day(d, long=False):
    if not re.match(r"\d{4}-\d\d-\d\d", d or ""):
        return ""
    v = datetime.date.fromisoformat(d[:10])
    return f"{v:%A}, {v.day} {v:%B %Y}" if long else f"{v.day} {v:%b}"

def link(s):
    if not s:
        return ""
    when = day(s.get("date"))
    if when and s["date"][:4] != E["date"][:4]:
        when += " " + s["date"][:4]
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
print("index.html now holds World", E["date"], "-", E["headline"])

