"""Check all actual JS/Python text motion functions without rendering any audio."""
from pathlib import Path
import subprocess,json,sys,math
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
from studio.typography import transform,progress,STYLES
script=(root/"studio"/"typography.js").read_text(encoding="utf-8")+'''
const out=[]
for(const [s] of textMotions)for(const p of [0,.1,.25,.5,.75,1])for(const strength of [0,50,100])out.push([s,p,strength,typeTransform(s,p,strength)])
console.log(JSON.stringify(out))
'''
# Pass source as stdin to avoid Windows command line limits.
rows=json.loads(subprocess.check_output(["node"],input=script,text=True,encoding="utf-8"))
assert {r[0] for r in rows}==set(STYLES)
for s,p,k,js in rows:
    assert all(math.isclose(a,b,rel_tol=1e-8,abs_tol=1e-8) for a,b in zip(js,transform(s,p,k))),(s,p,k,js)
assert len(rows)==360
print("S16 JS/Python text motion parity: 360 cases passed")
