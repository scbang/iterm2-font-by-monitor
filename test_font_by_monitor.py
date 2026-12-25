import json
import pathlib
import sys
import tempfile
import types
from types import SimpleNamespace as NS

sys.dont_write_bytecode = True
sys.modules["iterm2"] = types.SimpleNamespace(run_forever=lambda main: None)
import font_by_monitor as m

with tempfile.TemporaryDirectory() as d:
    path = pathlib.Path(d, "c.json")
    m._LOG = str(pathlib.Path(d, "log"))
    assert m.load_config(path) == (13, {})
    path.write_text(json.dumps({"default": 12, "sizes": {"A": 18}}))
    assert m.load_config(path) == (12, {"A": 18})
    path.write_text("{broken")
    assert m.load_config(path) == (13, {})
    path.write_text("[]")
    assert m.load_config(path) == (13, {})

    m.DEFAULT, m.SIZES = 13, {"A": 18}
    m.screens = lambda force=False: [[0, 0, 1728, 1117, "A", 1], [1728, 0, 2560, 1440, "B", 2], [0, 1117, 1920, 1080, "B", 3]]
    frame = lambda x, y: NS(origin=NS(x=x, y=y), size=NS(width=100, height=100))
    assert m.key_for(frame(10, 10)) == "A"
    assert m.key_for(frame(2000, 10)) == "B#2"
    assert m.key_for(frame(10, 1200)) == "B#3"
    assert m.size_for("A") == (18, False)
    assert m.size_for("B#2") == (15, True)
    assert m.size_for("B#3") == (14, True)
print("ok")
