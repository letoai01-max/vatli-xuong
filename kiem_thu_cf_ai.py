"""kiem_thu_cf_ai.py – kiểm thử cf_ai.py (cổng Cloudflare Workers AI) KHÔNG cần mạng, KHÔNG cần khoá thật.   [27/12/2026]
Chạy: python kiem_thu_cf_ai.py   → in "TẤT CẢ ĐẠT", thoát mã khác 0 nếu có ca hỏng."""
import json
import os
import sys

for k in list(os.environ):
    if k.startswith(("CF_", "CFG_CF_", "CLOUDFLARE_")):
        del os.environ[k]

import cf_ai as CF

LOI = []


def kiem(ten, dk):
    print(("  ✔ " if dk else "  ✘ ") + ten)
    if not dk:
        LOI.append(ten)


class TraLoi:
    def __init__(self, ma, than):
        self.status_code, self._than = ma, than
        self.text = json.dumps(than) if not isinstance(than, str) else than

    def json(self):
        if isinstance(self._than, str):
            raise ValueError("không phải JSON")
        return self._than


class GiaRequests:
    """Thay requests.post: ghi lại lượt gọi, trả lời theo hàm xu_ly(url, body)."""
    def __init__(self, xu_ly):
        self.xu_ly, self.goi = xu_ly, []

    def __call__(self, url, headers=None, data=None, timeout=None):
        body = json.loads(data.decode("utf-8"))
        self.goi.append((url, body, headers))
        return self.xu_ly(url, body)


def dat_khoa():
    os.environ.update({"CF_API_TOKEN": "tok-thu", "CF_ACCOUNT_ID": "acc123"})
    CF.dat_lai()


def ca_khong_khoa():
    print("1. Thiếu khoá / tắt công tắc")
    CF.dat_lai()
    kiem("không có khoá → co_khoa() = False", not CF.co_khoa())
    kiem("giai_lo không khoá → rỗng, không gọi mạng", CF.giai_lo([{"ma": "A", "dang": "TN", "noi_dung": "x"}]) == ({}, ""))
    os.environ.update({"CF_API_TOKEN": "t", "CF_ACCOUNT_ID": "a", "CF_AI": "0"})
    kiem("CF_AI = 0 → tắt hẳn", not CF.co_khoa())
    del os.environ["CF_AI"]
    kiem("đủ khoá → co_khoa() = True", CF.co_khoa())
    for k in ("CF_API_TOKEN", "CF_ACCOUNT_ID"):
        del os.environ[k]
    os.environ.update({"CLOUDFLARE_API_TOKEN": "t2", "CLOUDFLARE_ACCOUNT_ID": "a2"})
    kiem("nhận secret tên CLOUDFLARE_API_TOKEN / CLOUDFLARE_ACCOUNT_ID", CF.co_khoa() and CF._bien("CF_API_TOKEN") == "t2")
    del os.environ["CLOUDFLARE_API_TOKEN"], os.environ["CLOUDFLARE_ACCOUNT_ID"]


def ca_nhung():
    print("2. Nhúng véc-tơ, đếm neuron")
    dat_khoa()
    g = GiaRequests(lambda url, b: TraLoi(200, {"success": True, "result": {"shape": [len(b["text"]), 4], "data": [[1, 0, 0, 0]] * len(b["text"])}}))
    CF.requests.post = g
    v = CF.nhung(["câu %d" % i for i in range(100)])
    kiem("100 đoạn → 100 véc-tơ", len(v) == 100)
    kiem("chia lô 48 → 3 lượt gọi", len(g.goi) == 3)
    kiem("gọi đúng đường dẫn tài khoản + model", g.goi[0][0] == "https://api.cloudflare.com/client/v4/accounts/acc123/ai/run/@cf/baai/bge-m3")
    kiem("gửi Bearer token, bật truncate_inputs", g.goi[0][2]["Authorization"] == "Bearer tok-thu" and g.goi[0][1]["truncate_inputs"] is True)
    kiem("có ghi neuron (rất nhỏ với bge-m3)", 0 < CF.da_dung() < 5)
    # trần ngày
    os.environ["CF_NEURON_NGAY"] = "0.001"
    try:
        CF.nhung(["x" * 3000])
        kiem("vượt trần xưởng → HetNganSach", False)
    except CF.HetNganSach:
        kiem("vượt trần xưởng → HetNganSach", True)
    del os.environ["CF_NEURON_NGAY"]


