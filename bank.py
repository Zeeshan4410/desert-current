"""The weekly store of deep research, one file per place.
  python3 bank.py check qatar    check bank/qatar.json and its translations
  python3 bank.py show qatar     list what the daily edition can use today, and what is already on the page
  python3 bank.py copy qatar     copy the store's translations for every text the newest edition uses
bank/<place>.json: {"place", "made": "YYYY-MM-DD", "topic": skill topic for the week,
  "stories": {"projects": [...], "ai": [...], "next": [...], "career": [...]},
  "lessons": [{"date": "YYYY-MM-DD", "title", "steps", "paper"}], "charts": [...]}
Translations are in bank/<place>.ar.json and bank/<place>.ur.json."""
import datetime, json, pathlib, re, sys

here = pathlib.Path(__file__).parent
PLACES = ["world", "gcc", "europe", "asia", "pakistan", "china", "qatar", "australia", "usa", "india"]
LEAST = {"projects": 5, "ai": 3, "next": 3, "career": 6}
load = lambda p: json.loads(p.read_text(encoding="utf-8"))
save = lambda p, v: p.write_text(json.dumps(v, ensure_ascii=False, indent=1), encoding="utf-8")
digits = lambda s: sorted(v.strip(".,") for v in re.findall(r"\d[\d.,]*", s))
today = lambda: (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=3)).date().isoformat()

def texts(b):
    out = []
    def add(*v):
        for s in v:
            if isinstance(s, str) and any(c.isalpha() for c in s) and s not in out:
                out.append(s)
    add(b.get("topic"))
    for l in b["stories"].values():
        for s in l:
            add(s.get("tag"), s["title"], s["summary"], s.get("why"))
    for q in b["lessons"]:
        add(q["title"], *q["steps"])
        if q.get("paper"):
            add(q["paper"]["finding"], q["paper"]["limit"])
    for c in b.get("charts") or []:
        add(c["title"], (c.get("suffix") or "").strip(), c.get("note"), *[x["label"] for x in c["bars"]])
    return out

def check(place):
    b, bad = load(here / f"bank/{place}.json"), []
    def src(s, w):
        if not s or not s.get("name") or not re.match(r"https?://", s.get("url") or ""):
            bad.append(w + ": source needs name and url")
        d = (s or {}).get("date")
        if d and (not re.fullmatch(r"\d{4}-\d\d-\d\d", d) or d > b["made"]):
            bad.append(w + ": bad source date")
    if b.get("place") != place or not b.get("topic") or not re.fullmatch(r"\d{4}-\d\d-\d\d", b.get("made") or ""):
        bad.append("place, made or topic is wrong")
    if list(b["stories"]) != list(LEAST):
        bad.append(f"stories must have {list(LEAST)}")
    old = (datetime.date.fromisoformat(b["made"]) - datetime.timedelta(days=30)).isoformat()
    seen = set()
    for k, l in b["stories"].items():
        if len(l) < LEAST.get(k, 0):
            bad.append(f"{k}: only {len(l)} stories, at least {LEAST[k]}")
        for s in l:
            w = f"{k} / {s.get('title')}"
            if not all(s.get(x) for x in ("tag", "title", "summary", "why", "sources")):
                bad.append(w + ": needs tag, title, summary, why and sources")
                continue
            for r in s["sources"]:
                src(r, w)
            if len(s["title"].split()) > 8 or len(s["summary"].split()) > 48 or len(s["why"].split()) > 40:
                bad.append(w + ": too long")
            if s["title"] in seen:
                bad.append(w + ": title used twice")
            seen.add(s["title"])
            dates = [r["date"] for r in s["sources"] if r.get("date")]
            if dates and max(dates) < old and not s.get("background"):
                bad.append(w + ": older than 30 days, needs background true")
    if len(b["lessons"]) != 7 or len({q.get("date") for q in b["lessons"]}) != 7:
        bad.append("lessons must be 7, each with its own date")
    for q in b["lessons"]:
        if len(q.get("steps") or []) != 3:
            bad.append(f"lesson {q.get('title')}: needs 3 steps")
        if q.get("paper"):
            src(q["paper"].get("source"), "paper in " + q["title"])
    for c in b.get("charts") or []:
        src(c.get("source"), "chart " + c["title"])
        if not 2 <= len(c["bars"]) <= 6 or any(len(x["label"]) > 16 for x in c["bars"]):
            bad.append("chart needs 2-6 bars with short labels: " + c["title"])
    for x in bad:
        print("  PROBLEM:", x)
    need = texts(b)
    for code in ("ar", "ur"):
        p = here / f"bank/{place}.{code}.json"
        have = load(p) if p.exists() else {}
        for s in need:
            if not have.get(s):
                bad.append(s); print(f"  MISSING {code}:", s)
            elif digits(s) != digits(have[s]):
                bad.append(s); print(f"  NUMBERS DIFFER {code}:", s, "->", have[s])
    print(place, "store of", b["made"], {k: len(v) for k, v in b["stories"].items()}, "OK" if not bad else f"{len(bad)} to fix")
    return not bad

def show(place):
    p, now = here / f"bank/{place}.json", today()
    if not p.exists():
        print(place, "NO STORE"); return
    b, eds = load(p), [e for e in load(here / f"news/{place}.json")["editions"] if e["date"] < now]
    age = (datetime.date.fromisoformat(now) - datetime.date.fromisoformat(b["made"])).days
    print(place, "store of", b["made"], f"({age} days old)", "TOO OLD, do not use" if age > 8 else "")
    for k, l in b["stories"].items():
        for i, s in enumerate(l):
            days = sum(any(t["title"] == s["title"] for t in e["sections"].get(k, [])) for e in eds)
            last = bool(eds) and any(t["title"] == s["title"] for t in eds[0]["sections"].get(k, []))
            state = "new" if not days else f"shown {days} days, " + ("on the page yesterday" if last and days < 4 else "finished")
            print(f"  {k}[{i}] {state}: {s['title']}")
    print("  lesson today:", next((q["title"] for q in b["lessons"] if q["date"] == now), "none"), "| topic:", b["topic"])
    print("  charts:", [c["title"] for c in b.get("charts") or []])

def copy(place):
    from strings import texts as page_texts
    need = page_texts(load(here / f"news/{place}.json")["editions"])
    for code in ("ar", "ur"):
        n, k = here / f"news/{place}.{code}.json", here / f"bank/{place}.{code}.json"
        have, store = load(n) if n.exists() else {}, load(k) if k.exists() else {}
        add = {s: store[s] for s in need if s in store and s not in have}
        save(n, {**have, **add})
        print(place, code, len(add), "translations copied")

if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("check", "show", "copy") or any(p not in PLACES for p in sys.argv[2:]):
        sys.exit(__doc__)
    ok = [globals()[sys.argv[1]](p) for p in sys.argv[2:]]
    sys.exit(1 if False in ok else 0)
