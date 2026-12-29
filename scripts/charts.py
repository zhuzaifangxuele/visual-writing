"""Shared chart primitives for article illustrations, card panels and standalone SVG."""
import math, re, statistics, unicodedata
import editorial
from xml.etree import ElementTree
from xml.sax.saxutils import escape

INK, DARK, GREY, RULE, PAPER = '#0B0B0B', '#2B2F36', '#636C78', '#ADB3B8', '#F4F4F2'
GREEN, MINT, RED, ROSE = '#205F4B', '#DEF1E8', '#C62828', '#FDE7E7'
SANS = "'Segoe UI', Inter, 'Microsoft YaHei', 'Noto Sans SC', 'PingFang SC', sans-serif"
SERIF = "'Times New Roman', Cambria, Georgia, 'Noto Serif SC', SimSun, serif"
MONO = "'SFMono-Regular', Consolas, 'DejaVu Sans Mono', 'Noto Sans Mono CJK SC', monospace"
CLOSE = '。，、；：？！）】》」』”’….,!?;:%)]'
OPEN = '（【《「『“‘(['

def check(ok, msg):
    if not ok:
        raise ValueError(msg)

def txt(v):
    check(isinstance(v, str) and v.strip(), '需要非空文本，请检查缺失或空白字段')
    check(not re.search(r'[\x00-\x08\x0b-\x1f]', v), '文本含有控制字符')
    return v.strip()

def seq(v, low, high, name):
    check(isinstance(v, list) and low <= len(v) <= high, f'{name} 需要 {low} 至 {high} 项')
    return v

def num(v):
    check(type(v) in (int,float) and math.isfinite(v) and v>=0, f'需使用非负有限数值，收到 {v!r}')
    return v

def fmt(n):
    if n == 0: return '0'
    if abs(n) < .001 or abs(n) >= 1e7: return format(n,'.4g')
    return format(n,',.3f').rstrip('0').rstrip('.')

def approx(s):
    # Conservative em widths. Never expand a short line to fill the column.
    def weight(c):
        if unicodedata.combining(c): return 0
        if ord(c)>127: return 1.01
        if c in ' .,:;!|ijlI': return .365
        if c in 'WMmw@%': return .97
        return .735 if c.isupper() else .62
    return sum(map(weight, s))

def wrap(s, size, width, limit):
    lines=[]
    for paragraph in txt(s).split('\n'):
        tokens = re.findall(r"\d+(?:\.\d+)?\s?(?:毫秒|微秒|纳秒|分钟|小时|秒|[kmnμ]?s\b|[GMK]?B\b|%)|[A-Za-z0-9_+./%#-]+|.", paragraph.strip())
        line=''
        for tok in tokens:
            if approx(line+tok)*size>width and line:
                carry=''
                if tok[0] in CLOSE or line[-1] in OPEN:
                    # Move an intact last token with the following punctuation.
                    m=re.search(r'[A-Za-z0-9_+./%#-]+$|.$',line)
                    taken=len(m.group())
                    if tok[0] in CLOSE:
                        prior=re.search(r'(?:\d+(?:\.\d+)?\s?)?(?:毫秒|微秒|纳秒|分钟|小时|[kmnμ]?s|[GMK]?B)$',line)
                        if prior: taken=max(taken,len(prior.group()))
                    line, carry = line[:-taken], line[-taken:]
                if line.strip(): lines.append(line.strip())
                line=carry
            line=(line+tok).lstrip()
        if line.strip(): lines.append(line.strip())
    if len(lines)>1 and approx(lines[-1])<4 and approx(lines[-2])>10:
        prev=lines[-2]
        for pos in range(len(prev)-5, max(1,len(prev)-12),-1):
            if (prev[pos] not in CLOSE and prev[pos-1] not in OPEN and
                not re.search(r'[a-zA-Z0-9_.-]',prev[pos-1:pos+1]) and
                approx(prev[pos:]+lines[-1])*size<=width):
                lines[-2:]=[prev[:pos].strip(),(prev[pos:]+lines[-1]).strip()]
                break
    check(all(approx(line)*size <= width+1 for line in lines),'单个词或数值超宽，请缩短')
    check(0<len(lines)<=limit, f'“{s[:18]}…”需精简至 {limit} 行内或拆页')
    return lines

