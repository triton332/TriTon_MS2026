"""Independent smoke check: stored S17 look + actual branded native MP4 pixels."""
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import numpy as np

folder=Path(sys.argv[1])
assert (folder/"template-passed.txt").exists()
with sqlite3.connect(folder/"exports.sqlite3") as db:
    rows=db.execute("SELECT data FROM snapshots").fetchall()
    record=json.loads(db.execute("SELECT record FROM exports").fetchone()[0])
    assert record["render"]["quality"]=="high" and record["render"]["encoder"]=="libx264" and record["render"]["audio_kbps"]==192
assert len(rows)==1
doc=json.loads(rows[0][0])
assert doc["format"]=="TriTon/6"
d=doc["tracks"][0]["design"]
assert d["cues"]==[[200,"Lời minh họa"],[800,""]]
assert d["visualizer"]["style"]=="mirror"
assert d["visualizer"]["primary"]=="#ff00ff" and d["visualizer"]["secondary"]=="#00ffff"
assert d["typography"]["layers"]["title"]["fill"]=="#ff00ff"
assert d["layouts"][0]["title"]["y"]==320
movie=folder/"smoke.mp4"
info=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-of","json",str(movie)]))
v=next(s for s in info["streams"] if s["codec_type"]=="video")
a=next(s for s in info["streams"] if s["codec_type"]=="audio")
assert (v["width"],v["height"],v["codec_name"],v["nb_frames"],a["codec_name"])==(3840,2160,"h264","30","aac")
raw=subprocess.check_output(["ffmpeg","-v","error","-threads","1","-ss","0.6","-i",str(movie),"-frames:v","1","-f","rawvideo","-pix_fmt","rgb24","-threads","1","-"])
pixels=np.frombuffer(raw,dtype=np.uint8).reshape(2160,3840,3)
magenta=(pixels[:,:,0]>150)&(pixels[:,:,1]<115)&(pixels[:,:,2]>150)
cyan=(pixels[:,:,0]<115)&(pixels[:,:,1]>150)&(pixels[:,:,2]>150)
assert magenta[480:930].sum()>50, "Branded title pixels missing"
assert cyan[1200:1560].sum()>30, "Branded visualizer pixels missing"
print("S18 branded 4K template snapshot and MP4 title/visualizer colors verified")
