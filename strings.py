"""Lists every text in news.json that readers see, in order, without repeats."""
def texts(editions):
    out = []
    def add(*v):
        for s in v:
            if isinstance(s, str) and any(c.isalpha() for c in s) and s not in out:
                out.append(s)
    for e in editions:
        add(e["headline"], e["standfirst"], *e["lead"]["paras"])
        for n in e["numbers"]:
            add(n["label"], n["change"])
        c = e.get("chart")
        if c:
            add(c["title"], (c.get("suffix") or "").strip(), c.get("note"), *[b["label"] for b in c["bars"]])
        for stories in e["sections"].values():
            for s in stories:
                add(s.get("tag"), s["title"], s["summary"], s.get("why"))
        k = e.get("skill")
        if k:
            add(k.get("topic"), k["title"], *k["steps"])
            if k.get("paper"):
                add(k["paper"]["finding"], k["paper"].get("limit"))
    return out
