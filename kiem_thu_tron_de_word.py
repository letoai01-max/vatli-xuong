"""
kiem_thu_tron_de_word.py – kiểm thử tron_de_word.py không cần Drive (python kiem_thu_tron_de_word.py).
Dựng một đề Word mẫu có công thức Word (OMML), hình, bảng đáp án; trộn 4 mã rồi kiểm:
  - đáp án mới khớp NỘI DUNG phương án đúng của câu gốc (Phần I), ý Đ/S (Phần II), số (Phần III);
  - công thức và hình vẫn đi cùng câu; Phần IV giữ nguyên; số câu đánh lại 1..n; mã đề được ghi;
  - bản HS không còn bảng đáp án; bản GV có bảng theo mã mới; đề không có bảng → dùng đáp án nhập tay;
  - 4 mã khác nhau; đề có câu "Cả A và B" không bị trộn phương án.
"""
import base64
import io
import random
import re
import sys

from docx import Document
from docx.oxml import parse_xml

import Tron_de_docx as TW
import tron_de as TD
import tron_de_word as T

M_NS = 'xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math"'
W_NS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==")
LOI = []


def kiem(dk, ten):
    print(("  ✓ " if dk else "  ✗ ") + ten)
    if not dk:
        LOI.append(ten)


def them_cong_thuc(p, chu):
    p._p.append(parse_xml('<m:oMath %s><m:r><m:t>%s</m:t></m:r></m:oMath>' % (M_NS, chu)))


P1 = [  # (câu, [A,B,C,D], đáp án)
    ("Đơn vị của lực là", ["N", "J", "W", "Pa"], "A"),
    ("Vật chuyển động thẳng đều có vận tốc", ["thay đổi", "không đổi", "tăng dần", "giảm dần"], "B"),
    ("Công thức tính động năng là", ["mgh", "mv", "½mv²", "Fs"], "C"),
    ("Chọn phát biểu đúng", ["Cả A và B", "x", "y", "z"], "D"),           # không được trộn phương án
    ("Gia tốc rơi tự do gần đúng bằng", ["1 m/s²", "5 m/s²", "8 m/s²", "9,8 m/s²"], "D"),
    ("Đại lượng vectơ là", ["khối lượng", "vận tốc", "thời gian", "nhiệt độ"], "B"),
]
P2 = [("Thả rơi tự do một vật từ độ cao 20 m.", ["a) Vật rơi nhanh dần đều.", "b) g = 5 m/s².", "c) Thời gian rơi 2 s.", "d) Vận tốc chạm đất 10 m/s."], "a) Đ, b) S, c) Đ, d) S"),
      ("Một lò xo có độ cứng k.", ["a) ý một.", "b) ý hai.", "c) ý ba.", "d) ý bốn."], "a) S, b) S, c) Đ, d) Đ")]
P3 = [("Tính tốc độ trung bình (m/s).", "2,5"), ("Tính quãng đường (m).", "12"), ("Tính thời gian (s).", "0,4")]


