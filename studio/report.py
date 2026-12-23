"""Excel snapshot of local metrics. User text is always inert, even for formulas."""
from datetime import datetime
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from studio.analytics import FORMATS, LABELS, NETWORKS, ranking, summary


def write_report(path, data):
    import xlsxwriter
    path = Path(path)
    if path.suffix.lower() != ".xlsx":
        raise ValueError("Chọn tệp Excel .xlsx.")
    with TemporaryDirectory(dir=path.parent, prefix=".triton-") as folder:
        stage = Path(folder) / "report.xlsx"
        options = dict(strings_to_urls=False, strings_to_formulas=False, tmpdir=folder)
        with xlsxwriter.Workbook(stage, options) as book:
            build(book, data)
        try:
            if os.name == "nt":
                stage.rename(path)
            else:
                os.link(stage, path)
        except FileExistsError as exc:
            raise ValueError("Tệp đã tồn tại. Hãy chọn tên khác.") from exc
    return path.name


def build(book, data):
    stamp = datetime.fromisoformat(data["now"]).strftime("%d/%m/%Y %H:%M")
    book.set_properties({"title": "TriTon Music Studio · Hiệu quả nội dung"})
    def fmt(**style):
        return book.add_format(dict({"font_name": "Calibri", "font_size": 11,
                                     "font_color": "#1C2834", "valign": "vcenter"}, **style))
    title = fmt(font_size=15, bold=True, font_color="#C1F57C", bg_color="#1E252D", indent=1)
    note = fmt(font_color="#405365", bg_color="#EDF3F8", text_wrap=True, indent=1)
    header = fmt(bg_color="#324454", font_color="#FFFFFF", bold=True, indent=1)
    formats = {}
    for i, color in enumerate(["#FFFFFF", "#F2F6F8"]):
        formats[i] = {name: fmt(bg_color=color, num_format=pattern, indent=1,
                                align="left" if name == "text" else "right")
                      for name, pattern in [("text", "@"), ("n", "#,##0"), ("avg", "#,##0.0"),
                                            ("time", "dd/mm/yyyy hh:mm"), ("day", "dd/mm/yyyy"),
                                            ("ratio", "0.0%;[Red]-0.0%;0.0%")]}

    def table(name, label, caption, columns, rows, bars=None):
        sheet = book.add_worksheet(name)
        sheet.hide_gridlines(2)
        sheet.set_landscape()
        sheet.fit_to_pages(1, 0)
        sheet.repeat_rows(0, 3)
        sheet.freeze_panes(4, 2)
        sheet.set_tab_color("#628955" if name == "Tổng quan" else "#75879D")
        sheet.merge_range(0, 0, 0, len(columns)-1, "TriTon    /    "+label+"      ·      "+stamp+"  VN", title)
        sheet.merge_range(1, 0, 1, len(columns)-1, caption, note)
        sheet.set_row(0, 36)
        sheet.set_row(1, 32)
        sheet.set_row(2, 6)
        sheet.set_row(3, 25)
        for col, (text, width, _) in enumerate(columns):
            sheet.set_column(col, col, width)
            sheet.write_string(3, col, text, header)
        for n, record in enumerate(rows, 4):
            if n >= 1048576:
                raise ValueError("Báo cáo vượt số dòng một trang Excel.")
            sheet.set_row(n, 22)
            for col, (value, (_, _, typ)) in enumerate(zip(record, columns)):
                style = formats[n % 2][typ]
                if value is None:
                    sheet.write_blank(n, col, None, style)
                elif typ in ("time", "day"):
                    sheet.write_datetime(n, col, datetime.fromisoformat(value), style)
                elif typ == "text":
                    sheet.write_string(n, col, value, style)
                else:
                    sheet.write_number(n, col, value, style)
        if rows:
            sheet.autofilter(3, 0, len(rows)+3, len(columns)-1)
            if bars is not None:
                sheet.conditional_format(4, bars, len(rows)+3, bars,
                                         dict(type="data_bar", bar_color="#A6D8A3", min_type="num",
                                              min_value=0, max_type="num", max_value=1))

    sums, ranks, goals = [], [], []
    post_ids = {(r["channel"], r["url"]): f"P{i:04d}" for i, r in enumerate(data["rows"], 1)}
    for c, channel in NETWORKS.items():
        g = data["goals"].get(c)
        if g:
            goals.append([channel, "Đăng ký" if c == "youtube" else "Theo dõi", g["baseline"],
                          g["current"], g["target"], g["remaining"], g["progress"], g["deadline"], g["updated"]])
        for k, kind in FORMATS.items():
            group = [r for r in data["rows"] if r["kind"] == k and r["channel"] == c]
            if not any(r["kind"] == k for r in data["rows"]):
                continue
            for w, window in LABELS.items():
                info = summary(group, w, data["now"])
                sums.append([channel, kind, window, info["count"], info["measured"], info["due"],
                             info["total"], info["average"]])
                for songs, label in [(False, "Bài đăng"), (True, "Bài hát")]:
                    for item in ranking(group, w, songs):
                        ident = item["id"] if songs else post_ids[c, item["id"]]
                        ranks.append([channel, kind, window, label, item["rank"], item["title"],
                                      item["count"], item["total"], ident])
    table("Tổng quan", "Hiệu quả nội dung",
          "So sánh cùng định dạng và mốc. Trung bình chỉ tính bài có số liệu, kể cả 0. "
          "Không cộng các mốc lũy kế với nhau.",
          [("Kênh", 17, "text"), ("Định dạng", 18, "text"), ("Mốc", 15, "text"),
           ("Đã đăng", 14, "n"), ("Đã đo", 13, "n"), ("Đến hạn chưa đo", 23, "n"),
           ("Lượt xem", 21, "n"), ("Lượt xem / bài", 23, "avg")], sums)
    table("Bài đăng", "Lượt xem lũy kế",
          "Ô trống là chưa có số liệu. Dấu mốc tính từ giờ đăng thực tế hoặc tạm dùng giờ xác nhận. "
          "Mã dòng chỉ có giá trị trong báo cáo này.",
          [("Mã dòng", 14, "text"), ("Kênh", 17, "text"), ("Định dạng", 18, "text"),
           ("Tiêu đề", 46, "text"), ("Giờ đăng VN", 24, "time"), ("Nguồn giờ", 20, "text"),
           ("48 giờ", 19, "n"), ("7 ngày", 19, "n"), ("28 ngày", 19, "n"),
           ("Cập nhật VN", 24, "time"), ("Mã bài hát", 41, "text")],
          [[post_ids[r["channel"], r["url"]], NETWORKS[r["channel"]], FORMATS[r["kind"]], r["title"],
            r["posted"], "Đã lưu" if r["revision"] else "Tạm tính", *[r["views"][w] for w in LABELS],
            r["updated"] or None, r["song"] or None] for r in data["rows"]])
    table("Xếp hạng", "Thứ hạng theo lượt xem",
          "Lọc theo kênh, định dạng, mốc và nhóm. Bài hát gộp các bài đăng đã đo cùng mã bài. "
          "MP4 ngoài dự án chỉ xếp hạng theo bài đăng.",
          [("Kênh", 17, "text"), ("Định dạng", 18, "text"), ("Mốc", 15, "text"),
           ("Nhóm", 15, "text"), ("Hạng", 12, "n"), ("Tiêu đề", 46, "text"),
           ("Bài đã đo", 16, "n"), ("Lượt xem", 21, "n"), ("Mã dòng hoặc mã bài", 41, "text")], ranks)
    table("Mục tiêu", "Tăng trưởng kênh",
          "Tiến độ bằng số tăng thực tế chia cho số cần tăng từ ban đầu. Mỗi kênh giữ mục tiêu mới nhất.",
          [("Kênh", 17, "text"), ("Chỉ số", 17, "text"), ("Ban đầu", 18, "n"),
           ("Hiện tại", 18, "n"), ("Đích", 18, "n"), ("Còn thiếu", 18, "n"),
           ("Tiến độ", 19, "ratio"), ("Hạn", 17, "day"), ("Cập nhật VN", 24, "time")], goals, 6)
