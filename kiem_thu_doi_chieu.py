"""kiem_thu_doi_chieu.py – [28/12/2026] bảng đối chiếu từng câu (tt["chiTiet"]) của cổng chất lượng. Không gọi AI, không mạng.
Chạy: python kiem_thu_doi_chieu.py → "TẤT CẢ ĐẠT"."""
import sys

import cong_chat_luong as CCL

LOI = []


def kiem(ten, dk, them=""):
    print(("  ✔ " if dk else "  ✘ ") + ten + ("" if dk else "  → %s" % (them,)))
    if not dk:
        LOI.append(ten)


CAU = [{"so": "I.1", "dang": "TN", "dap_an": "B", "so_phuong_an": 4},
       {"so": "I.2", "dang": "TN", "dap_an": "C", "so_phuong_an": 4},
       {"so": "III.1", "dang": "TLN", "dap_an": "12,5"},
       {"so": "IV.1", "dang": "TL", "dap_an": "Giải thích bằng lời"},
       {"so": "I.3", "dang": "TN", "dap_an": "A", "so_phuong_an": 4}]
MAY = {"I.1": {"phuong_an_dung": ["B"], "tu_tin": "cao"},
       "I.2": {"phuong_an_dung": ["D"], "tu_tin": "cao"},
       "III.1": {"dap_so": 12.5},
       "I.3": {"phuong_an_dung": ["A"]}}
CCL.tach_dap_an = lambda *a: CAU
CCL.giai_doc_lap = lambda *a: (MAY, "gemini-2.5-flash")
CCL.phan_xu_groq = lambda gg, de, tc, cm: ({"I.2": "D"}, "groq/llama")
CCL.giai_openrouter = lambda *a: ({"I.2": "D", "I.3": "C"}, "deepseek")
CCL.OR = None

bc, tt, bang = CCL.kiem_dinh(None, "đề", "đáp án", ["m"], "gemini-soan")
ct = {c["so"]: c for c in tt.get("chiTiet", [])}
print("1. Bảng đối chiếu")
kiem("có đủ một dòng cho mỗi câu", len(tt["chiTiet"]) == 5, len(tt.get("chiTiet", [])))
kiem("câu khớp: kết luận đạt, có đáp án agent và máy", ct["I.1"]["kq"] == "dat" and ct["I.1"]["agent"] == "B" and ct["I.1"]["may"] == "B")
kiem("câu lệch, Groq + OpenRouter cùng máy → nên sửa, ghi đủ 2 ý kiến", ct["I.2"]["kq"] == "sua" and
     [(y["nguon"], y["da"], y["khop"]) for y in ct["I.2"]["yKien"]] == [("Groq", "D", False), ("OpenRouter", "D", False)], ct["I.2"])
kiem("câu tự luận bằng lời → định tính", ct["IV.1"]["kq"] == "dinhTinh")
kiem("đã khớp nhưng OpenRouter khác → vẫn đạt, ghi ý kiến và gợi ý", ct["I.3"]["kq"] == "dat" and ct["I.3"]["yKien"] == [{"nguon": "OpenRouter", "da": "C", "khop": False}]
     and "OpenRouter" in ct["I.3"]["goiY"], ct["I.3"])
kiem("ghi tên các nguồn giải", tt["nguon"] == {"may": "gemini-2.5-flash", "groq": "groq/llama", "openrouter": "deepseek"}, tt.get("nguon"))
print("2. Không đổi kết luận cũ")
kiem("số câu đạt như trước", tt["dat"] == 3 and tt["lech"] == 1 and tt["nen_sua"] == 1 and tt["dinh_tinh"] == 1, CCL.gon(tt))
kiem("bảng markdown vẫn đủ 5 câu", sum(1 for d in bc.splitlines() if d.startswith("| I")) == 5 and "| IV.1 |" in bc)
kiem("gon() bỏ bảng chi tiết khi ghi log", "chiTiet" not in CCL.gon(tt) and "dat" in CCL.gon(tt))
print("\nTẤT CẢ ĐẠT" if not LOI else "\nHỎNG %d ca: %s" % (len(LOI), "; ".join(LOI)))
sys.exit(1 if LOI else 0)
