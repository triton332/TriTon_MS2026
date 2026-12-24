"""Versioned composition contract. Time is absolute milliseconds, end exclusive.

S11 supports one clip per built-in visual layer. Audio is the immutable master;
background is the bottom plate. New source types require a new schema version.
"""
IDS = ("background", "visualizer", "logo", "cover", "artist", "title", "caption")
MAX_MS = 1800000


def validate_composition(value):
    def require(ok):
        if not ok:
            raise ValueError("Timeline hoặc lớp hình không hợp lệ.")
    require(type(value) is dict and set(value) == {"version", "layers"})
    require(type(value["version"]) is int and value["version"] == 1)
    rows = value["layers"]
    require(type(rows) is list and len(rows) == len(IDS))
    seen = set()
    for row in rows:
        require(type(row) is dict and set(row) == {"id", "enabled", "start", "end", "opacity"})
        key = row["id"]
        require(type(key) is str and key in IDS and key not in seen)
        seen.add(key)
        require(type(row["enabled"]) is bool)
        require(type(row["opacity"]) is int and 0 <= row["opacity"] <= 100)
        require(type(row["start"]) is int and 0 <= row["start"] < MAX_MS)
        end = row["end"]
        require(end is None or (type(end) is int and row["start"] < end <= MAX_MS))
    require(rows[0]["id"] == "background")


def opacity(row, index, fps):
    if not row["enabled"] or row["start"] * fps > index * 1000:
        return 0
    if row["end"] is not None and index * 1000 >= row["end"] * fps:
        return 0
    return row["opacity"] / 100
