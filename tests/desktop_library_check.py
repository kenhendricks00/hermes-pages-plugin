"""Browser layout test: render the real library with small SDK and JSX stand-ins."""
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
source = (ROOT / 'desktop/plugin.js').read_text(encoding='utf8')
# No real folder, settings or network access. Supply only the SDK controls used by Library.
harness = r'''
let query = '', lib, refreshed = 0
function jsx(tag, props = {}) {
  if (typeof tag === 'function') return tag(props)
  const el = document.createElement(tag)
  for (const [k,v] of Object.entries(props)) {
    if (k === 'children') {
      for (const item of [v].flat()) if (item != null && item !== false) el.append(item)
    } else if (k === 'className') el.className = v
    else if (k === 'onClick') el.onclick = v
    else if (v != null && v !== false) el.setAttribute(k,v)
  }
  return el
}
const jsxs = jsx, useMemo = fn => fn(), useState = v => [typeof v === 'function' ? v() : query, v => {query=v; render()}]
const sdk = {
  atom: v => ({get:()=>v,set:n=>{v=n;render()}}), useValue:a=>a.get(), useQueryClient:()=>({}),
  useQuery:()=>({data:lib,refetch:()=>refreshed++}), Button:'button', Badge:'span', Input:'input',
  EmptyState: p=>jsx('div',{children:p.title}), Codicon:p=>p.name==='refresh'?'↻':'⚙',
  SearchField: p=>{const el=jsx('input',{placeholder:p.placeholder,value:p.value});el.oninput=()=>p.onChange(el.value);return el}
}
''' + source[source.index('const {'):source.index('function Viewer(')] + r'''
document.head.append(jsx('style',{children:CSS}))
function render(){ document.body.replaceChildren(Library()) }
const titles=['Weekend in Kyoto','Studio notes','A guide to espresso','Winter reading list','Design review','Field recording notes']
const summaries=['A route through quiet streets, gardens and small cafés.','Microphone placement and take-by-take notes.','Dialing in the grind, dose and extraction time.','A short list of novels and essays for December.','Decisions from the library walkthrough.','Locations and gear for the next session.']
window.show = state => {lib={state,pages:titles.map((title,i)=>({title,slug:'page-'+i,summary:summaries[i],date:'2026-12-0'+(8-i),time:Date.UTC(2026,11,8-i),tags:[['Travel','Audio','Coffee','Books','Design','Audio'][i]]}))};render()}
'''
style = '''body{margin:0;height:100vh;background:#09090b;color:#fafafa;font:14px Arial;--ui-bg-card:#131316;--ui-text-tertiary:#aaaab0;--ui-text-secondary:#ccc;--chrome-action-hover:#212126;--ui-accent:blue}
button,input{font:inherit;color:inherit;border:0;background:none;cursor:pointer}input{box-sizing:border-box;border:1px solid #49494e;background:#121214;border-radius:4px;padding:9px 12px;min-width:0;width:100%}.hp-actions button{font-size:18px;width:32px;height:32px}.hp-choose{background:#1717ea;padding:10px 15px;border-radius:4px}.hp-card-meta span{background:#252529;border-radius:6px;padding:3px 6px;font-size:11px}'''
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel='chromium')
    page = browser.new_page()
    page.set_content('<style>' + style + '</style>')
    page.add_script_tag(content=harness)
    for width in (2350, 1440, 800, 360, 260):
        page.set_viewport_size({'width':width, 'height':780})
        for state in ('no-folder','ok'):
            page.evaluate('show', state)
            assert page.locator('.hp-library,.hp-body').evaluate_all('(els)=>els.every(e=>e.scrollWidth<=e.clientWidth+1)')
            assert page.locator('.hp-actions').bounding_box()['y'] >= 40
            if state == 'no-folder':
                page.get_by_text('Choose workspace').click(trial=True)
            else:
                assert page.locator('.hp-grid button').count() == 4
                assert page.locator('.hp-list button').count() == 2
                assert page.locator('.hp-count').all_text_contents() == ['4','2']
                page.locator('.hp-list button').last.click(trial=True)
    page.get_by_title('Refresh').click()
    assert page.evaluate('refreshed') == 1
    page.get_by_title('Settings').click()
    assert page.locator('.hp-settings').is_visible()
    page.get_by_title('Settings').click()
    page.locator('.hp-search input').fill('audio')
    assert page.locator('.hp-list button').count() == 2
    page.locator('.hp-search input').fill('absent')
    assert page.get_by_text('No matches').is_visible()
    browser.close()
print('Desktop library: first run, grouping, sizing, refresh, settings and search passed')
