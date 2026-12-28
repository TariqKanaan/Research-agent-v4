"""Run:  python test_guide.py   (no internet or key needed)"""
import io, json, tempfile, zipfile
import core, paper, litmap, guide

p = core.Project("x", root=tempfile.mkdtemp())
core.ask_model = lambda m, k, limit=0: (json.dumps({"fields": {"question": {"value": "هل يفيد X؟", "why": "w"},
    "prior": {"value": "ذكر [ghost2020] ذلك", "why": "w"}, "nope": {"value": "1"}}, "question": "ما بياناتك؟", "queries": ["ids iot"]}), "fake")
prop = guide.propose(p, "s", "فكرة", "", "k")
assert set(prop["fields"]) == {"question", "prior"} and "ghost2020" not in prop["fields"]["prior"]["value"]
assert guide.accept(p, "s", "question", "هل يفيد X؟") is None and p.card["question"]["status"] == core.STATUSES[0]
work = {"title": "T", "year": 2024, "doi": "d", "venue": "", "type": "article", "authors": ["Ali"], "retracted": False,
        "abstract": "We study transfer of detectors across two networks.", "id": "", "refs": []}
paper.search = lambda q, k="", since=None, ids=None: ([work, {**work, "title": "R", "doi": "r", "retracted": True}], 2)
assert [w["title"] for w in guide.search_all(p, "s", prop["queries"], "", 2022)] == ["T"]
paper.add_source(p, "s", work)
core.ask_model = lambda m, k, limit=0: (json.dumps([{"field": "question", "note": "نقل الكاشف",
    "quote": "We study transfer of detectors across two networks."}]), "fake")
assert guide.read_new(p, "s", "k", "", 3) == [] and "ali2024" in guide.evidence(p)
names = zipfile.ZipFile(io.BytesIO(guide.export(p))).namelist()
assert {"project.md", "papers/ali2024.md", "idea.json"} <= set(names)
print("OK")
