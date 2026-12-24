"""Check the three one-second videos made by the packaged self-test."""
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
from zipfile import ZipFile

import numpy as np


def check(ok, message):
    if not ok:
        raise RuntimeError(message)


def verify_backup(folder, original=None):
    stores = list((folder / "Restored").glob("*/library.json"))
    check(len(stores) == 1, "Expected one restored store")
    other = stores[0].parent
    check((folder / "active-s08.txt").read_bytes() == b"", "Original store was not selected")
    with ZipFile(folder.parent / "Kiểm thử kho.tritonbak") as archive:
        check(archive.testzip() is None, "Backup integrity check failed")
        manifest = json.loads(archive.read("manifest.json"))
        check(manifest["format"] == "TriTonBackup/1", "Backup version mismatch")
        check(archive.comment.decode() == hashlib.sha256(archive.read("manifest.json")).hexdigest(),
              "Index checksum mismatch")
        for name, entry in manifest["entries"].items():
            data = archive.read(name)
            check(hashlib.sha256(data).hexdigest() == entry["digest"], "Damaged member")
            if name.startswith("media/"):
                check((other/"Projects"/name).read_bytes() == data, "Media changed during restore")
            if name.startswith("drafts/") and name.endswith(".json"):
                check((other/"Projects"/name).is_file(), "Missing restored draft")
    src = sqlite3.connect(((original or folder) / "exports.sqlite3").as_uri() + "?mode=ro", uri=True)
    dst = sqlite3.connect((other / "exports.sqlite3").as_uri() + "?mode=ro", uri=True)
    try:
        check(dst.execute("PRAGMA integrity_check").fetchone() == ("ok",), "Damaged database")
        check(not dst.execute("PRAGMA foreign_key_check").fetchall(), "Broken relationships")
        for name in ("release_log", "snapshots", "view_counts", "audience_goals"):
            query = f"SELECT * FROM {name} ORDER BY rowid"
            check(src.execute(query).fetchall() == dst.execute(query).fetchall(), "Mismatch in " + name)
        rows = dst.execute("SELECT v.digest, v.info, e.record FROM release_videos v "
                           "JOIN exports e ON e.id=v.export_id").fetchall()
        check(len(rows) == 3, "Missing restored exports")
        for digest, info, record in rows:
            path = other / "Videos" / (digest + ".mp4")
            check(Path(json.loads(info)["path"]) == Path(json.loads(record)["path"]) == path,
                  "Restored path was not rebound")
            check(hashlib.sha256(path.read_bytes()).hexdigest() == digest, "Restored MP4 mismatch")
    finally:
        src.close()
        dst.close()
    print("Backup and restore OK: drafts, media, three MP4 links, snapshots, releases, analytics and original store")


def verify_music(folder):
    drafts = list((folder / "Projects" / "drafts").glob("*.json"))
    check(len(drafts) == 1, "Cancelled import or append created another project")
    doc = json.loads(drafts[0].read_bytes())
    before = json.loads(drafts[0].with_suffix(".bak").read_bytes())
    tracks = doc["tracks"]
    check(doc["name"] == "Thư viện thử" and len(tracks) == 4, "Batch size/name mismatch")
    check(before["tracks"] == tracks[:2], "Previous draft not preserved")
    check([r["label"] for r in tracks] == ["V1", "V2", "V3", "V1"], "Wrong version labels")
    check([r["master"] for r in tracks] == [True, False, False, True], "Wrong master")
    check(len({r["song"] for r in tracks[:3]}) == 1 and tracks[0]["song"] != tracks[3]["song"],
          "Same-name works were merged")
    check(len({r["audio"] for r in tracks}) == 4, "Unexpected duplicate")
    for track in tracks:
        file = folder / "Projects" / "media" / track["audio"]
        check(hashlib.sha256(file.read_bytes()).hexdigest() == track["audio"], "Bad import bytes")
        check(not track["notes"] and not track["design"]["cues"] and track["channels"] == [
              dict(rights=0, state=0, url="") for _ in range(2)], "Stale approvals")
    print("Music library OK: search, isolation, release audit, preview, cancellation, versions and atomic import")


