"""el_nang_cap.py – NÂNG CẤP GIÁO ÁN: phân tích + đề xuất thay đổi có kiểm soát (xưởng)

Luồng:
  1. bao_cao_tong_quan(): gửi AI dàn ý + thống kê + cảnh báo -> điểm mạnh, điểm thiếu,
     nhận xét theo 8 hạng mục (mục tiêu, kiến thức, cấu trúc, hoạt động, phân hoá,
     đánh giá, học liệu, ngôn ngữ).
  2. chia_doan(): chia khối theo mục, mỗi phần <= ~7000 kí tự.
  3. Mỗi phần: AI trả danh sách thay đổi (sua | them | xoa | nhan_xet) gắn ID khối.
  4. kiem_thay_doi(): hàm thuần kiểm và CHUẨN HOÁ từng thay đổi:
       - loại phải hợp chế độ (ra_soat chỉ nhận xét);
       - vị trí phải tồn tại; khối có công thức/hình bị khoá -> chuyển thành nhận xét;
       - 'goc' luôn lấy từ tài liệu, không tin AI;
       - đề xuất có con số không có trong giáo án gốc -> canXacMinh + cảnh báo can_xac_minh
         (nguyên tắc: không tự bịa số liệu, dữ kiện).
  5. Ghi de_xuat.json: báo cáo + danh sách thay đổi (trạng thái 'cho' – chờ giáo viên duyệt).

Gemini chỉ trả DỮ LIỆU; code ghép, kiểm và đánh mã.
[18/12/2026] Tạo mới.
"""
import json
import re

from el_ai import goi_ai_json
from el_chung import PHIEN_BAN_SCHEMA, HetHanMuc
from el_doc_docx import tra_khoi

HANG_MUC = {
    "muc_tieu": "Mục tiêu/yêu cầu cần đạt", "kien_thuc": "Kiến thức",
    "cau_truc": "Cấu trúc bài học", "hoat_dong": "Hoạt động học", "phan_hoa": "Phân hoá",
    "danh_gia": "Đánh giá", "hoc_lieu": "Học liệu", "ngon_ngu": "Ngôn ngữ/trình bày",
}
LOAI_CANH_BAO = ("trinh_bay", "thieu_thong_tin", "can_xac_minh", "de_xuat_su_pham")
LOAI_THEO_CHE_DO = {
    "ra_soat": {"nhan_xet"},
    "co_kiem_soat": {"sua", "them", "nhan_xet", "xoa"},
    "chuyen_sau": {"sua", "them", "nhan_xet", "xoa"},
}
MUC_DO = ("thap", "vua", "cao")
CHUOI_XAC_MINH = "Cần giáo viên xác minh"

HE_THONG = (
    "Bạn là chuyên gia sư phạm và chuyên môn, rà soát kế hoạch bài dạy theo Chương trình GDPT 2018 "
    "(Công văn 5512). Nguyên tắc BẮT BUỘC: giữ ý đồ sư phạm và nội dung cốt lõi của giáo viên; "
    "KHÔNG bịa dữ kiện, số liệu, thí nghiệm, nguồn trích dẫn hoặc đáp án; điều gì thiếu căn cứ "
    f"phải ghi '{CHUOI_XAC_MINH}'. Chỉ trả JSON đúng khuôn được yêu cầu, tiếng Việt có dấu."
)

MO_TA_CHE_DO = {
    "ra_soat": "CHẾ ĐỘ RÀ SOÁT: chỉ nhận xét và đề xuất (loai = nhan_xet), KHÔNG sửa văn bản.",
    "co_kiem_soat": ("CHẾ ĐỘ NÂNG CẤP CÓ KIỂM SOÁT: sửa/thêm vừa phải những chỗ thật cần; mỗi thay đổi "
                     "có lí do. Hạn chế xoá. Không tái cấu trúc toàn bài."),
    "chuyen_sau": ("CHẾ ĐỘ NÂNG CẤP CHUYÊN SÂU: được đề xuất tái cấu trúc hoạt động, bổ sung phân hoá, "
                   "đánh giá (tiêu chí, hướng dẫn chấm), học liệu (ảnh, thí nghiệm, mô phỏng, video)."),
}


