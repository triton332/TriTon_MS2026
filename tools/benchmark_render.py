"""S18 reproducible CPU/Auto smoke matrix + 4-minute silent technical test.
No copyrighted or generated music: PCM zero bytes and colored visual fixtures."""
import argparse
import json
import math
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
from threading import Event
import time

from PIL import Image, ImageDraw
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from studio.exporter import encode,size_for,validate
from studio.composition import IDS

def fixture(folder,cfg,duration):
    w,h=size_for(cfg)
    # Sparse allocation when supported. Bytes are all digital silence.
    with (folder/"source.pcm").open("wb") as f:
        f.truncate(cfg["samples"]*cfg["channels"]*2)
    frames=math.ceil(cfg["samples"]*cfg["fps"]/cfg["hz"])
    (folder/"heights.bin").write_bytes(bytes(154*frames))
    Image.new("RGB",(w,h),"#172339").save(folder/"poster.jpg",quality=95)
    for k in ("title","cover","artist"):
        im=Image.new("RGBA",(w,h))
        if k=="title":
            ImageDraw.Draw(im).rectangle((w//4,h//4,w*3//4,h//4+max(8,h//50)),fill="#f7df8f")
        im.save(folder/(k+".png"))
    # Distinct cue fixtures at start and near the end. No lyric reproduction.
    top=h*3//4
    for i,color in [(0,"#ff00ff"),(1,"#00ffff")]:
        im=Image.new("RGBA",(w,max(16,h//10)))
        ImageDraw.Draw(im).rectangle((w//3,2,w*2//3,im.height-3),fill=color)
        im.save(folder/f"cue-{i}.png")
    when=round(duration*1000/2)
    cfg["mv"]={"motion":0,"logo":0,"hasLogo":False,"top":top,"cues":[[0,True],[when,True]],
      "composition":{"version":1,"layers":[{"id":k,"enabled":True,"start":0,"end":None,"opacity":100} for k in IDS]},
      "visualizer":{"version":1,"style":"mirror","source":"spectrum","primary":"#f4f4f9","secondary":"#7664db",
                    "gradient":True,"size":65,"height":90,"x":50,"y":58,"sensitivity":100,"stroke":4,"opacity":100,"glow":12}}
    return frames

def verify_cues(movie,cfg,duration):
    w,h=size_for(cfg); x,y=w//2,h*3//4+h//20
    for t,which in ((0,"magenta"),(duration*.75,"cyan")):
        raw=subprocess.check_output(["ffmpeg","-v","error","-threads","1","-ss",str(t),"-i",str(movie),
            "-frames:v","1","-vf",f"crop=2:2:{x//2*2}:{y//2*2}","-f","rawvideo","-pix_fmt","rgb24","-threads","1","-"])
        r,g,b=np.frombuffer(raw,dtype=np.uint8).reshape(-1,3).mean(axis=0)
        assert b>140 and (r>140 and g<110 if which=="magenta" else g>140 and r<110),(t,r,g,b)

def one(root,res,aspect,fps,seconds,backend="cpu",dynamic=False):
    with tempfile.TemporaryDirectory(dir=root,prefix="fixture-") as d:
        d=Path(d);output=d/"Kiểm tra MV.mp4";hz=48000
        cfg=dict(res=res,aspect=aspect,fps=fps,rate=6,mode=1,hz=hz,channels=2,
                 samples=round(seconds*hz)+1,color="#ffffff",backend=backend,quality="high")
        actual=cfg["samples"]/hz
        frames=fixture(d,cfg,actual)
        if dynamic:
            cfg["mv"]["motion"]=1
            # Synthetic geometry levels are visual-only stress inputs, not audio.
            (d/"heights.bin").write_bytes(bytes((i*7+j*11)%255 for i in range(frames) for j in range(154)))
        result=encode(d,output,cfg,Event(),lambda p:None)
        assert result["frames"]==frames and (result["reused_frames"]==0 if dynamic else result["reused_frames"]>0)
        verify_cues(output,cfg,actual)
        result.update(aspect=("16:9","4:5","9:16")[aspect],source_s=actual,dynamic=dynamic,passed=True)
        print("S18 BENCH "+json.dumps(result,ensure_ascii=False),flush=True)
        return result

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--long",action="store_true")
    parser.add_argument("--matrix",action="store_true")
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    rows=[]
    print("S18 PLATFORM "+json.dumps({"platform":platform.platform(),"cpu":platform.processor(),
           "cores":os.cpu_count(),"ffmpeg":subprocess.check_output(["ffmpeg","-version"],text=True).splitlines()[0]}),flush=True)
    with tempfile.TemporaryDirectory(prefix="TriTon QA ") as root:
        if args.matrix:
            for res in (1,2,3):
                for aspect in (0,1,2):
                    rows.append(one(root,res,aspect,(24,30,60)[aspect],.55))
            rows.append(one(root,0,0,30,.55,"auto"))
            rows.append(one(root,3,0,30,3,dynamic=True))
        if args.long:
            rows.append(one(root,1,0,30,240))
    args.output.write_text(json.dumps(rows,indent=2),encoding="utf-8")
    print("S18 render matrix / long benchmark passed",flush=True)
if __name__=="__main__":
    main()
