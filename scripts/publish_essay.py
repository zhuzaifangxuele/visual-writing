#!/usr/bin/env python3
"""Publish a UTF-8 editorial manuscript to reflowable HTML and two-column vector pages."""
import argparse, html, re, subprocess, sys
from svg_utils import load_art
from export import article_pdf
from editorial import PALETTES
from charts import SERIF, GREEN
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
INK='#171716'
FACE=SERIF
X=46
CW=297
BOTTOM=862
LH=25.5
esc=html.escape

def require(ok,msg):
    if not ok: raise ValueError(msg)

def rich(s):
    s=re.sub(r'\*\*(.+?)\*\*',r'<strong>\1</strong>',esc(s))
    return re.sub(r'\[([^\]]+)\]\((https?://[^\s)]+)\)',r'<a href="\2">\1</a>',s)

def plain(s):
    return re.sub(r'\[([^\]]+)\]\(https?://[^\s)]+\)',r'\1',s).replace('**','')

def parse(path):
    raw=path.read_text(encoding='utf-8-sig').strip()
    blocks=[re.sub(r'\s*\n\s*',' ',s.strip()) for s in re.split(r'\n[ \t]*\n',raw) if s.strip()]
    require(blocks and blocks[0].startswith('# '),'第一段用 # 标题，段落之间留空行')
    title=blocks[0][2:].strip()
    require(plain(title).strip(), '请填写文章标题')
    lead=[]; items=[]; n=0
    for b in blocks[1:]:
        if b.startswith('## '):
            n+=1
            items.append(('h',b[3:].strip(),n))
        elif b.startswith('> '):
            require(n and items[-1][0]!='h','请将准则放在论述之后')
            items.append(('r',b[2:].strip(),None))
        elif b.startswith('!['):
            m=re.fullmatch(r'!\[([^\]]+)\]\(([^)]+)\)',b)
            require(n and m,'插图须在小节内，写作 ![图意](相对路径.svg)')
            items.append(('f',m[1],load_art(path.parent,m[2])))
        elif n: items.append(('p',b,None))
        else: lead.append(b)
    require(lead and items and items[-1][0]!='h','需要导语、二级标题和正文')
    require(all(items[i+1][0]!='h' for i,a in enumerate(items[:-1]) if a[0]=='h'),'存在空小节')
    require(all(x[1] for x in items),'发现空白段落')
    return title,lead,items

def web(title,lead,items,theme='jade'):
    css=(ROOT/'assets/essays/reader.css').read_text(encoding='utf-8')
    if theme!='jade':
        accent,_,wash=PALETTES[theme]
        css+=f":root{{--green:{accent}}}fieldset{{background:{wash};border:0;padding:1em 1.1em}}legend{{display:none}}h2{{border:0}}"
        if theme=='ochre':
            css+="h1{text-align:center;font-weight:500;border-bottom:1px solid}h1 em{font-size:1.18em;font-weight:700}header p:first-of-type:first-letter{float:none;font-size:inherit;color:inherit;padding:0}"
    result=['<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
            f'<title>{esc(plain(title))}</title><style>{css}</style></head><body><main><header><h1>']
    for i,t in enumerate(title.split('**')):
        if t: result.append('<span>'+('<em>'+esc(t)+'</em>' if i%2 else esc(t))+'</span>')
    result+=['</h1>']+[f'<p>{rich(t)}</p>' for t in lead]+['</header><section>']
    for typ,t,arg in items:
        if typ=='h': result.append(f'<h2><span>{arg:02d}</span>{rich(t)}</h2>')
        if typ=='p': result.append('<p>'+rich(t)+'</p>')
        if typ=='f':
            result.append(f'<figure><label><input type="checkbox" aria-label="放大配图">'
                          f'<span class="art"><img alt="{esc(t)}" src="{arg[3]}"></span>'
                          '<span class="zoom"></span></label></figure>')
        if typ=='r': result.append('<fieldset><legend>准则</legend>'+rich(t)+'</fieldset>')
    return '\n'.join(result+['</section></main></body></html>'])

