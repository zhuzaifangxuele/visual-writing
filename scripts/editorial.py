"""Editorial line illustrations. SVG primitives only; input is always data."""
from math import sqrt, isfinite, cos, sin, pi
from xml.sax.saxutils import escape

INK = '#1D1B18'
WHITE = '#FFFFFF'
FACE = "'Times New Roman', Cambria, Georgia, 'Noto Serif SC', SimSun, serif"
PALETTES = {'ochre': ('#896322','#EADFC5','#F7F2E6'),
            'blue': ('#294A7B','#D6E1F1','#EFF3F9'),
            'jade': ('#205F4B','#CFDFD7','#F0F6F3')}


def ensure(ok, msg):
    if not ok:
        raise ValueError(msg)


def pair(v, n=2):
    ensure(isinstance(v, list) and len(v)==n, f'需要 {n} 项')
    return v


def clean(v):
    ensure(isinstance(v,str) and v.strip() and all(ord(c)>=32 for c in v),'需要非空的单行文字')
    return v.strip()


def number(v):
    ensure(type(v) in (int,float) and isfinite(v) and v>0,'请填写正数')
    return v


class Plate:
    def __init__(self, theme):
        ensure(theme in PALETTES,'theme 可用 ochre / blue / jade')
        self.accent,self.tint,self.paper=PALETTES[theme]
        self.parts=[]

    def line(self,x,y,u,v,color=INK,weight=2,dash='none'):
        self.path(f'M{x} {y}L{u} {v}',color,weight,'none',dash)

    def path(self,p,color=INK,weight=2,fill='none',dash='none'):
        self.parts.append(f'<path d="{p}" stroke="{color}" stroke-width="{weight}" fill="{fill}" stroke-linejoin="round" stroke-linecap="round" stroke-dasharray="{dash}"/>')

    def dot(self,x,y,r,fill=WHITE,stroke=INK,weight=2):
        self.parts.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{weight}"/>')

    def label(self,x,y,text,span,size=25,color=INK,bold=500,anchor='middle'):
        text=clean(text)
        em=sum(1.02 if ord(c)>127 else .97 if c in 'MWmw%' else .34 if c in ' .il:' else .69 for c in text)
        sz=min(size,span/em)
        ensure(sz>=21,f'标签「{text}」过长，请缩成短语或手绘')
        self.parts.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="{FACE}" font-weight="{bold}" font-size="{sz:.2f}" fill="{color}">{escape(text)}</text>')

    def arrow(self,x,y,u,v,color=INK,dash='none',style='triangle',weight=2.3):
        # style: triangle (default, existing presets), open (two-stroke V),
        # fine (light line-art), none (plain connector with no head).
        length=((u-x)**2+(v-y)**2)**.5 or 1
        a,b=(u-x)/length,(v-y)/length
        if style=='triangle':
            self.line(x,y,u-12*a,v-12*b,color,weight,dash)
            self.tip(u,v,a,b,color)
        elif style=='open':
            self.line(x,y,u-2*a,v-2*b,color,weight,dash)
            self.line(u-11*a-5*b,v-11*b+5*a,u,v,color,weight)
            self.line(u-11*a+5*b,v-11*b-5*a,u,v,color,weight)
        elif style=='fine':
            w=max(1.4,weight-0.5)
            self.line(x,y,u-7*a,v-7*b,color,w,dash)
            self.line(u-9*a-4*b,v-9*b+4*a,u,v,color,w)
            self.line(u-9*a+4*b,v-9*b-4*a,u,v,color,w)
        elif style=='none':
            self.line(x,y,u,v,color,weight,dash)
        else:
            raise ValueError('箭头样式可用 triangle / open / fine / none')

    def tip(self,x,y,a=1,b=0,color=INK):
        self.path(f'M{x} {y}l{-14*a+6*b} {-14*b-6*a}l{-12*b} {12*a}Z',color,2.3,WHITE)

    def stroke(self,pts,color=INK,weight=2,dash='none'):
        """Freeform polyline, no fill."""
        ensure(len(pts)>=2,'折线至少两个点')
        d='M'+'L'.join(f'{x} {y}' for x,y in pts)
        self.path(d,color,weight,'none',dash)

    def polygon(self,pts,fill=WHITE,color=INK,weight=2,dash='none'):
        """Closed editable outline filled with fill."""
        ensure(len(pts)>=3,'多边形至少三个点')
        d='M'+'L'.join(f'{x} {y}' for x,y in pts)+'Z'
        self.path(d,color,weight,fill,dash)

    def icon(self,name,x,y,scale=1,fill=WHITE):
        # name may be a built-in key or a callable(p, fill) drawn in place.
        fn=name if callable(name) else ICONS.get(name)
        ensure(fn is not None, '可用物件 '+', '.join(sorted(ICONS))+'，或传入绘制函数')
        self.parts.append(f'<g transform="translate({x} {y}) scale({scale})">')
        fn(self,fill)
        self.parts.append('</g>')


