"""Run:  python test_paper.py   (no internet or key needed)"""
import io, json, tempfile, urllib.request
import core, paper

work = {"title": "IDS study", "publication_year": 2024, "doi": "https://doi.org/10.1/x", "type": "article",
        "authorships": [{"author": {"display_name": "Ali Hassan"}}], "primary_location": None,
        "abstract_inverted_index": {"world": [1], "Hello": [0]}, "is_retracted": False}
urllib.request.urlopen = lambda req, timeout: io.BytesIO(json.dumps({"results": [work], "meta": {"count": 1}}).encode())
found, count = paper.search("ids", "k", 2022)
assert count == 1 and found[0]["abstract"] == "Hello world"

p = core.Project("x", root=tempfile.mkdtemp())
key = paper.add_source(p, "s", found[0])
assert key == "hassan2024" and paper.add_source(p, "s", found[0]) is None
msgs = " ".join(paper.check(p, "related", "Prior work [hassan2024; ghost2020] got 97.5%.", 2500))
assert "ghost2020" in msgs and "لم تقرأ" in msgs and "97.5" in msgs
paper.update_source(p, "s", key, paper.READ[2], "reports 97.5 accuracy")
assert paper.check(p, "related", "Prior work on NF-ToN-IoT-v3 [hassan2024] got 97.5%.", 2500) == []
try:
    paper.messages(p, "results", "draft", "", "English", 2500)
    raise AssertionError("results drafted without results")
except RuntimeError:
    pass
paper.save_results(p, "s", "recall 41")
assert p.locked and paper.messages(p, "results", "draft", "", "English", 2500)
paper.save_section(p, "s", "results", "Recall was 41% [hassan2024].")
assert "## Results" in paper.export_md(p, "English") and "Ali Hassan" in paper.export_md(p, "English")
assert paper.bibtex(p).startswith("@article{hassan2024,")
print("OK")
