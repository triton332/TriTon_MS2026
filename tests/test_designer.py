"""Composition validation, exact timing and compositing (no music fixtures)."""
import copy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PIL import Image
from studio.composition import IDS, opacity, validate_composition
from studio.mv import Compositor, layer_names, validate_design
from test_mv import design


def composition():
    return dict(version=1, layers=[dict(id=k, enabled=True, start=0, end=None, opacity=100) for k in IDS])


class CompositionTests(unittest.TestCase):
    def test_optional_contract_and_legacy(self):
        validate_design(design())
        validate_design(dict(design(), composition=composition()))

    def test_reject_bad_versions_and_missing_rows(self):
        for v in (0, True, 2):
            with self.assertRaises(ValueError):
                validate_composition(dict(composition(), version=v))
        with self.assertRaises(ValueError):
            validate_composition(dict(composition(), layers=composition()['layers'][:-1]))

    def test_reject_bad_fields_and_duplicate_ids(self):
        for key, val in (('id','../file'),('id','background'),('enabled',1),
                         ('start',True),('start',-1),('end',0),('end',1800001),
                         ('opacity',101),('opacity',2.5)):
            c=composition()
            c['layers'][1][key]=val
            with self.subTest(key=key,val=val), self.assertRaises(ValueError):
                validate_composition(c)

    def test_background_cannot_be_reordered(self):
        c=composition()
        c['layers'][0],c['layers'][1]=c['layers'][1],c['layers'][0]
        with self.assertRaises(ValueError):
            validate_composition(c)

    def test_exact_frame_bounds_and_null_end(self):
        r=dict(id='title', enabled=True, start=100, end=600, opacity=60)
        for fps in (24,30,60):
            for i in range(fps):
                self.assertEqual(opacity(r,i,fps), .6 if 100*fps<=i*1000<600*fps else 0)
        r['end']=None
        self.assertEqual(opacity(r,10000,60),.6)
        r['enabled']=False
        self.assertEqual(opacity(r,10000,60),0)


class AdvancedFrameTests(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.size=(144,81)
        self.c=composition()
        self.cfg=dict(fps=30,mv=dict(motion=0,logo=0,hasLogo=False,
                    cues=[[200,True],[700,False]],top=61,composition=self.c))
        for key,color in [('cover','red'),('artist','blue'),('title','lime')]:
            im=Image.new('RGBA',self.size)
            im.putpixel((50,20),Image.new('RGBA',(1,1),color).getpixel((0,0)))
            im.save(self.root/(key+'.png'))
        Image.new('RGBA',(144,8),'white').save(self.root/'cue-0.png')

    def row(self,key):
        return next(r for r in self.c['layers'] if r['id']==key)

    def test_derived_assets_and_no_legacy_plate(self):
        self.assertEqual(layer_names(self.cfg),{'cover.png','artist.png','title.png','cue-0.png'})

    def test_color_order_timing_opacity_and_visualizer(self):
        self.row('title').update(start=100,end=600,opacity=50)
        self.row('artist')['enabled']=False
        self.row('background')['enabled']=False
        self.row('visualizer').update(start=200,end=400)
        renderer=Compositor(self.root,self.cfg,self.size)
        src=Image.new('RGB',self.size,'white')
        for i,expected in ((0,(255,0,0)),(3,(127,128,0)),(17,(127,128,0)),(18,(255,0,0))):
            frame=renderer.background(src,i)
            self.assertEqual(frame.getpixel((0,0)),(16,17,20))
            hit=[]
            renderer.overlay(frame,i,lambda target,alpha:hit.append(alpha))
            self.assertEqual(frame.getpixel((50,20)),expected)
            self.assertEqual(hit,[1] if 6<=i<12 else [])
            self.assertEqual(frame.getpixel((50,63)),(255,255,255) if 6<=i<21 else (16,17,20))
        rows=self.c['layers']
        a,b=rows.index(self.row('title')),rows.index(self.row('cover'))
        rows[a],rows[b]=rows[b],rows[a]
        renderer=Compositor(self.root,self.cfg,self.size)
        frame=renderer.background(src,10)
        renderer.overlay(frame,10)
        self.assertEqual(frame.getpixel((50,20)),(255,0,0))

    def test_background_blend(self):
        self.row('background')['opacity']=50
        renderer=Compositor(self.root,self.cfg,self.size)
        bg=renderer.background(Image.new('RGB',self.size,(100,101,102)),0)
        self.assertEqual(bg.getpixel((0,0)),(58,59,61))
