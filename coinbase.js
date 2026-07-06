// Coinbase reader (read-only). Pulls balances, cost basis, P&L from the Coinbase Advanced Trade API,
// plus live 1h/24h price change from public candles. Reads your API key from ./coinbase.json.
// Outputs JSON: { total_value, positions:[{asset, qty, value, avgEntry, costBasis, pnl, ch1h, ch24h}] }
// Never makes a trade/withdrawal — only GET requests.

const crypto = require('crypto');
const https = require('https');
const fs = require('fs');
const path = require('path');

const DUST = Number(process.argv[2] || 0.30);
const HOST = 'api.coinbase.com';
let creds;
try { creds = JSON.parse(fs.readFileSync(path.join(__dirname, 'coinbase.json'), 'utf8')); }
catch (e) { console.log(JSON.stringify({ total_value: 0, positions: [], note: 'no coinbase.json — skipping Coinbase' })); process.exit(0); }
const keyName = creds.name, privateKey = creds.privateKey;

const b64url = (i) => Buffer.from(i).toString('base64').replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
function makeJwt(iss, method, p) {
  const now = Math.floor(Date.now() / 1000);
  const header = { alg: 'ES256', kid: keyName, typ: 'JWT', nonce: crypto.randomBytes(16).toString('hex') };
  const payload = { sub: keyName, iss, nbf: now, exp: now + 120, uri: `${method} ${HOST}${p}` };
  const si = b64url(JSON.stringify(header)) + '.' + b64url(JSON.stringify(payload));
  const sig = crypto.sign('SHA256', Buffer.from(si), { key: privateKey, dsaEncoding: 'ieee-p1363' });
  return si + '.' + b64url(sig);
}
function rawGet(p, headers) {
  return new Promise((res, rej) => {
    const req = https.request({ hostname: HOST, path: p, method: 'GET', timeout: 20000, headers }, (r) => {
      let d = ''; r.on('data', (c) => (d += c)); r.on('end', () => res({ status: r.statusCode, body: d }));
    });
    req.on('timeout', () => req.destroy(new Error('timeout'))); req.on('error', rej); req.end();
  });
}
async function authGet(p) {
  const clean = p.split('?')[0];
  for (const iss of ['cdp', 'coinbase-cloud']) {
    const jwt = makeJwt(iss, 'GET', clean);
    const r = await rawGet(p, { Authorization: 'Bearer ' + jwt, 'Content-Type': 'application/json' });
    if (r.status !== 401) return r;
  }
  return { status: 401, body: 'unauthorized' };
}
const pubGet = (p) => rawGet(p, { 'Content-Type': 'application/json' });
const num = (x) => (x == null ? 0 : typeof x === 'object' ? parseFloat(x.value || 0) : parseFloat(x));

// 1h / 24h % from public hourly candles (no auth, no symbol→id mapping needed).
async function change(sym) {
  for (const quote of ['USD', 'USDC']) {
    try {
      const end = Math.floor(Date.now() / 1000), start = end - 26 * 3600;
      const r = await pubGet(`/api/v3/brokerage/market/products/${sym}-${quote}/candles?start=${start}&end=${end}&granularity=ONE_HOUR&limit=26`);
      if (r.status !== 200) continue;
      const c = (JSON.parse(r.body).candles || []).map((x) => Number(x.close)); // newest-first
      if (c.length < 2) continue;
      const now = c[0];
      const h1 = c[1] ? (now - c[1]) / c[1] * 100 : null;
      const ref24 = c[24] != null ? c[24] : c[c.length - 1];
      const h24 = ref24 ? (now - ref24) / ref24 * 100 : null;
      return { ch1h: h1, ch24h: h24 };
    } catch (e) {}
  }
  return { ch1h: null, ch24h: null };
}

(async () => {
  const pr = await authGet('/api/v3/brokerage/portfolios');
  if (pr.status !== 200) { console.log(JSON.stringify({ total_value: 0, positions: [], error: 'coinbase auth failed (' + pr.status + ')' })); process.exit(0); }
  const ports = (JSON.parse(pr.body).portfolios || []).filter((p) => !p.deleted);
  let raw = [];
  for (const p of ports) {
    const br = await authGet(`/api/v3/brokerage/portfolios/${p.uuid}`);
    if (br.status !== 200) continue;
    for (const s of (JSON.parse(br.body).breakdown || {}).spot_positions || []) {
      raw.push({ asset: s.asset, qty: num(s.total_balance_crypto), value: num(s.total_balance_fiat), avgEntry: num(s.average_entry_price), costBasis: num(s.cost_basis), pnl: num(s.unrealized_pnl) });
    }
  }
  raw = raw.filter((x) => x.value >= DUST).sort((a, b) => b.value - a.value);
  const positions = [];
  for (const x of raw) {
    const ch = x.asset === 'USDC' || x.asset === 'USD' ? { ch1h: 0, ch24h: 0 } : await change(x.asset);
    positions.push({ ...x, ch1h: ch.ch1h, ch24h: ch.ch24h });
  }
  console.log(JSON.stringify({ total_value: positions.reduce((s, x) => s + x.value, 0), positions }, null, 2));
})().catch((e) => { console.log(JSON.stringify({ total_value: 0, positions: [], error: e.message })); process.exit(0); });
