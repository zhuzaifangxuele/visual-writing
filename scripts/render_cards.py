#!/usr/bin/env python3
"""Render cards from JSON. Use --figures-only for article art."""
import argparse, json, re, sys
from pathlib import Path
from xml.etree import ElementTree
from xml.sax.saxutils import escape
from charts import (Drawing, check, txt, seq, wrap, plot, standalone, GREEN, GREY,
                    SANS, MONO, INK, SERIF, PAPER, RULE)
from export import exports
from editorial import SCENES, PALETTES

BASE = Path(__file__).resolve().parents[1]

def page(card,series_name,index,count):
    d=Drawing()
    title=txt(card['title'])
    story=seq(card['body'],1,2,'body')
    paras=[wrap(p,47,1380,4) for p in story]
    idea=wrap(card['idea'],54,1380,2)
    action=wrap(card['action'],41,1085,2)
    g=card['chart']
    editorial=g['type'] in SCENES
    accent,_,wash=PALETTES.get(g.get('theme','ochre'),PALETTES['ochre']) if editorial else (GREEN,None,PAPER)
    check(len(set([txt(card['title']),txt(card['subtitle']),txt(card['idea']),txt(card['action'])]+[txt(p) for p in story]))==len(story)+4,'存在整句重复，请给各段分配不同任务')
    # Anchor takeaway to the same baseline. Vary plot height and paragraph spacing.
    nlines=sum(map(len,paras))
    end=1609-73*(len(idea)-1)
    first=end-142-(nlines-1)*72-(len(paras)-1)*48
    check(first>=1055,'正文与结论过长，请精简或拆成两页')
    graph_end=min(930,first-359)
    if first-graph_end>388:
        first-=min(132,(first-graph_end-359)*.60)
    d.rect(0,0,1600,2000,'#FFFFFF')
    d.label(89,96,f'{index:02d} / {count:02d}',36,accent,600,MONO)
    plot(d,g,graph_end)
    if editorial:
        d.line(89,graph_end+27,1511,graph_end+27,accent,2.3)
    d.label(86,graph_end+148,title,107 if editorial else 114,INK,800 if editorial else 900,SERIF if editorial else SANS,width=1400,floor=83)
    d.label(90,graph_end+231,card['subtitle'],43,accent if editorial else GREY,400,SANS,width=1400,floor=36)
    y=first
    for lines in paras:
        for s in lines:
            d.label(90,y,s,47,INK,400,SERIF,width=1410,floor=45)
            y+=72
        y+=48
    for i,s in enumerate(idea):
        d.label(90,end+73*i,s,54,INK,700,SERIF,width=1410,floor=51)
    d.rect(89,1704,1422,166,wash,0 if editorial else 27)
    d.mid(203,1801,card['verb'],36,accent,700,SANS,184,31)
    d.line(317,1734,317,1840,RULE,2.5)
    for i,s in enumerate(action):
        d.label(360,1801-30*(len(action)-1)+60*i,s,41,INK,400,SERIF,width=1110,floor=39)
    d.label(89,1932,series_name,32,GREY,400,SANS,width=590)
    d.label(1511,1932,card['source'],32,GREY,400,SANS,'end',788)
    desc=txt(g['alt'])
    contents='\n'.join(d.out)
    svg=('<svg xmlns="http://www.w3.org/2000/svg" role="img" width="1600" height="2000" '
         'viewBox="0 0 1600 2000" xml:lang="zh-CN">\n'
         f'<title>{escape(title)}</title><desc>{escape(desc)}</desc>\n{contents}\n</svg>')
    ElementTree.fromstring(svg)
    return svg

def render(data):
    pages=[]
    cards=seq(data['cards'],1,99,'cards')
    for i,card in enumerate(cards,1):
        try:
            pages.append(page(card,txt(data['series']),i,len(cards)))
        except KeyError as e:
            raise ValueError(f'第 {i} 页缺少字段或选项无效 {e}') from e
        except (ValueError,TypeError,AttributeError,OverflowError,ElementTree.ParseError) as e:
            raise ValueError(f'第 {i} 页 {e}') from e
    return pages

def document(pages,title):
    template=(BASE/'assets/cards/reader.html').read_text(encoding='utf-8')
    body='\n'.join('<article><div class="paper">'+svg+'</div><nav><button data-kind="svg">保存 SVG</button><button data-kind="png">保存 PNG</button></nav></article>' for svg in pages)
    return re.sub(r'@@(TITLE|PAGES)@@',lambda m: escape(title) if m[1]=='TITLE' else body,template)

def main():
    ap=argparse.ArgumentParser(description='技术图文卡片 · 本地排版与导出')
    ap.add_argument('file',type=Path,help='UTF-8 的卡片 JSON')
    ap.add_argument('-o','--out',type=Path,default=Path('cards-out'))
    ap.add_argument('--figures-only',action='store_true',help='只从 figures 数组生成独立 SVG')
    ap.add_argument('--figures',action='store_true',help='额外输出单独的配图 SVG')
    ap.add_argument('--png',action='store_true')
    ap.add_argument('--pdf',action='store_true')
    ap.add_argument('--check',action='store_true',help='只检查输入及排版容量')
    args=ap.parse_args()
    try:
        raw=args.file.read_text(encoding='utf-8-sig')
        data=json.loads(raw)
        if args.figures_only:
            check(not (args.figures or args.png or args.pdf),'独立配图模式仅输出 SVG，无需附加 --figures、--png 或 --pdf')
            pages=standalone(data['figures'])
        else:
            pages=render(data)
            if args.figures: figures=standalone([card['chart'] for card in data['cards']])
            html=document(pages,data['series'])
        if args.check:
            print(f'已检查 {len(pages)} 张图' if args.figures_only else f'已检查 {len(pages)} 页')
            return 0
        out=args.out.expanduser().resolve()
        check(not out.exists() or (out.is_dir() and not any(out.iterdir())),
              '输出目录须为空，请用 -o 指定新目录，避免覆盖已有作品')
        out.mkdir(parents=True,exist_ok=True)
        if args.figures_only:
            for i,svg in enumerate(pages,1):
                (out/f'{i:02d}-figure.svg').write_text(svg,encoding='utf-8')
            print(f'{len(pages)} 张独立配图已生成于 {out}')
            return 0
        for i,svg in enumerate(pages,1):
            (out/f'{i:02d}.svg').write_text(svg,encoding='utf-8')
            if args.figures: (out/f'{i:02d}-figure.svg').write_text(figures[i-1],encoding='utf-8')
        (out/'index.html').write_text(html,encoding='utf-8')
        (out/'cards.json').write_text(raw,encoding='utf-8')
        print(f'{len(pages)} 页 SVG、HTML 和源稿已生成于 {out}')
    except (OSError,ValueError,KeyError,TypeError,AttributeError,OverflowError,ElementTree.ParseError) as e:
        print(f'输入或排版错误 · {e}',file=sys.stderr)
        return 2
    if args.png or args.pdf:
        try:
            exports(out,len(pages),args.png,args.pdf)
            print('附加导出完成')
        except Exception as e:
            print(f'附加导出失败 · {str(e)[:350]}\n请打开 {out/"index.html"} 另存图片或打印。',file=sys.stderr)
            return 3
    return 0

if __name__=='__main__':
    sys.exit(main())
