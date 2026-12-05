// Cloudflare Worker: Telegram Mini App -> GitHub Actions tetikleyici.
// Yalnızca geçerli Telegram initData'sı olan ve ALLOWED_USER_IDS listesindeki kullanıcılar tetikleyebilir.
// Secret'lar:  BOT_TOKEN, GH_TOKEN   |  Vars: ALLOWED_ORIGIN, ALLOWED_USER_IDS, GH_REPO, GH_WORKFLOW, GH_REF

const enc = new TextEncoder();

function json(obj, status, headers) {
  return new Response(JSON.stringify(obj), {
    status,
    headers: { 'Content-Type': 'application/json', ...headers },
  });
}

async function hmac(keyBytes, msg) {
  const key = await crypto.subtle.importKey('raw', keyBytes, { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
  const data = typeof msg === 'string' ? enc.encode(msg) : msg;
  return new Uint8Array(await crypto.subtle.sign('HMAC', key, data));
}

const toHex = (bytes) => Array.from(bytes, (b) => b.toString(16).padStart(2, '0')).join('');

function timingSafeEqual(a, b) {
  if (a.length !== b.length) return false;
  let r = 0;
  for (let i = 0; i < a.length; i++) r |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return r === 0;
}

// https://core.telegram.org/bots/webapps#validating-data-received-via-the-mini-app
async function verifyInitData(initData, botToken) {
  if (!initData || !botToken) return null;
  const params = new URLSearchParams(initData);
  const hash = params.get('hash');
  if (!hash) return null;
  params.delete('hash');
  const dataCheckString = [...params.entries()]
    .sort((a, b) => (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0))
    .map(([k, v]) => `${k}=${v}`)
    .join('\n');
  const secret = await hmac(enc.encode('WebAppData'), botToken);
  const signature = toHex(await hmac(secret, dataCheckString));
  if (!timingSafeEqual(signature, hash)) return null;
  const authDate = Number(params.get('auth_date') || 0);
  if (Date.now() / 1000 - authDate > 86400) return null; // 24 saatten eski oturum
  try {
    return JSON.parse(params.get('user'));
  } catch {
    return null;
  }
}

export default {
  async fetch(req, env) {
    const cors = {
      'Access-Control-Allow-Origin': env.ALLOWED_ORIGIN || '*',
      'Access-Control-Allow-Methods': 'POST, OPTIONS',
      'Access-Control-Allow-Headers': 'Content-Type',
      Vary: 'Origin',
    };
    if (req.method === 'OPTIONS') return new Response(null, { status: 204, headers: cors });
    if (req.method !== 'POST') return json({ error: 'Yalnızca POST' }, 405, cors);

    let body;
    try {
      body = await req.json();
    } catch {
      return json({ error: 'Geçersiz JSON' }, 400, cors);
    }
    const { date, initData } = body || {};
    if (!/^\d{2}-\d{2}-\d{2}$/.test(date || '')) {
      return json({ error: 'Geçersiz tarih (GG-AA-YY olmalı)' }, 400, cors);
    }

    const user = await verifyInitData(initData, env.BOT_TOKEN);
    if (!user) return json({ error: 'Telegram doğrulaması başarısız' }, 401, cors);

    const allowed = (env.ALLOWED_USER_IDS || '').split(',').map((s) => s.trim()).filter(Boolean);
    if (!allowed.includes(String(user.id))) return json({ error: 'Bu işlem için yetkiniz yok' }, 403, cors);

    const url = `https://api.github.com/repos/${env.GH_REPO}/actions/workflows/${env.GH_WORKFLOW || 'update.yml'}/dispatches`;
    const res = await fetch(url, {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${env.GH_TOKEN}`,
        Accept: 'application/vnd.github+json',
        'X-GitHub-Api-Version': '2022-11-28',
        'User-Agent': 'bist-carpan-worker',
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ ref: env.GH_REF || 'main', inputs: { date } }),
    });
    if (res.status !== 204) {
      return json({ error: `GitHub hatası: ${res.status}` }, 502, cors);
    }
    return json({ ok: true }, 202, cors);
  },
};
