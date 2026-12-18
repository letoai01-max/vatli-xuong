"""kiem_thu_elearning.py – KIỂM THỬ toàn bộ việc E-learning (không cần khoá, không gọi mạng)

Chạy: python kiem_thu_elearning.py   (sai -> thoát mã 1 để Actions báo đỏ)
Bao phủ bộ bài kiểm thử mục 13.1 của đề xuất:
  - DOCX có bảng, ảnh, công thức; giáo án thiếu đánh giá; thuật ngữ không nhất quán, đoạn trùng;
  - nâng cấp: chế độ, khối khoá, số liệu mới bị cờ xác minh; bản gốc không đổi; DOCX mở được;
  - storyboard đủ 10 loại tương tác; bộ chấm Python == bộ chấm player.js (chạy bằng node nếu có);
  - kiểm định chặn lỗi nghiêm trọng, lệch đáp án độc lập;
  - xuất HTML5 + SCORM 1.2 hợp lệ, không lộ khoá; storyboard sửa sau kiểm định bị chặn;
  - ngắt tác vụ rồi chạy lại: HOAN -> làm tiếp; XONG cùng khoaLap -> không tạo bản phát hành trùng.
[18/12/2026] Tạo mới.
"""
import copy
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import el_ai  # noqa: E402
import el_ap_dung  # noqa: E402
import el_bieu_thuc as BT  # noqa: E402
import el_chung  # noqa: E402
import el_doc_docx  # noqa: E402
import el_kiem_dinh  # noqa: E402
import el_mau  # noqa: E402
import el_nang_cap  # noqa: E402
import el_storyboard  # noqa: E402
import el_xuat_ban  # noqa: E402
import elearning  # noqa: E402

LOI = []


def kiem(dk, mo_ta):
    print(("  ✔ " if dk else "  ✘ ") + mo_ta, flush=True)
    if not dk:
        LOI.append(mo_ta)


# ---------------------------------------------------------------- 1. đọc DOCX
def t_phan_tich():
    print("1. Phân tích DOCX")
    b = el_mau.tao_giao_an_mau()
    pt = el_doc_docx.phan_tich_docx(b, "DA1", "mau.docx")
    tt = pt["thongTin"]
    kiem(tt["mon"] == "Vật lí" and tt["lop"] == "10" and "ném ngang" in tt["tenBai"] and "2 tiết" in tt["thoiLuong"],
         f"thông tin chung: {tt}")
    vt = [m["vaiTro"] for m in pt["muc"]]
    kiem(all(v in vt for v in ("muc_tieu", "thiet_bi", "khoi_dong", "hinh_thanh_kien_thuc", "luyen_tap", "van_dung")),
         "nhận diện đủ mục CV 5512")
    ct = [k for k in pt["khoi"] if k.get("coCongThuc")]
    kiem(len(ct) == 1 and "sqrt" in ct[0]["vb"] and ct[0]["khoa"], "công thức OMML -> chữ, khối bị khoá")
    kiem(pt["thongKe"]["soBang"] == 1 and pt["thongKe"]["soHinh"] == 1, "đếm bảng/hình")
    kiem(len(pt["cauHoi"]) == 1 and len(pt["cauHoi"][0]["phuongAn"]) == 4, "trích câu hỏi 4 phương án")
    ma = {c["ma"] for c in pt["canhBao"]}
    kiem({"THUAT_NGU", "HINH_THIEU_MO_TA", "CONG_THUC_CAN_KIEM"} <= ma, f"cảnh báo: {sorted(ma)}")
    kiem(el_doc_docx.phan_tich_docx(b)["khoi"] == el_doc_docx.phan_tich_docx(b)["khoi"], "ID khối ổn định giữa hai lần đọc")
    pt2 = el_doc_docx.phan_tich_docx(el_mau.tao_giao_an_mau(thieu_danh_gia=True))
    kiem("THIEU_DANH_GIA" not in {c["ma"] for c in pt2["canhBao"]}, "có luyện tập thì không báo thiếu đánh giá")
    try:
        el_doc_docx.phan_tich_docx(b"khong phai docx")
        kiem(False, "từ chối tệp không phải DOCX")
    except ValueError:
        kiem(True, "từ chối tệp không phải DOCX")
    return b, pt


