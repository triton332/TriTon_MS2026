"""S14 tests use numerical visual-level fixtures, not generated recordings."""
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from PIL import Image
import hashlib
import math

from studio.visualizer import STYLES, validate_visualizer, geometry, draw
from studio.mv import validate_design, layer_names
from studio.projects import validate_project, Library, unpack
from studio.snapshots import capture
from test_designer import composition
from test_mv import design
from test_animation import anim

def visualizer(style="minimal", **kwargs):
    return dict(dict(version=1,style=style,source="wave",primary="#ed3cff",secondary="#66ceff",gradient=True,
         size=60,height=100,x=50,y=50,sensitivity=100,stroke=5,opacity=100,glow=25),**kwargs)

# Fixed visual-analysis vectors independent of any recording.
SAMPLE=[(i*13+i*i*3)%256 for i in range(154)]
ZERO=[0]*154

class VisualizerTests(unittest.TestCase):
    def test_schema_strict_and_registry(self):
        self.assertEqual(len(STYLES),16)
        self.assertEqual(len(set(STYLES)),16)
        for s in STYLES:validate_visualizer(visualizer(s))
        for field,value in (("style","../ring"),("version",True),("source","file"),("size",101),
                            ("height",0),("x",101),("y",-1),("opacity",101),("glow",101),
                            ("stroke",0),("gradient",1),("primary","red"),("sensitivity",True)):
            with self.subTest(field=field),self.assertRaises(ValueError):validate_visualizer(visualizer(**{field:value}))
        with self.assertRaises(ValueError):validate_visualizer(dict(visualizer(),extra="unknown"))
    
    def test_geometry_reacts_for_all_styles_in_three_ratios(self):
        for H in (810,1800,2560):
            signatures=set()
            for style in STYLES:
                v=visualizer(style);low=geometry(v,ZERO,H);high=geometry(v,SAMPLE,H)
                self.assertNotEqual(low,high,style)
                self.assertTrue(0<len(high)<=720,style)
                signatures.add(repr(high))
                for kind,coords,w,t,a in high:
                    self.assertIn(kind,("line","circle","poly"))
                    self.assertTrue(0<=t<=1 and 0<=a<=1 and w>=0)
                    values=coords if kind=="circle" else [p for pair in coords for p in pair]
                    self.assertTrue(all(math.isfinite(n) for n in values))
            self.assertEqual(len(signatures),16)

    def test_native_pixels_distinct_and_reactive(self):
        fingerprints=set()
        for style in STYLES:
            v=visualizer(style)
            high=Image.new("RGB",(480,270),"#101114");low=high.copy()
            draw(high,v,SAMPLE);draw(low,v,ZERO)
            self.assertNotEqual(high.tobytes(),low.tobytes(),style)
            self.assertNotEqual(high.getbbox(),None)
            fingerprints.add(hashlib.sha256(high.tobytes()).hexdigest())
        self.assertEqual(len(fingerprints),16)

    def test_transparency_zero_and_global_layer_alpha(self):
        src=Image.new("RGB",(480,270),"#101114")
        blank=src.copy();draw(blank,visualizer("particle",opacity=0),SAMPLE)
        self.assertEqual(src.tobytes(),blank.tobytes())
        draw(blank,visualizer("piano"),SAMPLE,0)
        self.assertEqual(src.tobytes(),blank.tobytes())
        full=src.copy();half=src.copy()
        draw(full,visualizer("minimal",primary="#ffffff",gradient=False,glow=0),SAMPLE)
        draw(half,visualizer("minimal",primary="#ffffff",gradient=False,glow=0),SAMPLE,.5)
        self.assertGreater(max(full.getdata())[0],max(half.getdata())[0])
        self.assertGreater(max(half.getdata())[0],max(src.getdata())[0])

    def test_color_and_glow_effects(self):
        src=Image.new("RGB",(480,270),"black")
        a=src.copy();b=src.copy();c=src.copy()
        draw(a,visualizer("piano",primary="#ff0000",secondary="#00ffff",gradient=False,glow=0),SAMPLE)
        draw(b,visualizer("piano",primary="#ff0000",secondary="#00ffff",gradient=True,glow=0),SAMPLE)
        draw(c,visualizer("piano",primary="#ff0000",secondary="#00ffff",gradient=True,glow=90),SAMPLE)
        self.assertEqual(a.getchannel("G").getextrema()[1],0)
        self.assertGreater(b.getchannel("G").getextrema()[1],100)
        self.assertNotEqual(b.tobytes(),c.tobytes())

    def test_position_and_height(self):
        a=geometry(visualizer("smooth",x=20,y=20),SAMPLE,810)
        b=geometry(visualizer("smooth",x=40,y=40),SAMPLE,810)
        for one,two in zip(a,b):
            for (x,y),(x2,y2) in zip(one[1],two[1]):
                self.assertAlmostEqual(x2-x,288);self.assertAlmostEqual(y2-y,162)
        self.assertNotEqual(geometry(visualizer("smooth",height=25),SAMPLE,810),
                            geometry(visualizer("smooth",height=180),SAMPLE,810))
    
    def test_requires_composition_and_triton5(self):
        with self.assertRaises(ValueError):validate_design(dict(design(),visualizer=visualizer()))
        d=dict(design(),composition=composition(),animation=anim(),visualizer=visualizer())
        validate_design(d)
        tr=dict(id="a"*32,song="b"*32,master=True,label="V1",filename="silence.wav",title="test",artist="",audio="c"*64,notes="",background=None,logo=None,cover=None,
          channels=[dict(rights=0,state=0,url="") for _ in range(2)],
          settings=dict(theme=0,tint=0,mode=0,fps=30,amp=50,res=0,rate=6,aspect=0),design=d)
        doc=dict(format="TriTon/5",name="test",selected=tr["id"],millis=0,tracks=[tr])
        self.assertEqual(validate_project(doc),{"c"*64})
        for fmt in ("TriTon/2","TriTon/3","TriTon/4"):
            with self.assertRaises(ValueError):validate_project(dict(doc,format=fmt))
    
    def test_snapshot_rejects_mismatch(self):
        with TemporaryDirectory() as tmp:
            lib=Library(Path(tmp)/"Projects");ref=lib.put(b"silent fixture",True,True)
            d=dict(design(),composition=composition(),visualizer=visualizer("neon"))
            cfg=dict(record=dict(id="a"*32,song="b"*32,project="test",audio=ref,source="silence.wav",version="V1"),
                     theme=0,tint=0,mode=0,fps=30,amp=50,res=0,rate=6,aspect=0,title="test",
                     keep=dict(artist="",design=d,background=None,cover=None,logo=None),
                     mv=dict(motion=d["motion"],logo=d["logo"],hasLogo=False,top=0,cues=[[t,bool(s)] for t,s in d["cues"]],composition=d["composition"],visualizer=d["visualizer"]))
            self.assertEqual(unpack(capture(cfg,lib))["format"],"TriTon/5")
            self.assertIn("title.png",layer_names(cfg))
            cfg["mv"]["visualizer"]=visualizer("bass")
            with self.assertRaises(ValueError):capture(cfg,lib)