def ca_het_han_muc():
    print("3. Cloudflare báo hết hạn mức ngày (mã 4006)")
    dat_khoa()
    g = GiaRequests(lambda url, b: TraLoi(429, {"success": False, "errors": [{"code": 4006, "message": "you have used up your daily free allocation of 10,000 neurons"}]}))
    CF.requests.post = g
    try:
        CF.nhung(["a"])
        kiem("4006 → HetNganSach", False)
    except CF.HetNganSach:
        kiem("4006 → HetNganSach", True)
    kiem("chỉ gọi 1 lần, không thử lại", len(g.goi) == 1)
    kiem("đánh dấu hết ngày", CF._TT["het_ngay"])
    n = len(g.goi)
    kq = CF.giai_lo([{"ma": "A", "dang": "TN", "noi_dung": "đề"}])
    kiem("đã hết ngày → giai_lo không gọi thêm", kq == ({}, "") and len(g.goi) == n)


def ca_chat_va_giai():
    print("4. Giải độc lập, tránh cùng họ, đọc JSON")
    dat_khoa()

    def xu_ly(url, b):
        if b["model"] == "@cf/openai/gpt-oss-120b":
            return TraLoi(200, {"choices": [{"message": {"content": "x"}}], "usage": {"prompt_tokens": 100, "completion_tokens": 50}})
        noi = "<think>nháp</think>```json\n{\"ket_qua\":[{\"ma_cau\":\"C1\",\"dap_an\":\"B\"},{\"ma_cau\":\"LA\",\"dap_an\":\"A\"},{\"ma_cau\":\"C2\",\"dap_an\":\"\"}]}\n```"
        return TraLoi(200, {"choices": [{"message": {"content": noi}}], "usage": {"prompt_tokens": 300, "completion_tokens": 200}})
    g = GiaRequests(xu_ly)
    CF.requests.post = g
    dung = {}
    kq, model = CF.giai_lo([{"ma": "C1", "dang": "Nhiều lựa chọn", "noi_dung": "Đề 1"}, {"ma": "C2", "dang": "Trả lời ngắn", "noi_dung": "Đề 2"}],
                           tranh_ho={"openai"}, models_dung=dung)
    kiem("Groq đã dùng gpt-oss → bỏ gpt-oss của Cloudflare (cùng họ)", all(b["model"] != "@cf/openai/gpt-oss-120b" for _, b, _ in g.goi))
    kiem("dùng model khác họ đầu tiên (GLM)", model == "@cf/zai-org/glm-4.7-flash")
    kiem("nhận đáp án hợp lệ, bỏ mã lạ và đáp án rỗng", kq == {"C1": "B"} and dung == {"C1": "@cf/zai-org/glm-4.7-flash"})
    kiem("gọi endpoint OpenAI-compatible", g.goi[0][0].endswith("/ai/v1/chat/completions"))
    kiem("không gửi đáp án gốc trong lời nhắc", "dap_an_da_ghi" not in g.goi[0][1]["messages"][1]["content"])
    kiem("ghi neuron phần giải theo token thật", CF._TT["dung"]["giai"] > 0)
    kiem("họ model", CF.ho("@cf/openai/gpt-oss-20b") == "openai" and CF.ho("openai/gpt-oss-120b") == "openai"
         and CF.ho("@cf/google/gemma-4-26b-a4b-it") == "google" and CF.ho("@cf/zai-org/glm-4.7-flash") == "glm")


def ca_ngan_sach_giai():
    print("5. Trần riêng của phần giải: model đắt không vừa thì dùng model rẻ")
    dat_khoa()
    os.environ["CF_NEURON_GIAI"] = "60"           # gpt-oss-120b cần ~ >100 neuron cho lượt này, GLM rẻ hơn
    g = GiaRequests(lambda url, b: TraLoi(200, {"choices": [{"message": {"content": "{\"ket_qua\":[{\"ma_cau\":\"Q\",\"dap_an\":\"3.5\"}]}"}}],
                                               "usage": {"prompt_tokens": 400, "completion_tokens": 300}}))
    CF.requests.post = g
    kq, model = CF.giai_lo([{"ma": "Q", "dang": "Trả lời ngắn", "noi_dung": "Tính gia tốc " * 20}])
    kiem("bỏ gpt-oss-120b (quá trần), dùng model rẻ hơn", model != "@cf/openai/gpt-oss-120b" and kq == {"Q": "3.5"})
    os.environ["CF_NEURON_GIAI"] = "0"
    n = len(g.goi)
    kq2, _ = CF.giai_lo([{"ma": "Q", "dang": "Trả lời ngắn", "noi_dung": "Tính"}])
    kiem("trần giải = 0 → không gọi", kq2 == {} and len(g.goi) == n)
    del os.environ["CF_NEURON_GIAI"]


