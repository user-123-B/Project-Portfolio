"""同一份版面同時輸出 draw.io（.drawio）與 SVG。字型：標楷體。"""
import html, math
FONT = '標楷體'
SVG_FONT = '標楷體, DFKai-SB, BiauKai, serif'

def esc(s): return html.escape(str(s), quote=True)

class D:
    def __init__(self, w, h):
        self.w, self.h, self.items, self.n = w, h, [], 2
    def _id(self): self.n += 1; return f'c{self.n}'
    # ---------- 基本圖形 ----------
    def rect(self, x, y, w, h, fill='#ffffff', stroke='#000000', sw=1.5, r=0, label='', fs=20, fc='#000000', bold=False, valign='middle', dash=False, opacity=1):
        self.items.append(dict(k='rect', x=x, y=y, w=w, h=h, fill=fill, stroke=stroke, sw=sw, r=r, label=label, fs=fs, fc=fc, bold=bold, valign=valign, dash=dash, op=opacity))
    def ellipse(self, x, y, w, h, fill='#ffffff', stroke='#000000', sw=1.5):
        self.items.append(dict(k='ell', x=x, y=y, w=w, h=h, fill=fill, stroke=stroke, sw=sw))
    def cube(self, x, y, w, h, fill, d=14, stroke='#333333', top=0.10, left=0.30):
        self.items.append(dict(k='cube', x=x, y=y, w=w, h=h, fill=fill, d=d, stroke=stroke, top=top, left=left))
    def cyl(self, x, y, w, h, fill, size=14, stroke='#333333'):
        self.items.append(dict(k='cyl', x=x, y=y, w=w, h=h, fill=fill, size=size, stroke=stroke))
    def text(self, x, y, w, h, s, fs=20, color='#000000', bold=False, align='center'):
        self.items.append(dict(k='text', x=x, y=y, w=w, h=h, s=s, fs=fs, color=color, bold=bold, align=align))
    def line(self, pts, color='#000000', sw=2, arrow=True, dash=False):
        self.items.append(dict(k='edge', pts=pts, color=color, sw=sw, arrow=arrow, dash=dash))
    # ---------- 雲朵：外圈橢圓 + 內部白色矩形遮住內側弧線 ----------
    def cloud(self, x0, y0, x1, y1, r=34, color='#1d4ed8'):
        bumps = []
        def side(ax, ay, bx, by):
            n = max(1, round(math.hypot(bx - ax, by - ay) / (r * 2.6)))
            for i in range(n + 1): bumps.append((ax + (bx - ax) * i / n, ay + (by - ay) * i / n))
        side(x0, y0, x1, y0); side(x1, y0, x1, y1); side(x1, y1, x0, y1); side(x0, y1, x0, y0)
        for cx, cy in bumps: self.ellipse(cx - r * 1.5, cy - r * 1.5, r * 3, r * 3, '#ffffff', color, 3)
        self.rect(x0 - 2, y0 - 2, x1 - x0 + 4, y1 - y0 + 4, '#ffffff', 'none', 0)

    # ---------- 輸出 draw.io ----------
    def drawio(self, name):
        cells = []
        for it in self.items:
            k, i = it['k'], self._id()
            g = lambda: f'<mxGeometry x="{it["x"]:.1f}" y="{it["y"]:.1f}" width="{it["w"]:.1f}" height="{it["h"]:.1f}" as="geometry"/>'
            if k == 'rect':
                st = (f'rounded={1 if it["r"] else 0};arcSize={it["r"]};whiteSpace=wrap;html=1;fillColor={it["fill"]};strokeColor={it["stroke"]};strokeWidth={it["sw"]};'
                      f'fontFamily={FONT};fontSize={it["fs"]};fontColor={it["fc"]};fontStyle={1 if it["bold"] else 0};verticalAlign={it["valign"]};spacingTop=4;'
                      + ('dashed=1;' if it['dash'] else '') + (f'opacity={int(it["op"]*100)};' if it['op'] < 1 else ''))
                cells.append(f'<mxCell id="{i}" value="{esc(it["label"])}" style="{st}" vertex="1" parent="1">{g()}</mxCell>')
            elif k == 'ell':
                st = f'ellipse;whiteSpace=wrap;html=1;fillColor={it["fill"]};strokeColor={it["stroke"]};strokeWidth={it["sw"]};'
                cells.append(f'<mxCell id="{i}" value="" style="{st}" vertex="1" parent="1">{g()}</mxCell>')
            elif k == 'cube':
                st = (f'shape=cube;whiteSpace=wrap;html=1;boundedLbl=1;backgroundOutline=1;size={it["d"]};fillColor={it["fill"]};strokeColor={it["stroke"]};'
                      f'darkOpacity={it["top"]};darkOpacity2={it["left"]};')
                cells.append(f'<mxCell id="{i}" value="" style="{st}" vertex="1" parent="1">{g()}</mxCell>')
            elif k == 'cyl':
                st = f'shape=cylinder3;whiteSpace=wrap;html=1;boundedLbl=1;backgroundOutline=1;size={it["size"]};fillColor={it["fill"]};strokeColor={it["stroke"]};'
                cells.append(f'<mxCell id="{i}" value="" style="{st}" vertex="1" parent="1">{g()}</mxCell>')
            elif k == 'text':
                st = (f'text;html=1;whiteSpace=wrap;fontFamily={FONT};fontSize={it["fs"]};fontColor={it["color"]};fontStyle={1 if it["bold"] else 0};'
                      f'align={it["align"]};verticalAlign=middle;strokeColor=none;fillColor=none;')
                cells.append(f'<mxCell id="{i}" value="{esc(it["s"])}" style="{st}" vertex="1" parent="1">{g()}</mxCell>')
            elif k == 'edge':
                p = it['pts']
                st = (f'endArrow={"block" if it["arrow"] else "none"};endFill=1;endSize=8;html=1;rounded=0;strokeWidth={it["sw"]};strokeColor={it["color"]};'
                      + ('dashed=1;' if it['dash'] else ''))
                way = ''.join(f'<mxPoint x="{a}" y="{b}"/>' for a, b in p[1:-1])
                cells.append(f'<mxCell id="{i}" value="" style="{st}" edge="1" parent="1"><mxGeometry relative="1" as="geometry">'
                             f'<mxPoint x="{p[0][0]}" y="{p[0][1]}" as="sourcePoint"/><mxPoint x="{p[-1][0]}" y="{p[-1][1]}" as="targetPoint"/>'
                             + (f'<Array as="points">{way}</Array>' if way else '') + '</mxGeometry></mxCell>')
        return (f'<mxfile host="drawio" agent="python"><diagram id="d1" name="{esc(name)}"><mxGraphModel dx="1600" dy="1000" grid="1" gridSize="10" guides="1" '
                f'tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="{self.w}" pageHeight="{self.h}" math="0" shadow="0">'
                '<root><mxCell id="0"/><mxCell id="1" parent="0"/>' + ''.join(cells) + '</root></mxGraphModel></diagram></mxfile>')

    # ---------- 輸出 SVG（模擬 draw.io 的繪製方式） ----------
    def svg(self):
        o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}">', f'<rect width="{self.w}" height="{self.h}" fill="#fff"/>']
        cols = {}
        def marker(c):
            if c not in cols:
                cols[c] = f'm{len(cols)}'
                o.insert(2, f'<defs><marker id="{cols[c]}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="4.2" markerHeight="4.2" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="{c}"/></marker></defs>')
            return cols[c]
        def txt(x, y, w, h, s, fs, color, bold, align='center', valign='middle'):
            lines = str(s).split('\n'); lh = fs * 1.2
            if valign == 'top': y0 = y + 6 + fs * 0.9
            else: y0 = y + h / 2 - (len(lines) - 1) * lh / 2 + fs * 0.35
            ax = {'center': x + w / 2, 'left': x + 2, 'right': x + w - 2}[align]; an = {'center': 'middle', 'left': 'start', 'right': 'end'}[align]
            return ''.join(f'<text x="{ax:.1f}" y="{y0 + i * lh:.1f}" font-family="{SVG_FONT}" font-size="{fs}" fill="{color}" text-anchor="{an}"'
                           f'{" font-weight=\"bold\"" if bold else ""}>{esc(l)}</text>' for i, l in enumerate(lines))
        for it in self.items:
            k = it['k']
            if k == 'rect':
                st = 'none' if it['stroke'] == 'none' else it['stroke']
                o.append(f'<rect x="{it["x"]}" y="{it["y"]}" width="{it["w"]}" height="{it["h"]}" rx="{min(it["w"], it["h"]) * it["r"] / 100 if it["r"] else 0}" fill="{it["fill"]}" '
                         f'stroke="{st}" stroke-width="{it["sw"]}" opacity="{it["op"]}"{" stroke-dasharray=\"8 5\"" if it["dash"] else ""}/>')
                if it['label']: o.append(txt(it['x'], it['y'], it['w'], it['h'], it['label'], it['fs'], it['fc'], it['bold'], valign=it['valign']))
            elif k == 'ell':
                o.append(f'<ellipse cx="{it["x"] + it["w"] / 2}" cy="{it["y"] + it["h"] / 2}" rx="{it["w"] / 2}" ry="{it["h"] / 2}" fill="{it["fill"]}" stroke="{it["stroke"]}" stroke-width="{it["sw"]}"/>')
            elif k == 'cube':
                x, y, w, h, s = it['x'], it['y'], it['w'], it['h'], it['d']
                o.append(f'<path d="M{x},{y} L{x + w - s},{y} L{x + w},{y + s} L{x + w},{y + h} L{x + s},{y + h} L{x},{y + h - s} Z" fill="{it["fill"]}" stroke="{it["stroke"]}"/>')
                o.append(f'<path d="M{x},{y} L{x + w - s},{y} L{x + w},{y + s} L{x + s},{y + s} Z" fill="#000" fill-opacity="{it["top"]}" stroke="{it["stroke"]}"/>')
                o.append(f'<path d="M{x},{y} L{x + s},{y + s} L{x + s},{y + h} L{x},{y + h - s} Z" fill="#000" fill-opacity="{it["left"]}" stroke="{it["stroke"]}"/>')
            elif k == 'cyl':
                x, y, w, h, s = it['x'], it['y'], it['w'], it['h'], it['size']
                o.append(f'<path d="M{x},{y + s / 2} L{x},{y + h - s / 2} A{w / 2},{s / 2} 0 0 0 {x + w},{y + h - s / 2} L{x + w},{y + s / 2}" fill="{it["fill"]}" stroke="{it["stroke"]}"/>')
                o.append(f'<ellipse cx="{x + w / 2}" cy="{y + s / 2}" rx="{w / 2}" ry="{s / 2}" fill="{it["fill"]}" stroke="{it["stroke"]}"/>')
            elif k == 'text':
                o.append(txt(it['x'], it['y'], it['w'], it['h'], it['s'], it['fs'], it['color'], it['bold'], it['align']))
            elif k == 'edge':
                d = 'M' + ' L'.join(f'{a},{b}' for a, b in it['pts'])
                o.append(f'<path d="{d}" fill="none" stroke="{it["color"]}" stroke-width="{it["sw"]}"{" stroke-dasharray=\"8 5\"" if it["dash"] else ""}'
                         f'{f" marker-end=\"url(#{marker(it["color"])})\"" if it["arrow"] else ""}/>')
        o.append('</svg>'); return '\n'.join(o)