# ---------------------------------------------------------------- 2. nâng cấp
DE_XUAT_THO = [
    {"loai": "sua", "viTri": "p6", "deXuat": "1. Kiến thức: Mô tả và giải thích được chuyển động ném ngang là tổng hợp hai chuyển động.",
     "lyDo": "Đo được", "hangMuc": "muc_tieu", "mucDo": "vua"},
    {"loai": "them", "viTri": "p7", "deXuat": "3. Phẩm chất: Trung thực khi ghi số liệu.", "hangMuc": "muc_tieu"},
    {"loai": "sua", "viTri": "p13", "deXuat": "Tầm xa L = ..."},
    {"loai": "them", "viTri": "p22", "deXuat": "Hoạt động 5: Đánh giá\nPhiếu tiêu chí 4 mức trong 15 phút.", "hangMuc": "danh_gia"},
    {"loai": "sua", "viTri": "t1.r1.c1", "deXuat": "Rơi tự do (a = g)", "hangMuc": "kien_thuc"},
    {"loai": "xoa", "viTri": "p21", "lyDo": "Trùng ý", "hangMuc": "ngon_ngu"},
    {"loai": "nhan_xet", "viTri": "p12", "deXuat": "Nên chiếu video thật.", "hangMuc": "hoc_lieu"},
    {"loai": "sua", "viTri": "p999", "deXuat": "x"},
    {"loai": "sua", "viTri": "p9", "deXuat": "Máy chiếu, video thí nghiệm ném ngang."},
]


def t_nang_cap(b, pt):
    print("2. Kiểm thay đổi + áp dụng duyệt")
    ok, bo = el_nang_cap.kiem_thay_doi(DE_XUAT_THO, pt, "co_kiem_soat")
    theo = {t["viTri"]: t for t in ok}
    kiem(theo["p13"]["loai"] == "nhan_xet", "sửa khối có công thức -> nhận xét")
    kiem(theo["p22"]["canXacMinh"] and theo["p22"]["canhBao"] == "can_xac_minh", "số liệu mới không căn cứ -> cần xác minh")
    kiem(theo["p6"]["goc"].startswith("1. Kiến thức: Mô tả được"), "'goc' lấy từ tài liệu")
    kiem(any("p999" in x for x in bo) and any("không đổi" in x for x in bo), "loại vị trí sai và sửa không đổi")
    ok_rs, _ = el_nang_cap.kiem_thay_doi(DE_XUAT_THO, pt, "ra_soat")
    kiem(all(t["loai"] == "nhan_xet" for t in ok_rs), "chế độ rà soát chỉ còn nhận xét")
    for t in ok:
        t["trangThai"] = "tu_choi" if t["viTri"] == "p7" else "chap_nhan"
    dx = {"thayDoi": ok, "cheDo": "co_kiem_soat", "md5Goc": pt["md5Goc"], "tenTep": "mau.docx"}
    goc_truoc = bytes(b)
    sach, bq = el_ap_dung.dung_docx(b, dx)
    kiem(b == goc_truoc and el_chung.md5_bytes(b) == pt["md5Goc"], "bản gốc không đổi")
    kiem(not bq, f"không có thay đổi bị bỏ qua: {bq}")
    pt_moi = el_doc_docx.phan_tich_docx(sach)
    vb = "\n".join(k["vb"] for k in pt_moi["khoi"])
    than = vb.split("PHỤ LỤC: BẢNG THAY ĐỔI")[0]
    kiem("giải thích được" in vb and "Rơi tự do (a = g)" in vb and "Hoạt động 5: Đánh giá" in vb, "đã áp sửa/thêm/ô bảng")
    kiem("Thiết kế máng ném ngang" not in than and "Trung thực" not in than, "đã xoá; thay đổi bị từ chối không áp")
    kiem("PHỤ LỤC: BẢNG THAY ĐỔI" in vb, "có phụ lục bảng thay đổi")
    kiem(sum(1 for k in pt_moi["khoi"] if k.get("coCongThuc")) == 1, "công thức gốc còn nguyên")
    dd, _ = el_ap_dung.dung_docx(b, dx, danh_dau=True, phu_luc=False)
    vb_dd = "\n".join(k["vb"] for k in el_doc_docx.phan_tich_docx(dd)["khoi"])
    kiem("[SỬA c1]" in vb_dd and "[THÊM c4]" in vb_dd and "[XOÁ c6]" in vb_dd, "bản đánh dấu có nhãn chữ (không chỉ màu)")
    with zipfile.ZipFile(io.BytesIO(sach)) as z:
        kiem("word/comments.xml" in z.namelist(), "nhận xét được chấp nhận -> chú thích Word")
    kiem(el_ap_dung.kiem_md5(b + b"x", pt) != "", "phát hiện tệp gốc bị đổi (MD5)")
    ga = el_ap_dung.giao_an_da_duyet(pt, dx, {"email": "gv@truong.edu.vn"})
    kiem(any(k["nguon"] == ["p6", "c1"] for k in ga["khoi"]) and any(k["nguon"] == ["c4"] for k in ga["khoi"]),
         "giáo án đã duyệt truy vết về khối gốc/mã thay đổi")
    kiem(ga["conCanXacMinh"] == ["c4"], "giữ danh sách thay đổi còn cần xác minh")
    return sach, dx, ga


