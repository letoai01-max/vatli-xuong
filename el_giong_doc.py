"""el_giong_doc.py – LỜI GIẢNG ĐỌC TỰ ĐỘNG cho bài giảng E-learning (việc el_giong_doc, xưởng GitHub Actions)

Mỗi màn hình được một tệp MP3 "lời giảng" để học sinh tự học vẫn nghe như có giáo viên dẫn:
  1. Màn chưa có kịch bản (m.loiGiang) -> Gemini viết kịch bản NÓI (gộp nhiều màn một lần gọi):
     giọng giáo viên thân thiện, đọc công thức bằng lời ("v không", "g nhân t bình phương"), KHÔNG đọc đáp án câu hỏi.
     Màn giáo viên đã viết kịch bản -> dùng nguyên văn.
  2. Đọc bằng edge-tts (giọng Neural tiếng Việt, miễn phí – cùng bộ đọc của xưởng Video, render.py): Nữ HoaiMy / Nam NamMinh.
  3. Ghi MP3 vào tệp Apps Script dựng sẵn; trả kịch bản đã dùng để Apps Script gắn vào storyboard (kịch bản = bản chữ cho
     học sinh khiếm thính).
Lỗi một màn không làm hỏng các màn khác. Hết hạn mức Gemini khi chưa có kịch bản nào -> HOAN; màn đã có kịch bản vẫn được đọc.
[18/12/2026] Tạo mới.
[29/12/2026] Nhận cả khi AI trả danh sách thay vì đối tượng (lỗi "'list' object has no attribute 'get'" ở hai bài gần nhất).
"""
import asyncio
import re

from el_chung import HetHanMuc

GIONG = {"Nữ": "vi-VN-HoaiMyNeural", "Nam": "vi-VN-NamMinhNeural"}
MAN_MOI_LAN_AI = 14
TOI_DA_KY_TU = 1500
BYTE_MOI_GIAY = 6000           # edge-tts mặc định mp3 48 kbit/s


def lam_sach(chu):
    """Bỏ kí hiệu đánh dấu còn sót để giọng đọc không đọc '*', '$', '\\'."""
    s = str(chu or "")
    s = re.sub(r"\\frac\{([^{}]*)\}\{([^{}]*)\}", r"\1 trên \2", s)
    s = re.sub(r"\\sqrt\{([^{}]*)\}", r"căn bậc hai của \1", s)
    s = re.sub(r"\^2\b", " bình phương", s)
    s = re.sub(r"_0\b", " không", s)
    s = re.sub(r"\\(vec|mathrm|text|left|right)\b", "", s)
    s = re.sub(r"[*_$\\{}#`>|]", " ", s)
    s = re.sub(r"^\s*[-•]\s*", "", s, flags=re.M)
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r"\s+([,.;:!?])", r"\1", s)
    return s[:TOI_DA_KY_TU]


def ai_viet_loi_giang(ds, ten_bai):
    """ds: [{manHinh, tieuDe, noiDung, loiDan, cauHoi}] -> {manHinh: kịch bản}."""
    import json
    import el_ai
    man = [{"id": m["manHinh"], "tieuDe": m.get("tieuDe", ""), "noiDung": str(m.get("noiDung") or "")[:900],
            "loiDan": m.get("loiDan", ""), "cauHoi": str(m.get("cauHoi") or "")[:300]} for m in ds]
    loi_nhac = ("Bạn là giáo viên Vật lí THPT đang thu âm LỜI GIẢNG cho bài giảng E-learning \"" + str(ten_bai) + "\" để học sinh tự học.\n"
                "Viết kịch bản ĐỌC cho từng màn hình dưới đây. Yêu cầu:\n"
                "- Giọng thân thiện, xưng \"thầy cô\", gọi \"các em\"; 40–110 từ mỗi màn; câu ngắn, dễ nghe.\n"
                "- Giải thích ý chính của màn, KHÔNG đọc lại nguyên văn từng dòng chữ trên màn hình.\n"
                "- Công thức đọc bằng lời tiếng Việt (ví dụ: \"v không\", \"g nhân t bình phương chia hai\", \"căn bậc hai của hai h chia g\"); "
                "không dùng kí hiệu $, \\, *, ^.\n"
                "- Màn có câu hỏi: nêu nhiệm vụ và gợi ý cách nghĩ, TUYỆT ĐỐI KHÔNG nói đáp án.\n"
                "- Chỉ dùng kiến thức có trên màn hình; không thêm số liệu mới.\n\n"
                "CÁC MÀN:\n" + json.dumps(man, ensure_ascii=False) +
                "\n\nTrả về JSON: {\"loiGiang\": {\"<id màn>\": \"kịch bản\", …}}.")
    kq, _ = el_ai.goi_ai_json(loi_nhac, nhiet_do=0.4, max_tokens=16000)
    return doc_kich_ban(kq, ds)