def ca_loi_khoa():
    print("6. Khoá sai quyền (403) → bỏ model đó, không ném lỗi ra việc chính")
    dat_khoa()
    g = GiaRequests(lambda url, b: TraLoi(403, {"success": False, "errors": [{"code": 10000, "message": "Authentication error"}]}))
    CF.requests.post = g
    kq, model = CF.giai_lo([{"ma": "Q", "dang": "TN", "noi_dung": "đề"}])
    kiem("403 → trả rỗng, không ném", kq == {} and model == "")
    kiem("đánh dấu model hỏng cho phần còn lại của lượt", len(CF._TT["model_hong"]) == 3)


class Tab:
    def __init__(self, dong=None):
        self.dong = [CF.COT_SO] + (dong or [])

    def get(self, rng):
        a, b = rng.split(":")
        r0, r1 = int(a[1:]), int("".join(ch for ch in b if ch.isdigit()))
        return [list(x) for x in self.dong[r0 - 1:r1]]

    def update(self, range_name, values, value_input_option=None):
        r = int("".join(ch for ch in range_name.split(":")[0] if ch.isdigit()))
        self.dong[r - 1] = [self.dong[r - 1][0]] + list(values[0])

    def insert_row(self, hang, index=2, value_input_option=None):
        self.dong.insert(index - 1, list(hang))


class Kho:
    def __init__(self, tab):
        self.tab = tab

    def worksheet(self, ten):
        return self.tab


def ca_so_neuron(tmp):
    print("7. Sổ neuron CF_SuDung và cf_su_dung.json")
    dat_khoa()
    hom_nay = CF.ngay_utc()
    tab = Tab([["'" + hom_nay, "1000", "800", "200", "10", "0", "0", "{}", "x"]])
    kho = Kho(tab)
    CF.bat_dau(kho)
    kiem("đọc số đã dùng của lượt trước", abs(CF.da_dung() - 1000) < 1e-6)
    os.environ["CF_NEURON_GIAI"] = "250"
    kiem("trần giải trừ phần giải đã dùng hôm nay", abs(CF.con_lai("giai") - 50) < 1e-6)
    del os.environ["CF_NEURON_GIAI"]
    kiem("phần nhúng chừa lại phần giải chưa dùng (9000 − 1000 − (3500 − 200) = 4700)", abs(CF.con_lai("nhung") - 4700) < 1e-6, )
    CF._ghi_dung("nhung", "@cf/baai/bge-m3", 1_000_000, 0, 200)
    CF.ghi_so(kho)
    kiem("cộng dồn vào dòng hôm nay", abs(float(tab.dong[1][1]) - 2075) < 0.2 and int(tab.dong[1][4]) == 11)
    kiem("ghi theo model (JSON)", json.loads(tab.dong[1][7])["bge-m3"]["goi"] == 1)
    CF.ghi_so(kho)
    kiem("gọi ghi_so lần nữa không cộng trùng", abs(float(tab.dong[1][1]) - 2075) < 0.2)
    p = os.path.join(tmp, "cf.json")
    CF.xuat_json(tab, p)
    d = json.load(open(p, encoding="utf-8"))
    kiem("cf_su_dung.json có số hôm nay, trần, giờ đặt lại", abs(d["da_dung"] - 2075) < 0.2 and d["tran_xuong"] == 9000 and "dat_lai_luc" in d)
    kiem("cf_su_dung.json không chứa khoá / account", "tok-thu" not in open(p, encoding="utf-8").read() and "acc123" not in open(p, encoding="utf-8").read())
    tab2 = Tab([])
    CF.dat_lai()
    CF._ghi_dung("giai", "@cf/zai-org/glm-4.7-flash", 1000, 1000, 200)
    CF.ghi_so(Kho(tab2))
    kiem("ngày mới → chèn dòng mới ở trên", len(tab2.dong) == 2 and tab2.dong[1][0] == "'" + CF.ngay_utc())


def main():
    import tempfile
    goc = CF.requests.post
    try:
        ca_khong_khoa()
        ca_nhung()
        ca_het_han_muc()
        ca_chat_va_giai()
        ca_ngan_sach_giai()
        ca_loi_khoa()
        with tempfile.TemporaryDirectory() as tmp:
            ca_so_neuron(tmp)
    finally:
        CF.requests.post = goc
    if LOI:
        print("\n❌ HỎNG %d ca: %s" % (len(LOI), "; ".join(LOI)))
        sys.exit(1)
    print("\nTẤT CẢ ĐẠT")


if __name__ == "__main__":
    main()
