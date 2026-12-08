"""Stamps each page's own stylesheets and scripts with ?v= and a fingerprint of the file.

    python tools/stamp_assets.py      (after changing any of them; tests/check_site.py fails while a stamp is stale)

GitHub Pages lets a browser keep each file for 10 minutes, and a reload asks again only for the page itself, so a
changed stylesheet under the same name can reach a returning visitor up to 10 minutes late. Under a new name (its
fingerprint changes with it), it's fetched at once. The fingerprint is of the file with its line endings as git
stores them (LF), so a checkout on Windows and one on Linux agree.
"""
import hashlib, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGES = ("index.html", "404.html")
# a stylesheet or script of the site's own: a .css or .js href/src that isn't a full URL, stamped already or not
ASSET = re.compile(r'((?:href|src)=")(/?)([\w./-]+\.(?:css|js))(?:\?v=[0-9a-f]+)?(")')


def fingerprint(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:10]


def stamp(html, root=ROOT):
    """html with every one of the site's own stylesheets and scripts stamped with its current fingerprint."""
    return ASSET.sub(lambda m: m.group(1) + m.group(2) + m.group(3) + "?v=" + fingerprint(root / m.group(3)) + m.group(4), html)


def main(root=ROOT):
    for name in PAGES:
        page = root / name
        before = page.read_text(encoding="utf-8")
        after = stamp(before, root)
        if after != before:
            page.write_text(after, encoding="utf-8")
        print(("stamped " if after != before else "current ") + name)


if __name__ == "__main__":
    main()
