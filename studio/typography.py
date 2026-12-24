"""S16 deterministic text animation. Only visual transforms; no audio changes."""
import math
import re
from PIL import Image

STYLES=("fade","rise","drop","zoom_in","zoom_out","slide_left","slide_right","wide","tall","drift",
        "bounce","pop","overshoot","stretch","shake","pulse","breathe","sway","flicker","wave")
KEYS=("title","artist","caption")
FIELDS={"font","fill","second","gradient","outline","stroke","shadow","case","motion","ms","strength"}

def validate_typography(v):
    def require(ok):
        if not ok: raise ValueError("Thiết kế chữ S16 không hợp lệ.")
    require(type(v) is dict and set(v)=={"version","layers"} and type(v["version"]) is int and v["version"]==1)
    rows=v["layers"]
    require(type(rows) is dict and 1<=len(rows)<=3 and set(rows)<=set(KEYS))
    for r in rows.values():
        require(type(r) is dict and set(r)==FIELDS)
        for k,lo,hi in (("font",0,2),("stroke",0,10),("shadow",0,30),("ms",100,3000),("strength",0,100)):
            require(type(r[k]) is int and lo<=r[k]<=hi)
        for k in ("fill","second","outline"):
            require(type(r[k]) is str and re.fullmatch(r"#[0-9a-fA-F]{6}",r[k]) is not None)
        require(type(r["gradient"]) is bool and r["case"] in ("original","upper","lower"))
        require(r["motion"] in ("none",*STYLES))

def transform(kind,p,strength):
    """dx,dy in 1440-wide design units; sx,sy,alpha; exact rest at p=1."""
    p=max(0,min(1,p)); q=1-p; e=q*q*(1+2*p); s=strength/100
    dx=dy=0; sx=sy=alpha=1
    if kind=="fade": alpha=1-s*e
    elif kind=="rise": dy=90*s*e;alpha=1-s*e
    elif kind=="drop": dy=-90*s*e;alpha=1-s*e
    elif kind=="zoom_in": sx=sy=1-.65*s*e;alpha=1-.7*s*e
    elif kind=="zoom_out": sx=sy=1+.65*s*e;alpha=1-.7*s*e
    elif kind=="slide_left": dx=-220*s*e;alpha=1-.65*s*e
    elif kind=="slide_right": dx=220*s*e;alpha=1-.65*s*e
    elif kind=="wide": sx=1-.85*s*e;alpha=1-.5*s*e
    elif kind=="tall": sy=1-.85*s*e;alpha=1-.5*s*e
    elif kind=="drift": dx=-100*s*e;dy=70*s*e;alpha=1-s*e
    elif kind=="bounce": dy=-115*s*abs(math.cos(2.5*math.pi*p))*q;alpha=1-.45*s*e
    elif kind=="pop": sx=sy=1+s*(-.7*e+.25*math.sin(math.pi*p)*q);alpha=1-.55*s*e
    elif kind=="overshoot": dx=150*s*q*math.cos(1.5*math.pi*p);alpha=1-.5*s*e
    elif kind=="stretch": sx=1+.55*s*e;sy=1-.55*s*e;alpha=1-.35*s*e
    elif kind=="shake": dx=50*s*q*math.sin(7*math.pi*p);alpha=1-.35*s*e
    elif kind=="pulse": sx=sy=1+.22*s*math.sin(3*math.pi*p)*q
    elif kind=="breathe": sx=sy=1+.35*s*math.sin(math.pi*p);alpha=1-.25*s*math.sin(math.pi*p)
    elif kind=="sway": dx=70*s*math.sin(2*math.pi*p)*q;dy=20*s*math.sin(math.pi*p)
    elif kind=="flicker": alpha=1-s*q*(.25+.65*abs(math.cos(5*math.pi*p)))
    elif kind=="wave": dx=45*s*math.sin(4*math.pi*p)*q;dy=45*s*math.cos(3*math.pi*p)*q;alpha=1-.3*s*e
    if p>=1:return (0,0,1,1,1)
    return (dx,dy,sx,sy,alpha)

def progress(ms,start,end,duration):
    # Reserve at least half of a short cue for stable reading.
    span=max(1,min(duration,max(1,(end-start)/2)))
    return max(0,min(1,(ms-start)/span))

def animate_plate(item,row,anchor,size,ms,start,end):
    if not item:return item,1
    dx,dy,sx,sy,alpha=transform(row["motion"],progress(ms,start,end,row["ms"]),row["strength"])
    if (dx,dy,sx,sy)==(0,0,1,1):return item,alpha
    img,x,y=item;w,h=size;ax=anchor[0]*w/1000;ay=anchor[1]*h/1000
    nw=max(1,round(img.width*sx));nh=max(1,round(img.height*sy))
    if (nw,nh)!=img.size:img=img.resize((nw,nh),Image.Resampling.BICUBIC)
    return (img,round(ax+(x-ax)*sx+dx*w/1440),round(ay+(y-ay)*sy+dy*w/1440)),alpha