def sheet(p,f):
    p.path('M-26 -35H10L26 -19V35H-26Z',INK,2.4,f)
    p.path('M10 -34V-19H25',WHITE if f==p.accent else INK,2)
    for y,w in [(-9,14),(1,15),(11,15),(21,5)]:
        p.line(-15,y,w,y,WHITE if f==p.accent else INK,1.6)


def person(p,f):
    p.dot(0,-17,12,f,INK,2.6)
    p.path('M-23 29Q-23 1 0 1T23 29Z',INK,2.6,f)


def loaf(p,f):
    p.path('M-34 16V2C-34 -25 34 -25 34 2V16Q34 21 29 21H-29Q-34 21 -34 16Z',INK,2.5,f)
    for x in (-16,-3,10):
        p.path(f'M{x} -14q2 7 9 11',WHITE if f==p.accent else INK,2)
    p.line(-33,13,33,13,INK,1.6)


def screen(p,f):
    p.path('M-33 -26H33V17H-33Z',INK,2.5,f)
    p.path('M-10 17L-13 27H13L10 17M-22 27H22',INK,2.3)
    p.path('M-21 -14L-12 -6L-21 2M-5 3H12',WHITE if f==p.accent else INK,2.4)


def parcel(p,f):
    p.path('M0 -32L31 -17V17L0 33L-31 17V-17Z',INK,2.6,f)
    seam=WHITE if f==p.accent else INK
    p.path('M-30 -16L0 -1L30 -16M0 -1V31M-16 -24L15 -9V3',seam,2.2)
    p.path('M-23 7L-11 13',seam,2)


def book(p,f):
    p.path('M-25 -26Q-25 -34 -16 -34H24V24H-16Q-25 24 -25 31Z',INK,2.3,f)
    p.path('M24 24H-16C-27 24 -27 36 -16 36H25L24 24Z',INK,2.1,WHITE)
    p.path('M-15 -34V23M-11 30H24',INK,1.6)
    p.line(-7,-13,16,-13)
    p.line(-7,-5,9,-5)


def key(p,f):
    p.path('M-2 -7A17 17 0 1 0 -2 7H11V15H20V7H31V-7Z',INK,2.6,f)
    p.dot(-23,0,4,WHITE)


def house(p,f):
    p.path('M-29 28V-5L0 -31L29 -5V28Z',INK,2.6,f)
    p.path('M-8 28V5H8V28M-35 0L0 -31L35 0',INK,2.4)
    p.dot(0,-9,4,WHITE)


def repo(p,f):
    p.line(0,-26,0,24,INK,2.4)
    for y in (-26,0,24):
        p.dot(0,y,6,f,INK,2.2)
    p.path('M0 -10C18 -10 22 0 22 12',INK,2.4)
    p.dot(22,18,6,f,INK,2.2)