def dung_de(co_bang=True, tab_mot_dong=False):
    d = Document()
    d.add_paragraph("SỞ GD&ĐT HẢI PHÒNG\tĐỀ KIỂM TRA")
    d.add_paragraph("Mã đề: ......")
    d.add_paragraph("Họ, tên thí sinh: ..................")
    d.add_paragraph("PHẦN I. Câu trắc nghiệm nhiều phương án lựa chọn.")
    for i, (c, pa, _) in enumerate(P1):
        p = d.add_paragraph("Câu %d: %s " % (i + 1, c))
        if i == 2:
            them_cong_thuc(p, "W_đ=½mv²")                                   # công thức Word đi cùng câu 3
        if i == 4:
            d.add_picture(io.BytesIO(PNG))                                  # hình đi cùng câu 5
            d.paragraphs[-1].alignment = 1
            d.add_paragraph("Hình 1").alignment = 1
        if tab_mot_dong:
            q = d.add_paragraph()
            for j, x in enumerate(pa):
                q.add_run("%s. " % "ABCD"[j])
                q.add_run(x)
                if j < 3:
                    q.add_run().add_tab()
        else:
            for j, x in enumerate(pa):
                d.add_paragraph("%s. %s" % ("ABCD"[j], x))
    d.add_paragraph("PHẦN II. Câu trắc nghiệm đúng sai.")
    for i, (c, y, _) in enumerate(P2):
        d.add_paragraph("Câu %d: %s" % (i + 1, c))
        for x in y:
            d.add_paragraph(x)
    d.add_paragraph("PHẦN III. Câu trắc nghiệm trả lời ngắn.")
    for i, (c, _) in enumerate(P3):
        d.add_paragraph("Câu %d: %s" % (i + 1, c))
    d.add_paragraph("PHẦN IV. Tự luận.")
    d.add_paragraph("Câu 1: Phát biểu định luật II Newton.")
    d.add_paragraph("Câu 2: Giải bài toán chuyển động.")
    d.add_paragraph("----- HẾT -----")
    if co_bang:
        d.add_page_break()
        d.add_paragraph("ĐÁP ÁN")
        hang = [("Câu hỏi", "Đáp án"), ("PHẦN I", "")] + [(str(i + 1), x[2]) for i, x in enumerate(P1)] + \
               [("PHẦN II", "")] + [(str(i + 1), x[2]) for i, x in enumerate(P2)] + \
               [("PHẦN III", "")] + [(str(i + 1), x[1]) for i, x in enumerate(P3)]
        t = d.add_table(rows=len(hang), cols=2)
        for r, (a, b) in enumerate(hang):
            t.cell(r, 0).text, t.cell(r, 1).text = a, b
        d.add_paragraph("HƯỚNG DẪN CHẤM PHẦN IV: …")
    b = io.BytesIO()
    d.save(b)
    return b.getvalue()


def cac_cau(du_lieu):
    """[(phần, chữ câu kèm phương án, có công thức, có hình)] theo thứ tự trong file."""
    doc = Document(io.BytesIO(du_lieu))
    els, ct = TW.cau_truc_hien_tai(doc.element.body)
    kq = {}
    for p in (1, 2, 3, 4):
        kq[p] = []
        for c in ct[p]:
            khoi = els[c["start"]:c["end"]]
            chu = "\n".join(TW.text_ke_ca_cong_thuc(e) for e in khoi)
            co = lambda tag: any(True for e in khoi for _ in e.iter(tag))
            kq[p].append({"chu": chu, "so": c["so"], "ct": co(TW.M + "oMath"), "hinh": co(TW.W + "drawing")})
    return kq, doc


def chu_pa(chu, nhan):
    m = re.search(r"(?:^|\s|(?<=[^\s]))%s\.\s*(.*?)(?=\s*[A-D]\.\s|\n|$)" % nhan, chu)
    return m.group(1).strip() if m else None


