"""Create an editable, single-output project without copying source files."""
import hashlib

from .projects import CHUNK, check, dump, unpack, validate_project


def capture(cfg, library):
    """Freeze the actual output settings, including batch overrides, before rendering."""
    keep = cfg.get("keep")
    if keep is None:
        return None
    check(type(keep) is dict)
    record = cfg["record"]
    settings = {k: cfg[k] for k in ("theme", "tint", "mode", "fps", "amp", "res", "rate", "aspect")}
    track = dict(
        id=record["id"], song=record["song"], master=True, label=record["version"],
        filename=record["source"], audio=record["audio"], title=cfg["title"],
        artist=keep["artist"], settings=settings, design=keep["design"],
        background=keep["background"], logo=keep["logo"], cover=keep["cover"],
        notes="", channels=[dict(rights=0, state=0, url="") for _ in range(2)],
    )
    name = "Bản dựng · " + (track["title"].strip() or record["project"])
    doc = dict(format="TriTon/6" if "typography" in track["design"] else "TriTon/5" if "visualizer" in track["design"] else "TriTon/4" if "animation" in track["design"] else "TriTon/3" if "sequence" in track["design"] else "TriTon/2", name=name[:100], selected=track["id"], millis=0, tracks=[track])
    raw = dump(doc)
    design, mv = track["design"], cfg["mv"]
    check(design.get("typography") == mv.get("typography"))
    if "typography" in design:
        layout=design["layouts"][cfg["aspect"]]
        check(mv.get("textAnchors")=={k:[layout[k]["x"],layout[k]["y"]] for k in design["typography"]["layers"]})
    else: check("textAnchors" not in mv)
    check(design.get("visualizer") == mv.get("visualizer"))
    check(design.get("animation") == mv.get("animation"))
    check(design.get("sequence") == mv.get("sequence"))
    check(design.get("composition") == mv.get("composition"))
    check(design["motion"] == mv["motion"] and design["logo"] == mv["logo"])
    check(bool(track["logo"]) == mv["hasLogo"])
    check([[t, bool(s)] for t, s in design["cues"]] == mv["cues"])
    library.check_files(doc)
    return raw


def reopen(history, key, library):
    """Verify all media on a worker before staging a new project."""
    try:
        doc = unpack(history.snapshot(key))
        check(doc["format"] in ("TriTon/2", "TriTon/3", "TriTon/4", "TriTon/5", "TriTon/6") and len(doc["tracks"]) == 1)
        sizes = library.check_files(doc)
        for ref in sizes:
            digest = hashlib.sha256()
            with library.path(ref).open("rb") as f:
                for block in iter(lambda: f.read(CHUNK), b""):
                    digest.update(block)
            check(digest.hexdigest() == ref)
        return doc
    except (OSError, TypeError, ValueError, KeyError, RecursionError) as exc:
        raise ValueError("Bản dựng bị thiếu hoặc dữ liệu đã thay đổi. Hãy mở tệp .triton đã lưu.") from exc


def retained_media(history):
    """Fail closed. A broken history must not trigger collection of its media."""
    refs = set()
    for raw in history.snapshots():
        refs.update(validate_project(unpack(raw)))
    return refs
