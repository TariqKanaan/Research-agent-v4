"""Run:  python test_core.py   (no internet or key needed)"""
import tempfile
import core

p = core.Project("t/../x", root=tempfile.mkdtemp())
assert ".." not in p.dir.name
assert p.gate()
assert p.update("s", "gap", "g", "مسنود بمصدر")            # source required
for k in core.GATE:
    assert p.update("s", k, "10 نقاط " + k, "مسنود بمصدر", "10.1/x") is None
assert p.gate() == []
p.update("s", "problem", "new problem 5", "مسنود بمصدر", "x")
assert p.card["gap"]["review"] and p.gate()                 # dependents reopen
p.locked = True
assert p.update("s", "failure", "1", "محسوم")               # needs a reason
assert p.update("s", "failure", "1", "محسوم", reason="r") is None
assert p.events()[-1]["event"] == "deviation"
p.log("s", "chat", mode="انقدني", model="m", input="q", reply="a")
msgs = p.messages("انقدني", "hello")
assert msgs[0]["role"] == "system" and msgs[-1]["content"] == "hello" and len(msgs) == 4
assert "1 تفاعلاً" in p.ai_statement()
assert core.Project(p.dir.name, root=p.dir.parent).card["failure"]["value"] == "1"
print("OK")
