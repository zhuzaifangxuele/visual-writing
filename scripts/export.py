"""Local optional exports. Keep editable pages even when browser export fails."""
from pathlib import Path
import os, shutil, tempfile, subprocess, base64
from charts import check

def browser_path():
    for name in ('chromium','chromium-browser','google-chrome','chrome','msedge'):
        if shutil.which(name): return shutil.which(name)
    paths=['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
           '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge',
           '/Applications/Chromium.app/Contents/MacOS/Chromium']
    for env in ('PROGRAMFILES','PROGRAMFILES(X86)','LOCALAPPDATA'):
        if os.environ.get(env):
            paths += [str(Path(os.environ[env])/path) for path in
                      ('Google/Chrome/Application/chrome.exe','Microsoft/Edge/Application/msedge.exe')]
    return next((s for s in paths if Path(s).is_file()),None)

def inkscape_exports(folder,n,png,pdf):
    # Render using locally installed system fonts. No remote job or font service.
    with tempfile.TemporaryDirectory() as temp:
        parts=[]
        for i in range(1,n+1):
            def convert(path):
                subprocess.run(['inkscape',str(folder/f'{i:02d}.svg'),'--export-filename='+str(path)],
                               check=True,capture_output=True,timeout=60)
            if png: convert(folder/f'{i:02d}.png')
            if pdf:
                target=Path(temp)/f'{i:02d}.pdf'
                convert(target)
                parts.append(str(target))
        if pdf:
            dest=folder/'cards.pdf'
            if n==1: shutil.copyfile(parts[0],dest)
            else: subprocess.run(['pdfunite',*parts,str(dest)],check=True,capture_output=True,timeout=90)

def browser_exports(folder,n,png,pdf,print_html=None,dest=None):
    browser=browser_path()
    url=(print_html or folder/'index.html').resolve().as_uri()
    dest=dest or folder/'cards.pdf'
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        sync_playwright=None
    if sync_playwright:
        with sync_playwright() as p:
            with p.chromium.launch(executable_path=browser,headless=True) as b:
                tab=b.new_page(viewport={'width':1600,'height':2000},device_scale_factor=1)
                tab.goto(url)
                tab.emulate_media(media='print')
                tab.evaluate('document.fonts.ready')
                issues=tab.evaluate('''() => Array.from(document.querySelectorAll("svg text")).filter(t=>{
                    const r=t.getBBox(); return r.x<48 || r.x+r.width>1552 || r.y<0 || r.y+r.height>2000;
                }).map(t=>t.textContent)''')
                check(print_html or not issues, '文字越过安全边界，请缩短 '+str(issues))
                if png:
                    for i,svg in enumerate(tab.locator('article svg').all(),1):
                        svg.screenshot(path=str(folder/f'{i:02d}.png'))
                if pdf: tab.pdf(path=str(dest),print_background=True,prefer_css_page_size=True)
    else:
        check(browser,'未发现本机 Chrome、Edge 或 Chromium。请检查本机浏览器，已保留 SVG 和 HTML。')
        with tempfile.TemporaryDirectory() as temp:
            args=[browser,'--headless','--no-first-run','--no-default-browser-check',
                  '--disable-background-networking','--disable-extensions','--disable-sync',
                  '--user-data-dir='+temp,'--force-device-scale-factor=1','--hide-scrollbars']
            def run(flags):
                r=subprocess.run(args+flags,capture_output=True,timeout=90)
                check(r.returncode==0,'浏览器导出失败。请检查本机浏览器，已保留 SVG 和 HTML。')
            if png:
                for i in range(1,n+1):
                    run(['--window-size=1600,2000','--screenshot='+str(folder/f'{i:02d}.png'),
                         (folder/f'{i:02d}.svg').as_uri()])
            if pdf:
                run(['--no-pdf-header-footer','--print-to-pdf='+str(dest),url])
def exports(folder,n,png,pdf):
    if shutil.which('inkscape') and (not pdf or n==1 or shutil.which('pdfunite')):
        try: inkscape_exports(folder,n,png,pdf)
        except (OSError,subprocess.SubprocessError): browser_exports(folder,n,png,pdf)
    else:
        browser_exports(folder,n,png,pdf)
    if png:
        for i in range(1,n+1):
            path=folder/f'{i:02d}.png'
            with path.open('rb') as f: header=f.read(24)
            check(header[:8]==b'\x89PNG\r\n\x1a\n' and int.from_bytes(header[16:20],'big')==1600 and
                  int.from_bytes(header[20:24],'big')==2000, f'{path.name} 尺寸异常，请在 index.html 另存')
    if pdf:
        with (folder/'cards.pdf').open('rb') as f: check(f.read(5)==b'%PDF-','PDF 导出失败')

def inkscape_article(folder,pages):
    check(shutil.which('inkscape'),'PDF 需要 Inkscape，请使用已生成的 HTML 或 SVG')
    check(len(pages)==1 or shutil.which('pdfunite'),'合并多页需 pdfunite')
    with tempfile.TemporaryDirectory() as temp:
        parts=[]
        for i,p in enumerate(pages):
            dest=Path(temp)/f'{i}.pdf'
            subprocess.run(['inkscape',str(p),'--export-filename='+str(dest)],capture_output=True,check=True,timeout=90)
            parts.append(str(dest))
        dest=folder/'article.pdf'
        if len(parts)>1: subprocess.run(['pdfunite',*parts,str(dest)],check=True,timeout=120)
        else: shutil.copyfile(parts[0],dest)
        check(dest.stat().st_size>500,'检查 PDF 导出')

def article_pdf(folder, pages):
    if shutil.which('inkscape') and (len(pages)==1 or shutil.which('pdfunite')):
        try:
            inkscape_article(folder, pages)
            return
        except (OSError, subprocess.SubprocessError, ValueError):
            pass
    # Print the exact page artwork, independent of the mobile HTML flow.
    dest = folder/'article.pdf'
    with tempfile.TemporaryDirectory() as tmp:
        page = Path(tmp)/'print.html'
        html = """<!doctype html><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'">
<style>@page{size:720pt 900pt;margin:0}body{margin:0}
img{display:block;width:720pt;height:900pt;break-after:page}img:last-child{break-after:auto}</style>"""
        for path in pages:
            html += '<img src="data:image/svg+xml;base64,' + base64.b64encode(path.read_bytes()).decode() + '">'
        page.write_text(html,encoding='utf-8')
        browser_exports(folder,len(pages),False,True,page,dest)
    with dest.open('rb') as f:
        check(f.read(5)==b'%PDF-', '长文 PDF 导出失败')
