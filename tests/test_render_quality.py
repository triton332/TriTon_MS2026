from copy import deepcopy
import threading
import tempfile
from pathlib import Path
import unittest
from PIL import Image
import numpy as np
from studio.exporter import size_for,validate
from studio.render_quality import choose_encoder,target_rate,audio_rate,verify_streams,validate_policy
from studio.mv import Compositor
from studio.composition import IDS

class QualityTests(unittest.TestCase):
    def setUp(self):
        self.cfg=dict(res=3,aspect=0,fps=30,rate=6,mode=0,hz=48000,channels=2,samples=48001,color="#fff000")
    def test_targets(self):
        self.assertEqual(target_rate(self.cfg,(3840,2160)),6)
        self.assertEqual(target_rate(dict(self.cfg,quality="high"),(3840,2160)),45)
        self.assertEqual(target_rate(dict(self.cfg,quality="high",fps=60),(3840,2160)),80)
        self.assertEqual(audio_rate(dict(self.cfg,quality="high")),192)
        self.assertEqual(size_for(dict(self.cfg,aspect=2)),(2160,3840))
        self.assertEqual(size_for(dict(self.cfg,aspect=1)),(2160,2700))
    def test_policy_validation(self):
        for key,value in (("backend","invented"),("quality","unknown"),("quality",None)):
            with self.assertRaises(ValueError):validate(dict(self.cfg,**{key:value}))
    def test_auto_probe_and_fallback(self):
        stop=threading.Event();calls=[]
        def q(c,*_):
            calls.append(c);return c=="h264_qsv"
        self.assertEqual(choose_encoder(self.cfg,(3840,2160),stop,q),"libx264")
        self.assertEqual(calls,[])
        self.assertEqual(choose_encoder(dict(self.cfg,backend="auto"),(3840,2160),stop,q),"h264_qsv")
        self.assertEqual(calls,["h264_nvenc","h264_qsv"])
        self.assertEqual(choose_encoder(dict(self.cfg,backend="auto"),(3840,2160),stop,lambda *_:False),"libx264")
    def test_stream_time_and_formats(self):
        v=dict(codec_name="h264",width=3840,height=2160,nb_frames="31",avg_frame_rate="30/1",pix_fmt="yuv420p",duration="1.033333",start_time="0")
        a=dict(codec_name="aac",sample_rate="48000",channels=2,duration="1.000000",start_time="0")
        row=verify_streams({"video":v,"audio":a},self.cfg,31,(3840,2160))
        self.assertAlmostEqual(row["av_delta_ms"],33.33)
        for stream,key,value in (("video","avg_frame_rate","60/1"),("audio","channels",1),("audio","duration","1.1"),("audio","start_time","0.5"),("video","duration","1.1"),("video","pix_fmt","yuv444p")):
            bad=deepcopy({"video":v,"audio":a});bad[stream][key]=value
            with self.assertRaises(ValueError):verify_streams(bad,self.cfg,31,(3840,2160))
    def test_frame_key_and_cue(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            for key in ("cover","title","artist"):
                Image.new("RGBA",(128,72)).save(p/(key+".png"))
            c=dict(self.cfg,res=0,mv=dict(motion=0,logo=0,hasLogo=False,top=50,cues=[[100,False]],composition={"version":1,"layers":[{"id":k,"enabled":True,"start":0,"end":None,"opacity":100} for k in IDS]}))
            com=Compositor(p,c,(128,72));a=np.zeros(154,dtype=np.uint8);b=a.copy();b[0]=1
            self.assertEqual(com.frame_key(0,a),com.frame_key(1,a))
            self.assertNotEqual(com.frame_key(0,a),com.frame_key(3,a))
            self.assertNotEqual(com.frame_key(0,a),com.frame_key(0,b))
            com.layers["layers"][1]["end"]=20
            self.assertNotEqual(com.frame_key(0,a),com.frame_key(1,a))
            com.mv["motion"]=1
            self.assertIsNone(com.frame_key(0,a))