def stamp(p,f):
    p.path('M-24 26H24',INK,2.8)
    p.path('M-14 26V12H14V26',INK,2.4,f)
    p.dot(0,-8,14,f,INK,2.4)
    p.dot(0,-8,4,WHITE,INK,1.6)


def db(p,f):
    p.path('M-26 -18V18C-26 28 26 28 26 18V-18',INK,2.4,f)
    p.path('M-26 -18C-26 -28 26 -28 26 -18C26 -8 -26 -8 -26 -18Z',INK,2.4,p.tint if f==p.accent else WHITE)
    p.path('M-26 0C-26 10 26 10 26 0',INK,1.8)


def magnifier(p,f):
    p.dot(-8,-8,17,f,INK,2.8)
    p.line(5,5,26,26,INK,3.2)


def shield(p,f):
    p.path('M0 -31L26 -21V4C26 18 12 28 0 33C-12 28 -26 18 -26 4V-21Z',INK,2.6,f)
    p.path('M-10 1L-2 9L12 -7',WHITE if f==p.accent else p.accent,3)


def globe(p,f):
    p.dot(0,0,26,f,INK,2.5)
    p.path('M-26 0H26',INK,2)
    p.path('M0 -26C-14 -12 -14 12 0 26C14 12 14 -12 0 -26Z',INK,2)
    p.path('M-22 -12C-10 -6 10 -6 22 -12M-22 12C-10 6 10 6 22 12',INK,1.8)


def hub(p,f):
    p.line(0,0,-24,-20,INK,2.2); p.line(0,0,24,-20,INK,2.2)
    p.line(0,0,-26,8,INK,2.2); p.line(0,0,20,22,INK,2.2)
    for x,y in ((-24,-20),(24,-20),(-26,8),(20,22)):
        p.dot(x,y,7,f,INK,2.2)
    p.dot(0,0,10,p.accent,INK,2.2)


def branch(p,f):
    p.dot(-18,-20,6,f,INK,2.2)
    p.dot(-18,20,6,f,INK,2.2)
    p.dot(18,0,6,f,INK,2.2)
    p.path('M-18 -14V14',INK,2.4)
    p.path('M-18 0C-2 0 -4 0 12 0',INK,2.4)


def tree(p,f):
    p.line(0,22,0,-4,INK,2.6)
    p.path('M0 -4C-8 -12 -18 -12 -22 -6M0 -4C8 -12 18 -12 22 -6M0 6C-8 0 -16 2 -20 8M0 6C8 0 16 2 20 8',INK,2.2)
    p.dot(0,-28,14,f,INK,2.4)
    p.dot(-24,-8,7,f,INK,2.2)
    p.dot(24,-8,7,f,INK,2.2)


def lifebuoy(p,f):
    p.dot(0,0,26,f,INK,2.5)
    p.dot(0,0,12,WHITE,INK,2.2)
    for a in (45,135,225,315):
        r=a*pi/180
        p.line(12*cos(r),12*sin(r),26*cos(r),26*sin(r),INK,2.4)


def folder(p,f):
    p.path('M-28 -22H-6L2 -14H28V24H-28Z',INK,2.4,f)
    p.line(-20,-4,20,-4,INK,1.8)


def tag(p,f):
    p.path('M-28 -18H4L28 0L4 18H-28Z',INK,2.4,f)
    p.dot(-16,0,5,WHITE,INK,2)


def vendor(p,f):
    p.path('M-28 4H28V26H-28Z',INK,2.4,f)
    p.path('M-32 -4L-24 -24H24L32 -4Z',INK,2.4,f)
    p.path('M-9 26V10H9V26',INK,2.2)


def team(p,f):
    p.dot(-10,-16,10,f,INK,2.4)
    p.path('M-28 26C-28 10 -24 0 -10 0C4 0 8 10 8 26Z',INK,2.4,f)
    p.dot(16,-10,9,p.tint if f==p.accent else WHITE,INK,2.2)
    p.path('M4 26C4 12 16 8 22 14C28 20 28 24 28 26Z',INK,2.2,f)


