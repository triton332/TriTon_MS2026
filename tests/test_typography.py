import unittest
from copy import deepcopy
from PIL import Image
from studio.typography import STYLES,validate_typography,transform,progress,animate_plate
from studio.mv import validate_design,layer_names
from test_mv import design
from test_designer import composition
from test_visualizer import visualizer

def row(**kw):
    return dict(dict(font=2,fill="#ffffff",second="#dddddd",gradient=True,outline="#000000",stroke=2,shadow=10,case="upper",motion="rise",ms=600,strength=100),**kw)
def typography(**kw):
    return {"version":1,"layers":{"title":row(**kw)}}

class TypographyTests(unittest.TestCase):
    def test_schema_and_all_styles(self):
        self.assertEqual(len(STYLES),20)
        for s in STYLES:validate_typography(typography(motion=s))
        for k,v in [("font",3),("fill","red"),("gradient",1),("stroke",11),("shadow",-1),("ms",99),("strength",True),("motion","../bad"),("case","bad")]:
            with self.subTest(k=k),self.assertRaises(ValueError):validate_typography(typography(**{k:v}))
    def test_distinct_and_converge(self):
        curves={tuple(tuple(round(v,6) for v in transform(s,p,100)) for p in (.1,.25,.5,.75)) for s in STYLES}
        self.assertEqual(len(curves),20)
        for s in STYLES:
            self.assertEqual(transform(s,1,100),(0,0,1,1,1))
            self.assertEqual(transform(s,.25,0),(0,0,1,1,1))
            for p in range(101):
                dx,dy,x,y,a=transform(s,p/100,100)
                self.assertTrue(x>0 and y>0 and 0<=a<=1)
    def test_short_cue_and_absolute_start(self):
        self.assertEqual(progress(100,100,300,600),0)
        self.assertEqual(progress(150,100,300,600),.5)
        self.assertEqual(progress(200,100,300,600),1)
        self.assertEqual(progress(400,0,1000,600),.8)
    def test_animated_plate_position_and_scale(self):
        item=(Image.new("RGBA",(100,40),"#ffffff"),500,200)
        moved,a=animate_plate(item,row(motion="slide_left"),[500,500],(1440,810),0,0,1000)
        self.assertEqual(moved[1],280);self.assertLess(a,1)
        zoom,a=animate_plate(item,row(motion="zoom_in"),[500,500],(1440,810),0,0,1000)
        self.assertLess(zoom[0].width,100)
        self.assertEqual(animate_plate(item,row(),[500,500],(1440,810),1000,0,1000),(item,1))
    def test_requires_composition(self):
        with self.assertRaises(ValueError):validate_design(dict(design(),typography=typography()))
        validate_design(dict(design(),composition=composition(),visualizer=visualizer(),typography=typography()))
    def test_render_anchor_validation(self):
        cfg={"mv":{"motion":0,"logo":0,"hasLogo":False,"top":0,"cues":[],"composition":composition(),"typography":typography(),"textAnchors":{"title":[500,500]}}}
        self.assertIn("title.png",layer_names(cfg))
        bad=deepcopy(cfg);bad["mv"]["textAnchors"]["title"]=[1001,0]
        with self.assertRaises(ValueError):layer_names(bad)

    def test_snapshot_and_version(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from studio.projects import Library,unpack,validate_project
        from studio.snapshots import capture
        with TemporaryDirectory() as tmp:
            lib=Library(Path(tmp)/"Projects");ref=lib.put(b"silent fixture",True,True)
            d=dict(design(),composition=composition(),typography=typography())
            anchor=[d["layouts"][0]["title"][k] for k in ("x","y")]
            cfg=dict(record=dict(id="a"*32,song="b"*32,project="test",audio=ref,source="silence.wav",version="V1"),theme=0,tint=0,mode=0,fps=30,amp=50,res=0,rate=6,aspect=0,title="test",keep=dict(artist="",design=d,background=None,cover=None,logo=None),mv=dict(motion=d["motion"],logo=d["logo"],hasLogo=False,top=0,cues=[[t,bool(s)] for t,s in d["cues"]],composition=d["composition"],typography=d["typography"],textAnchors={"title":anchor}))
            doc=unpack(capture(cfg,lib));self.assertEqual(doc["format"],"TriTon/6")
            with self.assertRaises(ValueError):validate_project(dict(doc,format="TriTon/5"))
            cfg["mv"]["textAnchors"]={"title":[999,999]}
            with self.assertRaises(ValueError):capture(cfg,lib)

    def test_caption_motion_restarts_per_cue_and_blank_hides(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from studio.mv import Compositor
        with TemporaryDirectory() as tmp:
            folder=Path(tmp);size=(144,81)
            for name in ("cover","title","artist"):Image.new("RGBA",size).save(folder/(name+".png"))
            for i in (0,1):
                p=Image.new("RGBA",(144,30));p.paste((255,255,255,255),(55,5,85,20));p.save(folder/f"cue-{i}.png")
            t={"version":1,"layers":{"caption":row(motion="fade",ms=600)}}
            cfg=dict(fps=30,samples=48000,hz=48000,mv=dict(motion=0,logo=0,hasLogo=False,top=40,cues=[[100,True],[500,True],[800,False]],composition=composition(),typography=t,textAnchors={"caption":[500,700]}))
            c=Compositor(folder,cfg,size)
            def peak(i):
                f=Image.new("RGB",size,"black");c.overlay(f,i);return f.getextrema()[0][1]
            self.assertEqual(peak(3),0);self.assertGreater(peak(9),240);self.assertEqual(peak(15),0);self.assertGreater(peak(20),240);self.assertEqual(peak(24),0)