# ---------------------------------------------------------------- 3. biểu thức
def t_bieu_thuc():
    print("3. Biểu thức an toàn")
    kiem(abs(BT.tinh_chuoi("v0*sqrt(2*h/g)", {"v0": 10, "h": 20, "g": 10}) - 20) < 1e-9, "tầm xa = 20")
    kiem(BT.tinh_chuoi("-2^2", {}) == -4 and BT.tinh_chuoi("2^3^2", {}) == 512, "ưu tiên toán tử, ^ kết hợp phải")
    for sai in ("__import__('os')", "a;b", "2**", "sin(", "foo(1)", "1 2"):
        try:
            BT.phan_tich(sai)
            kiem(False, f"từ chối '{sai}'")
        except BT.LoiBieuThuc:
            kiem(True, f"từ chối '{sai}'")
    kiem(BT.ds_bien(BT.phan_tich("a*pi+b")) == {"a", "b"}, "liệt kê biến, bỏ hằng")


# ---------------------------------------------------------------- 4. storyboard + chấm
def t_storyboard():
    print("4. Storyboard + bộ chấm")
    sb = el_storyboard.chuan_hoa(el_mau.storyboard_mau())
    loi, cb = el_storyboard.kiem_storyboard(sb)
    kiem(not loi, f"storyboard mẫu hợp lệ {loi}")
    loai = {m["tuongTac"]["loai"] for m in sb["manHinh"] if m.get("tuongTac")}
    kiem(loai == set(el_storyboard.LOAI_TUONG_TAC), f"đủ 10 loại tương tác: {sorted(loai)}")
    for m in sb["manHinh"]:
        tt = m.get("tuongTac")
        if not tt or not tt["tinhDiem"]:
            continue
        kiem(el_storyboard.cham(tt, el_storyboard.dap_an_dung(tt))[0], f"{tt['loai']}: đáp án đúng được chấm đúng")
        kiem(not el_storyboard.cham(tt, el_storyboard.tra_loi_sai_mau(tt))[0], f"{tt['loai']}: trả lời sai bị chấm sai")
    hong = copy.deepcopy(sb)
    hong["manHinh"][5]["tuongTac"]["phuongAn"][0]["dung"] = True
    hong["manHinh"][4]["tuongTac"]["dauRa"][0]["bieuThuc"] = "v0*sqrt(2*h/q)"
    hong["manHinh"][7]["tuongTac"]["doanVan"] = "chỉ có [[1]]"
    hong["manHinh"][1]["tuongTac"]["luaChon"][0]["denManHinh"] = "mh99"
    loi, _ = el_storyboard.kiem_storyboard(hong)
    nd = " ".join(x["noiDung"] for x in loi)
    kiem("đúng 1 đáp án" in nd and "chưa khai báo" in nd and "không khớp" in nd and "mh99" in nd, "bắt lỗi cấu hình tương tác")
    _so_khop_js(sb)
    return sb


