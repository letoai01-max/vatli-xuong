"""kiem_thu_elearning.py – KIỂM THỬ toàn bộ việc E-learning (không cần khoá, không gọi mạng)

Chạy: python kiem_thu_elearning.py   (sai -> thoát mã 1 để Actions báo đỏ)
Bao phủ bộ bài kiểm thử mục 13.1 của đề xuất:
  - DOCX có bảng, ảnh, công thức; giáo án thiếu đánh giá; thuật ngữ không nhất quán, đoạn trùng;
  - nâng cấp: chế độ, khối khoá, số liệu mới bị cờ xác minh; bản gốc không đổi; DOCX mở được;
  - storyboard đủ loại tương tác; bộ chấm Python == bộ chấm player.js (chạy bằng node nếu có);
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
import el_giong_doc  # noqa: E402
import el_video  # noqa: E402
import el_cau_hoi  # noqa: E402
import el_lab  # noqa: E402
import el_hoc_lieu  # noqa: E402
import el_xuat_ban as XB  # noqa: E402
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
    kiem(loai == set(el_storyboard.LOAI_TUONG_TAC) - {"phong_thi_nghiem"}, f"đủ loại tương tác (thí nghiệm ảo kiểm ở mục 13): {sorted(loai)}")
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
    kiem(isinstance(kq.get("suDung"), dict) and "giayChay" in kq["suDung"] and "goiAI" in kq["suDung"], f"kết quả ghi lượng dùng AI: {kq.get('suDung')}")
    tao("kq_huy.json", {"trangThai": "HUY"})
    tao("goi_huy.json", {"phienBan": 2, "loai": "el_phan_tich", "ma": "H", "maDuAn": "DA1", "khoaLap": "h", "vao": {"docxGoc": "goc.docx"},
                         "dich": {"phanTich": "pt.json"}})
    kiem(elearning.chay("goi_huy.json", "kq_huy.json", kho) == 0 and kho.doc_json("kq_huy.json")["trangThai"] == "HUY", "việc đã huỷ: xưởng không làm, không ghi đè")
    ph = el_chung.PhienEL(kho, "kq_huy.json", {"loai": "el_phan_tich"})
    try:
        ph.kiem_huy(); kiem(False, "đang chạy mà bị huỷ -> DaHuy")
    except el_chung.DaHuy:
        kiem(True, "đang chạy mà bị huỷ -> DaHuy")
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


def t_hoc_lieu():
    print("9. Máy tạo học liệu (el_hoc_lieu)")
    SPEC = {"khung": [0, 16, 0, 9], "alt": "Sơ đồ ném ngang", "doiTuong": [
        {"kieu": "truc", "x": 2, "y": 7, "huong_y": "xuong"},
        {"kieu": "duong_cong", "ham": "7 - 0.06*(x-2)^2", "tu_x": 2, "den_x": 15, "dung_tai_y": 1, "mau": "xanh", "chieu": True},
        {"kieu": "mui_ten", "tu": [2, 7], "den": [4, 7], "nhan": "$\\vec{v}_0$"}, {"kieu": "mat_phang", "tu": [0.5, 1], "den": [15, 1]},
        {"kieu": "kieu_la"}]}
    nhat = {"lap": 0, "kiem": 0}

    def lap(muc, gop_y=""):
        nhat["lap"] += 1
        if "3D" in muc["moTa"]:
            return {"ve_duoc": False, "ly_do": "hình 3D"}
        return SPEC

    def kiem_anh(muc, png, la_so_do):
        nhat["kiem"] += 1
        if la_so_do and "xiên" in muc["moTa"] and nhat["kiem"] == 2:
            return False, "thiếu vectơ g"
        return True, ""

    from PIL import Image
    buf = io.BytesIO(); Image.new("RGB", (2400, 1200), (200, 120, 40)).save(buf, "JPEG")
    cc = {"lap_so_do": lap, "kiem_anh": kiem_anh,
          "goi_y_anh": lambda m: {"tuKhoa": "basketball shot", "moTaAnh": "cầu thủ ném bóng", "alt": "Cầu thủ ném bóng rổ"},
          "web_tim_anh": lambda k: (buf.getvalue(), "Wikimedia Commons, CC BY-SA 4.0"),
          "tao_anh": lambda m: None}
    ds = [{"khoa": "hl1", "manHinh": "mh3", "hlId": "mh3.hl1", "loai": "so_do", "moTa": "Sơ đồ phân tích chuyển động ném ngang"},
          {"khoa": "hl2", "manHinh": "mh7", "hlId": "mh7.hl1", "loai": "anh", "moTa": "Sơ đồ phân tích ném xiên"},
          {"khoa": "hl3", "manHinh": "mh2", "hlId": "mh2.hl1", "loai": "anh", "moTa": "Hình ảnh cầu thủ ném bóng rổ"},
          {"khoa": "hl4", "manHinh": "mh5", "hlId": "mh5.hl1", "loai": "video", "moTa": "Video thí nghiệm"},
          {"khoa": "hl5", "manHinh": "mh6", "hlId": "mh6.hl1", "loai": "so_do", "moTa": "Mô hình 3D súng phun nước"}]
    phien = el_chung.PhienEL(el_chung.KhoTep(tempfile.mkdtemp()), "", {})
    kq = el_hoc_lieu.tao_hoc_lieu(ds, phien, cong_cu=cc)
    r = {x["khoa"]: x for x in kq}
    kiem(r["hl1"]["ok"] and r["hl1"]["cach"] == "ve_code" and r["hl1"]["du_lieu"][:8] == b"\x89PNG\r\n\x1a\n" and r["hl1"]["alt"],
         "sơ đồ ném ngang: vẽ bằng code, PNG + alt (bỏ qua đối tượng lạ)")
    kiem(r["hl2"]["ok"] and r["hl2"]["cach"] == "ve_code" and nhat["lap"] >= 3, "'ảnh' có mô tả sơ đồ -> vẽ code; chưa khớp thì vẽ lại theo góp ý")
    w = Image.open(io.BytesIO(r["hl3"]["du_lieu"])).size
    kiem(r["hl3"]["ok"] and r["hl3"]["cach"] == "web" and "CC BY-SA" in r["hl3"]["nguon"] and max(w) <= 1600,
         f"ảnh thực tế: ảnh giấy phép tự do, ghi nguồn, thu nhỏ {w}")
    kiem(not r["hl4"]["ok"] and "giáo viên" in r["hl4"]["loi"], "video: không tạo, để giáo viên")
    kiem(not r["hl5"]["ok"] and "3D" in r["hl5"]["loi"], "hình không vẽ được bằng code -> báo lí do, không đưa hình sai")
    # ảnh web không khớp -> ảnh AI; model ảnh hết hạn mức -> bỏ qua ảnh AI còn lại
    cc2 = dict(cc, web_tim_anh=lambda k: None, tao_anh=lambda m: buf.getvalue())
    kq = el_hoc_lieu.tao_hoc_lieu(ds[2:3], phien, cong_cu=cc2)
    kiem(kq[0]["ok"] and kq[0]["cach"] == "ai_anh" and "AI tạo" in kq[0]["nguon"], "không có ảnh web -> ảnh AI tạo, ghi rõ 'AI tạo'")

    def het_anh(m):
        raise el_chung.HetHanMuc("429")
    kq = el_hoc_lieu.tao_hoc_lieu(ds[2:3] * 2, phien, cong_cu=dict(cc2, tao_anh=het_anh))
    kiem(not kq[0]["ok"] and not kq[1]["ok"], "model tạo ảnh hết hạn mức -> bỏ qua, không treo")

    def het(m, g=""):
        raise el_chung.HetHanMuc("429 ngày")
    try:
        el_hoc_lieu.tao_hoc_lieu(ds[:1], phien, cong_cu=dict(cc, lap_so_do=het))
        kiem(False, "hết hạn mức khi chưa làm được gì -> HetHanMuc (HOAN)")
    except el_chung.HetHanMuc:
        kiem(True, "hết hạn mức khi chưa làm được gì -> HetHanMuc (HOAN)")
    dem = {"n": 0}

    def lap_roi_het(m, g=""):
        dem["n"] += 1
        if dem["n"] > 1:
            raise el_chung.HetHanMuc("429")
        return SPEC
    kq = el_hoc_lieu.tao_hoc_lieu(ds[:2], phien, cong_cu=dict(cc, lap_so_do=lap_roi_het, kiem_anh=lambda *a: (True, "")))
    kiem(kq[0]["ok"] and not kq[1]["ok"] and "hạn mức" in kq[1]["loi"], "hết hạn mức giữa chừng -> giữ học liệu đã tạo")

    # đầu-cuối qua elearning.chay
    d = tempfile.mkdtemp()
    kho = el_chung.KhoTep(d)
    for t in ("sb.json", "a.png", "b.png", "kq.json", "goi.json"):
        open(os.path.join(d, t), "wb").close()
    kho.ghi_json("sb.json", {"manHinh": []})
    goc = dict(el_hoc_lieu.CONG_CU)
    el_hoc_lieu.CONG_CU.update(cc)
    kho.ghi_json("goi.json", {"phienBan": 2, "loai": "el_hoc_lieu", "ma": "DA1_hl", "maDuAn": "DA1", "khoaLap": "h1",
                              "vao": {"storyboard": "sb.json"}, "dich": {"hl1": "a.png", "hl4": "b.png"},
                              "thamSo": {"tenBai": "Ném ngang", "ds": [ds[0], ds[3]]}})
    el_ai_ds = el_ai.ds_model
    el_ai.ds_model = lambda k=None: []
    ma = elearning.chay("goi.json", "kq.json", kho)
    el_ai.ds_model = el_ai_ds
    el_hoc_lieu.CONG_CU.clear(); el_hoc_lieu.CONG_CU.update(goc)
    kqj = kho.doc_json("kq.json")
    kiem(ma == 0 and kqj["trangThai"] == "XONG" and kqj["tep"] == {"hl1": "a.png"} and kho.doc("a.png")[:4] == b"\x89PNG"
         and len(kqj["hocLieu"]) == 2 and "du_lieu" not in json.dumps(kqj), f"elearning.chay el_hoc_lieu: {kqj.get('tomTat') or kqj.get('loi')}")
    kiem(el_chung.kiem_goi_el({"phienBan": 2, "loai": "el_hoc_lieu", "ma": "m", "maDuAn": "d", "vao": {"storyboard": "s"},
                               "dich": {}, "thamSo": {"ds": [{"khoa": "x", "hlId": "h"}]}}) == ["thamSo.ds[0] thiếu khoa hoặc dich tương ứng."],
         "kiểm gói el_hoc_lieu: khoá không có tệp đích")
    # kiểm định: học liệu máy tạo -> gợi ý, không chặn
    sb = el_mau.storyboard_mau()
    sb["manHinh"][0]["hocLieu"] = [{"loai": "so_do", "moTa": "Sơ đồ", "url": "drive:x", "alt": "a", "nguon": "máy", "aiTao": True, "cachTao": "ve_code"}]
    bc = el_kiem_dinh.kiem_tra_tu_dong(el_storyboard.chuan_hoa(sb))
    x = [y for y in bc.ds if y["ma"] == "HOC_LIEU_MAY_TAO"]
    kiem(x and x[0]["mucDo"] == "goi_y", "kiểm định: học liệu máy tạo chỉ là gợi ý xem lại")
    sb["manHinh"][1]["canXacMinh"] = True
    m1 = [y["mucDo"] for y in el_kiem_dinh.kiem_tra_tu_dong(el_storyboard.chuan_hoa(sb)).ds if y["ma"] == "CAN_XAC_MINH"]
    m2 = [y["mucDo"] for y in el_kiem_dinh.kiem_tra_tu_dong(el_storyboard.chuan_hoa(sb), None, True).ds if y["ma"] == "CAN_XAC_MINH"]
    kiem(m1 == ["nghiem_trong"] and m2 == ["canh_bao"], "tự động hoàn toàn: 'cần xác minh' thành cảnh báo; bình thường vẫn chặn")
    shutil.rmtree(d)


def Image_mo(b):
    from PIL import Image
    return Image.open(io.BytesIO(b))


def t_sua_29_12():
    """[29/12/2026] Dựng lại các tình huống đã hỏng trong dữ liệu chạy thật ngày 19/12."""
    print("9b. Các lỗi đo được trên bài thật (29/12/2026)")
    H = el_hoc_lieu
    phien = el_chung.PhienEL(el_chung.KhoTep(tempfile.mkdtemp()), "", {})
    bang = {"khung": [0, 16, 0, 9], "alt": "Bảng và đồ thị", "doiTuong": [
        {"kieu": "chu", "x": 3.7, "y": 7.6, "noiDung": "Bảng số liệu"}, {"kieu": "chu", "x": 12, "y": 8.3, "noiDung": "Đồ thị d – t"},
        {"kieu": "bang", "x": 0.6, "y": 6.8, "rong": 6.2, "hang": [["t (s)", "0", "1", "2", "3"], ["d (m)", "0", "2", "4", "6"]]},
        {"kieu": "truc", "x": 9, "y": 1.2, "dai_x": 6, "dai_y": 6.4, "nhan_x": "t (s)", "nhan_y": "d (m)",
         "vach_x": [{"tai": 1.6 * i, "nhan": str(i)} for i in (1, 2, 3)], "vach_y": [{"tai": 1.8 * i, "nhan": str(2 * i)} for i in (1, 2, 3)]},
        {"kieu": "duong_cong", "ham": "1.2 + 1.125*(x-9)", "tu_x": 9, "den_x": 13.8, "mau": "xanh"}]}
    png, loi = H.ve_png(bang)
    kiem(loi == 0 and not bang["_nhanDe"], "bảng số liệu + đồ thị có vạch chia: không nhãn nào đè nhau")
    de = {"doiTuong": [{"kieu": "chu", "x": 8, "y": 4, "noiDung": "Bảng số liệu"}, {"kieu": "chu", "x": 8.1, "y": 4.05, "noiDung": "Đồ thị d – t"}]}
    H.ve_png(de)
    kiem(not de["_nhanDe"], "hai nhãn đặt trùng chỗ: máy tự dời ra")
    kiem(H.soat_spec({"doiTuong": [{"kieu": "mui_ten", "tu": [3, 2], "den": [3, 4], "nhan": "$\\vec{g}$"}]}) and
         not H.soat_spec({"doiTuong": [{"kieu": "mui_ten", "tu": [3, 4], "den": [3, 2], "nhan": "$\\vec{g}$"}, {"kieu": "mui_ten", "tu": [3, 2], "den": [3, 4], "nhan": "v"}]}),
         "vectơ g vẽ hướng lên bị máy bắt, vectơ khác không bị bắt nhầm")
    thay = []

    def lap(m, g=""):
        thay.append((g, m.get("_banVeTruoc", ""), m.get("_thayAnh")))
        d = 2 if g else 6                              # lần đầu g hướng lên, lần sau đã sửa
        return {"doiTuong": [{"kieu": "mui_ten", "tu": [3, 4], "den": [3, d], "nhan": "g"}], "alt": "a"}
    xem = []
    cc = {"lap_so_do": lap, "kiem_anh": lambda m, p, s: (xem.append(s) or True, ""), "goi_y_anh": lambda m: {"tuKhoa": "a", "tuKhoaKhac": ["b", "c"], "moTaAnh": "x"},
          "web_tim_anh": lambda k: None, "tao_anh": lambda m: (_ for _ in ()).throw(el_chung.HetHanMuc("429"))}
    ds = [{"khoa": "h1", "manHinh": "mh3", "hlId": "x", "loai": "anh", "moTa": "Hình 10.1: Thí nghiệm ống Newton có và không có không khí"},
          {"khoa": "h2", "manHinh": "mh4", "hlId": "y", "loai": "anh", "moTa": "Hình 10.2: Thí nghiệm dây dọi"},
          {"khoa": "h3", "manHinh": "mh2", "hlId": "z", "loai": "anh", "moTa": "Hình ảnh nhà du hành vũ trụ David Scott thả rơi búa và lông chim"}]
    kq = H.tao_hoc_lieu(ds, phien, cong_cu=cc)
    kiem(kq[0]["ok"] and kq[1]["ok"] and "không phải ảnh chụp" in kq[0]["nguon"], "ống Newton, dây dọi: hết lượt tạo ảnh vẫn có sơ đồ, ghi rõ không phải ảnh chụp")
    kiem(not kq[2]["ok"], "sự kiện có thật (David Scott): không vẽ thay, để thầy/cô đưa ảnh")
    kiem(thay[1][0] and "doiTuong" in thay[1][1] and len(xem) == 2, "vẽ lại được xem bản vẽ trước; lỗi máy bắt được thì không tốn lượt AI xem ảnh")
    tim = []
    H.tao_hoc_lieu(ds[2:], phien, cong_cu=dict(cc, web_tim_anh=lambda k: tim.append(k)))
    kiem(tim == ["a", "b", "c"], "ảnh web: thử đủ ba bộ từ khoá")
    dt = {"kieu": "do_thi", "nhan_x": "t (s)", "nhan_y": "d (m)", "duong": [{"diem": [[0, 0], [10, 20], [25, 50]]}], "diem": [{"x": 10, "y": 20, "nhan": "A", "giong": True}]}
    sai = json.loads(json.dumps(dt)); sai["diem"].append({"x": 15, "y": 45, "nhan": "C"})
    kiem(not H.soat_spec({"doiTuong": [dt]}) and "điểm C (15; 45) không nằm trên đường" in "; ".join(H.soat_spec({"doiTuong": [sai]})), "đồ thị: điểm lệch khỏi đường bị máy bắt (lỗi hình mh3 Bài 7)")
    kiem(any("do_thi" in x for x in H.soat_spec({"doiTuong": [{"kieu": "truc", "nhan_x": "t (s)"}]})) and any("bang" in x for x in H.soat_spec({"doiTuong": [{"kieu": "chu", "noiDung": "1 | 2"}]})) and
         not H.soat_spec({"doiTuong": [{"kieu": "truc", "nhan_x": "x (m)"}]}), "đồ thị theo t và bảng ghép tay bị trả lại, hệ trục x–y của quỹ đạo thì không")
    am = {"doiTuong": [{"kieu": "do_thi", "nhan_x": "t", "nhan_y": "v", "duong": [{"ham": "4 - 2*t", "tu": 0, "den": 4}], "diem": [{"x": 2, "y": 0}]}]}
    p1, l1 = H.ve_png(am); p2, l2 = H.ve_png({"doiTuong": [dt]})
    kiem(l1 == 0 and l2 == 0 and not H.soat_spec(am) and not am["_nhanDe"], "đồ thị có giá trị âm và đồ thị theo hàm vẽ được, không nhãn đè nhau")
    w, h = Image_mo(p2).size
    kiem(w > 900 and Image_mo(p2).convert("L").crop((0, 0, w, 20)).getextrema()[0] > 240, f"hình được cắt viền trắng, đủ nét ({w}×{h})")
    kiem(el_storyboard.sua_khoa({"duDoan": {"giaiThisch": "vì"}, "cauHoi": "x", "ghiRieng": 1}) == {"duDoan": {"giaiThich": "vì"}, "cauHoi": "x", "ghiRieng": 1}, "tên trường AI gõ sai được sửa, trường lạ giữ nguyên")
    mau = {"manHinh": [{"id": "a", "noiDung": "Thả vật từ $h = 45$ m, $g = 10$", "tuongTac": {"loai": "dien_so", "cauHoi": "t?", "dapAn": 3, "giaiThich": "t = 3 s"}},
        {"id": "b", "tuongTac": {"loai": "dien_so", "cauHoi": "v?", "dapAn": 18, "giaiThich": "v = 17,89. Dùng giá trị chuẩn theo giáo án."}},
        {"id": "c", "tuongTac": {"loai": "mo_phong", "bien": [{"kyHieu": "v"}], "dauRa": [{"kyHieu": "k"}], "doThi": {"x": "t", "y": "d"}}},
        {"id": "d", "nhom": "kiem_tra", "tuongTac": {"loai": "dien_so", "cauHoi": "Vật rơi từ 45 m, g = 10. Thời gian?", "dapAn": 3, "giaiThich": "t = 3 s"}}]}
    ma = sorted(x["ma"] for x in el_storyboard.soat_noi_dung(mau))
    kiem(ma == ["DAP_AN_KHAC_LOI_GIAI", "DO_THI_MO_PHONG", "LOI_THUA", "TRUNG_CAU_LUYEN"], f"soát nội dung bắt đúng 4 lỗi của bài thật: {ma}")
    kiem(not [x for x in el_storyboard.soat_noi_dung(el_storyboard.chuan_hoa(el_mau.storyboard_mau())) if x["mucDo"] == "canh_bao"], "bài mẫu tốt không bị cảnh báo oan")
    man = [{"khoa": "g1", "manHinh": "mh1"}, {"khoa": "g2", "manHinh": "mh2"}]
    G = el_giong_doc.doc_kich_ban
    chuan = {"mh1": "một", "mh2": "hai"}
    kiem(all(G(x, man) == chuan for x in ({"loiGiang": chuan}, chuan, [{"loiGiang": chuan}], [{"id": "mh1", "loiGiang": "một"}, {"manHinh": "mh2", "kichBan": "hai"}],
             {"loiGiang": [{"id": "mh1", "loiGiang": "một"}, {"id": "mh2", "noiDung": "hai"}]}, [{"mh1": "một"}, {"mh2": "hai"}], ["một", "hai"])), "lời giảng: nhận đủ 7 khuôn AI hay trả")
    try:
        G(["chỉ một"], man); kiem(False, "lời giảng thiếu màn thì không đoán")
    except ValueError:
        kiem(True, "lời giảng thiếu màn thì không đoán")
    lan = []

    def viet(d, t):
        lan.append(1)
        if len(lan) == 1:
            raise ValueError("sai khuôn")
        return chuan
    r = el_giong_doc.tao_giong_doc(man, {}, phien, cong_cu={"viet": viet, "doc": lambda *a: b"x" * 12000})
    kiem(len(lan) == 2 and all(x["ok"] for x in r), "lời giảng sai khuôn: hỏi lại một lần rồi chạy tiếp")
    kb = el_video.chuan_kich_ban(dict(KB_VIDEO, giayThat=1.79))
    het = max(float(v.get("t_den", kb["thoiLuong"])) for v in kb["chuyenDong"])
    kiem(el_video.dong_ho_hinh(kb, het).startswith("t = 1.79 s") and "chiếu chậm" in el_video.dong_ho_hinh(kb, het) and "chậm" not in el_video.dong_ho_hinh(dict(kb, giayThat=None), 1),
         "video: đồng hồ chạy theo thời gian thật và ghi chiếu chậm")
    sb = el_storyboard.chuan_hoa({"manHinh": [{"id": "mh4", "tieuDe": "a", "hocLieu": [{"loai": "tep", "moTa": "Mô phỏng GeoGebra", "nguon": "d19"},
         {"loai": "anh", "moTa": "Đồ thị", "nguon": "d25", "banQuyen": "SGK Kết nối tri thức"}, {"loai": "tep", "moTa": "Phiếu", "url": "drive:A"}]}]})
    bo = el_storyboard.don_hoc_lieu_ai(sb); m = sb["manHinh"][0]
    kiem(len(bo) == 1 and [h["moTa"] for h in m["hocLieu"]] == ["Đồ thị", "Phiếu"] and not m["hocLieu"][0]["nguon"] and "GeoGebra" in m["ghiChu"], "storyboard: bỏ tệp GeoGebra không tạo được, xoá nguồn AI tự ghi, giữ tệp đã có")
    N = el_xuat_ban.nguon_hoc_sinh
    a, b = N({"nguon": "d25", "banQuyen": "SGK Kết nối tri thức", "aiTao": True, "cachTao": "ve_code"}), N({"nguon": "Wikimedia, CC BY", "banQuyen": "x"})
    kiem("xưởng vẽ" in a["nguon"] and "SGK" not in a["banQuyen"] and b["nguon"] == "Wikimedia, CC BY" and N({"nguon": "d12, d13"})["nguon"] == "", "xuất bản: học sinh không còn thấy 'Nguồn: d25', hình tự vẽ không ghi của SGK")


def t_cong_tac():
    """[29/12/2026] Công tắc EL_TAT và cơ chế tự lùi: tắt hoặc hỏng phần nâng cấp thì việc chính vẫn chạy như bản cũ."""
    print("9c. Công tắc tắt và tự lùi")
    sb = {"manHinh": [{"id": "b", "tuongTac": {"loai": "dien_so", "cauHoi": "v?", "dapAn": 18, "giaiThich": "v = 17,89.", "tinhDiem": True}}], "mucTieu": []}
    co = lambda: any(x["ma"] == "DAP_AN_KHAC_LOI_GIAI" for x in el_kiem_dinh.kiem_tra_tu_dong(el_storyboard.chuan_hoa(json.loads(json.dumps(sb)))).ds)
    cu, goc = os.environ.pop("EL_TAT", None), el_kiem_dinh.soat_noi_dung
    try:
        bat = co(); os.environ["EL_TAT"] = "tat_ca"; tat = co(); os.environ["EL_TAT"] = "soat_hinh, soat_noi_dung"; tat2 = co()
        kiem(bat and not tat and not tat2 and el_chung.dang_bat("sua_khoa"), "EL_TAT tắt đúng phần, phần khác vẫn chạy")
        os.environ.pop("EL_TAT")
        el_kiem_dinh.soat_noi_dung = lambda s: 1 / 0
        kiem(el_kiem_dinh.kiem_tra_tu_dong(el_storyboard.chuan_hoa(json.loads(json.dumps(sb)))).ds and not co(), "bộ soát mới hỏng bất ngờ: kiểm định vẫn ra kết quả như cũ")
        g = el_hoc_lieu.go_nhan; el_hoc_lieu.go_nhan = lambda *a: 1 / 0
        png, loi = el_hoc_lieu.ve_png({"doiTuong": [{"kieu": "vat", "x": 8, "y": 4}]}); el_hoc_lieu.go_nhan = g
        kiem(png[:4] == b"\x89PNG" and loi == 0, "bộ dời nhãn hỏng: hình vẫn vẽ được")
    finally:
        el_kiem_dinh.soat_noi_dung = goc; os.environ.pop("EL_TAT", None)
        if cu is not None:
            os.environ["EL_TAT"] = cu


def t_giong_doc():
    print("10. Lời giảng đọc tự động (el_giong_doc)")
    ds = [{"khoa": "g1", "manHinh": "mh1", "tieuDe": "Mở đầu", "noiDung": "Mục tiêu"},
          {"khoa": "g2", "manHinh": "mh2", "loiGiang": "Thầy cô đã viết sẵn: các em quan sát quả bóng."},
          {"khoa": "g3", "manHinh": "mh3", "tieuDe": "Công thức", "noiDung": "$L = v_0\\sqrt{2h/g}$"}]
    goi_ai = []

    def viet(lo, ten):
        goi_ai.append([m["manHinh"] for m in lo])
        return {"mh1": "Chào các em, hôm nay **chúng ta** học ném ngang.", "mh3": "Tầm xa bằng v không nhân căn bậc hai của hai h chia g."}
    doc_vao = []

    def doc(chu, giong, toc):
        doc_vao.append(chu)
        if "lỗi" in chu:
            raise RuntimeError("mạng")
        return b"\xff\xf3\x64\xc4" + b"\x00" * 12000   # [19/12] như edge-tts thật: MP3 MPEG-2 không có thẻ ID3
    phien = el_chung.PhienEL(el_chung.KhoTep(tempfile.mkdtemp()), "", {})
    kq = el_giong_doc.tao_giong_doc(ds, {"tenBai": "Ném ngang", "giong": "Nam"}, phien, cong_cu={"viet": viet, "doc": doc})
    kiem(all(r["ok"] for r in kq) and goi_ai == [["mh1", "mh3"]], "AI chỉ viết kịch bản cho màn chưa có; màn giáo viên viết giữ nguyên")
    kiem(kq[1]["loiGiang"].startswith("Thầy cô đã viết sẵn") and kq[0]["thoiLuong"] == 2 and "*" not in doc_vao[0],
         "đọc đúng kịch bản, bỏ kí hiệu đánh dấu, ước thời lượng")
    kiem(el_giong_doc.lam_sach("$v_0$ và $t^2$, \\frac{1}{2}") == "v không và t bình phương, 1 trên 2", "đọc công thức bằng lời")
    kq = el_giong_doc.tao_giong_doc([{"khoa": "g1", "manHinh": "mh1", "loiGiang": "câu lỗi"}, ds[1]], {}, phien, cong_cu={"viet": viet, "doc": doc})
    kiem(not kq[0]["ok"] and kq[1]["ok"], "một màn đọc lỗi không làm hỏng màn khác")

    def het(lo, ten):
        raise el_chung.HetHanMuc("429")
    try:
        el_giong_doc.tao_giong_doc(ds[:1], {}, phien, cong_cu={"viet": het, "doc": doc})
        kiem(False, "hết hạn mức, chưa có kịch bản nào -> HOAN")
    except el_chung.HetHanMuc:
        kiem(True, "hết hạn mức, chưa có kịch bản nào -> HOAN")
    kq = el_giong_doc.tao_giong_doc(ds, {}, phien, cong_cu={"viet": het, "doc": doc})
    kiem([r["ok"] for r in kq] == [False, True, False], "hết hạn mức: màn giáo viên đã viết vẫn được đọc")
    # đóng gói: MP3 lời giảng vào assets/
    sb = el_mau.storyboard_mau()
    sb["manHinh"][0]["loiGiang"] = "Chào các em"
    sb["manHinh"][0]["giongDoc"] = {"url": "drive:AM1", "bam": "x", "giong": "Nữ", "thoiLuong": 3}
    sb = el_storyboard.chuan_hoa(sb)
    tep = {"AM1": b"\xff\xf3\x64\xc4" + b"\x00" * 5000, "ANH1": el_mau.PNG_1x1}   # [19/12] MP3 như edge-tts thật (không ID3)
    anh_xa, goi_tep, loi = XB.thu_hoc_lieu(sb, lambda ma: tep[ma])
    bai = XB.ban_hoc_sinh(sb, "X")
    XB._thay_url(bai, anh_xa)
    u = bai["manHinh"][0]["giongDoc"]["url"]
    kiem(not loi and u.startswith("assets/") and u.endswith(".mp3") and u in goi_tep and bai["manHinh"][0]["loiGiang"],
         "gói xuất bản có MP3 lời giảng + bản chữ")
    kiem(el_chung.kiem_goi_el({"phienBan": 2, "loai": "el_giong_doc", "ma": "m", "maDuAn": "d", "vao": {"storyboard": "s"},
                               "dich": {"g1": "a"}, "thamSo": {"ds": [{"khoa": "g1", "manHinh": "mh1"}]}}) == [], "kiểm gói el_giong_doc")


KB_VIDEO = {"tieuDe": "Ném ngang", "thoiLuong": 3, "nen": [{"kieu": "mat_phang", "tu": [0.5, 0.8], "den": [15.5, 0.8]}],
            "chuyenDong": [{"ten": "A", "x": "2+3*t", "y": "7-0.6*t^2", "t_den": 3, "vecto": [{"dx": "3", "dy": "-1.2*t", "tiLe": 0.4, "nhan": "v"}]}],
            "diemDung": [{"t": 1.2, "cauHoi": "Quỹ đạo có dạng gì?", "phuongAn": [{"noiDung": "Thẳng", "dung": False}, {"noiDung": "Parabol", "dung": True}],
                          "giaiThich": "y tỉ lệ x bình phương"},
                         {"t": 2, "cauHoi": "Câu hỏng", "phuongAn": [{"noiDung": "x", "dung": True}, {"noiDung": "y", "dung": True}]}],
            "moTa": "Vật ném ngang vạch đường parabol."}


def t_video():
    print("11. Video mô phỏng có điểm dừng (el_video)")
    goi = {"kb": 0, "chon": []}

    def kich_ban(muc, gop_y=""):
        goi["kb"] += 1
        if "lỗi bt" in muc.get("moTa", "") and not gop_y:
            return dict(KB_VIDEO, chuyenDong=[{"x": "2+*t", "y": "1"}])
        return KB_VIDEO

    def chon(ds_man, so, ten):
        goi["chon"].append(so)
        return [{"id": "mh3", "moTa": "Mô phỏng ném ngang"}, {"id": "khong_co", "moTa": "x"}]
    cc = {"kich_ban": kich_ban, "chon": chon, "kiem": lambda m, png: (png[:4] == b"\x89PNG", "")}
    phien = el_chung.PhienEL(el_chung.KhoTep(tempfile.mkdtemp()), "", {})
    ds = [{"khoa": "v1", "manHinh": "mh5", "hlId": "mh5.hl1", "moTa": "Video thí nghiệm lỗi bt", "tieuDe": "Thí nghiệm"},
          {"khoa": "v2"}, {"khoa": "v3"}]
    ts = {"tenBai": "Ném ngang", "dsMan": [{"manHinh": "mh3", "tieuDe": "Phân tích", "noiDung": "..."}]}
    kq = el_video.tao_video(ds, ts, phien, cong_cu=cc)
    kiem(len(kq) == 2 and all(r["ok"] for r in kq) and goi["chon"] == [2], f"lấp video thiếu + AI chọn màn (bỏ id lạ): {[(r['manHinh'], r['moi']) for r in kq]}")
    r = kq[0]
    kiem(r["du_lieu"][4:8] == b"ftyp" and r["thoiLuong"] == 4 and goi["kb"] == 3, "MP4 thật (H.264); biểu thức lỗi -> AI sửa lại lần 2")
    kiem(len(r["diemDung"]) == 1 and r["diemDung"][0]["t"] == 1.2 and r["phuDe"], "chỉ giữ điểm dừng hợp lệ (đúng 1 đáp án) + bản chữ")
    kq = el_video.tao_video(ds[:1], ts, phien, cong_cu=dict(cc, kiem=lambda m, p: (False, "vật ra khỏi khung")))
    kiem(not kq[0]["ok"] and "chưa đạt" in kq[0]["loi"], "AI xem khung thấy sai 2 lần -> không dùng video")
    # QA: điểm dừng hỏng bị chặn; điểm dừng được đối chiếu độc lập
    sb = el_mau.storyboard_mau()
    sb["manHinh"][2]["hocLieu"].append({"id": "mh3.v", "loai": "video", "moTa": "Mô phỏng", "url": "drive:V", "alt": "", "phuDe": "x",
                                        "nguon": "máy", "thoiLuong": 5, "diemDung": [KB_VIDEO["diemDung"][0], {"t": 9, "cauHoi": "", "phuongAn": []}]})
    sb = el_storyboard.chuan_hoa(sb)
    bc = el_kiem_dinh.kiem_tra_tu_dong(sb)
    kiem(any(x["ma"] == "DIEM_DUNG_LOI" and x["mucDo"] == "nghiem_trong" for x in bc.ds), "điểm dừng thiếu câu hỏi/đáp án -> lỗi chặn")
    nhan = {}

    def giai(ds):
        nhan["ds"] = ds
        return {c["ma"]: ("A" if "@" in c["ma"] else "") for c in ds}, "groq-gia"
    tk = el_kiem_dinh.doi_chieu_doc_lap(sb, el_kiem_dinh._BaoCao(), giai)
    kiem(any("@mh3.v#1" in c["ma"] for c in nhan["ds"]) and tk["lech"] >= 1, "câu hỏi điểm dừng được giải độc lập; sai khoá -> lệch")


def t_cau_hoi():
    print("12. Ngân hàng câu hỏi (el_cau_hoi)")
    tho = [{"mucDo": "NB", "mucTieuId": "mt1", "loai": "mcq_mot", "cauHoi": "Quỹ đạo vật ném ngang là", "giaiThich": "y ~ x^2",
            "phuongAn": [{"noiDung": "đường thẳng", "dung": False}, {"noiDung": "parabol", "dung": True}, {"noiDung": "tròn", "dung": False}, {"noiDung": "elip", "dung": False}]},
           {"mucDo": "VD", "mucTieuId": "mt2", "loai": "dien_so", "cauHoi": "h = 20 m, g = 10. Thời gian rơi (s)?", "dapAn": 2, "donVi": "s", "saiSo": 0.05,
            "giaiThich": "t = sqrt(2h/g)"},
           {"mucDo": "TH", "loai": "mcq_mot", "cauHoi": "Câu hỏng: hai đáp án đúng", "phuongAn": [{"noiDung": "a", "dung": True}, {"noiDung": "b", "dung": True}]},
           {"mucDo": "TH", "loai": "dung_sai", "cauHoi": "Xét các nhận định", "menhDe": [{"noiDung": "vx không đổi", "dung": True}, {"noiDung": "ay = g", "dung": True},
                                                                                     {"noiDung": "vy không đổi", "dung": False}, {"noiDung": "quỹ đạo thẳng", "dung": False}]},
           {"mucDo": "NB", "loai": "keo_tha", "cauHoi": "dạng lạ"}]
    goi = {}

    def giai(ds):
        goi["ds"] = ds
        return {"q1": "B", "q2": "2.0", "q4": "a) Đ, b) Đ, c) Đ, d) S"}, "groq-gia"
    phien = el_chung.PhienEL(el_chung.KhoTep(tempfile.mkdtemp()), "", {})
    kq = el_cau_hoi.tao_cau_hoi({"khoi": [{"vb": "Ném ngang..."}], "mucTieu": [{"id": "mt1", "noiDung": "x"}]},
                                {"maTran": {"NB": 2, "TH": 2, "VD": 1}, "tenBai": "Ném ngang"}, phien, cong_cu={"soan": lambda *a: tho, "giai": giai})
    dc = {c["maTam"]: c["doiChieu"] for c in kq["cauHoi"]}
    kiem(len(kq["cauHoi"]) == 3 and kq["thongKe"]["loai"] == 2, f"loại câu hỏng/dạng lạ, giữ 3 câu hợp lệ: {kq['thongKe']}")
    kiem(dc == {"q1": "khop", "q2": "khop", "q4": "lech"} and "tuongTac" in kq["cauHoi"][0] and "dung" in json.dumps(kq["cauHoi"][0]),
         "giải độc lập: khớp → khop, sai một ý → lech (giáo viên xem)")
    kiem(all('"dung"' not in json.dumps(c) and '"dapAn"' not in json.dumps(c) for c in goi["ds"]) and kq["cauHoi"][1]["mucDo"] == "VD", "lời giải độc lập không thấy đáp án; giữ mức độ")
    # player: xáo mã đề tất định
    js = r"""