def khoi_sang_chu(k):
    nhan = [k["id"]]
    if k.get("capDo"):
        nhan.append(f"H{k['capDo']}")
    if k.get("khoa"):
        nhan.append("KHOÁ")
    if k["kieu"] == "bang":
        dong = [f"[{k['id']}|BẢNG]"]
        for h in k["hang"]:
            for o in h:
                dong.append(f"  [{o['id']}{'|KHOÁ' if o.get('khoa') else ''}] {o['vb']}")
        return "\n".join(dong)
    return f"[{'|'.join(nhan)}] {k['vb']}"


def chia_doan(phan_tich, toi_da=7000):
    tra = {k["id"]: k for k in phan_tich["khoi"]}
    doan, hien, dai = [], [], 0
    for m in phan_tich["muc"]:
        chu = [khoi_sang_chu(tra[i]) for i in m["khoi"] if i in tra and (tra[i].get("vb") or tra[i]["kieu"] == "bang")]
        do_dai = sum(len(c) for c in chu)
        if hien and dai + do_dai > toi_da:
            doan.append(hien)
            hien, dai = [], 0
        hien += chu
        dai += do_dai
    if hien:
        doan.append(hien)
    # mục quá dài: cắt tiếp theo dòng
    kq = []
    for d in doan:
        phan, dai = [], 0
        for c in d:
            if phan and dai + len(c) > toi_da * 1.4:
                kq.append(phan)
                phan, dai = [], 0
            phan.append(c)
            dai += len(c)
        if phan:
            kq.append(phan)
    return kq


def dan_y(phan_tich):
    dong = []
    for m in phan_tich["muc"]:
        dong.append(f"{'  ' * max(0, m['capDo'] - 1)}- [{m['vaiTro']}] {m['tieuDe']} ({len(m['khoi'])} khối)")
    return "\n".join(dong)


# ---------------------------------------------------------------- lời nhắc
def loi_nhac_tong_quan(phan_tich, che_do):
    tt = phan_tich["thongTin"]
    cb = "\n".join(f"- {c['noiDung']}" for c in phan_tich["canhBao"][:30]) or "(không)"
    return f"""Giáo án: môn {tt.get('mon') or '?'}, lớp {tt.get('lop') or '?'}, bài "{tt.get('tenBai') or '?'}", thời lượng {tt.get('thoiLuong') or '?'}.
{MO_TA_CHE_DO[che_do]}

DÀN Ý:
{dan_y(phan_tich)}

THỐNG KÊ: {json.dumps(phan_tich['thongKe'], ensure_ascii=False)}
CẢNH BÁO TỰ ĐỘNG:
{cb}

Hãy đánh giá tổng quát. Trả JSON:
{{"tongQuan": "2-4 câu", "diemManh": ["..."], "diemThieu": ["..."],
 "theoHangMuc": {{{', '.join(f'"{k}": "nhận xét ngắn"' for k in HANG_MUC)}}}}}"""


def loi_nhac_chi_tiet(phan_tich, che_do, phan, so, tong):
    tt = phan_tich["thongTin"]
    loai = sorted(LOAI_THEO_CHE_DO[che_do])
    return f"""Giáo án môn {tt.get('mon') or '?'}, lớp {tt.get('lop') or '?'}, bài "{tt.get('tenBai') or '?'}".
{MO_TA_CHE_DO[che_do]}
Đây là phần {so}/{tong}. Mỗi dòng có mã khối trong [..]; H1-H3 là tiêu đề; KHOÁ = khối có công thức/hình:
KHÔNG được 'sua'/'xoa' khối KHOÁ, chỉ 'nhan_xet'. Với bảng, 'sua' phải nhắm vào mã ô (tX.rY.cZ).

NỘI DUNG:
{chr(10).join(phan)}

Đề xuất thay đổi. Quy tắc:
- loai thuộc {loai}. 'sua': viTri = mã khối cần sửa, deXuat = TOÀN BỘ văn bản mới của khối.
  'them': viTri = mã khối mà nội dung mới đặt NGAY SAU, deXuat = văn bản mới (nhiều đoạn ngăn bằng \\n),
  kieuMoi = "doan" hoặc "tieu_de". 'xoa': viTri = khối bỏ đi. 'nhan_xet': chỉ góp ý.
- hangMuc thuộc {list(HANG_MUC)}; mucDo thuộc {list(MUC_DO)}; canhBao thuộc {list(LOAI_CANH_BAO)}.
- Mọi số liệu/dữ kiện mới phải có canCu (nguồn: SGK, chương trình...) hoặc canXacMinh = true.
- Không đề xuất thay đổi chỉ để thay từ đồng nghĩa. Tối đa 15 thay đổi giá trị nhất.
Trả JSON: {{"thayDoi": [{{"loai": "...", "viTri": "p12", "deXuat": "...", "kieuMoi": "doan",
 "lyDo": "...", "hangMuc": "...", "mucDo": "...", "canCu": "", "canhBao": "...", "canXacMinh": false}}]}}"""