def kiem_mot_lan(ten, du_lieu, dap_an_nhap=None, tab_mot_dong=False):
    print("\n== " + ten)
    ct = T.doc_cau_truc(du_lieu, dap_an_nhap)
    kiem(ct["soCau"] == {"p1": 6, "p2": 2, "p3": 3, "p4": 2}, "đọc đúng số câu %s" % ct["soCau"])
    kiem(ct["dapAn"][1] == [x[2] for x in P1] and ct["dapAn"][3] == [x[1] for x in P3], "đọc đủ đáp án")
    cfg = {"tronCau": {1: True, 2: True, 3: True}, "tronPhuongAn": True, "tronYPhan2": True, "danhLaiSoHinh": True}
    de_gia = {"phan%d" % p: [None] * ct["soCau"]["p%d" % p] for p in (1, 2, 3)}
    rng, da_dung, ban = random.Random("TW-thu"), set(), []
    for ma in ("101", "102", "103", "104"):
        hv, _ = TD.tao_bo_hoan_vi(de_gia, cfg, rng, da_dung)
        gv, hs, da, ax, gc = T.tron_mot_ma_docx(du_lieu, ma, hv, cfg, ct["dapAn"])
        k, doc = cac_cau(gv)
        # Phần I: phương án mang đáp án mới phải là nội dung đúng của câu gốc
        ok1 = True
        for i, c in enumerate(k[1]):
            g = ax["p1"][i]["goc"] - 1
            dung_goc = P1[g][1]["ABCD".index(P1[g][2])]
            if P1[g][0] not in c["chu"] or chu_pa(c["chu"], da["p1"][i]) != dung_goc:
                ok1 = False
                print("    sai P1 mã", ma, "vị trí", i + 1, repr(c["chu"][:120]), da["p1"][i], dung_goc)
            if not c["chu"].lstrip().startswith("Câu %d" % (i + 1)):
                ok1 = False
        kiem(ok1, "mã %s: Phần I đáp án mới đúng nội dung, đánh số lại 1..6" % ma)
        i_cong_thuc = [i for i, c in enumerate(k[1]) if "Công thức tính động năng" in c["chu"]][0]
        kiem(k[1][i_cong_thuc]["ct"], "mã %s: công thức Word vẫn ở câu động năng" % ma)
        i_hinh = [i for i, c in enumerate(k[1]) if "rơi tự do gần đúng" in c["chu"]][0]
        kiem(k[1][i_hinh]["hinh"] and sum(c["hinh"] for c in k[1]) == 1, "mã %s: hình đi cùng câu của nó" % ma)
        i_ca = [i for i, c in enumerate(k[1]) if "Chọn phát biểu đúng" in c["chu"]][0]
        kiem(chu_pa(k[1][i_ca]["chu"], "A") == "Cả A và B" and da["p1"][i_ca] == "D", "mã %s: câu \"Cả A và B\" giữ nguyên phương án" % ma)
        # Phần II: mỗi ý mang nhãn mới, Đ/S theo nội dung
        ok2 = True
        for i, c in enumerate(k[2]):
            g = ax["p2"][i]["goc"] - 1
            goc_ds = TD.doc_dap_an_p2(P2[g][2])
            moi_ds = TD.doc_dap_an_p2(da["p2"][i])
            for j, nhan in enumerate("abcd"):
                m = re.search(r"(?m)^%s\)\s*(.*)$" % nhan, c["chu"])
                noi_dung = m.group(1) if m else ""
                g_y = [x[3:] for x in P2[g][1]].index(noi_dung) if noi_dung in [x[3:] for x in P2[g][1]] else -1
                if g_y < 0 or moi_ds.get(nhan) != goc_ds["abcd"[g_y]]:
                    ok2 = False
        kiem(ok2, "mã %s: Phần II ý trộn, Đ/S theo đúng nội dung" % ma)
        ok3 = all(P3[ax["p3"][i]["goc"] - 1][0] in c["chu"] and da["p3"][i] == P3[ax["p3"][i]["goc"] - 1][1] for i, c in enumerate(k[3]))
        kiem(ok3, "mã %s: Phần III đáp án theo câu" % ma)
        kiem([c["chu"].split("\n")[0] for c in k[4]] == ["Câu 1: Phát biểu định luật II Newton.", "Câu 2: Giải bài toán chuyển động."], "mã %s: Phần IV giữ nguyên" % ma)
        toan = "\n".join(p.text for p in doc.paragraphs)
        kiem("Mã đề: " + ma in toan, "mã %s: ghi mã đề" % ma)
        # bảng đáp án GV theo mã mới
        bang = TW.doc_dap_an_goc(TW.danh_sach_khoi(doc.element.body))
        kiem([bang[1][i + 1] for i in range(6)] == da["p1"] and [bang[3][i + 1] for i in range(3)] == da["p3"], "mã %s: bảng đáp án GV theo mã mới" % ma)
        dhs = Document(io.BytesIO(hs))
        chu_hs = "\n".join(p.text for p in dhs.paragraphs)
        kiem(not dhs.tables and "ĐÁP ÁN" not in chu_hs and "HƯỚNG DẪN CHẤM" not in chu_hs and "HẾT" in chu_hs, "mã %s: bản HS bỏ đáp án, giữ dòng HẾT" % ma)
        kiem(dhs.element.body[-1].tag.endswith("sectPr"), "mã %s: bản HS còn sectPr (khổ giấy, lề)" % ma)
        kq_hs, _ = cac_cau(hs)
        kiem({p: len(kq_hs[p]) for p in (1, 2, 3, 4)} == {1: 6, 2: 2, 3: 3, 4: 2}, "mã %s: bản HS đủ câu" % ma)
        ban.append(tuple(c["chu"][:30] for c in k[1]) + tuple(da["p1"]))
    kiem(len(set(ban)) == 4, "4 mã khác nhau")
    th = T.tao_bang_tong_hop("Đề thử", ["101", "102"], {"101": {"p1": list("ABCDAB")}, "102": {"p1": list("BADCBA")}}, {"p1": 6, "p2": 0, "p3": 0})
    t = Document(io.BytesIO(th)).tables[0]
    kiem(t.cell(0, 1).text == "Mã 101" and t.cell(3, 2).text == "D", "bảng tổng hợp các mã")