def width(s):
    return sum(1 if ord(c)>127 else .30 if c in ' il.:,;!|' else .91 if c in 'WwMm%' else .59 for c in s)

def wrap(s,em,first=None):
    tokens=re.findall(r'[A-Za-z0-9_+%/-]+(?:[:.][a-zA-Z0-9]+)*|.',plain(s))
    lines=[]; line=''
    for t in tokens:
        cap=first if first and len(lines)<2 else em
        require(width(t)<=em,'过长单词或路径请改成短标签 '+t[:20])
        if line and width(line+t)>cap+.03:
            carry=''
            if t in '，。？！、；：）”」》】….,!?;:)]' or line[-1] in '《“（「【(':
                m=re.search(r'[A-Za-z0-9_%/.+-]+$|.$',line)
                carry=m.group(); line=line[:-len(carry)]
            if line.strip(): lines.append(line.rstrip())
            line=carry
        line=(line+t).lstrip()
    if line: lines.append(line)
    if len(lines)>1 and width(lines[-1])<2.2:
        prev=lines[-2]
        if len(prev)>6 and all(ord(c)>127 for c in prev[-4:]) and prev[-3] not in '。！？、，）”》':
            lines[-2:]=[prev[:-3],prev[-3:]+lines[-1]]
    return lines

def text(x,y,t,size=15.5,color=INK,weight=400,align='start',space=0):
    return (f'<text x="{x:.2f}" y="{y:.2f}" fill="{color}" font-size="{size:g}" font-family="{FACE}" '
            f'font-weight="{weight}" text-anchor="{align}" letter-spacing="{space:.3f}">{esc(t)}</text>')

def rule(x,y,end,weight=.7):
    return f'<path d="M{x:g} {y:g}H{end:g}" stroke="{INK}" stroke-width="{weight}"/>'

def justified(x,y,line,size,available,last):
    space=(available-size*width(line))/max(1,len(line)-1)
    if last or space>size*.11: space=0
    return text(x,y,line,size,space=max(0,space))

def mast(title,lead,theme='jade'):
    accent=PALETTES[theme][0]
    out=[]; y=39
    require(title.count('**') in (0,2),'标题最多标一个重点')
    parts=[(i,t) for i,t in enumerate(title.split('**')) if t]
    if len(parts)==1 and width(parts[0][1])>13:
        parts=[(parts[0][0],t) for t in wrap(parts[0][1],13)]
    fs=min(49,625/max(width(t) for i,t in parts))
    require(fs>=30 and len(parts)<=3,'精简标题或调整 **重点行** 的断句')
    if theme=='blue':
        out.append(rule(X,y-13,674,3))
        y+=5
    for i,t in parts:
        if theme=='ochre':
            size=min(625/width(t),64 if i%2 else 40)
            out.append(text(360,y+size*.92,t,size,accent if i%2 else INK,700 if i%2 else 500,'middle'))
            y+=size*1.17
        else:
            out.append(text(X-2,y+fs*.92,t,fs,accent if i%2 else INK,600))
            y+=fs*1.13
    y+=16
    if theme=='jade': out.extend([rule(X,y,674,2),rule(X,y+5,674,.7)])
    else: out.append(rule(X,y,674,.9))
    y+=27
    for j,p in enumerate(lead):
        drop=theme!='ochre' and not j and len(p)>20 and '\u4e00'<=p[0]<='\u9fff'
        if drop: out.append(text(X-1,y+43,p[0],48,accent,700))
        ls=wrap(p[1:] if drop else p,628/18,571/18 if drop else None)
        for i,line in enumerate(ls):
            pad=57 if drop and i<2 else 0
            out.append(justified(X+pad,y+17,line,18,628-pad,i==len(ls)-1)); y+=28.5
        y+=10
    y+=7; out.append(rule(X,y,674,.65))
    require(y<=648,'导语过长，把论证放入编号章节')
    return ''.join(out),y+21