# ---------------------------------------------------------------- kiểm (thuần)
def _so_trong(vb):
    return set(re.findall(r"\d+(?:[.,]\d+)?", vb or ""))


def kiem_thay_doi(ds_tho, phan_tich, che_do, bat_dau=1):
    """Trả (danh_sách_hợp_lệ, danh_sách_ghi_chú_loại_bỏ). Hàm thuần."""
    tra = tra_khoi(phan_tich)
    so_goc = _so_trong("\n".join(k.get("vb", "") for k in phan_tich["khoi"]))
    hop_le, bo, da_sua = [], [], set()
    so = bat_dau
    cho_phep = LOAI_THEO_CHE_DO[che_do]
    for td in ds_tho or []:
        if not isinstance(td, dict):
            bo.append("Phần tử không phải đối tượng.")
            continue
        loai = str(td.get("loai") or "").strip()
        vi_tri = str(td.get("viTri") or "").strip()
        de_xuat = str(td.get("deXuat") or "").strip()
        ghi_chu = []
        if loai not in ("sua", "them", "xoa", "nhan_xet"):
            bo.append(f"Loại lạ '{loai}' ở {vi_tri}.")
            continue
        if vi_tri not in tra:
            bo.append(f"Vị trí không tồn tại '{vi_tri}'.")
            continue
        k = tra[vi_tri]
        if loai not in cho_phep:
            ghi_chu.append(f"Chế độ {che_do} không cho phép '{loai}' – chuyển thành nhận xét.")
            loai = "nhan_xet"
        if loai in ("sua", "xoa") and k.get("khoa"):
            ghi_chu.append("Khối có công thức/hình – giáo viên sửa tay theo gợi ý.")
            loai = "nhan_xet"
        if loai == "sua" and k["kieu"] == "bang":
            ghi_chu.append("Sửa bảng phải theo từng ô – chuyển thành nhận xét.")
            loai = "nhan_xet"
        if loai == "them" and k["kieu"] == "o":
            ghi_chu.append("Không chèn đoạn mới vào giữa bảng – chuyển thành nhận xét.")
            loai = "nhan_xet"
        if loai in ("sua", "them") and not de_xuat:
            bo.append(f"'{loai}' ở {vi_tri} thiếu nội dung đề xuất.")
            continue
        goc = k.get("vb", "")
        if loai == "sua":
            if re.sub(r"\s+", " ", de_xuat) == re.sub(r"\s+", " ", goc):
                bo.append(f"Sửa {vi_tri} không đổi gì.")
                continue
            if vi_tri in da_sua:
                bo.append(f"Trùng thay đổi 'sua' ở {vi_tri} – giữ đề xuất đầu.")
                continue
            da_sua.add(vi_tri)
        hang_muc = td.get("hangMuc") if td.get("hangMuc") in HANG_MUC else "ngon_ngu"
        muc_do = td.get("mucDo") if td.get("mucDo") in MUC_DO else "vua"
        canh_bao = td.get("canhBao") if td.get("canhBao") in LOAI_CANH_BAO else (
            "de_xuat_su_pham" if loai != "nhan_xet" else "trinh_bay")
        can_cu = str(td.get("canCu") or "").strip()
        xac_minh = bool(td.get("canXacMinh")) or CHUOI_XAC_MINH.lower() in de_xuat.lower()
        so_moi = _so_trong(de_xuat) - so_goc - {str(i) for i in range(0, 11)}
        if loai in ("sua", "them") and so_moi and not can_cu:
            xac_minh = True
            ghi_chu.append(f"Có số liệu mới ({', '.join(sorted(so_moi)[:5])}) chưa có căn cứ.")
        if xac_minh:
            canh_bao = "can_xac_minh"
        hop_le.append({
            "id": f"c{so}", "loai": loai, "viTri": vi_tri, "goc": goc if loai != "them" else "",
            "deXuat": de_xuat if loai != "xoa" else "",
            "kieuMoi": "tieu_de" if td.get("kieuMoi") == "tieu_de" else "doan",
            "lyDo": str(td.get("lyDo") or "").strip(), "hangMuc": hang_muc, "mucDo": muc_do,
            "canCu": can_cu, "canhBao": canh_bao, "canXacMinh": xac_minh,
            "ghiChu": " ".join(ghi_chu), "nguon": "ai", "trangThai": "cho",
        })
        so += 1
    return hop_le, bo