def dung_de_khuon_xuong(n1=12):
    """Khuôn xuat_de_v2: câu và 4 phương án chung một đoạn (ngắt dòng), bảng đáp án ngang 10 cột/bảng."""
    d = Document()
    d.add_paragraph("ĐỀ KIỂM TRA")
    d.add_paragraph("PHẦN I. Câu trắc nghiệm nhiều phương án lựa chọn.")
    cau1 = [("Câu hỏi số %d" % (i + 1), ["pa%d-%s" % (i + 1, x) for x in "ABCD"], "ABCD"[i % 4]) for i in range(n1)]
    for i, (c, pa, _) in enumerate(cau1):
        p = d.add_paragraph()
        p.add_run("Câu %d." % (i + 1)).bold = True
        p.add_run(" " + c)
        if i == 0:
            them_cong_thuc(p, "v=v0+at")
        for j, x in enumerate(pa):
            p.add_run().add_break()
            p.add_run("ABCD"[j] + ".").bold = True
            p.add_run(" " + x)
    d.add_paragraph("PHẦN II. Câu trắc nghiệm đúng sai.")
    for i, (c, y, _) in enumerate(P2):
        p = d.add_paragraph()
        p.add_run("Câu %d. %s" % (i + 1, c))
        for x in y:
            p.add_run().add_break()
            p.add_run(x)
    d.add_paragraph("PHẦN III. Câu trắc nghiệm trả lời ngắn.")
    for i, (c, _) in enumerate(P3):
        d.add_paragraph("Câu %d. %s" % (i + 1, c))
    d.add_paragraph("----HẾT----")
    d.add_paragraph("ĐÁP ÁN VÀ HƯỚNG DẪN GIẢI")
    d.add_paragraph("Phần I")
    for a in range(0, n1, 10):
        k = cau1[a:a + 10]
        t = d.add_table(rows=2, cols=len(k) + 1)
        t.cell(0, 0).text, t.cell(1, 0).text = "Câu", "Đáp án"
        for j, x in enumerate(k):
            t.cell(0, j + 1).text, t.cell(1, j + 1).text = str(a + j + 1), x[2]
    d.add_paragraph("Phần II")
    t = d.add_table(rows=len(P2) + 1, cols=5)
    for j, x in enumerate(["Câu", "a", "b", "c", "d"]):
        t.cell(0, j).text = x
    for i, (_, _, da) in enumerate(P2):
        ds = TD.doc_dap_an_p2(da)
        t.cell(i + 1, 0).text = str(i + 1)
        for j, k in enumerate("abcd"):
            t.cell(i + 1, j + 1).text = "Đ" if ds[k] else "S"
    d.add_paragraph("Phần III")
    t = d.add_table(rows=2, cols=len(P3) + 1)
    t.cell(0, 0).text, t.cell(1, 0).text = "Câu", "Đáp án"
    for j, x in enumerate(P3):
        t.cell(0, j + 1).text, t.cell(1, j + 1).text = str(j + 1), x[1]
    b = io.BytesIO()
    d.save(b)
    return b.getvalue(), cau1