def figure(arg,x,y,uid):
    w,h,svg,_=arg
    inner=''.join(ET.tostring(el,encoding='unicode') for el in svg)
    inner=re.sub(r'(\bid="|url\(#)([\w.-]+)',lambda m:m[1]+uid+m[2],inner)
    return f'<g transform="translate({x} {y}) scale({CW/w})" font-family="{FACE}" fill="{INK}">{inner}</g>'

def units(items,theme='jade'):
    accent,_,wash=PALETTES[theme]
    # Flow line groups, keep short conclusions, figures and headings intact.
    out=[]
    for idx,(kind,t,arg) in enumerate(items):
        if kind=='h':
            lines=wrap(t,258/17.5)
            require(len(lines)<=2,'小标题最多两行 '+t)
            def head(x,y,lines=lines,n=arg):
                if theme!='jade':
                    return (text(x,y+29,f'{n:02d}',22,accent,600)
                            +''.join(text(x+39,y+28+25*i,q,17.5,INK,700) for i,q in enumerate(lines)))
                return (rule(x,y,x+CW,1.7)+text(x,y+31,f'{n:02d}',26,GREEN)+
                        ''.join(text(x+40,y+30+25*i,q,17.5,INK,700) for i,q in enumerate(lines)))
            out.append(('h',25*len(lines)+20,20,head))
        elif kind=='p':
            lines=wrap(t,CW/15.5)
            for i,s in enumerate(lines):
                out.append(('p',LH,8 if not i else 0,lambda x,y,s=s,last=i==len(lines)-1:justified(x,y+17,s,15.5,CW,last)))
        elif kind=='f':
            out.append(('f',CW*arg[1]/arg[0]+10,11,lambda x,y,a=arg,u=idx:figure(a,x,y,'g%d_'%u)))
        else:
            lines=wrap(t,(CW-26)/14.4)
            require(len(lines)<=6,'准则太长，请压缩或移入正文')
            h=22*len(lines)+28
            def box(x,y,ls=lines,h=h):
                if theme!='jade':
                    return (f'<rect x="{x}" y="{y}" width="{CW}" height="{h}" fill="{wash}"/>'
                            f'<path d="M{x} {y}v{h}" stroke="{accent}" stroke-width="2"/>'
                            +''.join(text(x+13,y+30+22*i,q,14.4) for i,q in enumerate(ls)))
                return (f'<path d="M{x+54} {y+7}H{x+CW}V{y+h}H{x}V{y+7}H{x+10}" stroke="{INK}" stroke-width=".9" fill="none"/>'
                        +text(x+16,y+11,'准 则',10.8,GREEN,700)+
                        ''.join(text(x+13,y+32+22*i,q,14.4) for i,q in enumerate(ls)))
            out.append(('r',h,14,box))
    return out


def arrange(U,top):
    # Minimize whitespace variance on each spread; penalize stranded lines.
    n=len(U)
    costs={0:(0,[])}
    for col in range(200):
        limit=BOTTOM-(top if col<2 else 82)
        after={}
        for a,(prev,breaks) in costs.items():
            y=0
            for i in range(a,n):
                typ,h,gap,_=U[i]; y+=h+(gap if i>a else 0)
                if y>limit: break
                b=i+1
                if typ=='h': continue
                penalty=0
                if b<n:
                    if U[b][0]=='r': penalty+=4600
                    if typ=='p' and U[b][0]=='p' and U[b][2]==0:
                        penalty+=850
                        if i==a or gap or i==0 or U[i-1][0]!='p': penalty+=15800
                        if b+1==n or U[b+1][0]!='p' or U[b+1][2]: penalty+=15800
                    if i==a and col>=2: penalty+=6000
                cost=prev+(limit-y)**2+penalty
                if b not in after or cost<after[b][0]: after[b]=(cost,breaks+[(a,b,y)])
        if n in after and (col%2 or (col==0 and (n<5 or len(after)==1))): return after[n][1]
        if not after and col<2: after={0:(0,[(0,0,0),(0,0,0)][:col+1])}
        require(after,'无法分页，请缩短导语、准则或小标题')
        costs=after
    raise ValueError('请将超长稿件分卷处理')

