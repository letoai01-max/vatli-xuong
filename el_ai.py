"""el_ai.py – CỔNG GỌI AI cho các việc E-learning (xưởng). Không tự gọi API: dùng lại bộ gọi chung của xưởng.

Luồng:
  1. goi_ai_json(loi_nhac, he_thong, …) -> (dict, model): đi qua doc_de.goi_gemini – xoay khoá GEMINI_API_KEY_<số>,
     khoá trả phí có trần, 429 phút/ngày, khoá hỏng, model 404, dự phòng OpenRouter, ghi tab Quota_SuDung (quota_xuong).
     doc_de.HetHanMuc -> el_chung.HetHanMuc (gói chuyển HOAN, giữ tienDo); doc_de.KhoaHong -> el_chung.KhoaHong.
  2. ds_model(kho): danh sách model đọc từ tab CauHinh (doc_de.doc_cau_hinh: MODEL_CHINH, MODEL_DU_PHONG);
     CFG_EL_MODELS (tab CauHinhDong, tuỳ chọn) được đặt lên đầu nếu muốn model riêng cho E-learning.
  3. giai_doc_lap_groq(ds) -> ({ma: đáp án chữ}, model): groq_xuong.giai_lo – model KHÁC HÃNG giải đề, không thấy đáp án.
     Công tắc VONG_KIEM_TRA_THU_HAI_GROQ (CauHinhDong / trung_tam_dieu_phoi.json) do groq_xuong.san_sang() kiểm.
Nạp muộn doc_de / groq_xuong (nặng, cần gspread) để test chạy được không cần khoá; test thay goi_ai_json bằng bản giả.
[18/12/2026] Tạo mới. [18/12/2026] Đối chiếu repo thật: bỏ bộ gọi Gemini riêng, dùng doc_de.goi_gemini + groq_xuong.
"""
import json
import os
import re

from el_chung import HetHanMuc, KhoaHong

PHUT_HOAN_HET_HAN_MUC = 60          # cùng mốc phan_tich_de.py


def _doc_de():
    import doc_de   # nạp muộn: cần gspread, requests
    return doc_de


def ds_model(kho=None):
    try:
        X = _doc_de()
    except ImportError as e:   # chạy tách khỏi repo xưởng (kiểm thử): không có doc_de
        print(f"[cảnh báo] không nạp được doc_de ({e}).", flush=True)
        return [m.strip() for m in os.environ.get("CFG_EL_MODELS", "").split(",") if m.strip()]
    goc = []
    if kho is not None:
        try:
            goc = X.doc_cau_hinh(kho)
        except Exception as e:  # noqa: BLE001 – không đọc được CauHinh thì dùng mặc định của xưởng
            print(f"[cảnh báo] không đọc được tab CauHinh ({type(e).__name__}) – dùng model mặc định.", flush=True)
    if not goc:
        goc = [X.MODEL_MAC_DINH] + list(X.MODEL_DU_PHONG_MAC_DINH)
    rieng = [m.strip() for m in os.environ.get("CFG_EL_MODELS", "").split(",") if m.strip()]
    return (rieng + [m for m in goc if m not in rieng])[:6]


_DS_MODEL = []


def dat_ds_model(ds):
    _DS_MODEL[:] = list(ds or [])


def boc_json(van_ban):
    """Lấy JSON từ phản hồi (bỏ rào ```json, lấy khối {...} ngoài cùng)."""
    s = re.sub(r"<think>[\s\S]*?</think>", "", (van_ban or "")).strip()
    s = re.sub(r"^```(?:json)?\s*|\s*```$", "", s)
    try:
        return json.loads(s)
    except ValueError:
        pass
    dau, cuoi = s.find("{"), s.rfind("}")
    if dau >= 0 and cuoi > dau:
        return json.loads(s[dau:cuoi + 1])
    raise ValueError("Phản hồi AI không chứa JSON hợp lệ.")


def goi_ai_json(loi_nhac, he_thong="", nhiet_do=0.3, phien=None, max_tokens=60000):
    """Trả (dict, model). Ném HetHanMuc (đã đổi sang el_chung) / KhoaHong / RuntimeError (lỗi tạm)."""
    X = _doc_de()
    payload = {"contents": [{"role": "user", "parts": [{"text": loi_nhac}]}],
               "generationConfig": {"temperature": nhiet_do, "responseMimeType": "application/json",
                                    "maxOutputTokens": max_tokens}}
    if he_thong:
        payload["systemInstruction"] = {"parts": [{"text": he_thong}]}
    try:
        data, model = X.goi_gemini(payload, _DS_MODEL or ds_model())
    except X.HetHanMuc as e:
        raise HetHanMuc(f"Hết hạn mức Gemini: {str(e)[:200]}", phut_cho=PHUT_HOAN_HET_HAN_MUC) from e
    except X.KhoaHong as e:
        raise KhoaHong(str(e)[:300]) from e
    cand = (data.get("candidates") or [None])[0]
    if not cand:
        raise RuntimeError("Gemini không trả kết quả: " + json.dumps(data, ensure_ascii=False)[:200])
    chu = "".join(p.get("text", "") for p in (cand.get("content") or {}).get("parts", []) if not p.get("thought"))
    if cand.get("finishReason") == "MAX_TOKENS":
        raise RuntimeError(f"Gemini hết chỗ trả lời (MAX_TOKENS, model {model}) – hãy giảm số màn hình hoặc chia giáo án.")
    if phien:
        phien.nhat_ky("AI", f"model {model}")
    return boc_json(chu), model


def giai_doc_lap_groq(ds):
    """ds: [{ma, dang TN|DS|TLN, noi_dung, phuong_an}] -> ({ma: đáp án chữ}, model). Không có Groq -> ({}, '')."""
    try:
        import groq_xuong as G
    except Exception as e:  # noqa: BLE001 – thiếu module: bỏ vòng đối chiếu, nơi gọi tự ghi cảnh báo
        print(f"[cảnh báo] không nạp được groq_xuong ({type(e).__name__}).", flush=True)
        return {}, ""
    if not G.san_sang():
        return {}, ""
    return G.giai_lo(ds)