def kiem_khuon_xuong():
    print("\n== Khuôn xưởng: phương án ngắt dòng trong một đoạn, bảng đáp án ngang 10 cột")
    du, cau1 = dung_de_khuon_xuong()
    ct = T.doc_cau_truc(du)
    kiem(ct["soCau"]["p1"] == 12 and ct["dapAn"][1] == [x[2] for x in cau1], "đọc 12 đáp án qua 2 bảng ngang")
    kiem(ct["dapAn"][2] == [TD.ghi_dap_an_p2(TD.doc_dap_an_p2(x[2])) for x in P2] and ct["dapAn"][3] == [x[1] for x in P3], "đọc bảng ngang Phần II, III")
    cfg = {"tronCau": {1: True, 2: True, 3: True}, "tronPhuongAn": True, "tronYPhan2": True, "danhLaiSoHinh": True}
    hv, _ = TD.tao_bo_hoan_vi({"phan1": [0] * 12, "phan2": [0] * 2, "phan3": [0] * 3}, cfg, random.Random(3), set())
    gv, hs, da, ax, gc = T.tron_mot_ma_docx(du, "209", hv, cfg, ct["dapAn"])
    doc = Document(io.BytesIO(gv))
    els, c2 = TW.cau_truc_hien_tai(doc.element.body)
    ok, so_tron = True, 0
    for i, c in enumerate(c2[1]):
        chu = TW.text_ke_ca_cong_thuc(els[c["start"]])
        g = ax["p1"][i]["goc"] - 1
        dung = cau1[g][1]["ABCD".index(cau1[g][2])]
        m = re.search(r"%s\.\s*(pa\d+-[A-D])" % da["p1"][i], chu)
        ok &= bool(m) and m.group(1) == dung and cau1[g][0] in chu and chu.startswith("Câu %d." % (i + 1))
        so_tron += 1 if ax["p1"][i].get("phuongAn") else 0
        if not chu.count("A.") == chu.count("B.") == 1:
            ok = False
    kiem(ok and so_tron >= 10, "Phần I trộn phương án trong đoạn, đáp án đúng nội dung (%d/12 câu đã trộn PA)" % so_tron)
    kiem(sum(1 for _ in doc.element.body.iter(TW.M + "oMath")) == 1, "công thức giữ nguyên")
    o = T.tim_o_dap_an(TW.danh_sach_khoi(doc.element.body), c2)
    kiem([T.doc_o(o[1][k], 1) for k in range(1, 13)] == da["p1"] and [T.doc_o(o[3][k], 3) for k in (1, 2, 3)] == da["p3"]
         and [T.doc_o(o[2][k], 2) for k in (1, 2)] == da["p2"], "bảng ngang GV ghi theo mã mới (I, II, III)")
    ok2 = True
    for i, c in enumerate(c2[2]):
        chu = TW.text_ke_ca_cong_thuc(els[c["start"]])
        g = ax["p2"][i]["goc"] - 1
        goc, moi = TD.doc_dap_an_p2(P2[g][2]), TD.doc_dap_an_p2(da["p2"][i])
        for k in "abcd":
            m = re.search(r"%s\)\s*(.*?)(?=[a-d]\)|$)" % k, chu)
            gy = [x[3:] for x in P2[g][1]].index(m.group(1)) if m and m.group(1) in [x[3:] for x in P2[g][1]] else -1
            ok2 &= gy >= 0 and moi[k] == goc["abcd"[gy]]
    kiem(ok2, "Phần II trộn ý trong đoạn, Đ/S theo nội dung")
    kiem(not Document(io.BytesIO(hs)).tables, "bản HS bỏ bảng đáp án")


if __name__ == "__main__":
    kiem_khuon_xuong()
    kiem_mot_lan("Đề có bảng đáp án, phương án mỗi dòng một", dung_de(True))
    kiem_mot_lan("Đề có bảng, 4 phương án một dòng cách tab", dung_de(True, tab_mot_dong=True), tab_mot_dong=True)
    nhap = {"p1": {str(i + 1): x[2] for i, x in enumerate(P1)}, "p2": {str(i + 1): x[2] for i, x in enumerate(P2)},
            "p3": {str(i + 1): x[1] for i, x in enumerate(P3)}}
    kiem_mot_lan("Đề KHÔNG có bảng, đáp án nhập tay", dung_de(False), nhap)
    # không có đáp án → không trộn phương án, không sai
    print("\n== Đề không bảng, không nhập đáp án")
    du = dung_de(False)
    ct = T.doc_cau_truc(du)
    cfg = {"tronCau": {1: True, 2: True, 3: True}, "tronPhuongAn": True, "tronYPhan2": True, "danhLaiSoHinh": True}
    hv, _ = TD.tao_bo_hoan_vi({"phan1": [0] * 6, "phan2": [0] * 2, "phan3": [0] * 3}, cfg, random.Random(1), set())
    gv, hs, da, ax, gc = T.tron_mot_ma_docx(du, "201", hv, cfg, ct["dapAn"])
    k, _ = cac_cau(gv)
    kiem(all(chu_pa(c["chu"], "A") == P1[ax["p1"][i]["goc"] - 1][1][0] for i, c in enumerate(k[1])), "không có đáp án → giữ nguyên phương án")
    kiem(len(ct["canhBao"]) >= 6, "có cảnh báo thiếu đáp án")
    print("\n" + ("TẤT CẢ ĐẠT" if not LOI else "LỖI %d: %s" % (len(LOI), LOI)))
    sys.exit(1 if LOI else 0)
