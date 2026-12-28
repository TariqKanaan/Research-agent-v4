"""Run:  python test_litmap.py   (no internet or key needed)"""
import json, tempfile
import core, paper, litmap

tei = b'<TEI xmlns="http://www.tei-c.org/ns/1.0"><text><body><div><head>Limits</head><p>Our study only uses simu-\nlated traffic with 2 devices.</p></div></body></text></TEI>'
parts = litmap.tei_parts(tei)
assert parts[0][0] == "Limits"
good = {"field": "limits", "note": "حركة محاكاة لجهازين: 2", "quote": "Our study only uses simulated traffic with 2 devices."}
core.ask_model = lambda m, k: (json.dumps([good, {**good, "quote": "We tested on a large real network."},
                                           {**good, "note": "99 جهازاً"}]), "fake")
result = litmap.extract(parts, "k")
assert len(result["items"]) == 1 and result["rejected"] == 2

p = core.Project("x", root=tempfile.mkdtemp())
base = {"title": "A", "year": 2024, "doi": "d1", "authors": ["Ali"], "retracted": False, "venue": "", "type": "article", "abstract": ""}
paper.add_source(p, "s", {**base, "id": "W1", "refs": ["W8", "W9"]})
paper.add_source(p, "s", {**base, "title": "B", "doi": "d2", "id": "W2", "refs": ["W1", "W8", "W9"]})
litmap.save(p, "s", "ali2024", "الملخص", result)
rows = litmap.matrix(p)
assert any(r["ali2024"] == "غير متاح (ملخص)" for r in rows) and litmap.to_csv(rows)
paper.search = lambda q, k="", since=None, ids=None: ([{"id": i, "title": "Base " + i, "year": 2020} for i in ids], 2)
assert litmap.refresh(p, "") == []
dot = litmap.graph(p)
assert '"ali2024-2" -> "ali2024";' in dot and 'label="2"' in dot and "Base W8" in dot
assert "1 تفاعلاً" in p.ai_statement()
print("OK")
