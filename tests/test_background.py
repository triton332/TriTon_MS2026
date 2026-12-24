from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
import copy
import hashlib
import unittest
from PIL import Image
from studio import background as bg
from studio.projects import Library,validate_project
from studio.health import Health
from test_mv import design

def image(ref='a'*64,duration=400):
    return dict(kind='image',ref=ref,name='Ảnh.png',duration=duration)

def video(ref='b'*64):
    return dict(kind='video',ref=ref,name='Nền.mp4',duration=800,**{'in':100,'out':500})

def seq(clips,repeat=True,shade=0):
    return dict(version=1,clips=clips,repeat=repeat,shade=shade)


class SequenceTests(unittest.TestCase):
    def test_schema_rejects_invalid_and_mixed_types(self):
        for bad in [seq([]),seq([image()]*13),seq([image(),video()]),seq([video(),video()]),
                    seq([dict(video(),out=101)]),seq([dict(image(),ref='../secret')]),
                    seq([image()],shade=76),seq([image()],repeat=1)]:
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                bg.validate_sequence(bad)

    def test_sequence_starts_at_background_layer(self):
        self.assertEqual(bg.sequence_index(20,30,500),5)
        self.assertEqual(bg.sequence_index(1,30,500),0)
        self.assertEqual(bg.sequence_index(24,24,500),12)

    def test_loop_and_hold_exact_frame_counts(self):
        for fps in (24,30,60):
            c=(400*fps+999)//1000
            s=seq([video()])
            self.assertEqual(bg.schedule(s,c-1,fps),(0,c-1,c))
            self.assertEqual(bg.schedule(s,c,fps),(0,0,c))
            s['repeat']=False
            self.assertEqual(bg.schedule(s,c+100,fps),(0,c-1,c))
        s=seq([image(duration=100),image(duration=200)])
        self.assertEqual(bg.schedule(s,3,30),(1,0,6))
        self.assertEqual(bg.schedule(s,9,30),(0,0,3))

    def test_portability_and_health_including_new_refs(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp);lib=Library(root/'Projects')
            audio=lib.put(b'silence fixture',True,True)
            path=root/'image.png';Image.new('RGB',(16,16),'red').save(path)
            ref=lib.put(path.read_bytes(),True,True)
            track=dict(id='a'*32,song='b'*32,master=True,label='V1',filename='test.wav',
                       title='Test',artist='',audio=audio,notes='',background=None,cover=None,logo=None,
                       channels=[dict(rights=0,state=0,url='') for _ in range(2)],
                       settings=dict(theme=0,tint=0,mode=0,fps=30,amp=50,res=0,rate=6,aspect=0),
                       design=dict(design(),sequence=seq([image(ref)])))
            doc=dict(format='TriTon/3',name='Dự án',selected=track['id'],millis=0,tracks=[track])
            self.assertEqual(validate_project(doc),{audio,ref})
            with self.assertRaises(ValueError):validate_project(dict(doc,format='TriTon/2'))
            lib.autosave(doc);archive=root/'Thử.triton';lib.save(archive,doc)
            self.assertEqual(Library(root/'other').load(archive),doc)
            health=Health(root).scan()
            self.assertEqual(set(health['projects'][0]['refs']),{audio,ref})
            lib.path(ref).unlink()
            self.assertTrue(any(p['key']==ref and p['status']=='missing' for p in Health(root).scan()['assets']))

    def test_frozen_sources_reject_substitution(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp);media=root/'media';media.mkdir();dest=root/'render';dest.mkdir()
            (media/('a'*64)).write_bytes(b'mismatch')
            with self.assertRaises(ValueError):bg.prepare(dest,media,seq([image()]),Event())


class DecodeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=TemporaryDirectory()
        cls.root=Path(cls.tmp.name)
        path=cls.root/('b'*64)
        bg.command_run(["ffmpeg","-nostdin","-v","error","-f","lavfi","-i","color=c=0x600018:s=320x180:r=30:d=0.3",
                        "-f","lavfi","-i","color=c=0x001860:s=320x180:r=30:d=0.5","-filter_complex",
                        "[0:v][1:v]concat=n=2:v=1:a=0","-an","-c:v","libx264","-pix_fmt","yuv420p",
                        "-threads","2","-f","mp4",str(path)])
        for ref,col in [('a'*64,'red'),('c'*64,'blue')]:
            Image.new('RGB',(32,24),col).save(cls.root/ref,format='PNG')

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_video_metadata_and_preview(self):
        import io
        p=self.root/('b'*64)
        self.assertEqual(bg.inspect(p,'video')['duration'],800)
        clip=video()
        for local,red in [(0,True),(7,False)]:
            img=Image.open(io.BytesIO(bg.make_preview(p,clip,local,30,(64,80),0)))
            self.assertEqual(img.size,(64,80))
            r,g,b=img.getpixel((5,5));self.assertEqual(r>b,red)

    def test_video_decoder_frames_trim_repeat_hold(self):
        for repeat in (True,False):
            reader=bg.BackgroundReader(self.root,seq([video()],repeat),(64,80),30)
            try:
                for i in range(30):
                    r,g,b=reader.get(i).getpixel((5,5))
                    self.assertEqual(r>b,i%12<6 if repeat else i<6,str(i))
            finally:reader.close()

    def test_slideshow_reorder_shade_and_hold(self):
        reader=bg.BackgroundReader(self.root,seq([image(duration=100),image('c'*64,100)],False,50),(80,64),30)
        try:
            self.assertEqual(reader.get(0).getpixel((0,0)),(135,8,10))
            self.assertEqual(reader.get(3).getpixel((0,0)),(8,8,137))
            self.assertEqual(reader.get(25).getpixel((0,0)),(8,8,137))
        finally:reader.close()