def institution(p,f):
    p.path('M-30 26H30M-28 26V2H28V26',INK,2.4,f)
    p.path('M-34 2L0 -28L34 2Z',INK,2.4,f)
    for x in (-18,-6,6,18):
        p.line(x,6,x,22,INK,2.2)


def megaphone(p,f):
    p.path('M-30 4L10 -18H18V22H10L-30 0Z',INK,2.4,f)
    p.path('M18 -8C28 -8 28 12 18 12',INK,2.4)
    p.path('M-16 12V26H-6V15',INK,2.4,f)


def doc_code(p,f):
    p.path('M-26 -32H10L26 -16V32H-26Z',INK,2.4,f)
    p.path('M10 -32V-16H25',INK,2)
    p.path('M-10 -2L-18 6L-10 14M10 -2L18 6L10 14M2 -6L-2 18',INK,2.2)


def check(p,f):
    p.dot(0,0,26,f,INK,2.5)
    p.path('M-12 1L-3 10L14 -9',p.accent if f!=p.accent else WHITE,3.2)


def ban(p,f):
    p.dot(0,0,26,f,INK,2.5)
    p.line(-18,-18,18,18,INK,3)


def gear(p,f):
    pts=[]
    for i in range(16):
        r=25 if i%2==0 else 18
        a=i*pi/8
        pts.append((round(r*cos(a),1),round(r*sin(a),1)))
    p.polygon(pts,f,INK,2.2)
    p.dot(0,0,7,WHITE,INK,2)


def gauge(p,f):
    p.path('M-28 16A30 30 0 0 1 28 16',INK,2.8,f)
    p.line(0,16,-13,-8,INK,3.2)
    p.dot(0,16,5,INK,INK,2)


def trend(p,f):
    p.path('M-26 24V-24M-26 24H28',INK,2.4)
    p.path('M-21 12L-8 0L2 8L22 -14',p.accent,3)
    p.dot(22,-14,4,p.accent,INK,1.6)


def flame(p,f):
    p.path('M0 -30C14 -14 22 0 16 14C10 26 -10 26 -16 14C-20 4 -10 -4 -4 -10C-2 -4 2 0 4 2C4 -12 6 -22 0 -30Z',INK,2.4,f)
    p.path('M0 12C6 6 8 12 5 18C2 22 -4 22 -6 18C-8 14 -4 10 0 12Z',INK,1.8)


def signpost(p,f):
    p.line(0,-26,0,26,INK,2.6)
    p.path('M-26 -18H18L28 -10L18 -2H-26Z',INK,2.4,f)
    p.path('M26 4H-18L-28 12L-18 20H26Z',INK,2.4,f)


def feed(p,f):
    p.dot(-18,20,5,INK,INK,2)
    p.path('M-18 2A18 18 0 0 1 0 20',INK,2.8)
    p.path('M-18 -16A36 36 0 0 1 20 20',INK,2.8)


def inbox(p,f):
    p.path('M-28 -18H28V18H-28Z',INK,2.4,f)
    p.path('M-28 4H-8L-2 12H2L8 4H28',INK,2.4)


def target(p,f):
    p.dot(0,0,26,'none',INK,2.4)
    p.dot(0,0,15,f,INK,2.2)
    p.dot(0,0,5,p.accent,INK,2)


def clipboard(p,f):
    p.path('M-22 -26H22V28H-22Z',INK,2.4,f)
    p.path('M-9 -32H9V-20H-9Z',INK,2.2,f)
    p.line(-12,-2,12,-2,INK,1.8)
    p.line(-12,9,8,9,INK,1.8)


def wrench(p,f):
    p.path('M8 -26A14 14 0 0 0 -6 -6C-6 0 -2 4 -8 10L-24 26L-26 24L-12 8C-6 2 -10 -2 -8 -8A14 14 0 0 0 8 -26Z',INK,2.4,f)
    p.dot(4,-22,4,WHITE,INK,1.8)