JS_SO_KHOP = r"""
const vm = require('vm'), fs = require('fs');
const ctx = { window: {}, console };
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(process.argv[2], 'utf8'), ctx);
const ca = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const P = ctx.window.ELPlayer;
const ra = ca.map(c => c.bt ? +P.BieuThuc.tinhChuoi(c.bt, c.bien).toFixed(9) : P.cham(c.tt, c.tl).dung);
console.log(JSON.stringify(ra));
"""


def _so_khop_js(sb):
    if not shutil.which("node"):
        print("  (bỏ qua so khớp JS: không có node)")
        return
    ca, mong = [], []
    for m in sb["manHinh"]:
        tt = m.get("tuongTac")
        if tt and tt["tinhDiem"]:
            for tl in (el_storyboard.dap_an_dung(tt), el_storyboard.tra_loi_sai_mau(tt)):
                ca.append({"tt": tt, "tl": tl})
                mong.append(el_storyboard.cham(tt, tl)[0])
    for bt, bien in (("v0*sqrt(2*h/g)", {"v0": 7, "h": 3, "g": 9.8}), ("-2^2+ln(e)", {}), ("2^-1*-3", {}), ("log(1000)/abs(-3)", {})):
        ca.append({"bt": bt, "bien": bien})
        mong.append(round(BT.tinh_chuoi(bt, bien), 9))
    d = tempfile.mkdtemp()
    with open(os.path.join(d, "t.js"), "w") as f:
        f.write(JS_SO_KHOP)
    with open(os.path.join(d, "ca.json"), "w") as f:
        json.dump(ca, f, ensure_ascii=False)
    player = os.path.join(el_xuat_ban.THU_MUC_RUNTIME, "player.js")
    r = subprocess.run(["node", os.path.join(d, "t.js"), player, os.path.join(d, "ca.json")],
                       capture_output=True, text=True, timeout=60)
    kiem(r.returncode == 0 and json.loads(r.stdout or "null") == mong,
         f"bộ chấm + biểu thức JS khớp Python ({len(ca)} ca) {r.stderr[:200]}")


# ---------------------------------------------------------------- 5. kiểm định
def giai_gia(sb, sai=False):
    """Giả groq_xuong.giai_lo: trả đáp án đúng theo khoá (hoặc cố tình sai) ở đúng định dạng chữ của Groq."""
    import el_kiem_dinh as K
    tra = {m["id"]: m["tuongTac"] for m in sb["manHinh"] if m.get("tuongTac")}

    def giai(ds):
        kq = {}
        for c in ds:
            tt = tra[c["ma"]]
            if c["dang"] == "TN":
                i = [k for k, p in enumerate(tt["phuongAn"]) if p.get("dung")][0]
                kq[c["ma"]] = K.CHU[(i + 1) % len(tt["phuongAn"])] if sai else K.CHU[i]
            elif c["dang"] == "DS":
                ds_ = tt.get("phuongAn") or tt.get("menhDe")
                kq[c["ma"]] = ", ".join(f"{K.DS_Y[k]}) {'Đ' if bool(x.get('dung')) != sai else 'S'}" for k, x in enumerate(ds_))
            else:
                kq[c["ma"]] = str(float(tt["dapAn"]) * (3 if sai else 1)).replace(".", ",")
        return kq, "groq-gia"
    return giai


