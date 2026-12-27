/**
 * Cổng Cloudflare cho hệ sinh thái Vật lí Xưởng. Lớp trung gian giữ quyền gọi Workers AI:
 * Apps Script chỉ biết địa chỉ Worker và mã kí CF_WORKER_SECRET, không bao giờ cầm CLOUDFLARE_API_TOKEN.
 * Worker gọi model qua liên kết "AI" của chính tài khoản nên lúc chạy cũng không cần token.
 */
const MODEL = ['@cf/baai/bge-m3', '@cf/baai/bge-reranker-base'];
const LECH_MS = 5 * 60 * 1000, BYTE_TOI_DA = 200 * 1024;
const tra = (ma, d) => new Response(JSON.stringify(d), { status: ma, headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store' } });
const loi = (ma, code, message) => tra(ma, { ok: false, error: { code, message } });

async function dungChuKy(chuoi, hex, khoa) {
  if (!/^[0-9a-f]{64}$/.test(hex || '')) return false;
  const k = await crypto.subtle.importKey('raw', new TextEncoder().encode(khoa), { name: 'HMAC', hash: 'SHA-256' }, false, ['verify']);
  return crypto.subtle.verify('HMAC', k, Uint8Array.from(hex.match(/../g), x => parseInt(x, 16)), new TextEncoder().encode(chuoi));      // so sánh thời gian không đổi
}

export default {
  async fetch(req, env) {
    const u = new URL(req.url);
    if (req.method === 'GET' && u.pathname === '/suc-khoe') return tra(200, { ok: true });
    if (req.method !== 'POST' || u.pathname !== '/v1/run') return loi(404, 'KHONG_CO', 'Không có đường dẫn này.');
    if (!env.CF_WORKER_SECRET || env.CF_WORKER_SECRET.length < 24) return loi(503, 'CHUA_CAU_HINH', 'Worker chưa có CF_WORKER_SECRET.');
    const than = await req.text(), ts = req.headers.get('x-thoi-gian') || '';
    if (than.length > BYTE_TOI_DA) return loi(413, 'QUA_LON', 'Yêu cầu quá lớn.');
    if (!(await dungChuKy(ts + '.' + than, req.headers.get('x-chu-ky'), env.CF_WORKER_SECRET))) return loi(401, 'CHU_KY_SAI', 'Chữ kí không đúng.');
    if (!(Math.abs(Date.now() - Number(ts)) <= LECH_MS)) return loi(401, 'HET_HAN_GOI', 'Gói đã hết hạn.');
    if (env.GIOI_HAN && !(await env.GIOI_HAN.limit({ key: 'download-agent' })).success) return loi(429, 'QUA_NHANH', 'Gọi quá nhanh.');
    let d;
    try { d = JSON.parse(than); } catch { return loi(400, 'YEU_CAU_SAI', 'Thân yêu cầu không phải JSON.'); }
    const { model, input } = d;
    if (!MODEL.includes(model)) return loi(400, 'MODEL_KHONG_DUOC_PHEP', 'Model không nằm trong danh sách cho phép.');
    if (!input || typeof input.query !== 'string' || !Array.isArray(input.contexts) || !input.contexts.length || input.contexts.length > 60) return loi(400, 'YEU_CAU_SAI', 'Thiếu query hoặc contexts.');
    try {
      const result = await env.AI.run(model, { query: input.query, contexts: input.contexts.map(c => ({ text: String(c.text || ' ') })) });
      console.log(JSON.stringify({ model, soDoan: input.contexts.length, ok: true }));                    // nhật kí không chứa nội dung truy vấn hay chữ kí
      return tra(200, { ok: true, result });
    } catch (e) {
      console.log(JSON.stringify({ model, ok: false }));
      return /limit|quota|429|neurons/i.test(String(e && e.message)) ? loi(429, 'HET_HAN_MUC', 'Workers AI hết hạn mức.') : loi(502, 'AI_LOI', 'Workers AI không trả kết quả.');
    }
  }
};
