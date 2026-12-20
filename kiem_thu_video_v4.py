"""
kiem_thu_video_v4.py – KIỂM THỬ QA KĨ THUẬT VIDEO (kiem_dinh_video.py) VÀ PHẦN V4 CỦA render.py (chạy được không cần khoá, không cần mạng)

[20/12/2026] Tạo mới.
  1. Hàm thuần: đọc log blackdetect / silencedetect / ebur128 / ffprobe, phân tích .srt, luật đánh giá.
  2. render.py: muc_am_luong (công tắc chuẩn hoá âm lượng), so_quyen_tai_san (ảnh AI chỉ vào sổ khi thật sự dùng).
  3. Nếu máy có ffmpeg: dựng một tệp hỏng cố ý (đoạn đen 2,5 giây, không có tiếng, phụ đề chồng nhau) và một tệp tốt,
     chạy kiem_dinh_video.main thật và kiểm qa.json. Không có ffmpeg thì bỏ qua phần 3 (in cảnh báo, không đỏ).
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


if __name__ == "__main__":
    thu_ham_thuan()
    thu_render()
    thu_ffmpeg_that()
    print("== %s" % ("TẤT CẢ ĐÚNG" if not SAI else "%d ca sai: %s" % (len(SAI), "; ".join(SAI))), flush=True)
    sys.exit(1 if SAI else 0)
