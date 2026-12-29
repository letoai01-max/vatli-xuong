"""
kiem_thu_video_v4.py – KIỂM THỬ QA KĨ THUẬT VIDEO (kiem_dinh_video.py) VÀ PHẦN V4 CỦA render.py (chạy được không cần khoá, không cần mạng)

[20/12/2026] Tạo mới.
  1. Hàm thuần: đọc log blackdetect / silencedetect / ebur128 / ffprobe, phân tích .srt, luật đánh giá.
  2. render.py: muc_am_luong (công tắc chuẩn hoá âm lượng), so_quyen_tai_san (ảnh AI chỉ vào sổ khi thật sự dùng).
  3. Nếu máy có ffmpeg: dựng một tệp hỏng cố ý (đoạn đen 2,5 giây, không có tiếng, phụ đề chồng nhau) và một tệp tốt,
     chạy kiem_dinh_video.main thật và kiểm qa.json. Không có ffmpeg thì bỏ qua phần 3 (in cảnh báo, không đỏ).
  4. [29/12/2026] V4.1: đồ thị theo biểu thức, chuẩn hoá mô phỏng (từ chối biến lạ, thiếu dấu nhân), dựng mô phỏng và đồ thị vẽ dần
     thành MP4 đúng độ dài (cần ffmpeg), quỹ đạo khớp phương trình.
  5. [29/12/2026] V4.2: tải tài sản từng phần (máy chủ giả cục bộ, không ra mạng), cảnh ảnh/clip của thầy, intro/outro + logo + nhạc nền
     (độ dài, phụ đề dời), bìa 3D, mô tả có mốc chương, .vtt, bản dọc 9:16, QA bỏ qua khoảng lặng trong intro/outro.
  7. [29/12/2026] V4.4: chuyển cảnh mềm giữ độ dài và tiếng, lấy kịch bản thử lại khi web app lỗi 5xx (máy chủ giả cục bộ).
  6. [29/12/2026] V4.3: tốc độ đọc, thanh tiến trình chạy theo thời gian (đo điểm ảnh), cảnh câu hỏi củng cố không lộ đáp án.
Sai kì vọng → thoát mã 1 để workflow kiem_thu báo đỏ.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

import kiem_dinh_video as K

SAI = []


def ca(ten, dieu_kien, chi_tiet=""):
    print(("✔ " if dieu_kien else "✘ ") + ten + ("" if dieu_kien else " → " + str(chi_tiet)[:300]), flush=True)
    if not dieu_kien:
        SAI.append(ten)


def co(loi, lop, loai, muc=None):
    return any(x["lop"] == lop and x["loai"] == loai and (muc is None or x["muc"] == muc) for x in loi)


def thu_ham_thuan():
    log_den = "[blackdetect @ 0x1] black_start:2 black_end:4.5 black_duration:2.5\n[blackdetect @ 0x1] black_start:10 black_end:10.6 black_duration:0.6"
    ca("đọc blackdetect", K.doc_blackdetect(log_den) == [(2.0, 4.5, 2.5), (10.0, 10.6, 0.6)], K.doc_blackdetect(log_den))
    log_lang = "[silencedetect @ 0x2] silence_start: 5.2\n[silencedetect @ 0x2] silence_end: 8.4 | silence_duration: 3.2\n[silencedetect @ 0x2] silence_start: 20.1"
    ca("đọc silencedetect (kể cả lặng tới cuối tệp)", K.doc_silencedetect(log_lang) == [(5.2, 3.2), (20.1, None)], K.doc_silencedetect(log_lang))
    log_eb = "[Parsed_ebur128_0 @ 0x3] Summary:\n\n  Integrated loudness:\n    I:         -16.3 LUFS\n    Threshold: -26.5 LUFS\n\n  True peak:\n    Peak:       -1.2 dBFS"
    ca("đọc ebur128", K.doc_ebur128(log_eb) == {"lufs": -16.3, "dinh": -1.2}, K.doc_ebur128(log_eb))
    ca("ebur128 im lặng hoàn toàn (-inf)", K.doc_ebur128("Summary:\n I: -inf LUFS\n True peak:\n Peak: -inf dBFS") == {"lufs": None, "dinh": None})
    pr = K.doc_ffprobe({"streams": [{"codec_type": "video", "codec_name": "h264", "width": 1280, "height": 720, "avg_frame_rate": "25/1", "pix_fmt": "yuv420p"}],
                        "format": {"duration": "41.2"}})
    ca("đọc ffprobe: thiếu luồng tiếng", pr["tieng"] is None and pr["hinh"]["fps"] == 25.0 and pr["doDai"] == 41.2, pr)
    srt = "1\n00:00:00,000 --> 00:00:02,500\nXin chào\n\n2\n00:00:02,000 --> 00:00:04,000\nChồng câu trước\n\n3\n00:00:05,000 --> 00:00:04,000\nNgược"
    cau, ltt = K.phan_tich_srt(srt)
    ca("phân tích .srt", len(cau) == 3 and not ltt and cau[1]["vao"] == 2.0, (cau, ltt))
    loi, da_do = K.danh_gia({"probe": pr, "giaiMaLoi": "", "den": [(2, 4.5, 2.5)], "lang": [(5.2, 3.2)], "amLuong": {"lufs": -24.0, "dinh": -0.1},
                             "srt": srt, "timeline": {"tongGiay": 38.0, "canh": [{"so": 4, "loaiYeuCau": "anh_ai", "loaiThucTe": "tieu_de", "ghiChu": "thay"}]},
                             "lufsDich": -16})
    ca("thiếu tiếng → nghiêm trọng", co(loi, "am_thanh", "thieu_tieng", "nghiem_trong"))
    ca("đen 2,5 giây → nghiêm trọng", co(loi, "ki_thuat", "khung_den", "nghiem_trong"))
    ca("lặng 3,2 giây → vừa", co(loi, "am_thanh", "lang_dai", "vua"))
    ca("lệch LUFS mục tiêu → vừa", co(loi, "am_thanh", "do_lon", "vua"))
    ca("đỉnh -0,1 dBTP → vừa", co(loi, "am_thanh", "dinh", "vua"))
    ca("phụ đề chồng nhau và ngược giờ", co(loi, "phu_de", "chong_nhau") and co(loi, "phu_de", "moc_gio"))
    ca("độ dài lệch timeline → vừa", co(loi, "ki_thuat", "lech_do_dai", "vua"))
    ca("ảnh AI bị thay → nhẹ (lớp hình)", co(loi, "hinh", "thay_the", "nhe"))
    ca("daDo đủ 4 lớp", da_do == ["am_thanh", "hinh", "ki_thuat", "phu_de"], da_do)
    loi2, _ = K.danh_gia({"probe": dict(pr, tieng={"codec": "aac"}), "giaiMaLoi": "", "den": [], "lang": [], "amLuong": {"lufs": -16.2, "dinh": -2},
                          "srt": "1\n00:00:00,000 --> 00:00:02,000\nỔn\n", "lufsDich": -16})
    ca("tệp tốt: không lỗi", loi2 == [], loi2)
    loi3, _ = K.danh_gia({"probe": dict(pr, tieng={"codec": "aac"}), "srt": None})
    ca("thiếu phụ đề → nghiêm trọng", co(loi3, "phu_de", "thieu_phu_de", "nghiem_trong"))
    loi4, dd4 = K.danh_gia({})
    ca("không đo được gì → không bịa lỗi, không bịa lớp", loi4 == [] and dd4 == [], (loi4, dd4))


def thu_render():
    try:
        import render as R
    except ImportError as e:   # máy không có edge_tts / matplotlib: bỏ qua phần này
        print("⚠️ Bỏ qua thử render.py: %s" % e, flush=True)
        return
    ca("âm lượng: không có hoSo → None (giữ như bản cũ)", R.muc_am_luong({}) is None)
    ca("âm lượng: -16 → -16.0", R.muc_am_luong({"hoSo": {"amLuongLUFS": "-16"}}) == -16.0)
    ca("âm lượng: rỗng hoặc vô lí → None", R.muc_am_luong({"hoSo": {"amLuongLUFS": ""}}) is None and R.muc_am_luong({"hoSo": {"amLuongLUFS": "5"}}) is None)
    ds = R.so_quyen_tai_san({}, "vi-VN-HoaiMyNeural", {4: {"loai_thuc_te": "tieu_de"}})
    ca("sổ quyền: ảnh AI bị thay thì không ghi ảnh AI", all(x["loai"] != "ảnh AI" for x in ds) and any(x["trangThai"] == "CHUA_RO_CONG_KHAI" for x in ds), ds)
    ds2 = R.so_quyen_tai_san({}, "vi-VN-HoaiMyNeural", {4: {"loai_thuc_te": "anh_ai"}})
    ca("sổ quyền: có ảnh AI thật thì ghi", any(x["loai"] == "ảnh AI" for x in ds2), ds2)


def thu_ffmpeg_that():
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        print("⚠️ Không có ffmpeg: bỏ qua thử trên tệp thật.", flush=True)
        return
    tm = tempfile.mkdtemp()
    out = os.path.join(tm, "out")
    os.makedirs(out)
    try:
        # Tệp hỏng: 2,5 giây đen + 3 giây hình, không có tiếng; phụ đề chồng nhau.
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=black:s=1280x720:r=25:d=2.5", "-f", "lavfi", "-i",
                        "testsrc=s=1280x720:r=25:d=3", "-filter_complex", "[0:v][1:v]concat=n=2:v=1[v]", "-map", "[v]", "-c:v", "libx264",
                        "-pix_fmt", "yuv420p", os.path.join(out, "HONG.mp4")], check=True)
        open(os.path.join(out, "HONG.srt"), "w", encoding="utf-8").write("1\n00:00:00,000 --> 00:00:03,000\nA\n\n2\n00:00:02,000 --> 00:00:09,000\nB\n")
        K.main(["HONG", "--thu-muc", out])
        q = json.load(open(os.path.join(out, "qa.json"), encoding="utf-8"))
        ca("tệp thật hỏng: bắt thiếu tiếng", co(q["loi"], "am_thanh", "thieu_tieng", "nghiem_trong"), q["loi"])
        ca("tệp thật hỏng: bắt đoạn đen", co(q["loi"], "ki_thuat", "khung_den", "nghiem_trong"), q["loi"])
        ca("tệp thật hỏng: bắt phụ đề chồng và vượt độ dài", co(q["loi"], "phu_de", "chong_nhau") and co(q["loi"], "phu_de", "vuot_do_dai"), q["loi"])
        # Tệp tốt: hình + tiếng 6 giây, phụ đề đúng.
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=1280x720:r=25:d=6", "-f", "lavfi", "-i",
                        "sine=frequency=330:sample_rate=44100:duration=6", "-af", "volume=0.3,tremolo=f=4:d=0.6", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-shortest", os.path.join(out, "TOT.mp4")], check=True)
        open(os.path.join(out, "TOT.srt"), "w", encoding="utf-8").write("1\n00:00:00,000 --> 00:00:03,000\nMột\n\n2\n00:00:03,000 --> 00:00:05,900\nHai\n")
        K.main(["TOT", "--thu-muc", out])
        q = json.load(open(os.path.join(out, "qa.json"), encoding="utf-8"))
        nt = [x for x in q["loi"] if x["muc"] == "nghiem_trong"]
        ca("tệp thật tốt: không có lỗi nghiêm trọng", not nt, nt)
        ca("tệp thật tốt: đo đủ kĩ thuật, âm thanh, phụ đề", all(x in q["daDo"] for x in ("ki_thuat", "am_thanh", "phu_de")), q["daDo"])
        ca("không có mp4 → thoát êm, không ghi qa.json", K.main(["KHONGCO", "--thu-muc", out]) == 0 and not os.path.exists(os.path.join(out, "qa_KHONGCO.json")))
    finally:
        shutil.rmtree(tm, ignore_errors=True)


def thu_v41():
    """[29/12/2026] Mô phỏng theo phương trình + đồ thị theo biểu thức (render.py 4.1)."""
    try:
        import render as R
    except ImportError as e:
        print("⚠️ Bỏ qua thử V4.1: %s" % e, flush=True)
        return
    p, la_bt = R.diem_duong({"bieuThuc": "9.8*t", "bien": "t", "tu": 0, "den": 1})
    ca("đồ thị theo biểu thức: lấy mẫu đúng", la_bt and len(p) == 240 and abs(p[-1][1] - 9.8) < 1e-9 and abs(p[0][1]) < 1e-12, p[-1] if len(p) else p)
    p2, la2 = R.diem_duong({"bieuThuc": "9.8*", "diem": [[0, 0], [1, 2]]})
    ca("đồ thị: biểu thức hỏng → dùng điểm có sẵn", not la2 and len(p2) == 2, p2)
    vat = {"ten": "bi", "x": "1+3*t", "y": "8-4.9*t^2", "t_den": 1.2, "vecto": [{"dx": "3", "dy": "-9.8*t", "nhan": "v"}]}
    ca("mô phỏng: phương trình hợp lệ được chấp nhận", len(R.chuan_mo_phong({"vat": [vat]})) == 1)
    for sai, mo_ta in (("8-g*t^2/2", "biến lạ g"), ("8-4.9t^2", "thiếu dấu nhân")):
        try:
            R.chuan_mo_phong({"vat": [dict(vat, y=sai)]})
            ca("mô phỏng: từ chối " + mo_ta, False, sai)
        except ValueError:
            ca("mô phỏng: từ chối " + mo_ta, True)
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        print("⚠️ Không có ffmpeg: bỏ qua dựng mô phỏng thật.", flush=True)
        return
    tm = tempfile.mkdtemp()
    try:
        ra = os.path.join(tm, "mp.mp4")
        R.dung_mo_phong({"khung": [0, 16, 0, 9], "nen": [{"kieu": "truc", "goc": [1, 0.3], "dai": [14, 8]}], "vat": [vat], "tiLe": "1 ô = 1 m"}, 1.2, ra)
        js = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", ra], capture_output=True, text=True).stdout)
        pr = K.doc_ffprobe(js)
        ca("dựng mô phỏng: MP4 1280×720, dài ~1,2 giây", pr["hinh"] and (pr["hinh"]["rong"], pr["hinh"]["cao"]) == (1280, 720) and abs(pr["doDai"] - 1.2) < 0.15, pr)
        ra2 = os.path.join(tm, "dt.mp4")
        R.dung_do_thi_dan({"x": "t", "y": "v", "duong": [{"ten": "v", "bieuThuc": "9.8*t", "bien": "t", "tu": 0, "den": 1}]}, 1.0, 0.8, ra2)
        pr2 = K.doc_ffprobe(json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", ra2],
                                                      capture_output=True, text=True).stdout))
        ca("đồ thị vẽ dần: MP4 dài ~1 giây", pr2["hinh"] and abs(pr2["doDai"] - 1.0) < 0.15, pr2)
        try:
            R.dung_mo_phong({"vat": [dict(vat, x="1+3t")]}, 1.0, os.path.join(tm, "hong.mp4"))
            ca("dựng mô phỏng: biểu thức hỏng → ném lỗi để render lùi về hình tĩnh", False)
        except ValueError:
            ca("dựng mô phỏng: biểu thức hỏng → ném lỗi để render lùi về hình tĩnh", True)
    finally:
        shutil.rmtree(tm, ignore_errors=True)


def thu_v42():
    """[29/12/2026] Tài sản của thầy, gói đăng tải, bản dọc (render.py 4.2)."""
    try:
        import render as R
    except ImportError as e:
        print("⚠️ Bỏ qua thử V4.2: %s" % e, flush=True)
        return
    kb = {"hoSo": {"introTep": "intro.mp4", "logoTep": "", "nhacNenTep": "nhac.mp3"},
          "canh": [{"hinh": {"loai": "anh_thay", "tep": "a.jpg"}}, {"hinh": {"loai": "so_do"}}]}
    ca("can_tai: đúng tệp cảnh + intro + nhạc", R.can_tai(kb) == {("rieng", "a.jpg"), ("chung", "intro.mp4"), ("chung", "nhac.mp3")}, R.can_tai(kb))
    ca("can_tai: kịch bản 4.1 → không tải gì", R.can_tai({"canh": [{"hinh": {"loai": "so_do"}}]}) == set())
    ca("vtt: đầu WEBVTT, mốc dùng dấu chấm", R.viet_vtt([(1.5, 3.25, "Một")]).startswith("WEBVTT\n\n00:00:01.500 --> 00:00:03.250\nMột"))
    ca("srt: đánh số từ 1", R.viet_srt([(0, 1, "A"), (1, 2, "B")]).startswith("1\n00:00:00,000 --> 00:00:01,000\nA\n\n2\n"))
    kbc = {"canh": [{"so": 1, "hinh": {"tieuDe": "Mở bài"}, "loiThoai": "x"}, {"so": 2, "hinh": {}, "loiThoai": "Hai ba bốn"},
                    {"so": 3, "hinh": {"tieuDe": "Cảnh ngắn"}}, {"so": 4, "hinh": {"tieuDe": "Kết"}}]}
    tg = [{"so": 1, "vao": 3.0}, {"so": 2, "vao": 15.0}, {"so": 3, "vao": 27.0}, {"so": 4, "vao": 31.0}]
    ch = R.moc_chuong(kbc, tg, 3.0)
    ca("mốc chương: bắt đầu 0:00, mỗi chương ≥ 10 giây, intro ngắn gộp", [round(t) for t, _ in ch] == [0, 15, 27] and ch[0][1] == "Mở bài", ch)
    ca("mốc chương: dưới 3 chương → rỗng", R.moc_chuong(kbc, tg[:2], 0) == [])
    R.TAI_SAN.clear(); R.TAI_SAN[("chung", "nhac.mp3")] = {"duong": "/x", "loai": "am", "ten": "nhac.mp3"}
    th = R.chuan_bi_them({"nhacNenTep": "nhac.mp3", "nhacNenDb": "-55", "introTep": "khong_co.mp4"})
    ca("phần thêm: nhạc có, dB kẹp về -40, intro thiếu bị bỏ", set(th) == {"nhac", "nhacDb"} and th["nhacDb"] == -40.0, th)
    ca("phần thêm: hoSo rỗng → {} (dựng y như 4.1)", R.chuan_bi_them({}) == {})
    ca("sổ quyền: tệp của thầy ghi RO_THAY", all(x["trangThai"] == "RO_THAY" for x in R.quyen_phan_them(th)) and len(R.quyen_phan_them(th)) == 1)
    lang = {"probe": {"doDai": 30, "hinh": {"rong": 1280, "cao": 720, "fps": 25, "codec": "h264", "pix": "yuv420p"}, "tieng": True},
            "lang": [(0.0, 4.0)], "timeline": {"phanDau": 4.0, "tongGiay": 30}}
    ca("QA: khoảng lặng nằm trong intro không tính lỗi", not co(K.danh_gia(lang)[0], "am_thanh", "lang_dai"))
    lang["timeline"] = {"tongGiay": 30}
    ca("QA: không có intro thì vẫn bắt khoảng lặng", co(K.danh_gia(lang)[0], "am_thanh", "lang_dai"))
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        print("⚠️ Không có ffmpeg: bỏ qua dựng thật V4.2.", flush=True)
        return
    import base64, http.server, threading, urllib.parse
    tm, cu, tam_cu = tempfile.mkdtemp(), os.getcwd(), R.TAM
    try:
        os.chdir(tm); os.makedirs("out"); os.makedirs("tam"); R.TAM = os.path.join(tm, "tam")
        f = lambda *a: subprocess.run(["ffmpeg", "-v", "error", "-y"] + list(a), check=True)
        f("-f", "lavfi", "-i", "testsrc2=s=800x600:d=1", "-frames:v", "1", "anh.jpg")
        f("-f", "lavfi", "-i", "testsrc=s=640x360:r=30:d=1", "-c:v", "libx264", "-pix_fmt", "yuv420p", "clip.mp4")
        f("-f", "lavfi", "-i", "color=c=navy:s=1920x1080:r=30:d=2", "-c:v", "libx264", "-pix_fmt", "yuv420p", "intro.mp4")   # không có tiếng
        f("-f", "lavfi", "-i", "sine=f=220:d=4", "-c:a", "libmp3lame", "nhac.mp3")
        f("-f", "lavfi", "-i", "sine=f=330:d=3", "-af", "tremolo=f=3:d=0.7", "giong.mp3")
        from PIL import Image
        Image.new("RGBA", (100, 100), (255, 200, 0, 200)).save("logo.png")
        tep = {"i1": "anh.jpg", "i2": "clip.mp4", "i3": "intro.mp4", "i4": "logo.png", "i5": "nhac.mp3"}

        class May(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(self.path).query))
                if q.get("t") != "k" or q.get("a") != "taisan" or q.get("id") not in tep:
                    r = {"loi": "không được phép"}
                else:
                    b = open(tep[q["id"]], "rb").read(); n = 4096; k = int(q.get("phan", 0))
                    r = {"phan": k, "tong": -(-len(b) // n), "b64": base64.b64encode(b[k * n:(k + 1) * n]).decode()}
                d = json.dumps(r).encode(); self.send_response(200); self.end_headers(); self.wfile.write(d)

            def log_message(self, *a):
                pass
        sv = http.server.HTTPServer(("127.0.0.1", 0), May)
        threading.Thread(target=sv.serve_forever, daemon=True).start()
        ds = [{"id": "i1", "ten": "anh.jpg", "loai": "anh", "nhom": "rieng"}, {"id": "i2", "ten": "clip.mp4", "loai": "video", "nhom": "rieng"},
              {"id": "i3", "ten": "intro.mp4", "loai": "video", "nhom": "chung"}, {"id": "i4", "ten": "logo.png", "loai": "anh", "nhom": "chung"},
              {"id": "i5", "ten": "nhac.mp3", "loai": "am", "nhom": "chung"}, {"id": "i9", "ten": "la.jpg", "loai": "anh", "nhom": "rieng"}]
        R.TAI_SAN.clear()
        R.tai_tai_san("http://127.0.0.1:%d/" % sv.server_port, "k", "M1", ds,
                      {("rieng", "anh.jpg"), ("rieng", "clip.mp4"), ("chung", "intro.mp4"), ("chung", "logo.png"), ("chung", "nhac.mp3"), ("rieng", "la.jpg")})
        sv.shutdown()
        ok = R.TAI_SAN.get(("chung", "nhac.mp3"))
        ca("tải tài sản nhiều phần: đủ 5 tệp, byte khớp, tệp bị từ chối thì bỏ",
           len(R.TAI_SAN) == 5 and ok and open(ok["duong"], "rb").read() == open("nhac.mp3", "rb").read(), list(R.TAI_SAN))
        R.NHAT_KY_CANH.clear()
        for loai, ten in (("anh_thay", "anh.jpg"), ("video_thay", "clip.mp4")):
            thu = os.path.join(R.TAM, loai); os.makedirs(thu)
            clip = os.path.join(thu, "c.mp4")
            R.dung_canh_tai_san({"tep": ten, "tieuDe": "Thử"}, loai, thu, "giong.mp3", 3.0, 3.5, clip, 7 if loai == "anh_thay" else 8)
            pr = K.doc_ffprobe(json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", clip], capture_output=True, text=True).stdout))
            ca("cảnh %s: 1280×720, có tiếng, dài ~3,5 giây (clip 1 giây được lặp)" % loai,
               pr["hinh"] and (pr["hinh"]["rong"], pr["hinh"]["cao"]) == (1280, 720) and pr["tieng"] and abs(pr["doDai"] - 3.5) < 0.2, pr)
        ca("cảnh của thầy: ghi vào sổ quyền RO_THAY", sum(1 for x in R.so_quyen_tai_san({}, "g", R.NHAT_KY_CANH) if x["trangThai"] == "RO_THAY") == 2)
        try:
            R.dung_canh_tai_san({"tep": "khong_co.jpg"}, "anh_thay", R.TAM, "giong.mp3", 3, 3.5, "x.mp4", 9)
            ca("cảnh của thầy: thiếu tệp → ném lỗi để lùi về màn hình chữ", False)
        except ValueError:
            ca("cảnh của thầy: thiếu tệp → ném lỗi để lùi về màn hình chữ", True)
        noi = os.path.join(R.TAM, "noi.mp4")
        f("-f", "lavfi", "-i", "testsrc=s=1280x720:r=25:d=4", "-i", "giong.mp3", "-filter_complex", "[1:a]apad[a]", "-map", "0:v", "-map", "[a]", "-t", "4",
          "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", noi)
        open("out/M1.srt", "w", encoding="utf-8").write(R.viet_srt([(0.2, 2.0, "Một"), (2.1, 3.8, "Hai")]))
        th = R.chuan_bi_them({"introTep": "intro.mp4", "logoTep": "logo.png", "nhacNenTep": "nhac.mp3", "nhacNenDb": -24})
        dau, cuoi = R.ghep_them(noi, "out/M1.srt", "FontSize=15", -16.0, th, "out/M1.mp4")
        pr = K.doc_ffprobe(json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", "out/M1.mp4"], capture_output=True, text=True).stdout))
        ca("intro + logo + nhạc: dài = intro 2 giây + 4 giây, 1280×720, H.264, có tiếng",
           abs(dau - 2.0) < 0.15 and cuoi == 0 and abs(pr["doDai"] - 6.0) < 0.25 and pr["hinh"]["codec"] == "h264" and pr["tieng"]
           and (pr["hinh"]["rong"], pr["hinh"]["cao"]) == (1280, 720), (dau, pr))
        R.goi_dang_tai("M1", {"tieuDe": "Thử bìa", "canh": [{"so": 1, "hinh": {"tieuDe": "A"}}]}, [(2.2, 4.0, "Một")],
                       [{"so": 1, "vao": 2.0, "ra": 6.0, "loaiThucTe": "so_do"}], 6.0, 2.0)
        bia = Image.open("out/anh_bia.png")
        ca("gói đăng tải: bìa 1280×720, mo_ta.txt có tiêu đề, .vtt", bia.size == (1280, 720) and open("out/mo_ta.txt", encoding="utf-8").read().startswith("Thử bìa")
           and open("out/M1.vtt", encoding="utf-8").read().startswith("WEBVTT"))
        R.ban_doc("M1", {"tieuDe": "Thử dọc"}, "out/M1.mp4")
        pr = K.doc_ffprobe(json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", "out/M1_doc.mp4"], capture_output=True, text=True).stdout))
        ca("bản dọc: 720×1280, cùng độ dài, có tiếng", (pr["hinh"]["rong"], pr["hinh"]["cao"]) == (720, 1280) and abs(pr["doDai"] - 6.0) < 0.25 and pr["tieng"], pr)
        R.man_hinh_chu_3d("Tiêu đề rất dài để thử xuống dòng nhiều lần cho chắc chắn", "Phụ đề", "tc.png")
        ca("màn hình chữ 3D: 1280×720", Image.open("tc.png").size == (1280, 720))
    except (subprocess.CalledProcessError, RuntimeError, OSError) as e:
        ca("V4.2 dựng thật chạy hết", False, e)
    finally:
        os.chdir(cu); R.TAM = tam_cu
        shutil.rmtree(tm, ignore_errors=True)


def thu_v43():
    """[29/12/2026] Thanh tiến trình, tốc độ đọc, câu hỏi củng cố (render.py 4.3)."""
    try:
        import render as R
    except ImportError as e:
        print("⚠️ Bỏ qua thử V4.3: %s" % e, flush=True)
        return
    ca("tốc độ đọc: -10 → -10%, 50 → +30%, rỗng → +0%", (R.toc_do_doc(-10), R.toc_do_doc("50"), R.toc_do_doc("")) == ("-10%", "+30%", "+0%"))
    cq = [{"cau": "Câu một", "phuongAn": ["a", "b", "c", "d"], "dapAn": "B", "giaiThich": "BÍ_MẬT_ĐÁP_ÁN"}]
    kb = {"canh": [{"so": 1, "loiThoai": "x"}], "cauHoi": cq}
    R.them_canh_cau_hoi(kb, {"cauHoiCuoi": False})
    ca("câu hỏi cuối: tắt → không thêm cảnh", len(kb["canh"]) == 1)
    R.them_canh_cau_hoi(kb, {"cauHoiCuoi": 1})
    c = kb["canh"][-1]
    ca("câu hỏi cuối: thêm cảnh cau_hoi, lời đọc có câu hỏi, không lộ đáp án/giải thích",
       len(kb["canh"]) == 2 and c["hinh"]["loai"] == "cau_hoi" and "Câu một" in c["loiThoai"] and "BÍ_MẬT" not in c["loiThoai"], c)
    if not shutil.which("ffmpeg"):
        print("⚠️ Không có ffmpeg: bỏ qua dựng thật V4.3.", flush=True)
        return
    tm = tempfile.mkdtemp()
    try:
        from PIL import Image
        anh = os.path.join(tm, "q.png")
        R.man_hinh_cau_hoi(cq * 3, anh)
        ca("màn hình câu hỏi: 1280×720", Image.open(anh).size == (1280, 720))
        vao, ra = os.path.join(tm, "den.mp4"), os.path.join(tm, "tt.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=black:s=1280x720:r=25:d=4", "-pix_fmt", "yuv420p", vao], check=True)
        R.chay(["ffmpeg", "-y", "-i", vao, "-filter_complex", R.loc_tien_trinh("[0:v]", (4.0, [2.0]), "[v]"), "-map", "[v]", "-c:v", "libx264", ra])
        do = []
        for t in (1, 3):
            k = os.path.join(tm, "k%d.png" % t)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", ra, "-frames:v", "1", k], check=True)
            a = Image.open(k).convert("RGB")
            do.append(sum(1 for x in range(1280) if a.getpixel((x, 717))[1] > 100 and a.getpixel((x, 717))[0] < 90))
        ca("thanh tiến trình: ~25%% ở giây 1, ~75%% ở giây 3 (đo %s điểm ảnh)" % do, abs(do[0] - 320) < 60 and abs(do[1] - 960) < 60, do)
        ca("thanh tiến trình: giữ độ dài video", abs(R.thoi_luong(ra) - 4.0) < 0.15)
    except (subprocess.CalledProcessError, RuntimeError, OSError) as e:
        ca("V4.3 dựng thật chạy hết", False, e)
    finally:
        shutil.rmtree(tm, ignore_errors=True)


def thu_v44():
    """[29/12/2026] Chuyển cảnh mềm, lấy kịch bản thử lại (render.py 4.4)."""
    try:
        import render as R
    except ImportError as e:
        print("⚠️ Bỏ qua thử V4.4: %s" % e, flush=True)
        return
    import http.server, threading
    dem = {"n": 0}

    class May(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            dem["n"] += 1
            if dem["n"] == 1:
                self.send_response(503); self.end_headers(); return
            ok = "pb=" + R.PHIEN_BAN in self.path
            b = json.dumps({"canh": [{"loiThoai": "x"}], "pbNhan": ok}).encode()
            self.send_response(200); self.end_headers(); self.wfile.write(b)

        def log_message(self, *a):
            pass
    sv = http.server.HTTPServer(("127.0.0.1", 0), May)
    threading.Thread(target=sv.serve_forever, daemon=True).start()
    import time
    ngu, time.sleep = time.sleep, (lambda s: None)                     # không chờ thật khi thử
    try:
        kb = R.lay_kich_ban("http://127.0.0.1:%d/" % sv.server_port, "k", "M1")
    finally:
        time.sleep = ngu
        sv.shutdown()
    ca("lấy kịch bản: lần 1 lỗi 503 → thử lại được, gửi kèm phiên bản render", dem["n"] == 2 and kb.get("pbNhan") is True, (dem, kb))
    if not shutil.which("ffmpeg"):
        print("⚠️ Không có ffmpeg: bỏ qua dựng thật V4.4.", flush=True)
        return
    tm = tempfile.mkdtemp()
    try:
        vao = os.path.join(tm, "c.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=white:s=1280x720:r=25:d=2", "-f", "lavfi", "-i", "sine=f=440:d=2",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", vao], check=True)
        ra = R.chuyen_canh_mem(vao, 2.0)
        from PIL import Image
        k = os.path.join(tm, "k.png")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", ra, "-frames:v", "1", k], check=True)
        sang_dau = Image.open(k).convert("L").getpixel((640, 360))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "1", "-i", ra, "-frames:v", "1", k], check=True)
        sang_giua = Image.open(k).convert("L").getpixel((640, 360))
        pr = K.doc_ffprobe(json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", ra], capture_output=True, text=True).stdout))
        ca("chuyển cảnh mềm: khung đầu tối, giữa sáng, giữ độ dài và tiếng (%s→%s)" % (sang_dau, sang_giua),
           ra != vao and sang_dau < 60 and sang_giua > 200 and abs(pr["doDai"] - 2.0) < 0.1 and pr["tieng"], pr)
    except (subprocess.CalledProcessError, RuntimeError, OSError) as e:
        ca("V4.4 dựng thật chạy hết", False, e)
    finally:
        shutil.rmtree(tm, ignore_errors=True)


if __name__ == "__main__":
    thu_ham_thuan()
    thu_render()
    thu_ffmpeg_that()
    thu_v41()
    thu_v42()
    thu_v43()
    thu_v44()
    print("== %s" % ("TẤT CẢ ĐÚNG" if not SAI else "%d ca sai: %s" % (len(SAI), "; ".join(SAI))), flush=True)
    sys.exit(1 if SAI else 0)