def calendar(p,f):
    p.path('M-24 -22H24V26H-24Z',INK,2.4,f)
    p.path('M-24 -8H24',INK,2.2)
    p.path('M-12 -30V-16M12 -30V-16',INK,2.2)


def mail(p,f):
    p.path('M-28 -18H28V18H-28Z',INK,2.4,f)
    p.path('M-28 -18L0 4L28 -18',INK,2.2)


def alert(p,f):
    p.path('M0 -30L30 26H-30Z',INK,2.6,f)
    p.line(0,-10,0,10,INK,3)
    p.dot(0,18,3,INK,INK,2)


def layers(p,f):
    p.polygon([(-26,-16),(0,-28),(26,-16),(0,-4)],f,INK,2.2)
    p.path('M-26 0L0 12L26 0',INK,2.2)
    p.path('M-26 14L0 26L26 14',INK,2.2)


def container(p,f):
    p.path('M-28 -22H28V24H-28Z',INK,2.4,f)
    p.path('M-28 -22L-20 -32H20L28 -22',INK,2.2,f)
    p.line(-28,6,28,6,INK,2)
    p.line(-10,15,10,15,INK,2)


def clock(p,f):
    p.dot(0,0,26,f,INK,2.5)
    p.path('M0 -16V0L12 8',INK,2.6)


def lock(p,f):
    p.path('M-22 0H22V28H-22Z',INK,2.5,f)
    p.path('M-13 0V-10A13 13 0 0 1 13 -10V0',INK,2.5)
    p.dot(0,14,4,WHITE,INK,2)


ICONS={'sheet':sheet,'person':person,'loaf':loaf,'screen':screen,'parcel':parcel,
       'book':book,'key':key,'house':house,
       'repo':repo,'stamp':stamp,'db':db,'magnifier':magnifier,'shield':shield,
       'globe':globe,'hub':hub,'branch':branch,'tree':tree,'lifebuoy':lifebuoy,
       'folder':folder,'tag':tag,'vendor':vendor,'team':team,'institution':institution,
       'megaphone':megaphone,'doc_code':doc_code,'check':check,'ban':ban,'gear':gear,
       'gauge':gauge,'trend':trend,'flame':flame,'signpost':signpost,'feed':feed,
       'inbox':inbox,'target':target,'clipboard':clipboard,'wrench':wrench,
       'calendar':calendar,'mail':mail,'alert':alert,'layers':layers,
       'container':container,'clock':clock,'lock':lock}


def replicate(p,g):
    # One source, one channel per recipient. The count is exact.
    n=g['count']
    ensure(type(n)==int and 2<=n<=4,'count 取 2–4')
    objects=pair(g['objects'],3)
    names=pair(g['labels'],3)
    cy=139
    p.icon(objects[0],91,cy,1.68,p.paper)
    for i in range(n):
        y=cy+(i-(n-1)/2)*min(104,195/(n-1))
        p.path(f'M148 {cy}C207 {cy} 203 {y} 266 {y}',INK,2.1)
        p.tip(279,y)
        p.icon(objects[1],321,y,.88 if n==4 else 1.1,p.tint)
        p.arrow(369,y,484,y)
        p.icon(objects[2],535,y,.88 if n==4 else 1.1,p.accent)
    for x,text in zip((94,321,535),names):
        p.label(x,315,text,181,25,p.accent if x==535 else INK,700)
    return 336


def gates(p,g):
    labels=pair(g['labels'],3)
    notes=pair(g['notes'],3)
    opened=g['open']
    ensure(type(opened)==int and 0<=opened<=2,'open 是 0–2 的位置')
    p.line(13,194,627,194)
    for i,x in enumerate((111,320,529)):
        is_open=i==opened
        p.path(f'M{x-54} 194V106a54 54 0 0 1 108 0V194Z',INK,2.7,WHITE if is_open else p.tint)
        if is_open:
            p.arrow(x,18,x,172,p.accent)
        else:
            for dx in (-32,-11,11,32):
                p.line(x+dx,194,x+dx,108-sqrt(45**2-dx**2),INK,1.7)
            p.line(x-53,138,x+53,138,INK,2.6)
        p.label(x,235,labels[i],191,27,INK,700)
        p.label(x,276,notes[i],191,23,p.accent if is_open else INK)
    return 296