def t_kiem_dinh(sb, ga):
    print("5. Kiểm định")
    import el_kiem_dinh as K
    tt_ds = {m["tuongTac"]["loai"]: m["tuongTac"] for m in sb["manHinh"] if m.get("tuongTac")}
    kiem(K.de_doc_lap(tt_ds["mcq_mot"])["dang"] == "TN" and K.de_doc_lap(tt_ds["mcq_nhieu"])["dang"] == "DS"
         and K.de_doc_lap(tt_ds["dung_sai"])["dang"] == "DS" and K.de_doc_lap(tt_ds["dien_so"])["dang"] == "TLN"
         and K.de_doc_lap(tt_ds["noi_cap"]) is None, "đổi tương tác sang dạng câu của groq_xuong (TN/DS/TLN)")
    kiem("dap" not in json.dumps(K.de_doc_lap(tt_ds["mcq_mot"]), ensure_ascii=False).lower()
         and "dung" not in K.de_doc_lap(tt_ds["mcq_mot"]), "câu gửi Groq không chứa khoá đáp án")
    kiem(K.so_khop(tt_ds["mcq_mot"], "Đáp án: B") is True and K.so_khop(tt_ds["mcq_mot"], "C") is False
         and K.so_khop(tt_ds["dung_sai"], "a) S, b) Đ") is True and K.so_khop(tt_ds["dien_so"], "2,0") is True
         and K.so_khop(tt_ds["dien_so"], "4") is False and K.so_khop(tt_ds["mcq_mot"], "") is None, "so khớp đáp án chữ của Groq")
    kd = el_kiem_dinh.kiem_dinh(sb, None, giai_gia(sb))
    chan = [x for x in kd["loi"] if x["mucDo"] == "nghiem_trong"]
    kiem(not any(x["ma"] == "CHAM_SAI" for x in chan), "không lỗi chấm ở mẫu")
    kiem(kd["doiChieuDocLap"]["khop"] == 4 and kd["doiChieuDocLap"]["lech"] == 0, f"đối chiếu độc lập khớp 4 câu {kd['doiChieuDocLap']}")
    kiem(kd["datKiemDinh"] and kd["diem"]["tong"] >= 85, f"mẫu đạt kiểm định ({kd['diem']['tong']}) {[x['ma'] for x in chan]}")
    kd2 = el_kiem_dinh.kiem_dinh(sb, None, giai_gia(sb, sai=True))
    kiem(not kd2["datKiemDinh"] and sum(1 for x in kd2["loi"] if x["ma"] == "DAP_AN_LECH" and x["mucDo"] == "nghiem_trong") == 4,
         "lệch đáp án độc lập -> chặn xuất bản")
    sb3 = copy.deepcopy(sb)
    for m in sb3["manHinh"]:
        if m.get("tuongTac"):
            m["tuongTac"]["xacMinhGV"] = True
    kd3 = el_kiem_dinh.kiem_dinh(sb3, None, giai_gia(sb, sai=True))
    kiem(not any(x["ma"] == "DAP_AN_LECH" and x["mucDo"] == "nghiem_trong" for x in kd3["loi"]), "giáo viên đã xác minh -> hạ thành cảnh báo")
    kd_k = el_kiem_dinh.kiem_dinh(sb, None, lambda ds: ({}, ""))
    kiem(kd_k["datKiemDinh"] and any(x["ma"] == "CHUA_DOI_CHIEU" for x in kd_k["loi"]), "không có Groq -> chỉ cảnh báo, giáo viên duyệt")
    sb4 = copy.deepcopy(sb)
    sb4["manHinh"][2]["hocLieu"][0]["url"] = ""
    sb4["manHinh"][6]["canXacMinh"] = True
    kd4 = el_kiem_dinh.kiem_dinh(sb4, None, giai_gia(sb))
    ma4 = {x["ma"] for x in kd4["loi"] if x["mucDo"] == "nghiem_trong"}
    kiem({"HOC_LIEU_THIEU_TEP", "CAN_XAC_MINH"} <= ma4 and not kd4["datKiemDinh"], "thiếu tệp học liệu / còn cần xác minh -> chặn")
    tong = sum(v["trongSo"] for v in kd["diem"]["theoTieuChi"].values())
    kiem(tong == 100, "trọng số thang điểm = 100")
    return kd


