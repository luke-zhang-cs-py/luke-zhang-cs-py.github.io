"""Renders the LinkedIn banner from banner/linkedin.html: linkedin-banner.png at LinkedIn's 1584x396, and
linkedin-banner@2x.png at twice that, which LinkedIn scales down and which stays sharp on high-density screens."""
import pathlib
from playwright.sync_api import sync_playwright
here = pathlib.Path(__file__).resolve().parent
SIZE = {"width": 1584, "height": 396}   # LinkedIn's personal banner size
FACES = ['800 112px "Bricolage Grotesque"', '400 30px "IBM Plex Sans"', '600 30px "IBM Plex Sans"',
         '400 24px "IBM Plex Mono"', '600 24px "IBM Plex Mono"']   # every face linkedin.html sets


def main():
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for scale, name in ((1, "linkedin-banner.png"), (2, "linkedin-banner@2x.png")):
            pg = b.new_page(viewport=SIZE, device_scale_factor=scale)
            pg.goto((here / "linkedin.html").as_uri())
            # load() lists the declared faces it loaded for each: an empty list means a fallback font would be used,
            # and a font file that won't load rejects, so both end up named in "fonts did not load"
            missing = pg.evaluate("async faces => { const got = await Promise.all(faces.map(f => document.fonts.load(f).catch(() => [])));"
                                  " return faces.filter((f, i) => !got[i].some(x => x.status === 'loaded')); }", FACES)
            if missing:   # never save a banner set in a fallback font
                raise SystemExit("fonts did not load: %s" % ", ".join(missing))
            pg.screenshot(path=str(here / name))
            pg.close()
            print("wrote banner/" + name)
        b.close()


if __name__ == "__main__":
    main()
