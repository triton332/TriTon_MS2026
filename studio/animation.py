"""Versioned animation contract, shared frame-domain rules with animation.js."""
from bisect import bisect_right
from .composition import IDS, opacity, MAX_MS
from .background import schedule, length, sequence_index

EASE = ("linear", "smooth", "hold")
DIPS = ("none", "black", "white")


def require(ok):
    if not ok:
        raise ValueError("Keyframe hoặc hiệu ứng không hợp lệ.")


def integer(v, lo, hi):
    return type(v) is int and lo <= v <= hi


def validate_animation(a):
    require(type(a) is dict and set(a) == {"version", "camera", "fades", "transition"})
    require(type(a["version"]) is int and a["version"] == 1)
    keys = a["camera"]
    require(type(keys) is list and len(keys) <= 32)
    last = -1
    for k in keys:
        require(type(k) is dict and set(k) == {"time","zoom","x","y","ease"})
        require(integer(k["time"], last+1, MAX_MS))
        require(integer(k["zoom"],100,200) and integer(k["x"],0,100) and integer(k["y"],0,100))
        require(k["ease"] in EASE)
        last = k["time"]
    fades = a["fades"]
    require(type(fades) is dict and set(fades) <= set(IDS))
    for f in fades.values():
        require(type(f) is dict and set(f) == {"in","out"})
        require(integer(f["in"],0,30000) and integer(f["out"],0,30000))
    t = a["transition"]
    require(type(t) is dict and set(t) == {"kind","ms"})
    require(t["kind"] in DIPS and integer(t["ms"],100,5000))


def camera_pose(keys, index, fps):
    """Absolute timeline; previous key owns easing until the next key."""
    if not keys:
        return None
    i = bisect_right([k["time"]*fps for k in keys], index*1000)
    left = keys[max(0,i-1)]
    right = keys[min(i,len(keys)-1)]
    if left is right:
        p=0
    else:
        p=(index*1000-left["time"]*fps)/((right["time"]-left["time"])*fps)
        p=max(0,min(1,p))
        if left["ease"]=="smooth":
            p=p*p*(3-2*p)
        elif left["ease"]=="hold":
            p=0
    return tuple((left[k]+(right[k]-left[k])*p)/100 for k in ("zoom","x","y"))


def layer_alpha(row,index,fps,animation,duration):
    a=opacity(row,index,fps)
    f=animation.get("fades",{}).get(row["id"])
    if not a or not f:
        return a
    now=index*1000/fps
    end=min(duration,row["end"]) if row["end"] is not None else duration
    return a*max(0,min(1,(now-row["start"])/f["in"] if f["in"] else 1,
                       (end-now)/f["out"] if f["out"] else 1))


def dip_amount(seq, transition, index, fps, start=0):
    """Dip on both sides of an image cut, using at most half of each clip.
    No fade at project start or at the held final frame. No audio changes."""
    if not seq or len(seq["clips"])<2 or transition["kind"]=="none":
        return 0
    index=sequence_index(index,fps,start)
    n, local, count=schedule(seq,index,fps)
    total=sum((length(c)*fps+999)//1000 for c in seq["clips"])
    span=min(count//2,max(1,(transition["ms"]*fps+1999)//2000))
    if not span:
        return 0
    amount=0
    if (n>0 or seq["repeat"] and index>=total) and local<span:
        amount=(span-local)/span
    if (n<len(seq["clips"])-1 or seq["repeat"]) and local>=count-span:
        amount=max(amount,(local-(count-span)+1)/span)
    return amount
