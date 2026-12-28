"""
kiem_thu_hop_dong_kho_chung.py – "hợp đồng" giữa xưởng và trang Kho chung Vật lí (Apps Script), không cần mạng.   [28/12/2026]
Trang Kho chung đọc trực tiếp các tệp công khai của xưởng trên GitHub Pages và gửi lệnh cau_mau.yml kèm tham số.
Bộ này kiểm các tệp / trường / tham số đó còn đúng tên, để khi sửa xưởng không vô tình làm hỏng Kho chung.
Danh sách đường dẫn lấy thẳng từ bản sao kiem_thu_web/kho_chung/GiaoDien.html (chuỗi XUONG + '...').
In "TẤT CẢ ĐẠT", thoát 1 nếu có ca hỏng.
"""
import json
import os
import re
import sys

import yaml

GOC = os.path.dirname(os.path.abspath(__file__))
loi = []


def kiem(ten, dk, them=""):
    print(("  ✅ " if dk else "  ❌ ") + ten + ((" – " + str(them)) if (them and not dk) else ""))
    if not dk:
        loi.append(ten)


def doc(*p):
    return open(os.path.join(GOC, *p), encoding="utf-8").read()


def main():
    html = doc("kiem_thu_web", "kho_chung", "GiaoDien.html")
    # 1. mọi tệp xưởng mà trang Kho chung đọc phải có trong repo
    duong = set(re.findall(r"docXuong\('([^']+)'", html)) | set(re.findall(r"XUONG \+ '([^'?]+)", html))
    duong |= {u.split("vatli-xuong/")[1] + f for u in re.findall(r"https://letoai01-max\.github\.io/vatli-xuong/[^'\"]*", html)
              for f in (["kc3d.js", "kho-chung-3d.glb"] if u.endswith("kho-chung-3d/") else [""]) if u.split("vatli-xuong/")[1]}
    duong = {d.split("?")[0] for d in duong if d and not d.endswith("/")}
    kiem("trang Kho chung có tham chiếu tệp xưởng để kiểm", len(duong) >= 4, sorted(duong))
    for d in sorted(duong):
        kiem("có tệp xưởng mà Kho chung dùng: " + d, os.path.isfile(os.path.join(GOC, d)))

    # 2. thư viện hình kính KC3D: đủ API, đủ 8 mô hình mà Kho chung gọi theo mã
    kc = doc("ui-assets", "kho-chung-3d", "kc3d.js")
    for ham in ("cauHinh", "san", "tao", "gan", "moiTruong", "MAU_TT"):
        kiem("KC3D có " + ham, re.search(r"\b" + ham + r"\b", kc) is not None)
    ma_dung = set(re.findall(r"'(loi-ai|agent|may-chu|kho-du-lieu|dieu-phoi|kiem-dinh|phan-tich|ket-noi)'", html))
    ma_co = set(re.findall(r"'([a-z-]+)'", kc[kc.index("const MA = ["):kc.index("];", kc.index("const MA = ["))]))
    kiem("mọi mô hình Kho chung dùng đều có trong KC3D.MA", ma_dung and ma_dung <= ma_co, ma_dung - ma_co)
    kiem("KC3D giữ trạng thái chạy chỉ cho running/sync", "CHAY_CLIP = { running: 1, sync: 1 }" in kc)

    # 3. biểu tượng ảnh xoay kho-3d.js: mọi ảnh được gọi tên đều có (tĩnh + bản -quay nếu có quay)
    k3 = doc("ui-assets", "kho-chung-3d", "kho-3d.js")
    ten_anh = set(re.findall(r":\s*'([a-z]+)'", k3[k3.index("var TAB"):k3.index("var CO_QUAY")]))
    quay = set(re.findall(r"(\w+): 1", k3[k3.index("var CO_QUAY"):k3.index("};", k3.index("var CO_QUAY"))]))
    for t in sorted(ten_anh | {"logo", "lammoi", "khoadong", "khoamo"}):
        kiem("có ảnh " + t + ".webp", os.path.isfile(os.path.join(GOC, "ui-assets", "kho-chung-3d", t + ".webp")))
    for t in sorted(quay):
        kiem("có ảnh xoay " + t + "-quay.webp", os.path.isfile(os.path.join(GOC, "ui-assets", "kho-chung-3d", t + "-quay.webp")))
    for nhan in ("kho câu hỏi", "kiểm trùng", "độ phủ", "các agent", "hạn mức", "nhật ký"):
        kiem("kho-3d.js nhận nhãn điều hướng '%s'" % nhan, "'%s'" % nhan in k3)

    # 4. JSON công khai: đúng trường mà trang đọc
    tt = json.loads(doc("chi_muc_ngu_nghia", "tuong_tu.json"))
    kiem("tuong_tu.json: cap_nhat/model/nguong/tien_do/cau", all(k in tt for k in ("cap_nhat", "model", "nguong", "tien_do", "cau")))
    kiem("tuong_tu.json: tien_do có tong, da_nhung", {"tong", "da_nhung"} <= set(tt["tien_do"]))
    mau = [x for v in list(tt["cau"].values())[:200] for x in v]
    kiem("tuong_tu.json: mỗi câu gần nghĩa có ma, giong (số), tt, trich", mau and all(isinstance(x.get("giong"), (int, float)) and {"ma", "tt", "trich"} <= set(x) for x in mau))
    nn = doc("chi_muc_ngu_nghia.py")
    kiem("chi_muc_ngu_nghia.py vẫn ghi đủ trường tuong_tu.json", all('"%s"' % k in nn for k in ("cap_nhat", "model", "nguong", "tien_do", "cau", "giong", "trich")))
    kiem("chi_muc_ngu_nghia.py vẫn ghi tab ChiMucNguNghia (Kho chung đọc để gộp câu trùng nghĩa)", '"ChiMucNguNghia"' in nn and "Mã câu | Giống ý nhất | Giống ý (%)" in nn)
    cf = json.loads(doc("cf_su_dung.json"))
    kiem("cf_su_dung.json: da_dung, tran_xuong, goi_mien_phi, hom_nay, cap_nhat", all(k in cf for k in ("da_dung", "tran_xuong", "goi_mien_phi", "hom_nay", "cap_nhat")))

    # 5. cau_mau.yml nhận đúng tham số Kho chung gửi (wdkBuCauThieu)
    y = yaml.safe_load(doc(".github", "workflows", "cau_mau.yml"))
    vao = (y.get(True) or y.get("on"))["workflow_dispatch"]["inputs"]
    kiem("cau_mau.yml có tham số che_do, nguon, so_bien_the, ma_bai, muc", {"che_do", "nguon", "so_bien_the", "ma_bai", "muc"} <= set(vao))
    kiem("cau_mau.yml: mặc định chế độ THỬ (không ghi kho)", vao["che_do"].get("default") == "thu")
    kiem("cau_mau.yml chuyển ma_bai/muc vào CAU_MAU_BAI/CAU_MAU_MUC", "CAU_MAU_BAI: ${{ inputs.ma_bai" in doc(".github", "workflows", "cau_mau.yml") and "CAU_MAU_MUC: ${{ inputs.muc" in doc(".github", "workflows", "cau_mau.yml"))
    kiem("cau_mau.yml cùng nhóm concurrency ngan_hang (Kho chung kiểm việc chờ của nhóm này)", y.get("concurrency", {}).get("group") == "ngan_hang")

    # 6. cổng Worker: đường, tiêu đề chữ kí và model mà Meta (MetaCloudflare.gs) dùng
    w = doc("Cloudflare_Worker", "worker.js")
    kiem("Worker có /suc-khoe và /v1/run", "'/suc-khoe'" in w and "'/v1/run'" in w)
    kiem("Worker kí HMAC qua x-thoi-gian / x-chu-ky trên 'thời_gian.thân'", "x-thoi-gian" in w and "x-chu-ky" in w and "ts + '.' + than" in w)
    kiem("Worker cho phép bge-reranker-base (Sắp theo ý) và bge-m3", "@cf/baai/bge-reranker-base" in w and "@cf/baai/bge-m3" in w)
    kiem("có workflow triển khai Worker", os.path.isfile(os.path.join(GOC, ".github", "workflows", "trien_khai_worker.yml")))

    # 7. Kho chung không mang bí mật
    kiem("bản sao GiaoDien.html không chứa chuỗi giống khoá", not re.search(r"ghp_[A-Za-z0-9]{10}|github_pat_|Bearer\s+[A-Za-z0-9]{8}|sk-[A-Za-z0-9]{20}", html))


if __name__ == "__main__":
    print("Hợp đồng xưởng ↔ trang Kho chung")
    main()
    print("TẤT CẢ ĐẠT" if not loi else "CÓ %d CA HỎNG" % len(loi))
    sys.exit(1 if loi else 0)