class Drawing:
    def __init__(self, compact=False):
        self.compact=compact
        self.in_plot=False
        self.out=[]
    def rect(self,x,y,w,h,fill,r=0,edge='none',sw=0,dash='none'):
        self.out.append(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{r:g}" fill="{fill}" stroke="{edge}" stroke-width="{sw}" stroke-dasharray="{dash}"/>')
    def circle(self,x,y,r,c,edge='none',sw=0,dash='none'):
        self.out.append(f'<circle cx="{x:g}" cy="{y:g}" r="{r:g}" fill="{c}" stroke="{edge}" stroke-width="{sw}" stroke-dasharray="{dash}"/>')
    def line(self,x,y,X,Y,c=RULE,sw=3,dash='none'):
        self.out.append(f'<line x1="{x:g}" y1="{y:g}" x2="{X:g}" y2="{Y:g}" stroke="{c}" stroke-width="{sw}" stroke-dasharray="{dash}"/>')
    def label(self,x,y,s,size=34,c=DARK,bold=500,font=SANS,anchor='start',width=None,floor=29):
        s=txt(s)
        check('\n' not in s, f'单行标签不能换行 “{s[:20]}”')
        if width and (self.compact or self.in_plot):
            # Labels are viewed at column width. Respect the original slot and vertical clearance.
            size=round(size*(1.35 if self.compact else 1.18))
        if width:
            size=min(size, int(width/max(approx(s),.1)))
            check(size>=floor, f'标签过长 “{s[:24]}”，请缩短')
        self.out.append(f'<text x="{x:g}" y="{y:g}" text-anchor="{anchor}" font-size="{size}" font-weight="{bold}" font-family="{font}" fill="{c}">{escape(s)}</text>')
    def mid(self,x,y,s,size=34,c=DARK,bold=500,font=SANS,width=1200,floor=29):
        self.label(x,y,s,size,c,bold,font,'middle',width,floor)

def series(d,g,top,bottom):
    rows=seq(g['rows'],2,2,'series.rows')
    unit=txt(g['unit'])
    lim=num(g['limit'])
    check(lim>0,'时限须大于零')
    vals=[[num(v) for v in seq(rr['values'],2,48,'values')] for rr in rows]
    check(len(vals[0])==len(vals[1]),'并排的序列需要相同样本量，避免截断样本')
    peak=max(lim,max(map(max,vals)))
    base=bottom-74
    scale=(base-top-72)/peak
    for i,(row,vs) in enumerate(zip(rows,vals)):
        left=162+685*i
        stride=585/len(vs)
        w=stride*.68
        d.line(left,base,left+585,base)
        y=base-lim*scale
        d.line(left,y,left+585,y,GREY,2.8,'11 9')
        if i==0:
            d.label(left,top+30,'时限 '+fmt(lim)+' '+unit+'（虚线）',32,GREY,500,SANS,width=355)
        j=vs.index(max(vs))
        for k,n in enumerate(vs):
            x=left+stride*(k+.5)
            if n>0:
                d.rect(x-w/2,base-n*scale,w,n*scale,RED if n>lim else GREEN,min(5,w/3))
        if vs[j]>lim:
            # Keep peak annotations above the bars.
            d.label(left+585,top+30,('第 '+str(j+1)+' 条 · ' if i and vs.count(vs[j])==1 else '')+fmt(vs[j])+' '+unit,32,RED,700,SANS,'end',550 if i else 210)
        d.mid(left+292,base+64,txt(row['name'])+'  ·  均值 '+fmt(statistics.mean(vs))+' '+unit,38,DARK,700,SANS,595)

def bars(d,g,top,bottom):
    rows=seq(g['rows'],2,5,'bars.rows')
    vs=[num(r['value']) for r in rows]
    check(max(vs)>0,'全零数据建议改用文字说明')
    h=(bottom-top)/len(rows)
    unit=txt(g['unit'])
    for i,(r,v) in enumerate(zip(rows,vs)):
        y=top+h*(i+.5)
        w=745*v/max(vs)
        b=min(56,h*.49)
        d.label(158,y+12,r['name'],36,DARK,600,SANS,width=314)
        if w: d.rect(495,y-b/2,w,b,{'accent':GREEN,'warn':RED,'base':RULE}[r.get('tone','base')],min(w/2,8))
        d.label(516+w,y+12,fmt(v)+' '+unit,34,DARK,700,SANS,width=216)
    d.line(494,top+5,494,bottom-5,GREY,2)

def nested(d,g,top,bottom):
    layers=seq(g['layers'],2,4,'nested.layers')
    n=len(layers)
    h=(bottom-top)/n
    for i,r in enumerate(layers):
        last=i==n-1
        y=top+i*h
        w=1282-i*696/(n-1)
        d.rect(158,y,w,bottom-y,GREEN if last else ['#FFFFFF','#F0FBF3',MINT][i],20,GREEN,3.5)
        d.label(192,y+h*.5-8,r['name'],36,'white' if last else DARK,700,SANS,width=w-68)
        d.label(192,y+h*.5+36,r['note'],31,'white' if last else GREY,500,SANS,width=w-68)

def dots(d,g,top,bottom):
    labs=seq(g['labels'],3,12,'dots.labels')
    rows=seq(g['rows'],2,2,'dots.rows')
    stride=1270/len(labs)
    h=(bottom-top-54)/2
    for i,r in enumerate(rows):
        y=top+i*h
        d.label(165,y+31,r['name'],34,DARK,700,SANS,width=1240)
        for j,val in enumerate(seq(r['values'],len(labs),len(labs),'dots.values')):
            cx=165+(j+.5)*stride
            cy=y+50+(h-71)/2
            w=stride-13
            d.rect(cx-w/2,y+50,w,h-71,MINT if val is not None else PAPER,15,GREEN if val is not None else GREY,3,'none' if val is not None else '10 9')
            if val is None:
                d.mid(cx,cy+11,'?',34,GREY,700,SANS)
            else:
                check(type(val)==int and 0<=val<=6,'点阵数值应为 0–6 的整数，缺失用 null')
                for a in range(val):
                    dx=(a%3-(min(3,val-a//3*3)-1)/2)*24
                    dy=(a//3-.5)*25 if val>3 else 0
                    d.circle(cx+dx,cy+dy,9.8,GREEN)
                if not val: d.mid(cx,cy+10,'0',30,GREEN,600,SANS)
            if i: d.mid(cx,bottom-5,labs[j],31,GREY,500,SANS,stride-9)

def network(d,g,top,bottom):
    n=g['count']
    check(type(n)==int and 3<=n<=8,'network.count 取 3–8 的整数')
    captions=seq(g['captions'],2,2,'network.captions')
    d.line(800,top+5,800,bottom,GREY,2.5,'12 12')
    cy=(top+bottom-57)/2
    ry=(bottom-top-154)/2
    for i,cx in enumerate([466,1134]):
        for j in range(n):
            a=2*math.pi*j/n-math.pi*.5
            x,y=cx+247*math.cos(a),cy+ry*math.sin(a)
            if not i: d.line(cx,cy,x,y,GREEN,5)
            d.circle(x,y,34,PAPER if i else DARK,RED if i else DARK,4)
        d.circle(cx,cy,76,PAPER if i else GREEN,GREY if i else GREEN,4,'12 11' if i else 'none')
        if not i: d.mid(cx,cy+11,g['hub'],35,'white',700,SANS,137)
        d.mid(cx,bottom-1,captions[i],34,RED if i else GREEN,600,SANS,610)

def steps(d,g,top,bottom):
    items=seq(g['items'],2,5,'steps.items')
    dx=1282/len(items)
    y=(top+bottom)*.5-6
    start=159+dx/2
    d.line(start,y,start+dx*(len(items)-1),y,RULE,5)
    for i,item in enumerate(items):
        cx=start+i*dx
        isfocus=item.get('focus',False)
        check(type(isfocus)==bool,'steps.focus 需要布尔值')
        color=GREEN if isfocus else DARK
        d.circle(cx,y,36 if isfocus else 31,color)
        d.mid(cx,y+11,str(i+1),32,'#FFFFFF',700,SANS)
        d.mid(cx,y-83,item['name'],40,color,700,SANS,dx-20,30)
        for j,line in enumerate(wrap(item['note'],32,dx-36,2)):
            d.mid(cx,y+112+j*47,line,32,GREY,500,SANS,dx-28)

def segments(d,g,top,bottom):
    names=seq(g['labels'],2,4,'segments.labels')
    k=g['focus']
    check(type(k)==int and 0<=k<len(names),'focus 是从 0 开始的区段下标')
    rows=seq(g['rows'],2,3,'segments.rows')
    unit=txt(g['unit'])
    vs=[[num(v) for v in seq(r['values'],len(names),len(names),'segments.values')] for r in rows]
    peak=max(map(sum,vs))
    check(peak>0,'分段合计应大于零')
    colors=['#B9C2C8','#6B7480','#DFE1E3','#353B42']
    colors[k]=GREEN
    for j,name in enumerate(names):
        x=160+1290*j/len(names)
        d.rect(x,top+1,28,28,colors[j],5)
        d.label(x+44,top+28,name,31,DARK,500,SANS,width=1290/len(names)-56)
    dy=(bottom-top-64)/len(rows)
    for i,(r,values) in enumerate(zip(rows,vs)):
        y=top+64+i*dy+dy/2
        d.label(160,y+12,r['name'],35,DARK,700,SANS,width=227)
        x=415
        for c,v in zip(colors,values):
            w=785*v/peak
            if v: d.rect(x,y-28,w,56,c,0)
            x+=w
        d.label(x+20,y+12,fmt(sum(values))+' '+unit,34,DARK,700,SANS,width=227)

KINDS={f.__name__:f for f in (series,bars,nested,dots,network,steps,segments)}


def plot(d,g,graph_end):
    if g['type'] in editorial.SCENES:
        return editorial.panel(d,g,graph_end)
    check(g['type'] in KINDS, '图形类型应为 '+', '.join([*KINDS,*editorial.SCENES]))
    d.in_plot=True
    d.out.append('<g class="diagram">')
    d.rect(89,136,1422,graph_end-136,PAPER,37)
    d.mid(800,216,g['heading'],39,DARK,700,SANS,1280,34)
    hint=g.get('hint')
    if hint: d.mid(800,276,hint,31,GREY,500,SANS,1280)
    top=304 if hint else 260
    bottom=graph_end-58
    check(bottom-top>=375,'图示空间不足，建议正文减少一行')
    KINDS[g['type']](d,g,top,bottom)
    d.out.append('</g>')
    d.in_plot=False

def standalone(charts):
    """Draw just the focal relationships without fabricating editorial copy."""
    result=[]
    for i,chart in enumerate(seq(charts,1,99,'figures'),1):
        try:
            if chart['type'] in editorial.SCENES:
                svg=editorial.standalone_svg(chart)
                ElementTree.fromstring(svg)
                result.append(svg)
                continue
            d=Drawing(compact=True)
            plot(d,chart,844)
            title=escape(txt(chart['heading']))
            alt=escape(txt(chart['alt']))
            inner=''.join(d.out)
            svg=('<svg xmlns="http://www.w3.org/2000/svg" role="img" width="1486" height="772" '
                 'viewBox="0 0 1486 772" xml:lang="zh-CN">'
                 f'<title>{title}</title><desc>{alt}</desc><g transform="translate(-57 -104)">{inner}</g></svg>')
            ElementTree.fromstring(svg)
            result.append(svg)
        except (KeyError,ValueError,TypeError,AttributeError,OverflowError,ElementTree.ParseError) as exc:
            raise ValueError(f'第 {i} 张配图字段错误或缺失 {exc}') from exc
    return result

