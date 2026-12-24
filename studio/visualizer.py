"""S14 deterministic visual geometry; inputs are measured levels, never generated audio."""
import math
import re
from PIL import ImageDraw

STYLES = ("minimal", "smooth", "silk", "piano", "frequency", "dual", "neon", "digital",
          "circular", "orbital", "aurora", "particle", "bass", "radial", "energy", "mirror")
FIELDS = {"version","style","source","primary","secondary","gradient","size","height",
          "x","y","sensitivity","stroke","opacity","glow"}


def validate_visualizer(v):
    def require(ok):
        if not ok:
            raise ValueError("Thông số Audio Visualizer không hợp lệ.")
    require(type(v) is dict and set(v) == FIELDS)
    require(type(v["version"]) is int and v["version"] == 1)
    require(v["style"] in STYLES and v["source"] in ("wave","spectrum"))
    require(type(v["gradient"]) is bool)
    for k in ("primary","secondary"):
        require(type(v[k]) is str and bool(re.fullmatch(r"#[0-9a-fA-F]{6}", v[k])))
    for k,lo,hi in (("size",10,100),("height",10,200),("x",0,100),("y",0,100),
                    ("sensitivity",25,200),("stroke",1,12),("opacity",0,100),("glow",0,100)):
        require(type(v[k]) is int and lo <= v[k] <= hi)


def geometry(v, levels, H):
    """Design space 1440×H. Each command: kind, coords, width, mix, alpha.
    All reactive displacement derives only from the supplied 154 measurements.
    """
    out=[]
    cx,cy=1440*v["x"]/100,H*v["y"]/100
    W=1440*v["size"]/100
    A=125*v["height"]/100*v["size"]/70
    S=v["stroke"]*v["size"]/70
    style=v["style"]
    def val(t):
        k=max(0,min(153,t*153))
        i=int(k);p=k-i
        return min(1,(float(levels[i])*(1-p)+float(levels[min(153,i+1)])*p)/255*v["sensitivity"]/100)
    def sm(t):
        return (val(t)*2+val(t-.018)+val(t+.018))/4
    def x(t):return cx+(t-.5)*W
    def add(kind,coords,width,t,a=1):
        out.append([kind,coords,width,max(0,min(1,t)),a])
    def line(points,width,t,a=1):add("line",points,max(.6,width),t,a)
    def dot(px,py,r,t,a=1):add("circle",[px,py,max(.6,r)],0,t,a)
    def poly(points,t,a):add("poly",points,0,t,a)
    def ring(px,py,r,width,t,a=1):add("circle",[px,py,max(.6,r)],max(.6,width),t,a)
    def path(n,fn,width,t,a=1):
        line([fn(i/(n-1)) for i in range(n)],width,t,a)
    def segment_path(points,width,a=1):
        for i in range(len(points)-1):
            line(points[i:i+2],width,i/max(1,len(points)-2),a)
    R=min(W/2,min(1440,H)*v["size"]/100*.50)
    r=R*.58
    def polar(t,rr):
        z=t*2*math.pi-math.pi/2
        return [cx+math.cos(z)*rr,cy+math.sin(z)*rr]
    if style=="minimal":
        for i in range(77):
            t=i/76;h=2+val(t)*A
            line([[x(t),cy-h/2],[x(t),cy+h/2]],S*.65,t)
    elif style=="smooth":
        segment_path([[x(i/76),cy-(sm(i/76)-.12)*A] for i in range(77)],S)
    elif style=="silk":
        for j in range(3):
            path(77,lambda t:[x(t),cy+math.sin(t*math.pi*4+j*.85)*sm(t)*A*.7+(j-1)*S*2],S*.65,j/2,.65+j*.12)
    elif style in ("piano","frequency","dual","neon"):
        n=32 if style=="piano" else 56
        for i in range(n):
            t=i/(n-1);h=2+val(t)*A
            width=max(S, W/(n-1)*(.62 if style=="piano" else .30)) if style!="neon" else S*.72
            if style=="dual":
                line([[x(t),cy-3],[x(t),cy-3-h]],width,t)
                line([[x(t),cy+3],[x(t),cy+3+h*.64]],width,1-t,.76)
            elif style=="neon":
                line([[x(t),cy+h*.25],[x(t),cy-h*.75]],width,t)
                dot(x(t),cy-h*.75,max(S*.8,1),t)
            else:
                line([[x(t),cy],[x(t),cy-h]],width,t)
                if style=="piano":
                    dot(x(t),cy-h,width*.5,t)
    elif style=="digital":
        for i in range(40):
            t=i/39;count=1+int(val(t)*8)
            step=max(3,A/9)
            for j in range(count):
                yy=cy-j*step
                width=max(S,W/39*.65)
                line([[x(t)-width/2,yy],[x(t)+width/2,yy]],step*.55,t,.55+.45*j/8)
    elif style=="circular":
        pts=[polar(i/64,r+R*.35*val((i%64)/64)*v["height"]/100) for i in range(65)]
        segment_path(pts,S)
    elif style=="orbital":
        ring(cx,cy,r,S*.75,0,.7)
        for i in range(60):
            t=i/60;rr=r+R*.34*val(t)*v["height"]/100
            p=polar(t,rr)
            dot(*p, max(1,S*.55+val(t)*S),t)
    elif style=="aurora":
        for j in range(3):
            top=[[x(i/64),cy-sm(i/64)*A*(.55+j*.2)-S*(j+1)] for i in range(65)]
            bottom=[[p[0],cy+S*(j+1)+sm(i/64)*A*.22] for i,p in enumerate(top)]
            poly(top+list(reversed(bottom)),j/2,.16+.08*j)
            line(top,S*.6,j/2,.82)
    elif style=="particle":
        for i in range(54):
            t=i/53;h=val(t)*A
            for j in (-1,0,1):
                yy=cy+j*h*.65+math.sin(t*math.pi*6+j)*h*.20
                dot(x(t),yy,S*(.45+val(t)*.65),t,.48 if j else .95)
    elif style=="bass":
        energy=sum(val(i/154) for i in range(24))/24
        for j in range(4):
            rr=R*(.27+j*.16)+R*.19*energy*v["height"]/100
            ring(cx,cy,rr,S*(1.3-j*.18),j/3,.94-j*.16)
    elif style=="radial":
        for i in range(72):
            t=i/72
            line([polar(t,r),polar(t,r+2+R*.38*val(t)*v["height"]/100)],S,t)
    elif style=="energy":
        ring(cx,cy,r*.77,S*.55,0,.45)
        for i in range(48):
            t=i/48;rr=r+R*.22*val(t)*v["height"]/100
            line([polar(t,rr),polar(t+.014,rr)],S*2.1,t)
            dot(*polar(t,rr),S*.6,t)
    elif style=="mirror":
        top=[[x(i/76),cy-2-sm(i/76)*A] for i in range(77)]
        bottom=[[x(i/76),cy+2+sm(i/76)*A] for i in range(77)]
        poly(top+list(reversed(bottom)),.5,.18)
        segment_path(top,S)
        segment_path(bottom,S,.82)
    return out


