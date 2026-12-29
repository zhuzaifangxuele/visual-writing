from xml.etree import ElementTree as ET
from pathlib import Path
import math, re, base64


def normalize_viewbox(root):
    # Translate artwork as well as resetting the viewport. Keep accessible metadata outside the group.
    x, y, w, h = map(float, root.attrib['viewBox'].replace(',', ' ').split())
    if not all(map(math.isfinite, (x, y, w, h))) or w <= 0 or h <= 0:
        raise ValueError('SVG 需要有限坐标和正宽高')
    if x or y:
        group = ET.Element('g', transform=f'translate({-x} {-y})')
        for child in list(root):
            if child.tag not in ('title', 'desc', 'defs'):
                root.remove(child)
                group.append(child)
        root.append(group)
    root.set('viewBox', f'0 0 {w} {h}')
    return w, h


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def load_art(folder,path):
    folder=Path(folder).resolve()
    require(not Path(path).anchor, '请提供相对路径')
    p=(folder/path).resolve()
    require(folder in p.parents and p.suffix.lower()=='.svg' and p.is_file(),'请使用稿件目录中的 SVG 文件 '+path)
    raw=p.read_bytes()
    require(len(raw)<=3_000_000 and b'<!' not in raw.replace(b'<!--',b''),'请使用简洁、自包含的 SVG')
    root=ET.fromstring(raw)
    allowed='svg g path rect line circle ellipse polyline polygon text tspan title desc defs pattern marker clipPath'.split()
    for el in root.iter():
        name=el.tag.split('}')[-1]
        require(name in allowed and el.tag in (name,'{http://www.w3.org/2000/svg}'+name),'SVG 需使用基本矢量元素 '+name)
        el.tag=name
        for key,v in el.attrib.items():
            k=key.split('}')[-1].lower()
            require(k not in ('href','src','style','base') and not k.startswith('on') and not re.search(r'(?i)javascript:|@import|url\s*\(\s*[^#]',v),'SVG 不允许脚本、外链或内联样式')
    require(root.tag=='svg','根元素应为 svg')
    w,h=normalize_viewbox(root)
    require(.18<=h/w<=1.15,'请使用横向或方形 viewBox，高宽比 0.18 至 1.15')
    root.set('xmlns','http://www.w3.org/2000/svg')
    root.set('width',str(w)); root.set('height',str(h))
    uri='data:image/svg+xml;base64,'+base64.b64encode(ET.tostring(root,encoding='utf-8')).decode()
    return w,h,root,uri