# ---------------------------------------------------------------- 6. xuất bản
def t_xuat_ban(sb, kd):
    print("6. Xuất bản HTML5 / SCORM 1.2")
    kd = dict(kd, maBam=el_xuat_ban.bam_storyboard(sb))
    doc_tep = lambda ma: el_mau.PNG_1x1  # noqa: E731
    ts = {"dinhDang": ["html5", "scorm12"], "maPhatHanh": "DEMO-v1-20261218", "xacNhanGV": {"email": "gv@x", "luc": "now"}}
    goi, tt, loi = el_xuat_ban.xuat_ban(sb, kd, ts, doc_tep)
    kiem(not loi and set(goi) == {"html5", "scorm12"}, f"tạo đủ hai gói {loi}")
    for d, z in goi.items():
        kiem(not el_xuat_ban.kiem_goi_zip(z, "scorm12" if d == "scorm12" else "local"), f"gói {d} hợp lệ")
    with zipfile.ZipFile(io.BytesIO(goi["scorm12"])) as z:
        bai = json.loads(z.read("lesson.js").decode()[len("window.EL_BAI = "):].strip().rstrip(";"))
        kiem("imsmanifest.xml" in z.namelist() and any(n.startswith("assets/") for n in z.namelist()), "manifest + học liệu đóng gói")
    kiem(all("nguon" not in m and "ghiChu" not in m for m in bai["manHinh"]), "bỏ trường nội bộ khỏi bản học sinh")
    sb_sua = copy.deepcopy(sb)
    sb_sua["manHinh"][0]["tieuDe"] = "Sửa sau kiểm định"
    _, _, loi2 = el_xuat_ban.xuat_ban(sb_sua, kd, ts, doc_tep)
    kiem(any("thay đổi sau lần kiểm định" in x for x in loi2), "sửa storyboard sau kiểm định -> chặn")
    _, _, loi3 = el_xuat_ban.xuat_ban(sb, kd, dict(ts, xacNhanGV={}), doc_tep)
    kiem(any("xác nhận" in x for x in loi3), "chưa có xác nhận giáo viên -> chặn")
    sb_bm = copy.deepcopy(sb)
    sb_bm["manHinh"][0]["noiDung"] += " AI" + "za" + "SyA1234567890abcdefghijklmnopqrstu"  # ghép chuỗi để không giống khoá thật
    z = el_xuat_ban.dung_goi(el_xuat_ban.ban_hoc_sinh(sb_bm, "X"), {}, "local")
    kiem(any("khoá bí mật" in x for x in el_xuat_ban.kiem_goi_zip(z, "local")), "phát hiện khoá API trong gói")
    return goi


# ---------------------------------------------------------------- 7. đầu-cuối qua elearning.chay (thư mục cục bộ)
class AIGia:
    """Giả lập Gemini theo nội dung lời nhắc."""

    def __init__(self, het_han_muc_lan=None):
        self.lan = 0
        self.het_han_muc_lan = het_han_muc_lan or set()

    def __call__(self, loi_nhac, he_thong="", nhiet_do=0.3, phien=None, **kw):
        self.lan += 1
        if self.lan in self.het_han_muc_lan:
            raise el_chung.HetHanMuc("giả lập 429 theo ngày")
        if "Hãy đánh giá tổng quát" in loi_nhac:
            return {"tongQuan": "Giáo án rõ ràng.", "diemManh": ["Có mô phỏng"], "diemThieu": ["Thiếu đánh giá"],
                    "theoHangMuc": {"danh_gia": "Thiếu tiêu chí"}}, "gia"
        if "Đề xuất thay đổi" in loi_nhac:
            return {"thayDoi": [x for x in DE_XUAT_THO if x["viTri"] in loi_nhac]}, "gia"
        if "Trả JSON theo khuôn" in loi_nhac:
            return el_mau.storyboard_mau(), "gia"
        return {}, "gia"


