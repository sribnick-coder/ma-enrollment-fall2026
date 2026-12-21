# tiny SVG chart helpers (no dependencies). Hover tooltips come from data-tip attributes read by site.js.
import html
GREEN='#1f5fa8'; INK='#16202e'; MID='#5b6b7f'; LIGHT='#8aa9cc'; GRID='#e3e8ef'; PALE='#eef3f9'; DKGREEN='#174b86'; NEG='#c0392b'; POS='#1e8449'  # GREEN is the accent blue here
def fmt(v,dec=0): return f"{v:,.{dec}f}".replace('-','−')
def esc(s): return html.escape(str(s),quote=True)
class Chart:
    def __init__(s,w,h,x0,x1,y0,y1,ml=62,mr=20,mt=14,mb=38):
        s.w,s.h,s.x0,s.x1,s.y0,s.y1,s.ml,s.mr,s.mt,s.mb=w,h,x0,x1,y0,y1,ml,mr,mt,mb; s.o=[]; s.hv=[]
    def X(s,x): return s.ml+(x-s.x0)/(s.x1-s.x0)*(s.w-s.ml-s.mr)
    def Y(s,y): return s.h-s.mb-(y-s.y0)/(s.y1-s.y0)*(s.h-s.mb-s.mt)
    def add(s,t): s.o.append(t)
    def text(s,x,y,t,size=14,fill=INK,anchor='middle',weight='400',px=True,extra=''):
        X,Y=(s.X(x),s.Y(y)) if px else (x,y)
        s.add(f'<text x="{X:.1f}" y="{Y:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}" {extra}>{esc(t)}</text>')
    def ygrid(s,ticks,fmtf=fmt,zero_bold=True):
        for t in ticks:
            y=s.Y(t)
            s.add(f'<line x1="{s.ml}" x2="{s.w-s.mr}" y1="{y:.1f}" y2="{y:.1f}" stroke="{INK if (t==0 and zero_bold) else GRID}" stroke-width="{1.2 if (t==0 and zero_bold) else 1}"/>')
            s.add(f'<text x="{s.ml-8}" y="{y+4.5:.1f}" font-size="13" fill="{MID}" text-anchor="end">{esc(fmtf(t))}</text>')
    def xticks(s,ticks,labels=None,size=13):
        for i,t in enumerate(ticks):
            s.add(f'<text x="{s.X(t):.1f}" y="{s.h-s.mb+20}" font-size="{size}" fill="{MID}" text-anchor="middle">{esc(labels[i] if labels else t)}</text>')
    def line(s,pts,color=INK,w=3,dash=None):
        d=' '.join(('M' if i==0 else 'L')+f'{s.X(x):.1f},{s.Y(y):.1f}' for i,(x,y) in enumerate(pts))
        s.add(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"'+(f' stroke-dasharray="{dash}"' if dash else '')+'/>')
    def dot(s,x,y,color=INK,r=5,tip=None):
        s.add(f'<circle cx="{s.X(x):.1f}" cy="{s.Y(y):.1f}" r="{r}" fill="{color}" stroke="#fff" stroke-width="2"/>')
        if tip: s.add(f'<circle class="tp" cx="{s.X(x):.1f}" cy="{s.Y(y):.1f}" r="{max(r+6,11)}" fill="transparent" data-tip="{esc(tip)}"/>')
    def bar(s,x,y,bw,color,base=0,tip=None):
        ya,yb=s.Y(max(y,base)),s.Y(min(y,base))
        s.add(f'<rect class="{"tp" if tip else ""}" x="{s.X(x)-bw/2:.1f}" y="{ya:.1f}" width="{bw:.1f}" height="{max(yb-ya,0.5):.1f}" fill="{color}" rx="2"'+(f' data-tip="{esc(tip)}"' if tip else '')+'/>')
    def rect(s,x,y,w,h,fill,tip=None,stroke='#fff'):
        s.add(f'<rect class="{"tp" if tip else ""}" x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="1.5"'+(f' data-tip="{esc(tip)}"' if tip else '')+'/>')
    def hover(s,x,tip,half,dots=()):
        """Full-height hover column centred on data x; dots=[(y,color),...] get highlighted while hovered."""
        cx=s.X(x); g=f'<g class="hg"><rect class="hit" x="{cx-half:.1f}" y="{s.mt}" width="{2*half:.1f}" height="{s.h-s.mt-s.mb}" data-tip="{esc(tip)}"/>'
        for y,col in dots: g+=f'<circle class="hdot" cx="{cx:.1f}" cy="{s.Y(y):.1f}" r="6.5" fill="{col}" stroke="#fff" stroke-width="2"/>'
        s.hv.append(g+'</g>')
    def svg(s,label=''):
        return f'<svg viewBox="0 0 {s.w} {s.h}" width="{s.w}" height="{s.h}" role="img" aria-label="{esc(label)}" xmlns="http://www.w3.org/2000/svg" font-family="Arial,Helvetica,sans-serif">'+''.join(s.o)+''.join(s.hv)+'</svg>'