def doc_kich_ban(kq, ds):
    """[29/12/2026] Nhận mọi khuôn AI hay trả: {"loiGiang": {id: chữ}} | {"loiGiang": [{…}]} | [{"id", "loiGiang"}] | {id: chữ} | danh sách chữ đúng thứ tự."""
    ma = [m["manHinh"] for m in ds]
    khoa_chu = ("loiGiang", "kichBan", "kich_ban", "noiDung", "text", "script")

    def chu(v):
        if isinstance(v, dict):
            v = next((v[k] for k in khoa_chu if isinstance(v.get(k), str)), "")
        return v.strip() if isinstance(v, str) else ""
    if isinstance(kq, dict) and "loiGiang" in kq and not isinstance(kq["loiGiang"], str):
        kq = kq["loiGiang"]
    if isinstance(kq, list) and len(kq) == 1 and isinstance(kq[0], dict) and isinstance(kq[0].get("loiGiang"), (dict, list)):
        kq = kq[0]["loiGiang"]
    ra = {}
    if isinstance(kq, dict):
        ra = {str(k): chu(v) for k, v in kq.items()}
    elif isinstance(kq, list):
        if kq and all(isinstance(x, str) for x in kq):
            ra = dict(zip(ma, map(chu, kq))) if len(kq) == len(ma) else {}      # lệch số lượng thì không đoán
        for x in kq:
            if isinstance(x, dict):
                i = next((x[k] for k in ("id", "manHinh", "ma") if x.get(k)), None)
                if i:
                    ra[str(i)] = chu(x)
                else:
                    ra.update({str(k): chu(v) for k, v in x.items() if str(k) in ma})
    ra = {k: v for k, v in ra.items() if k in ma and v}
    if not ra:
        raise ValueError("AI trả lời giảng sai khuôn")
    return ra


async def _edge(chu, giong, toc_do):
    import edge_tts
    buf = bytearray()
    async for phan in edge_tts.Communicate(chu, giong, rate=toc_do).stream():
        if phan.get("type") == "audio":
            buf.extend(phan["data"])
    return bytes(buf)


def doc_tts(chu, giong="Nữ", toc_do="+0%"):
    """Kịch bản -> MP3 bytes (thử lại 3 lần như render.doc)."""
    loi = None
    for _ in range(3):
        try:
            b = asyncio.run(_edge(chu, GIONG.get(giong, GIONG["Nữ"]), toc_do))
            if len(b) > 1000:
                return b
            loi = RuntimeError("tệp âm thanh rỗng")
        except Exception as e:  # noqa: BLE001 – mạng chập chờn: thử lại
            loi = e
    raise RuntimeError(f"Không tạo được giọng đọc: {loi}")


CONG_CU = {"viet": ai_viet_loi_giang, "doc": doc_tts}


def tao_giong_doc(ds, ts, phien, dong_ho=None, cong_cu=None):
    """ds: [{khoa, manHinh, loiGiang?, tieuDe, noiDung, loiDan, cauHoi}] -> [{khoa, manHinh, ok, loiGiang, thoiLuong, loi, du_lieu}]."""
    cc = dict(CONG_CU, **(cong_cu or {}))
    giong, toc_do = ts.get("giong", "Nữ"), ts.get("tocDo", "+0%")
    if not re.match(r"^[+-]\d{1,2}%$", str(toc_do)):
        toc_do = "+0%"
    kich_ban = {m["manHinh"]: m["loiGiang"] for m in ds if str(m.get("loiGiang") or "").strip()}
    can_viet = [m for m in ds if m["manHinh"] not in kich_ban]
    het = ""
    for i in range(0, len(can_viet), MAN_MOI_LAN_AI):
        lo = can_viet[i:i + MAN_MOI_LAN_AI]
        phien.buoc(f"AI viết lời giảng {i + 1}–{i + len(lo)}/{len(can_viet)} màn", 5 + 30 * i // max(1, len(can_viet)))
        try:
            try:
                kich_ban.update(cc["viet"](lo, ts.get("tenBai", "")))
            except (ValueError, TypeError, AttributeError) as e:      # sai khuôn: hỏi lại đúng một lần
                phien.nhat_ky("AI viết lời giảng", "sai khuôn, hỏi lại: " + str(e)[:100])
                kich_ban.update(cc["viet"](lo, ts.get("tenBai", "")))
        except HetHanMuc as e:
            het = "Gemini hết hạn mức – " + str(e)[:120]
            phien.canh_bao(het)
            break
        except Exception as e:  # noqa: BLE001 – lô lỗi: các màn đó báo lỗi, lô khác vẫn chạy
            phien.canh_bao(f"AI viết lời giảng lỗi ({str(e)[:120]})")
    if het and not kich_ban:
        raise HetHanMuc(het)
    ra = []
    for j, m in enumerate(ds):
        r = {"khoa": m["khoa"], "manHinh": m["manHinh"], "ok": False, "loiGiang": kich_ban.get(m["manHinh"], ""), "loi": ""}
        ra.append(r)
        if not r["loiGiang"]:
            r["loi"] = het or "chưa có kịch bản lời giảng"
            continue
        if dong_ho is not None and not dong_ho.con_gio(60):
            r["loi"] = "hết thời gian lượt chạy – bấm đọc lại để làm tiếp"
            continue
        phien.buoc(f"Đọc lời giảng {j + 1}/{len(ds)} ({m['manHinh']})", 40 + 58 * j // max(1, len(ds)))
        try:
            chu = lam_sach(r["loiGiang"])
            b = cc["doc"](chu, giong, toc_do)
            try:
                import el_ai
                el_ai.ghi_luong(kyTuTTS=len(chu))
            except ImportError:
                pass
            r.update(ok=True, du_lieu=b, thoiLuong=round(len(b) / BYTE_MOI_GIAY))
        except Exception as e:  # noqa: BLE001 – một màn lỗi không dừng cả bài
            r["loi"] = str(e)[:200]
            phien.canh_bao(f"[{m['manHinh']}] {r['loi']}")
    return ra