def t_dau_cuoi():
    print("7. Đầu-cuối qua elearning.chay (EL_CUC_BO)")
    d = tempfile.mkdtemp()
    kho = el_chung.KhoTep(d)

    def tao(ten, noi_dung=b""):
        with open(os.path.join(d, ten), "wb") as f:
            f.write(noi_dung if isinstance(noi_dung, bytes) else json.dumps(noi_dung, ensure_ascii=False).encode())
        return ten

    goc = el_mau.tao_giao_an_mau()
    tao("goc.docx", goc)
    tao("ANH1", el_mau.PNG_1x1)
    for t in ("pt.json", "dx.json", "sach.docx", "dd.json", "ga.json", "sb.json", "kd.json", "h5.zip", "sc.zip"):
        tao(t)
    ai = AIGia(het_han_muc_lan={2})  # lần 2 = phần rà soát chi tiết đầu tiên
    el_nang_cap.goi_ai_json = ai
    el_storyboard.goi_ai_json = ai
    el_ai_groq = el_ai.giai_doc_lap_groq
    el_ai.giai_doc_lap_groq = lambda ds: ({}, "")

    def viec(loai, vao, dich, ts=None, khoa="k1"):
        ma = f"DA1_{loai}"
        tao(f"goi_{ma}.json", {"phienBan": 2, "loai": loai, "ma": ma, "maDuAn": "DA1", "khoaLap": khoa,
                               "vao": vao, "dich": dich, "thamSo": ts or {}})
        if not os.path.exists(os.path.join(d, f"kq_{ma}.json")):
            tao(f"kq_{ma}.json")
        return elearning.chay(f"goi_{ma}.json", f"kq_{ma}.json", kho), kho.doc_json(f"kq_{ma}.json")

    ma, kq = viec("el_phan_tich", {"docxGoc": "goc.docx"}, {"phanTich": "pt.json"})
    kiem(ma == 0 and kq["trangThai"] == "XONG" and kq["phanTram"] == 100, f"el_phan_tich XONG: {kq.get('tomTat')}")
    ma, kq = viec("el_nang_cap", {"phanTich": "pt.json"}, {"deXuat": "dx.json"}, {"cheDo": "co_kiem_soat"})
    kiem(kq["trangThai"] == "HOAN" and kq.get("hoanDen") and kq["tienDo"].get("baoCao"), "hết hạn mức giữa chừng -> HOAN, giữ tiến độ")
    ma, kq = viec("el_nang_cap", {"phanTich": "pt.json"}, {"deXuat": "dx.json"}, {"cheDo": "co_kiem_soat"})
    dx = kho.doc_json("dx.json")
    kiem(kq["trangThai"] == "XONG" and kq["luot"] == 2 and dx["thongKe"]["tong"] >= 6, f"chạy lại làm tiếp và XONG: {kq.get('tomTat')}")
    for t in dx["thayDoi"]:
        t["trangThai"] = "chap_nhan"
    kho.ghi_json("dx.json", dx)
    ma, kq = viec("el_ap_dung", {"docxGoc": "goc.docx", "phanTich": "pt.json", "deXuat": "dx.json"},
                  {"docxNangCap": "sach.docx", "giaoAnDuyet": "ga.json", "docxDanhDau": "dd.json"},
                  {"nguoiDuyet": {"email": "gv@x", "luc": "t"}})
    kiem(kq["trangThai"] == "XONG" and zipfile.is_zipfile(os.path.join(d, "sach.docx")), "el_ap_dung tạo DOCX")
    with open(os.path.join(d, "goc.docx"), "rb") as f:
        kiem(f.read() == goc, "tệp gốc trên kho không bị ghi")
    ma, kq = viec("el_storyboard", {"giaoAnDuyet": "ga.json"}, {"storyboard": "sb.json"})
    kiem(kq["trangThai"] == "XONG", f"el_storyboard: {kq.get('tomTat')}")
    ma, kq = viec("el_kiem_dinh", {"storyboard": "sb.json"}, {"kiemDinh": "kd.json"})
    kd = kho.doc_json("kd.json")
    kiem(kq["trangThai"] == "XONG" and kd["maBam"] == el_xuat_ban.bam_storyboard(kho.doc_json("sb.json")), f"el_kiem_dinh: {kq.get('tomTat')}")
    ts = {"dinhDang": ["html5", "scorm12"], "maPhatHanh": "DA1-v1", "xacNhanGV": {"email": "gv@x", "luc": "t"}}
    if not kd["datKiemDinh"]:  # không có Groq -> CHUA_DOI_CHIEU là cảnh báo; mẫu vẫn phải đạt
        print("   lỗi chặn:", [x["ma"] for x in kd["loi"] if x["mucDo"] == "nghiem_trong"])
    ma, kq = viec("el_xuat_ban", {"storyboard": "sb.json", "kiemDinh": "kd.json"}, {"html5Zip": "h5.zip", "scormZip": "sc.zip"}, ts, khoa="ph1")
    kiem(kq["trangThai"] == "XONG" and zipfile.is_zipfile(os.path.join(d, "sc.zip")), f"el_xuat_ban: {kq.get('tomTat') or kq.get('loi')}")
    luc_truoc = os.path.getmtime(os.path.join(d, "sc.zip"))
    ma, kq2 = viec("el_xuat_ban", {"storyboard": "sb.json", "kiemDinh": "kd.json"}, {"html5Zip": "h5.zip", "scormZip": "sc.zip"}, ts, khoa="ph1")
    kiem(kq2["luot"] == kq["luot"] and os.path.getmtime(os.path.join(d, "sc.zip")) == luc_truoc,
         "chạy lại cùng khoaLap không tạo bản phát hành trùng")
    ma, kq = viec("el_ap_dung", {"docxGoc": "goc.docx"}, {"docxNangCap": "sach.docx"}, khoa="x")
    kiem(kq["trangThai"] == "LOI" and "phanTich" in kq["loi"] and "giaoAnDuyet" in kq["loi"], "gói thiếu trường -> báo mọi lỗi cùng lúc")
    el_ai.giai_doc_lap_groq = el_ai_groq
    shutil.copy(os.path.join(d, "h5.zip"), os.path.join(tempfile.gettempdir(), "el_demo_html5.zip"))
    shutil.copy(os.path.join(d, "sc.zip"), os.path.join(tempfile.gettempdir(), "el_demo_scorm12.zip"))
    shutil.rmtree(d)


