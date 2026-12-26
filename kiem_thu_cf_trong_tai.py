"""kiem_thu_cf_trong_tai.py – Cloudflare làm nguồn khác hãng thứ ba / trọng tài trong tu_giai.py (không mạng, không khoá). [27/12/2026]
Chạy: python kiem_thu_cf_trong_tai.py → "TẤT CẢ ĐẠT"."""
import os
import sys

for k in list(os.environ):
    if k.startswith(("CF_", "GROQ", "OPENROUTER")):
        del os.environ[k]

import tu_giai as TG

LOI = []


def kiem(ten, dk, chi_tiet=""):
    print(("  ✔ " if dk else "  ✘ ") + ten + ("" if dk else "  → %s" % (chi_tiet,)))
    if not dk:
        LOI.append(ten)


class Groq:
    kq = {"T1": "C", "T2": "C"}
    co_khoa = staticmethod(lambda: bool(Groq.kq))
    giai_lo = staticmethod(lambda ds: ({k: v for k, v in Groq.kq.items() if k in {x["ma"] for x in ds}}, "openai/gpt-oss-120b" if Groq.kq else ""))


class CF:
    """Giả cf_ai: ghi lại lượt gọi, trả đáp án đặt sẵn."""
    bat = True
    tra = {"T1": "B", "T2": "D"}
    goi = []
    co_khoa = staticmethod(lambda: CF.bat)
    ten_ngan = staticmethod(lambda m: str(m).split("/")[-1])
    ho = staticmethod(lambda m: "openai" if "gpt" in str(m) else str(m).split("/")[-1].split("-")[0])

    @staticmethod
    def giai_lo(ds, tranh_ho=(), models_dung=None):
        CF.goi.append(([x["ma"] for x in ds], set(tranh_ho)))
        kq = {x["ma"]: CF.tra[x["ma"]] for x in ds if x["ma"] in CF.tra}
        if models_dung is not None:
            for m in kq:
                models_dung[m] = "@cf/zai-org/glm-4.7-flash"
        return kq, "@cf/zai-org/glm-4.7-flash"


def chay():
    CF.goi = []
    TG.con_gio = lambda *a: True
    TG.giai_trinh_bay = lambda *a, **k: {"so": "B", "_model": "gemini-x"}
    TG.ghep_loi_giai = lambda *a: "lời giải"
    TG.dap_an_ghi_cot = lambda *a: "B"
    TG.D.tang4 = lambda ds, *a: ({m: {"phuong_an_dung": ["B"]} for m in ("T1", "T2")}, "gemini-x")
    return TG.giai_lo([{"ma": m, "dang": "tn", "noi_dung": "đề", "phuong_an": "A. B. C. D.", "goc": "", "link": []} for m in ("T1", "T2")], ["m"], None)


def main():
    TG.OR = None
    TG.G = Groq
    TG.CFA = CF

    print("1. Máy giải code ra B, Groq ra C → Cloudflare làm trọng tài")
    kq = chay()
    kiem("Cloudflare cùng ý máy (B) → nhận, ghi rõ nguồn khác ra C", kq["T1"].get("ok") and "Cloudflare glm-4.7-flash, nguồn khác ra khác (C)" in kq["T1"]["ghiChu"], kq["T1"])
    kiem("ba nguồn ba đáp án (B / C / D) → vẫn để thầy giải", not kq["T2"].get("ok") and "Cần thầy giải" in kq["T2"]["ghiChu"], kq["T2"])
    kiem("tránh cùng họ với Groq (gpt-oss → 'openai')", CF.goi and "openai" in CF.goi[-1][1], CF.goi)
    kiem("chỉ hỏi câu đang lệch", CF.goi[-1][0] == ["T1", "T2"], CF.goi)

    print("2. Không có Groq, không có OpenRouter → Cloudflare là nguồn khác hãng duy nhất")
    Groq.kq = {}
    kiem("co_khac_hang() nhận Cloudflare", TG.co_khac_hang())
    kq = chay()
    kiem("Cloudflare ra B, máy ra B → hai bằng chứng độc lập khớp, ghi lời giải", kq["T1"].get("ok") and "Cloudflare glm-4.7-flash" in kq["T1"]["ghiChu"], kq["T1"])
    kiem("Cloudflare ra D, máy ra B → không ghi, để thầy giải", not kq["T2"].get("ok") and "chưa thống nhất" in kq["T2"]["ghiChu"], kq["T2"])
    kiem("không gọi trọng tài lần hai cho câu Cloudflare đã giải", len(CF.goi) == 1, CF.goi)

    print("3. Tắt Cloudflare → như bản cũ")
    Groq.kq = {"T1": "C", "T2": "C"}
    CF.bat = False
    kq = chay()
    kiem("máy B / Groq C → không ghi lời giải, không gọi Cloudflare", not kq["T1"].get("ok") and not CF.goi, kq["T1"])
    Groq.kq = {}
    kiem("không còn nguồn khác hãng nào → co_khac_hang() = False", not TG.co_khac_hang())

    if LOI:
        print("\n❌ HỎNG %d ca: %s" % (len(LOI), "; ".join(LOI)))
        sys.exit(1)
    print("\nTẤT CẢ ĐẠT")


if __name__ == "__main__":
    main()
