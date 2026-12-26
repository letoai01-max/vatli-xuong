"""kiem_thu_khoa_nghi.py – [26/12/2026] khoá thầy cho nghỉ xuống cuối hàng; nhịp của Agent tải tài liệu; E-learning không bị báo quá hạn. Không cần mạng ngoài."""
import http.server, json, os, sys, threading
TRA = {"nghi": ["GEMINI_API_KEY_1", "OPENROUTER3"]}; NHAN = []


class May(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        NHAN.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        b = TRA["tho"] if "tho" in TRA else json.dumps({"ok": True, "nghi": TRA["nghi"]}).encode()
        self.send_response(200); self.end_headers(); self.wfile.write(b)

    def log_message(self, *a): pass


may = http.server.HTTPServer(("127.0.0.1", 0), May); threading.Thread(target=may.serve_forever, daemon=True).start()
for t in [t for t in os.environ if t.startswith(("GEMINI_API", "OPENROUTER"))]: del os.environ[t]
os.environ.update({"META_WEBAPP_URL": "http://127.0.0.1:%d" % may.server_port, "META_XUONG_TOKEN": "t", "no_proxy": "127.0.0.1", "NO_PROXY": "127.0.0.1", "GEMINI_API_KEY": "a", "GEMINI_API_KEY_1": "b",
                   "GEMINI_API_KEY_2": "c", "OPENROUTER1": "sk-or-1", "OPENROUTER3": "sk-or-3", "OPENROUTER4": "sk-or-4"})
import quota_xuong as Q, doc_de as D, openrouter_xuong as OR, tai_tai_lieu as T
hong = []


def kiem(ten, dung):
    print(("✅ " if dung else "❌ ") + ten); dung or hong.append(ten)


g = lambda: [t for t, _ in D.ds_khoa_mien_phi()]
kiem("khoá Gemini nghỉ xuống cuối, không bị bỏ", g() == ["GEMINI_API_KEY", "GEMINI_API_KEY_2", "GEMINI_API_KEY_1"])
kiem("khoá OpenRouter nghỉ xuống cuối", [t for t, _ in OR.ds_khoa()] == ["OPENROUTER1", "OPENROUTER4", "OPENROUTER3"])
kiem("chỉ hỏi Meta một lần", len(NHAN) == 1 and NHAN[0]["dong"] == {})
TRA["nghi"] = []; Q.ghi_luot("xưởng x", 200); Q.day_meta(ngay=True, doi=True)
kiem("thầy cho dùng lại: về thứ tự cũ sau nhịp kế", g() == ["GEMINI_API_KEY", "GEMINI_API_KEY_1", "GEMINI_API_KEY_2"])
TRA["nghi"] = ["GEMINI_API_KEY"]; Q.day_meta(ngay=True, doi=True); TRA["tho"] = b"<html>loi</html>"; Q.day_meta(ngay=True, doi=True)
kiem("câu trả lời lạ thì giữ nguyên", g()[-1] == "GEMINI_API_KEY")
os.environ["NGHI_KHOA_META"] = "0"; kiem("công tắc tắt: như cũ", g()[0] == "GEMINI_API_KEY"); del os.environ["NGHI_KHOA_META"]


class Tab:
    def __init__(s, d): s.d = d; s.ghi = {}
    def col_values(s, c): return [r[0] for r in s.d]
    def update(s, range_name, values, value_input_option=None): s.ghi[range_name] = values[0][0]
    def get_all_values(s, value_render_option=None): return s.d


class Gc:
    def __init__(s): s.t = Tab([["Agent"], ["x"], ["Agent tải tài liệu"]])
    def open_by_key(s, k): return s
    def worksheet(s, t): return s.t


def nhip(gio, ok=True, chu="Chờ"):
    c = Gc(); T.ghi_nhip_agent(c, ok, "ghi", Tab([["h"] * 8, [T.bay_gio_so() - gio / 24, "u", "", "", "", "", "", chu]])); return c.t.ghi


kiem("tải tài liệu chạy tốt: ghi cột E đúng dòng", "E3" in nhip(2) and "F3" not in nhip(2) and "1 tệp chờ" in nhip(2)["G3"])
kiem("tệp chờ tải quá 48 giờ: báo lỗi", "F3" in nhip(60) and "E3" not in nhip(60))
kiem("tệp đã tải xong thì không tính", "E3" in nhip(60, chu="Xong"))
kiem("đọc được cả ngày dạng chữ", T._tuoi_gio("2020-01-01 00:00:00") > 1000 and T._tuoi_gio("01/01/2020 00:00") > 1000 and T._tuoi_gio("?") == 0)
import canh_gac; kiem("canh gác bỏ quá hạn cho E-learning", "Xưởng E-learning (Python)" in canh_gac.CHAY_THEO_YEU_CAU)
print("\nHỎNG: " + ", ".join(hong) if hong else "\n✅ Đạt hết."); sys.exit(bool(hong))