def spreads(title,lead,items,theme='jade'):
    accent=PALETTES[theme][0]
    intro,first=mast(title,lead,theme)
    u=units(items,theme); columns=arrange(u,first)
    for start in range(0,len(columns),2):
        top=first if start==0 else 82
        header=plain(title)
        out=[f'<svg xmlns="http://www.w3.org/2000/svg" width="720pt" height="900pt" viewBox="0 0 720 900"><title>{esc(header)}</title><rect width="720" height="900" fill="#fff"/>']
        if start==0: out.append(intro)
        elif theme=='ochre':
            out.extend([text(360,46,header,min(11,500/width(header)),INK,500,'middle',1.5),
                        text(360,882,f'—  {start//2+1}  —',13,accent,500,'middle')])
        else:
            out.extend([text(X,50,header,min(12,550/width(header))),text(674,51,str(start//2+1),16,accent,400,'end'),rule(X,62,674)])
        pair=columns[start:start+2]
        if len(pair)==2:
            end=min(BOTTOM,top+max(h+min(6*sum(q[2]>0 for q in u[a+1:b]),BOTTOM-top-h) for a,b,h in pair)+5)
            divider=accent if theme=='ochre' else INK
            out.append(f'<path d="M360 {top}V{end}" stroke="{divider}" stroke-width=".8"/>')
        for j,(a,b,total) in enumerate(pair):
            x=X+j*331
            y=top
            plus=min(6,max(0,(BOTTOM-top-total)/max(1,sum(q[2]>0 for q in u[a+1:b]))))
            for i in range(a,b):
                kind,h,gap,draw=u[i]
                if i!=a and gap: y+=gap+plus
                out.append(draw(x,y)); y+=h
        out.append('</svg>')
        data='\n'.join(out); ET.fromstring(data)
        yield data

def main():
    parser=argparse.ArgumentParser(description='图解长文排版')
    parser.add_argument('manuscript',type=Path)
    parser.add_argument('-o','--out',type=Path,default=Path('article-out'))
    parser.add_argument('--theme',choices=tuple(PALETTES),default='jade',help='jade 墨绿 / ochre 赭金 / blue 靛蓝')
    parser.add_argument('--check',action='store_true')
    parser.add_argument('--pdf',action='store_true')
    parser.add_argument('--html-only',action='store_true')
    args=parser.parse_args()
    require(not(args.html_only and args.pdf),'--html-only 与 --pdf 不能同时使用')
    data=parse(args.manuscript.resolve())
    html_content=web(*data,theme=args.theme)
    pages=[] if args.html_only else list(spreads(*data,theme=args.theme))
    print('章节',sum(k=='h' for k,t,arg in data[2]),'插图',sum(k=='f' for k,t,arg in data[2]),'印刷页',len(pages))
    if args.check: return
    out=args.out.resolve()
    require(not out.exists() or (out.is_dir() and not any(out.iterdir())),'请指定新的输出目录')
    out.mkdir(parents=True,exist_ok=True)
    (out/'article.html').write_text(html_content,encoding='utf-8')
    paths=[]
    for i,p in enumerate(pages,1):
        path=out/f'page-{i:02d}.svg'; paths.append(path)
        path.write_text(p,encoding='utf-8')
    if args.pdf: article_pdf(out,paths)
    print(out)

if __name__=='__main__':
    try: main()
    except (ValueError,OSError,KeyError,TypeError,ET.ParseError,subprocess.SubprocessError) as e:
        sys.exit('排版失败 · '+str(e))