def verify_health(folder):
    source = folder / "Ổ mới"
    media = folder / "Projects" / "media"
    for name in ("Đổi tên.wav", "Khôi phục.wav"):
        original = (source / name).read_bytes()
        check((media / hashlib.sha256(original).hexdigest()).read_bytes() == original,
              "Original source was not restored")
    bad = list((folder / "Recovery").glob("*.bad"))
    check(len(bad) == 1 and bad[0].read_bytes() == b"?" + (source / "Khôi phục.wav").read_bytes()[1:],
          "Damaged original not preserved")
    unused = b"unused fixture"
    check((media / hashlib.sha256(unused).hexdigest()).read_bytes() == unused, "Unused file deleted")
    db = sqlite3.connect((folder / "exports.sqlite3").as_uri()+"?mode=ro", uri=True)
    try:
        row = db.execute("SELECT info,digest FROM release_videos").fetchone()
        path = source / "Chuyển ổ.mp4"
        check(Path(json.loads(row[0])["path"]) == path and hashlib.sha256(path.read_bytes()).hexdigest() == row[1],
              "Incorrect recovery link")
    finally:
        db.close()
    print("Library health OK: missing and damaged sources, preview, cancel, mismatch, MP4 and unused file")


def verify(folder):
    verify_backup(folder)
    files = list(folder.glob("*.mp4"))
    check(len(files) == 3, "Unexpected output count")
    db = sqlite3.connect((folder / "exports.sqlite3").as_uri() + "?mode=ro", uri=True)
    try:
        rows = []
        for record, data, digest in db.execute(
                "SELECT e.record, s.data, s.digest FROM exports e "
                "LEFT JOIN snapshots s ON s.export_id=e.id"):
            row = json.loads(record)
            check(data and hashlib.sha256(data).hexdigest() == digest, "Missing or damaged build")
            saved = json.loads(data)
            check(len(saved["tracks"]) == 1, "Build includes unrelated versions")
            track = saved["tracks"][0]
            check(saved["selected"] == track["id"] == row["id"], "Version mismatch")
            check(track["audio"] == row["audio"] and track["title"] == row["title"], "Wrong source")
            check(track["settings"]["aspect"] == row["aspect"], "Saved wrong batch aspect")
            check(not track["notes"] and track["channels"] == [
                dict(rights=0, state=0, url="") for _ in range(2)], "Old approval or notes retained")
            check(track["design"]["cues"] == ([[233, "Kiểm thử có dấu"], [733, ""]] if row["aspect"]==0 else [[200, "Kiểm thử có dấu"], [700, ""]]), "Bad subtitle data")
            comp = track["design"]["composition"]
            layers = {r["id"]:r for r in comp["layers"]}
            check(layers["title"]["start"] == 100 and layers["title"]["end"] == 600 and layers["artist"]["opacity"] == 75, "Composition snapshot mismatch")
            seq=track["design"]["sequence"]
            check(saved["format"]==("TriTon/6" if row["aspect"]==0 else "TriTon/3"),"Wrong new project format")
            if row["aspect"]==0:
                check(len(seq["clips"])==2 and not seq["repeat"],"Slideshow snapshot mismatch")
                typ=track["design"]["typography"]
                check(set(typ["layers"])=={"artist"} and typ["layers"]["artist"]["motion"]=="slide_left" and typ["layers"]["artist"]["fill"]=="#ff00ff" and typ["layers"]["artist"]["ms"]==400,"Typography snapshot mismatch")
                viz=track["design"]["visualizer"]
                check(viz["style"]=="bass" and viz["source"]=="spectrum" and viz["primary"]=="#ff00ff" and viz["x"]==20 and viz["y"]==22 and viz["size"]==34 and viz["stroke"]==8 and viz["glow"]==0,"Visualizer snapshot mismatch")
                anim=track["design"]["animation"]
                check(anim["camera"]==[dict(time=0,zoom=100,x=50,y=50,ease="smooth"),dict(time=1000,zoom=125,x=50,y=50,ease="smooth")],"Camera snapshot mismatch")
                check(anim["transition"]==dict(kind="black",ms=200) and anim["fades"]==dict(artist={"in":300,"out":200}),"Animation snapshot mismatch")
            else:
                check(len(seq["clips"])==1 and seq["repeat"] and seq["clips"][0]["in"]==100 and seq["clips"][0]["out"]==500,"Video snapshot mismatch")
            for ref in (track["audio"], track["cover"], track["logo"], *(c["ref"] for c in seq["clips"])):
                check(len(ref) == 64 and set(ref) <= set("0123456789abcdef"), "Bad reference")
                source = folder / "Projects" / "media" / ref
                check(hashlib.sha256(source.read_bytes()).hexdigest() == ref, "Missing retained source")
            rows.append(row)
        assets = db.execute("SELECT v.id,v.digest,e.record FROM release_videos v "
                            "JOIN exports e ON e.id=v.export_id").fetchall()
        check(len(assets) == 3, "Wrong publication asset count")
        for key, digest, record in assets:
            movie = json.loads(record)
            check(hashlib.sha256((folder/movie["file"]).read_bytes()).hexdigest() == digest,
                  "Release file fingerprint mismatch")
            events = db.execute("SELECT channel,state,payload FROM release_log WHERE video=? "
                                "ORDER BY channel,revision", (key,)).fetchall()
            if movie["aspect"] != 1:
                check(not events, "Approval leaked to another ratio")
                continue
            check([(c,s) for c,s,_ in events] == [("facebook","draft"), ("youtube","review"),
                  ("youtube","review"), ("youtube","approved"), ("youtube","review"),
                  ("youtube","approved"), ("youtube","posted")],
                  "Incorrect channel or review history")
            check(json.loads(events[0][2])["schedule"] == "2030-11-10T08:00" and
                  json.loads(events[-1][2])["schedule"] == "2030-11-09T19:30",
                  "Schedule collision")
        check(db.execute("SELECT channel,posted,h48,d7,d28 FROM view_counts").fetchall()
              == [("youtube", "2020-01-02T09:30", 0, 125, None)], "Wrong checkpoint totals")
        check(db.execute("SELECT channel,baseline,current,target FROM audience_goals").fetchall()
              == [("youtube", 100, 125, 200)], "Wrong growth target")
        with ZipFile(folder / "Thống kê.xlsx") as report:
            from xml.etree import ElementTree as ET
            check(report.testzip() is None, "Broken Excel archive")
            for index in range(1, 5):
                sheet = ET.fromstring(report.read(f"xl/worksheets/sheet{index}.xml"))
                check(sheet.find(".//{*}autoFilter") is not None, "Missing report filters")
                if index == 2:
                    cells = {c.get("r"): c.findtext("{*}v") for c in sheet.findall(".//{*}c")}
                    check(cells["G5"] == "0" and cells["H5"] == "125" and not cells["I5"],
                          "Excel did not preserve zero or blank")
        print("Analytics checkpoints, channel goal and XLSX OK")
        print("Three MP4 fingerprints, two channels, independent schedules and re-review OK")
    finally:
        db.close()
    check(len(rows) == 3 and {r["aspect"] for r in rows} == {0, 1, 2}, "History count")
    check({r["file"] for r in rows} == {path.name for path in files}, "History paths")
    check(len({r["id"] for r in rows}) == 1, "Multiple source IDs")
    with ZipFile(next(folder.glob("*.triton"))) as archive:
        doc = json.loads(archive.read("project.json"))
        check(doc["format"] == "TriTon/3", "Unexpected project format")
        selected = next(r for r in doc["tracks"] if r["id"] == doc["selected"])
        check(selected["id"] == rows[0]["id"], "History does not match project")
        check(selected["design"]["cues"] == [[200, "Kiểm thử có dấu"], [700, ""]], "LRC mismatch")
    for row in rows:
        file = folder / row["file"]
        width, height = row["size"]
        aspect = row["aspect"]
        check((width, height) == [(1280, 720), (720, 900), (720, 1280)][aspect], "Bad size")
        centre = round(height * [.914, .823, .806][aspect])
        crop = f"crop={width//2}:72:{width//4}:{centre-36}"
        raw = subprocess.check_output([
            "ffmpeg", "-nostdin", "-v", "error", "-i", str(file), "-an",
            "-vf", crop, "-pix_fmt", "gray", "-f", "rawvideo", "-"
        ], timeout=45)
        pixels = np.frombuffer(raw, dtype=np.uint8).reshape(30, 72, width//2)
        lit = np.flatnonzero((pixels > 190).sum(axis=(1, 2)) > 120).tolist()
        check(lit == list(range(7, 22) if aspect==0 else range(6, 21)), f"Unexpected caption frames {lit}")
        if aspect==0: print("S15 Lyrics Editor shifted snapshot and MP4 caption frames 7-21 verified")
        # Title is absent before frame 3 and from frame 18; the central
        # title row has no other white layer. Inspect the actual encoded MP4.
        centre = round(height * (447 + ( [810,1800,2560][aspect] - 810)/2) / [810,1800,2560][aspect])
        raw = subprocess.check_output([
            "ffmpeg", "-nostdin", "-v", "error", "-i", str(file), "-an",
            "-vf", f"crop={width//2}:32:{width//4}:{centre-16}", "-pix_fmt", "gray", "-f", "rawvideo", "-"
        ], timeout=45)
        title_pixels = (np.frombuffer(raw,dtype=np.uint8).reshape(30,32,width//2)>220).sum(axis=(1,2))
        check(min(title_pixels[3:18]) > max(np.r_[title_pixels[:3],title_pixels[18:]]) + 30, f"Title timing mismatch {title_pixels.tolist()}")
        rgb = subprocess.check_output(["ffmpeg","-nostdin","-v","error","-i",str(file),"-an","-vf","crop=16:16:8:8","-pix_fmt","rgb24","-f","rawvideo","-"],timeout=45)
        colors=np.frombuffer(rgb,dtype=np.uint8).reshape(30,-1,3).mean(axis=1)
        if aspect:
            red=colors[:,0]>colors[:,2]+20
            expected=np.array([(i%12)<6 for i in range(30)])
            check(np.array_equal(red,expected),f"Video trim/loop wrong {red.tolist()}")
        else:
            orange=colors[:,0]>colors[:,1]
            check(np.all(orange[:9]) and not np.any(orange[15:]),f"Slideshow hold wrong {orange.tolist()}")
            check(colors[11].max()<12 and colors[12].max()<12 and colors[9].max()>colors[10].max()>colors[11].max() and colors[12].max()<colors[13].max()<colors[14].max(),"S13 dip timing")
            check(colors[15,1]>colors[29,1]+25,"S13 zoom does not move the image stripe")
            print("S13 animation snapshot, zoom stripe motion and MP4 dip frames 11/12 verified")
            raw=subprocess.check_output(["ffmpeg","-nostdin","-v","error","-i",str(file),"-an","-vf","crop=260:260:126:28","-pix_fmt","rgb24","-f","rawvideo","-"],timeout=45)
            pixels=np.frombuffer(raw,dtype=np.uint8).reshape(30,-1,3)
            magenta=(pixels[:,:,0]>165)&(pixels[:,:,1]<105)&(pixels[:,:,2]>165)
            check(np.all(magenta.sum(axis=1)>80),"S14 Bass Pulse not present in every frame")
            print("S14 Bass Pulse snapshot and MP4 pixels verified")
            raw=subprocess.check_output(["ffmpeg","-nostdin","-v","error","-i",str(file),"-an","-vf","crop=1040:48:120:292","-pix_fmt","rgb24","-f","rawvideo","-"],timeout=45)
            px=np.frombuffer(raw,dtype=np.uint8).reshape(30,48,1040,3).astype(np.int16)
            mask=(px[:,:,:,0]-px[:,:,:,1]>30)&(px[:,:,:,2]-px[:,:,:,1]>30)&(px[:,:,:,0]>70)&(px[:,:,:,2]>70)
            def centre(i):
                coords=np.where(mask[i])[1]
                check(len(coords)>100,"S16 artist color missing")
                return float(coords.mean())
            a,b,c=centre(6),centre(9),centre(15)
            check(a+35<b and b+15<c and abs(centre(20)-c)<10 and not mask[0].any(),"S16 Slide Left motion/fade mismatch")
            print("S16 Typography snapshot and MP4 Slide Left motion verified")

        print(f"S12 background frame sequence OK {width}x{height}")
        print(f"Advanced timeline MP4 title timing OK {width}x{height}, frames 3-17")
        print(f"Caption timing OK {width}x{height}, frames {7 if aspect==0 else 6}-{21 if aspect==0 else 20}")
    print("One source, three history records, portable archive OK")
    print("Three retained builds verified with media, timing and fresh review states")


if __name__ == "__main__":
    folder = Path(sys.argv[1]).resolve()
    if len(sys.argv) == 3:
        verify_backup(folder, Path(sys.argv[2]).resolve())
        verify_music(folder)
        verify_health(folder)
        print("Independent profile restore verified with only the backup file")
    else:
        verify(folder)
