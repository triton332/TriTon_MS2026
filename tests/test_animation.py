"""Camera interpolation, fades, transitions, downgrade refusal and render pixels."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from PIL import Image
from studio.animation import validate_animation, camera_pose, layer_alpha, dip_amount
from studio.mv import Compositor, validate_design, layer_names
from studio.projects import validate_project
from test_designer import composition
from test_mv import design
from test_background import image, seq


def anim(ease="linear"):
    return dict(version=1, camera=[
        dict(time=100,zoom=100,x=0,y=0,ease=ease),
        dict(time=900,zoom=200,x=100,y=100,ease="linear")],
        fades={},transition=dict(kind="none",ms=600))


class AnimationTests(unittest.TestCase):
    def test_strict_schema(self):
        validate_animation(anim())
        for bad in [dict(anim(),version=True),dict(anim(),camera=anim()["camera"]*2),
                    dict(anim(),camera=[dict(anim()["camera"][0],zoom=201)]),
                    dict(anim(),camera=[dict(anim()["camera"][0],ease="bad")]),
                    dict(anim(),fades={"audio":{"in":0,"out":5}}),
                    dict(anim(),transition={"kind":"white","ms":5001})]:
            with self.subTest(bad=bad),self.assertRaises(ValueError):validate_animation(bad)
        with self.assertRaises(ValueError):validate_design(dict(design(),animation=anim()))
        validate_design(dict(design(),composition=composition(),animation=anim()))

    def test_camera_start_end_and_easing(self):
        for fps in (24,30,60):
            keys=anim()["camera"]
            self.assertEqual(camera_pose(keys,0,fps),(1,0,0))
            self.assertEqual(camera_pose(keys,fps,fps),(2,1,1))
            self.assertEqual(camera_pose(keys,fps//2,fps),(1.5,.5,.5))
        self.assertEqual(camera_pose(anim("smooth")["camera"],9,30),(1.15625,.15625,.15625))
        self.assertEqual(camera_pose(anim("hold")["camera"],26,30),(1,0,0))
        self.assertEqual(camera_pose(anim("hold")["camera"],27,30),(2,1,1))

    def test_fade_preserves_time_and_opacity(self):
        r=dict(id="title",enabled=True,start=100,end=900,opacity=80)
        a=dict(anim(),fades={"title":{"in":200,"out":200}})
        for i,v in ((0,0),(3,0),(6,.4),(9,.8),(21,.8),(24,.4),(27,0)):
            self.assertAlmostEqual(layer_alpha(r,i,30,a,1000),v)
        r["end"]=None
        self.assertAlmostEqual(layer_alpha(r,27,30,a,1000),.4)
        r["enabled"]=False
        self.assertEqual(layer_alpha(r,15,30,a,1000),0)

    def test_transition_frame_boundaries_and_hold(self):
        s=seq([image(),image("b"*64)],False)
        t=dict(kind="black",ms=200)
        self.assertEqual([dip_amount(s,t,i,30) for i in (0,8,9,10,11,12,13,14,15,29)],
                         [0,0,1/3,2/3,1,1,2/3,1/3,0,0])
        self.assertEqual(dip_amount(s,t,17,30,200),1)
        s["repeat"]=True
        self.assertEqual(dip_amount(s,t,23,30),1)
        self.assertEqual(dip_amount(s,t,24,30),1)

    def test_crop_and_dip_pixels(self):
        with TemporaryDirectory() as tmp:
            folder=Path(tmp);size=(80,40)
            for name in ("cover","title","artist"):
                Image.new("RGBA",size).save(folder/(name+".png"))
            a=anim();c=composition()
            cfg=dict(fps=30,samples=48000,hz=48000,mv=dict(motion=0,logo=0,hasLogo=False,cues=[],top=0,composition=c,animation=a))
            source=Image.new("RGB",size,"red");source.paste("blue",(40,20,80,40))
            r=Compositor(folder,cfg,size)
            self.assertEqual(r.background(source,0).getpixel((0,0)),(255,0,0))
            self.assertEqual(r.background(source,27).getpixel((5,5)),(0,0,255))
            a["transition"]=dict(kind="white",ms=200)
            cfg["mv"]["sequence"]=seq([image(),image("b"*64)],False)
            self.assertEqual(r.background(source,12).getpixel((0,0)),(255,255,255))

    def test_project_version_and_validation(self):
        tr=dict(id="a"*32,song="b"*32,master=True,label="V1",filename="silence.wav",title="test",artist="",audio="c"*64,notes="",background=None,logo=None,cover=None,
          channels=[dict(rights=0,state=0,url="") for _ in range(2)],
          settings=dict(theme=0,tint=0,mode=0,fps=30,amp=50,res=0,rate=6,aspect=0),
          design=dict(design(),composition=composition(),animation=anim()))
        doc=dict(format="TriTon/4",name="test",selected=tr["id"],millis=0,tracks=[tr])
        self.assertEqual(validate_project(doc),{"c"*64})
        for fmt in ("TriTon/2","TriTon/3"):
            with self.assertRaises(ValueError):validate_project(dict(doc,format=fmt))

    def test_layer_fade_composited_pixels(self):
        with TemporaryDirectory() as tmp:
            folder=Path(tmp);size=(80,40)
            for name in ("cover","artist","title"):
                Image.new("RGBA",size,"white" if name=="title" else (0,0,0,0)).save(folder/(name+".png"))
            a=dict(anim(),camera=[],fades={"title":{"in":200,"out":200}})
            c=composition()
            cfg=dict(fps=30,samples=48000,hz=48000,mv=dict(motion=0,logo=0,hasLogo=False,cues=[],top=0,composition=c,animation=a))
            r=Compositor(folder,cfg,size)
            for index,expected in ((0,0),(3,128),(6,255),(27,128)):
                frame=Image.new("RGB",size,"black")
                r.overlay(frame,index)
                self.assertEqual(frame.getpixel((40,20)),(expected,)*3)

    def test_snapshot_rejects_animation_mismatch_and_preserves_version(self):
        from studio.projects import Library, unpack
        from studio.snapshots import capture
        with TemporaryDirectory() as tmp:
            lib=Library(Path(tmp)/"Projects")
            ref=lib.put(b"silent fixture",True,True)
            d=dict(design(),composition=composition(),animation=anim())
            cfg=dict(record=dict(id="a"*32,song="b"*32,project="test",audio=ref,source="silence.wav",version="V1"),
                     theme=0,tint=0,mode=0,fps=30,amp=50,res=0,rate=6,aspect=0,title="test",
                     keep=dict(artist="",design=d,background=None,cover=None,logo=None),
                     mv=dict(motion=d["motion"],logo=d["logo"],hasLogo=False,cues=[[t,bool(s)] for t,s in d["cues"]],composition=d["composition"],animation=d["animation"]))
            self.assertEqual(unpack(capture(cfg,lib))["format"],"TriTon/4")
            cfg["mv"]["animation"]=dict(anim(),camera=[])
            with self.assertRaises(ValueError):capture(cfg,lib)