var vm=require('vm'),fs=require('fs');var ctx={Math:Math,JSON:JSON,localStorage:{getItem:function(){return null},setItem:function(){}}};ctx.window=ctx;
vm.createContext(ctx);vm.runInContext(fs.readFileSync(process.argv[1],'utf8'),ctx);var P=ctx.ELPlayer;
var mh=[{id:'a'},{id:'k1',nhom:'kiem_tra',tuongTac:{loai:'mcq_mot',phuongAn:[{id:'p1'},{id:'p2'},{id:'p3'},{id:'p4'}]}},{id:'k2',nhom:'kiem_tra'},{id:'k3',nhom:'kiem_tra'},{id:'k4',nhom:'kiem_tra'}];
var x=P.xaoTronKiemTra(mh,{soMaDe:4},'hs-1','B1'),y=P.xaoTronKiemTra(mh,{soMaDe:4},'hs-1','B1');var de={};
for(var i=0;i<40;i++){de[P.xaoTronKiemTra(mh,{soMaDe:4},'hs-'+i,'B1').maDe]=1}
console.log(JSON.stringify({ma:x.maDe,cung:JSON.stringify(x)===JSON.stringify(y),dau:x.mh[0].id,so:Object.keys(de).length,
 ids:x.mh.slice(1).map(function(m){return m.id}).sort().join(','),goc:mh[1].tuongTac.phuongAn[0].id}));"""
    import subprocess
    out = json.loads(subprocess.run(["node", "-e", js, os.path.join(os.path.dirname(os.path.abspath(__file__)), "elearning_runtime", "player.js")], capture_output=True, text=True, check=True).stdout)
    kiem(out["cung"] and out["dau"] == "a" and out["so"] == 4 and out["ids"] == "k1,k2,k3,k4" and out["goc"] == "p1",
         f"mã đề tất định theo người học, 4 mã đề, chỉ xáo phần kiểm tra, không sửa bài gốc ({out['ma']})")
    # [28/12/2026] lưu tiến độ SCORM quá dài: giữ điểm mọi câu; chưa trả lời thì không trừ lượt
    js2 = r"""
