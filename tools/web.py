"""Gera um único HTML que executa o mesmo calc.py em MicroPython WebAssembly."""
import base64
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'firmware'))
import calc

mp = Path(sys.argv[1] if len(sys.argv) > 1 else root / "node_modules") / "@micropython/micropython-webassembly-pyscript"
assert json.loads((mp / "package.json").read_text())["version"] == "1.27.0"
html = (root / "web/index.html").read_text()
for token, value in {
    "LICENSE": (root / "LICENSE-MicroPython.txt").read_text(),
    "PYTHON": json.dumps((root / "firmware/calc.py").read_text()),
    "KEYMAP": json.dumps(list(zip(calc.KEYS, calc.GOLD, calc.BLUE))),
    "RUNTIME": (mp / "micropython.mjs").read_text(),
    "BINARY": base64.b64encode((mp / "micropython.wasm").read_bytes()).decode(),
}.items():
    html = html.replace("{{" + token + "}}", value)
(root / "16C.html").write_text(html)
