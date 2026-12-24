"""S17 portable visual-only templates. No asset paths, lyrics, timings or metadata."""
import json
import os
import tempfile
from pathlib import Path
from .mv import validate_design, integer

MAX_BYTES = 256 * 1024
MAX_ITEMS = 48
KEYS = {"format", "name", "look", "settings"}
LOOK = {"preset", "motion", "logo", "layouts", "typography", "visualizer"}
LAYOUT = {"x", "y", "size", "font", "ink"}

def require(ok):
    if not ok:
        raise ValueError("Template không hợp lệ hoặc vượt giới hạn.")

def validate_template(doc):
    require(type(doc) is dict and set(doc) == KEYS and doc["format"] == "TriTonTemplate/1")
    name = doc["name"]
    require(type(name) is str and 1 <= len(name.strip()) <= 60 and name == name.strip()
            and all(ord(c) >= 32 and ord(c)!=127 for c in name))
    look, settings = doc["look"], doc["settings"]
    require(type(look) is dict and set(look) == LOOK)
    require(type(settings) is dict and set(settings) == {"theme","tint","mode","amp"})
    for k,lo,hi in (("theme",0,2),("tint",0,4),("mode",0,1),("amp",15,100)):
        require(integer(settings[k],lo,hi))
    require(type(look["layouts"]) is list and len(look["layouts"]) == 3)
    for row in look["layouts"]:
        require(type(row) is dict and set(row) == {"title","artist","caption"})
        for style in row.values():
            require(type(style) is dict and set(style) == LAYOUT)
    design = {k:v for k,v in look.items() if v is not None}
    design["cues"] = []
    # Existing consumers are deliberately unchanged. This dummy composition
    # validates optional styles without importing any composition from templates.
    from .composition import IDS
    design["composition"] = {"version":1,"layers":[
        {"id":k,"enabled":True,"start":0,"end":None,"opacity":100} for k in IDS]}
    validate_design(design)
    return doc

def encode(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False, separators=(",",":")).encode("utf-8")

def read_json(path):
    with Path(path).open("rb") as f:
        raw = f.read(MAX_BYTES+1)
    require(len(raw) <= MAX_BYTES)
    return json.loads(raw.decode("utf-8-sig"))

class Templates:
    def __init__(self, root):
        self.path = Path(root)/"mv-templates.json"

    def list(self):
        if not self.path.exists():
            return []
        docs = read_json(self.path)
        require(type(docs) is list and len(docs)<=MAX_ITEMS)
        for doc in docs:
            validate_template(doc)
        require(len({d["name"].casefold() for d in docs})==len(docs))
        return docs

    def write(self, docs):
        require(len(docs)<=MAX_ITEMS)
        raw=encode(docs)
        require(len(raw)<=MAX_BYTES)
        self.path.parent.mkdir(parents=True,exist_ok=True)
        fd, temp=tempfile.mkstemp(prefix=".mv-templates-",dir=self.path.parent)
        try:
            with os.fdopen(fd,"wb") as f:
                f.write(raw)
                f.flush()
                os.fsync(f.fileno())
            os.replace(temp,self.path)
        finally:
            Path(temp).unlink(missing_ok=True)
        return docs

    def add(self, doc):
        validate_template(doc)
        docs=self.list()
        if any(d["name"].casefold()==doc["name"].casefold() for d in docs):
            raise ValueError("Tên mẫu đã tồn tại. Hãy đặt tên khác.")
        return self.write([*docs,doc])

    def remove(self,name):
        docs=self.list()
        out=[d for d in docs if d["name"]!=name]
        require(len(out)==len(docs)-1)
        return self.write(out)

    def import_file(self,path):
        return self.add(read_json(path))

    def export_file(self,doc,path):
        validate_template(doc)
        raw=encode(doc)
        require(len(raw)<=MAX_BYTES)
        # No overwrite, even if another process creates the target after dialog.
        target=Path(path)
        f=target.open("xb")
        try:
            with f:
                f.write(raw)
        except Exception:
            target.unlink(missing_ok=True)
            raise
        return True