var vm=require('vm'),fs=require('fs');var ctx={Math:Math,JSON:JSON};ctx.window=ctx;vm.createContext(ctx);vm.runInContext(fs.readFileSync(process.argv[1],'utf8'),ctx);var P=ctx.ELPlayer;
var tl={},da=[];for(var i=0;i<90;i++){da.push('mh'+i);tl['mh'+i]={tl:{a:'câu trả lời dài '+i,b:'x'},lan:1+i%2,xong:true,tiLe:i%3?1:0}}
var s=P.nenLuu({tl:tl,da:da},4000),o=P.moLuu(JSON.parse(s)),ok=da.every(function(k){return o.tl[k].tiLe===tl[k].tiLe&&o.tl[k].xong&&o.tl[k].lan===tl[k].lan});
var ds={loai:'dung_sai',menhDe:[{id:'a'},{id:'b'}]};
console.log(JSON.stringify({dai:s.length,ok:ok,da:o.da.length,trong:!!P.conThieu({loai:'mcq_mot'},[]),so0:P.conThieu({loai:'dien_so'},'0'),thieu:P.conThieu(ds,{a:false}),du:P.conThieu(ds,{a:false,b:true})}));"""
    o2 = json.loads(subprocess.run(["node", "-e", js2, os.path.join(os.path.dirname(os.path.abspath(__file__)), "elearning_runtime", "player.js")], capture_output=True, text=True, check=True).stdout)
    kiem(o2["dai"] <= 4000 and o2["ok"] and o2["da"] == 90, f"bài 90 màn: dữ liệu lưu LMS còn {o2['dai']} kí tự, giữ đủ lượt và điểm từng câu")
    kiem(o2["trong"] and o2["so0"] == "" and "1 ý" in o2["thieu"] and o2["du"] == "", "chưa trả lời đủ thì nhắc, không trừ lượt; đáp số 0 vẫn được nhận")


def t_lab():
    print("13. Phòng thí nghiệm ảo (el_lab)")
    kiem(el_lab.kiem_lab(el_lab.MAU_NEM_NGANG) == [], "mẫu Ném ngang hợp lệ trên toàn miền tham số")
    sai = json.loads(json.dumps(el_lab.MAU_NEM_NGANG))
    sai["vat"][0]["tKetThuc"] = "sqrt((h-30)/g)"          # âm khi h < 30
    kiem(any("thời gian kết thúc" in x for x in el_lab.kiem_lab(sai)), "bắt biểu thức chỉ đúng ở một phần miền tham số")
    sai2 = json.loads(json.dumps(el_lab.MAU_NEM_NGANG)); sai2["doDac"][1]["bieuThuc"] = "v0*k"
    kiem(any("chưa khai báo" in x for x in el_lab.kiem_lab(sai2)), "bắt kí hiệu chưa khai báo")
    sai3 = json.loads(json.dumps(el_lab.MAU_NEM_NGANG)); sai3["nhiemVu"]["duDoan"]["luaChon"][0]["dung"] = True
    kiem(any("đúng 1" in x for x in el_lab.kiem_lab(sai3)), "dự đoán phải đúng 1 lựa chọn đúng")
    tt = el_storyboard._chuan_tuong_tac(el_lab.MAU_NEM_NGANG, "mh9")
    kiem(el_storyboard.kiem_tuong_tac(tt) == [] and not tt["tinhDiem"] and el_storyboard.cham(tt, None) == (True, 1.0),
         "storyboard nhận tương tác phong_thi_nghiem (không tính điểm)")
    lan = {"n": 0}

    def viet(ds, ten, gop_y=""):
        lan["n"] += 1
        tt2 = json.loads(json.dumps(el_lab.MAU_NEM_NGANG))
        if lan["n"] == 1:
            tt2["vat"][0]["x"] = "v0*t+("
        return {"sauMan": "mh3", "ten": "TN", "tuongTac": tt2}
    phien = el_chung.PhienEL(el_chung.KhoTep(tempfile.mkdtemp()), "", {})
    kq = el_lab.tao_lab([{"manHinh": "mh3", "tieuDe": "x"}], {"tenBai": "Ném ngang"}, phien, cong_cu={"viet": viet})
    kiem(kq["ok"] and lan["n"] == 2 and kq["sauMan"] == "mh3", "AI viết sai biểu thức → nhận lỗi, sửa lần 2")
    kq = el_lab.tao_lab([], {"mau": "nem_ngang", "sauMan": "mh2"}, phien)
    kiem(kq["ok"] and kq["man"]["tuongTac"]["loai"] == "phong_thi_nghiem", "dùng mẫu Ném ngang không cần AI")


def main():
    b, pt = t_phan_tich()
    _, _, ga = t_nang_cap(b, pt)
    t_bieu_thuc()
    sb = t_storyboard()
    kd = t_kiem_dinh(sb, ga)
    t_xuat_ban(sb, kd)
    t_dau_cuoi()
    t_ai_thuan()
    t_hoc_lieu()
    t_sua_29_12()
    t_cong_tac()
    t_giong_doc()
    t_video()
    t_cau_hoi()
    t_lab()
    print()
    if LOI:
        print(f"✘ {len(LOI)} ca SAI:")
        for x in LOI:
            print("   -", x)
        sys.exit(1)
    print("✔ Tất cả ca kiểm thử E-learning đều đạt.")


if __name__ == "__main__":
    main()