def t_ai_thuan():
    print("8. Bóc JSON, kiểm gói, lỗi tạm")
    kiem(el_ai.boc_json('```json\n{"a": 1}\n```') == {"a": 1} and el_ai.boc_json('xx {"b": [1]} yy') == {"b": [1]}
         and el_ai.boc_json('<think>…</think>{"c": 2}') == {"c": 2}, "bóc JSON (rào ```, <think>)")
    kiem(el_chung.la_loi_tam(RuntimeError("model lỗi 503: high demand")) and not el_chung.la_loi_tam(ValueError("x")), "nhận diện lỗi tạm")
    e = el_chung.HetHanMuc("x", phut_cho=60)
    kiem(e.phut_cho == 60, "HetHanMuc mang số phút hoãn")
    kiem(el_chung.kiem_goi_el({"phienBan": 2, "loai": "el_xuat_ban", "ma": "m", "maDuAn": "d",
                               "vao": {"storyboard": "s", "kiemDinh": "k"}, "dich": {},
                               "thamSo": {"dinhDang": ["html5"]}}) == [
        "Thiếu dich.html5Zip cho định dạng html5.", "Xuất bản cần thamSo.xacNhanGV {email, luc} – giáo viên chưa xác nhận."],
        "kiểm gói xuất bản: thiếu đích + chưa xác nhận")


def main():
    b, pt = t_phan_tich()
    _, _, ga = t_nang_cap(b, pt)
    t_bieu_thuc()
    sb = t_storyboard()
    kd = t_kiem_dinh(sb, ga)
    t_xuat_ban(sb, kd)
    t_dau_cuoi()
    t_ai_thuan()
    print()
    if LOI:
        print(f"✘ {len(LOI)} ca SAI:")
        for x in LOI:
            print("   -", x)
        sys.exit(1)
    print("✔ Tất cả ca kiểm thử E-learning đều đạt.")


if __name__ == "__main__":
    main()
