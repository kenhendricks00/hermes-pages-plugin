"""Run directly with Playwright. Exercise the shipped CSS with window controls overlaid."""
import re
from pathlib import Path
from playwright.sync_api import sync_playwright

src = (Path(__file__).resolve().parents[1] / 'desktop/plugin.js').read_text(encoding='utf8')
match = re.search(r'const CSS = `(.*?)`', src, re.S)
assert match
css = match[1]
with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True, channel='chromium')
    page = browser.new_page()
    for width in (2350, 800, 360, 260):
        page.set_viewport_size({'width': width, 'height': 480})
        for header in (
            '<header class="hp-head"><div class="hp-title"><h1>Pages</h1></div>'
            '<div class="hp-actions"><button>Refresh</button><button>Settings</button></div></header>',
            '<div class="hp-bar"><button>Pages</button><div class="hp-bar-title">A long page title</div>'
            '<div class="hp-bar-actions"><button>Reload</button><button>Open in browser</button>'
            '<button>Copy link</button><button>Show file</button></div></div>',
        ):
            page.set_content('<style>body{margin:0}button{height:28px;padding:0 12px}' + css + '</style>'
                             + header + '<aside style="position:fixed;top:0;right:0;width:138px;height:40px"></aside>')
            for button in page.locator('button').all():
                box = button.bounding_box()
                assert box['y'] >= 40 and box['x'] + box['width'] <= width, (width, box)
                button.click(timeout=1500)
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    browser.close()
print('Library and viewer controls fit and click at 2350, 800, 360 and 260px')