def overlap(p,g):
    a,b=pair(g['labels'])
    p.label(222,33,a,407)
    p.dot(237,178,123,p.tint,INK,2.5)
    p.dot(403,178,123,'none',INK,2.5)
    h=sqrt(123**2-83**2)
    p.path(f'M320 {178-h}A123 123 0 0 1 320 {178+h}A123 123 0 0 1 320 {178-h}Z',INK,2.4,p.accent)
    lines=g['both']
    ensure(isinstance(lines,list) and len(lines) in (1,2),'both 用一或两行')
    for i,line in enumerate(lines):
        p.label(320,187+31*(i-(len(lines)-1)/2),line,69,25,WHITE,700)
    p.label(419,339,b,407)
    return 354


def routes(p,g):
    labels=pair(g['labels'])
    outcomes=pair(g['outcomes'])
    p.path('M102 149C190 149 185 67 282 67H578',INK,2.6,'none','8 8')
    p.tip(592,67)
    p.path('M102 149C190 149 185 231 282 231H578',p.accent,4)
    p.tip(592,231,color=p.accent)
    p.dot(96,149,16,p.tint,INK,2.6)
    p.label(94,201,g['start'],159,24,INK,700)
    for i,(y,z) in enumerate([(43,107),(209,274)]):
        p.label(429,y,labels[i],342,26,INK if not i else p.accent,700)
        p.label(429,z,outcomes[i],365,23)
    return 295


def rebuild(p,g):
    a,b=pair(g['labels'])
    p.line(18,217,245,217)
    p.line(386,217,622,217)
    for x,y,r in [(53,192,-3),(111,190,5),(200,188,-12),(67,133,14),(145,136,-14),(108,77,2),(197,78,9)]:
        p.parts.append(f'<g transform="translate({x} {y}) rotate({r})">')
        p.path('M-24 -24H24V24H-24Z',INK,2.3,p.paper)
        p.parts.append('</g>')
    p.arrow(266,144,364,144,p.accent)
    for x,y in [(452,192),(452,142),(452,92),(502,92),(552,92),(552,142),(552,192)]:
        p.path(f'M{x-25} {y-25}h50v50h-50Z',INK,2.3,p.tint if x!=502 else p.accent)
    p.label(132,261,a,247)
    p.label(503,261,b,249,25,p.accent,700)
    return 282


def balance(p,g):
    # Qualitative comparison only. Arm angles do not encode a measured ratio.
    objects=pair(g['objects'])
    labels=pair(g['labels'])
    p.path('M320 120L284 261H356Z',INK,2.6,p.paper)
    p.line(235,262,405,262,INK,2.7)
    p.line(128,79,512,161,INK,4.5)
    p.dot(320,120,7,p.accent)
    for i,(x,y) in enumerate(((128,79),(512,161))):
        p.path(f'M{x-70} {y+83}L{x} {y}L{x+70} {y+83}',INK,2)
        p.icon(objects[i],x,y+55,.76,WHITE if not i else p.tint)
        p.path(f'M{x-73} {y+83}h146q-73 76 -146 0Z',INK,2.3,WHITE if not i else p.accent)
        p.label(x,y-26,labels[i],232,26,p.accent if i else INK,700)
    return 308

