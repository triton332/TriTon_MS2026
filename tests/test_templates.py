from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from studio.templates import Templates, validate_template, MAX_BYTES, MAX_ITEMS

def fixture(name="Mẫu vàng"):
    layout={k:dict(x=500,y=y,size=40,font=0,ink=1) for k,y in (("title",400),("artist",250),("caption",850))}
    return dict(format="TriTonTemplate/1",name=name,look=dict(preset=1,motion=1,logo=0,
         layouts=[deepcopy(layout) for _ in range(3)],typography=None,visualizer=None),
         settings=dict(theme=1,tint=0,mode=0,amp=65))

class TemplateTests(unittest.TestCase):
    def test_roundtrip(self):
        with TemporaryDirectory() as root:
            root=Path(root);lib=Templates(root);d=fixture()
            self.assertEqual(lib.add(d),[d]);self.assertEqual(Templates(root).list(),[d])
            p=root/"Mẫu riêng.tritontemplate";lib.export_file(d,p)
            self.assertEqual(lib.remove(d["name"]),[]);self.assertEqual(lib.import_file(p),[d])
            with self.assertRaises(FileExistsError):lib.export_file(d,p)
            self.assertEqual(json.loads(p.read_text("utf-8")),d)
    def test_duplicate_name_keeps_original(self):
        with TemporaryDirectory() as root:
            lib=Templates(root);lib.add(fixture());before=lib.path.read_bytes()
            with self.assertRaises(ValueError):lib.add(fixture("MẪU VÀNG"))
            self.assertEqual(lib.path.read_bytes(),before)
    def test_deny_extra_content(self):
        for key in ("cues","sequence","animation","composition","audio","path","logoRef"):
            d=fixture();d["look"][key]=[]
            with self.assertRaises(ValueError):validate_template(d)
        d=fixture();d["look"]["layouts"][0]["title"]["asset"]="secret"
        with self.assertRaises(ValueError):validate_template(d)
    def test_invalid_import_atomic(self):
        with TemporaryDirectory() as root:
            lib=Templates(root);lib.add(fixture());before=lib.path.read_bytes()
            p=Path(root)/"bad.tritontemplate"
            for raw in (b"wrong",b"x"*(MAX_BYTES+1),b'{"format":"TriTon/6"}'):
                p.write_bytes(raw)
                with self.assertRaises(ValueError):lib.import_file(p)
                self.assertEqual(lib.path.read_bytes(),before)
    def test_ranges(self):
        for key,v in (("theme",3),("amp",True),("amp",101)):
            d=fixture();d["settings"][key]=v
            with self.assertRaises(ValueError):validate_template(d)
        for name in ("", "a\nb", "a"*61, " leading"):
            with self.assertRaises(ValueError):validate_template(fixture(name))
    def test_max_and_delete(self):
        with TemporaryDirectory() as root:
            lib=Templates(root)
            for i in range(MAX_ITEMS):lib.add(fixture(str(i)))
            with self.assertRaises(ValueError):lib.add(fixture("overflow"))
            self.assertEqual(len(lib.list()),MAX_ITEMS)
            self.assertEqual(len(lib.remove("0")),MAX_ITEMS-1)
            with self.assertRaises(ValueError):lib.remove("0")
