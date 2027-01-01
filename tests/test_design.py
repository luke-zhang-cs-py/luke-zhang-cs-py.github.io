"""The palette's chain: design/palettes.py generates design/palettes.json, and tokens.css takes the portfolio's
colours from it (DESIGN.md: "the only place palette values come from"; change the generator, don't hand-edit hex).

    python -m coverage run -m pytest -q tests && python -m coverage report
"""
import json, pathlib, re, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
PALETTES = ROOT / "design" / "palettes.json"


def test_palettes_json_is_what_palettes_py_generates():
    # run as the script it is (it prints the JSON), from anywhere: it reads no file, only its fixed seed
    out = subprocess.run([sys.executable, str(ROOT / "design" / "palettes.py")], capture_output=True, text=True, check=True).stdout
    assert json.loads(out) == json.loads(PALETTES.read_text(encoding="utf-8")), "rerun design/palettes.py > design/palettes.json"


def test_tokens_css_has_the_portfolios_palette_as_generated():
    # every colour token of the portfolio's palette in tokens.css's one colour block, with the value palettes.json
    # has (the block may add the page's own, like the palette dialog's scrim, which the generator doesn't make)
    want = {k: v for k, v in json.loads(PALETTES.read_text(encoding="utf-8"))["portfolio"]["dark"].items() if k.startswith("--")}
    block = re.search(r":where\(:root\),\.theme-dark\{([^}]*)\}", (ROOT / "tokens.css").read_text(encoding="utf-8")).group(1)
    have = {k: v.strip() for k, v in re.findall(r"(--color-[\w-]+):([^;]+);", block)}
    assert len(want) == 9 and {k: have.get(k) for k in want} == want