def rgb(color):
    return tuple(int(color[i:i+2],16) for i in (1,3,5))


def draw(frame,v,levels,alpha=1):
    """Native stroke/shape rasterization. Halo is a soft-looking layered stroke,
    not an expensive full-frame blur; RGB source-over for each primitive."""
    scale=frame.width/1440
    H=frame.height/scale
    c1,c2=rgb(v["primary"]),rgb(v["secondary"])
    g=geometry(v,levels,H)
    a0=alpha*v["opacity"]/100
    if a0<=0:return
    pen=ImageDraw.Draw(frame,"RGBA")
    def render(cmd,halo=False):
        kind,coords,width,t,a=cmd
        if halo and kind=="poly":return
        t=t if v["gradient"] else 0
        color=tuple(round(x+(y-x)*t) for x,y in zip(c1,c2))
        strength=a0*a*(v["glow"]/100*.22 if halo else 1)
        fill=(*color,round(255*strength))
        widen=3+v["glow"]*.14 if halo else 0
        wd=max(1,round((width+widen)*scale))
        if kind=="line":
            points=[(round(x*scale),round(y*scale)) for x,y in coords]
            pen.line(points,fill=fill,width=wd,joint="curve")
        elif kind=="poly":
            pen.polygon([(round(x*scale),round(y*scale)) for x,y in coords],fill=fill)
        else:
            x,y,r=coords
            # circle halo expands the dot/ring, core remains unchanged.
            r+=((width+widen)/2 if width else widen/2 if halo else 0)
            box=tuple(round(q*scale) for q in (x-r,y-r,x+r,y+r))
            if width:pen.ellipse(box,outline=fill,width=wd)
            else:pen.ellipse(box,fill=fill)
    if v["glow"]:
        for cmd in g:render(cmd,True)
    for cmd in g:render(cmd)