def thong_ke_thay_doi(ds):
    tk = {"tong": len(ds), "theoLoai": {}, "theoHangMuc": {}, "canXacMinh": 0}
    for td in ds:
        tk["theoLoai"][td["loai"]] = tk["theoLoai"].get(td["loai"], 0) + 1
        tk["theoHangMuc"][td["hangMuc"]] = tk["theoHangMuc"].get(td["hangMuc"], 0) + 1
        tk["canXacMinh"] += 1 if td["canXacMinh"] else 0
    return tk


# ---------------------------------------------------------------- chạy
def nang_cap(phan_tich, che_do, phien=None, dong_ho=None, tien_do=None):
    """Trả de_xuat dict. Ném HetHanMuc (kèm tiến độ dở) nếu hết hạn mức."""
    tien_do = tien_do if isinstance(tien_do, dict) else {}
    model = tien_do.get("model", "")
    if "baoCao" not in tien_do:
        if phien:
            phien.buoc("Đánh giá tổng quát", 10)
        bc, model = goi_ai_json(loi_nhac_tong_quan(phan_tich, che_do), HE_THONG, phien=phien)
        tien_do["baoCao"] = {
            "tongQuan": str(bc.get("tongQuan", "")),
            "diemManh": [str(x) for x in bc.get("diemManh", [])][:12],
            "diemThieu": [str(x) for x in bc.get("diemThieu", [])][:12],
            "theoHangMuc": {k: str((bc.get("theoHangMuc") or {}).get(k, "")) for k in HANG_MUC},
        }
        tien_do["model"] = model
    phan = chia_doan(phan_tich)
    tien_do.setdefault("xongPhan", 0)
    tien_do.setdefault("thayDoi", [])
    tien_do.setdefault("boQua", [])
    for i in range(tien_do["xongPhan"], len(phan)):
        if dong_ho and not dong_ho.con_gio(120):
            raise HetHanMuc("Sắp hết giờ chạy – lưu tiến độ, lượt sau làm tiếp.")
        if phien:
            phien.buoc(f"Rà soát phần {i + 1}/{len(phan)}", 15 + 80 * i / max(1, len(phan)))
            phien.kq["tienDo"] = tien_do
        try:
            kq, model = goi_ai_json(loi_nhac_chi_tiet(phan_tich, che_do, phan[i], i + 1, len(phan)),
                                    HE_THONG, phien=phien)
        except HetHanMuc:
            if phien:
                phien.kq["tienDo"] = tien_do
            raise
        hop_le, bo = kiem_thay_doi(kq.get("thayDoi"), phan_tich, che_do, len(tien_do["thayDoi"]) + 1)
        tien_do["thayDoi"] += hop_le
        tien_do["boQua"] += bo
        tien_do["xongPhan"] = i + 1
        tien_do["model"] = model
    return {
        "phienBanSchema": PHIEN_BAN_SCHEMA, "maDuAn": phan_tich.get("maDuAn"),
        "md5Goc": phan_tich.get("md5Goc"), "cheDo": che_do, "model": tien_do.get("model", model),
        "baoCao": tien_do["baoCao"], "thayDoi": tien_do["thayDoi"],
        "boQua": tien_do["boQua"][:100], "canhBaoPhanTich": phan_tich.get("canhBao", []),
        "thongKe": thong_ke_thay_doi(tien_do["thayDoi"]),
    }