def units(p,g):
    # The pictures are the counts. Use a common item width for both rows.
    a,b=pair(g['counts'])
    ensure(all(type(x)==int and 0<=x<=10 for x in (a,b)) and max(a,b),'counts 取 0–10 的整数，至少一项非零')
    labels=pair(g['labels'])
    unit=clean(g['unit'])
    item=g['object']
    ensure(callable(item) or item in ICONS,'未知物件')
    spacing=min(79,350/max(a,b))
    for i,(n,y) in enumerate(((a,79),(b,206))):
        p.label(126,y+9,labels[i],119,24,INK,600,'end')
        for j in range(n):
            p.icon(item,151+spacing*(j+.5),y,spacing/83,p.tint if not i else p.accent)
        p.label(571,y+10,f'{n} {unit}',116,28,INK if not i else p.accent,700)
    p.line(22,143,619,143,INK,1.4,'3 6')
    return 271


def schedule(p,g):
    # Each job has the same length. The marker is computed from the deadline.
    rows=pair(g['rows'])
    step=number(g['duration'])
    limit=number(g['deadline'])
    unit=clean(g['unit'])
    ensure(len(unit)<=3,'unit 请用短单位')
    ensure(all(isinstance(r,dict) and isinstance(r.get('jobs'),list) and r['jobs'] for r in rows),'请为两行填写任务数组')
    n=max(len(r['jobs']) for r in rows)
    ensure(isfinite(step*n) and len({r['jobs'][-1] for r in rows})==1,'两行最后一项必须是同一目标任务，且总时长有限')
    ensure(1<=n<=4 and limit<=step*n,'deadline 应落在排程内，最多四项')
    dx=473/n
    end=149+473*(limit/step/n)
    p.label(min(508,max(152,end)),36,f'期限 {limit:g} {unit}',253,23,p.accent,700)
    for y,row in zip((69,159),rows):
        jobs=row['jobs']
        ensure(isinstance(jobs,list) and jobs,'每行至少一项')
        for j,name in enumerate(jobs):
            left=149+j*dx
            focus=(j==len(jobs)-1)
            p.path(f'M{left} {y}h{dx}v61h{-dx}Z',INK,2.3,p.tint if focus else WHITE)
            p.label(left+dx/2,y+40,name,dx-13,25,p.accent if focus else INK,700 if focus else 500)
        p.label(125,y+39,row['name'],117,24,INK,600,'end')
    # Keep the guide continuous except where a label actually crosses it.
    start=48
    for row,y in zip(rows,(69,159)):
        for j,name in enumerate(row['jobs']):
            if abs(end-(149+dx*(j+.5))) < min(dx/2,14*len(name)+5):
                p.line(end,start,end,y+13,p.accent,2.6,'5 5')
                start=y+47
    p.line(end,start,end,245,p.accent,2.6,'5 5')
    p.line(149,246,622,246)
    for i in range(n+1):
        x=149+dx*i
        p.line(x,246,x,254)
        p.label(x,284,f'{i*step:g}',min(dx-9,95),23,INK,500,'end' if i==n else 'middle')
    p.label(125,284,unit,117,23,INK,500,'end')
    return 304


SCENES={fn.__name__:fn for fn in (replicate,gates,overlap,routes,rebuild,balance,units,schedule)}


def compose(g):
    p=Plate(g.get('theme','ochre'))
    clean(g['heading'])
    clean(g['alt'])
    h=SCENES[g['type']](p,g)
    if g.get('hint'):
        p.label(320,h+21,g['hint'],611,22,p.accent)
        h+=37
    return ''.join(p.parts),h


def standalone_svg(g):
    art,h=compose(g)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" role="img" width="640" height="{h}" '
            f'viewBox="0 0 640 {h}" xml:lang="zh-CN"><title>{escape(g["heading"])}</title>'
            f'<desc>{escape(g["alt"])}</desc>{art}</svg>')


def panel(d,g,graph_end):
    art,h=compose(g)
    scale=min(1390/640,(graph_end-125)/h)
    ensure(scale>=1.5,'插画缩得过小，请减少正文或拆页')
    x=800-320*scale
    y=125+(graph_end-125-h*scale)/2
    d.out.append(f'<g class="diagram" transform="translate({x} {y}) scale({scale})">{art}</g>')

