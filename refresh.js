// Portfolio Tracker — one-command, read-only, free.
//   node refresh.js
// Reads the wallets/exchanges in config.json, finds every token, prices it live (GeckoTerminal for
// on-chain, Coinbase for Coinbase), shows value + 1h/24h change + P&L, builds portfolio.html, and
// logs a dated snapshot to history.csv. Works on ANY EVM chain (just add its name in config) + Solana
// + Coinbase. Add a coin's chain to config and it just works — even tiny coins other trackers ignore.

const https = require('https');
const fs = require('fs');
const path = require('path');
const { execFileSync } = require('child_process');

const DIR = __dirname;
function loadJSON(f, fallback) { try { return JSON.parse(fs.readFileSync(path.join(DIR, f), 'utf8')); } catch (e) { return fallback; } }
const CFG = loadJSON('config.json', null);
if (!CFG) { console.error('No config.json found. Copy config.example.json to config.json and fill in your wallets.'); process.exit(1); }
const DUST = Number(CFG.dustUsd || 0.30);
const ETHERSCAN_KEY = (() => { try { return fs.readFileSync(path.join(DIR, 'etherscan.key'), 'utf8').trim(); } catch (e) { return null; } })();
const COSTBASIS = CFG.costBasis || {};

// Supported EVM chains. Add more here (Etherscan v2 chainid + GeckoTerminal network) and they just work.
const CHAINS = {
  ethereum: { esId: 1, gt: 'eth', rpc: 'https://eth.llamarpc.com', wnative: '0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2', sym: 'ETH' },
  base: { esId: 8453, gt: 'base', rpc: 'https://mainnet.base.org', wnative: '0x4200000000000000000000000000000000000006', sym: 'ETH' },
  arbitrum: { esId: 42161, gt: 'arbitrum', rpc: 'https://arb1.arbitrum.io/rpc', wnative: '0x82aF49447D8a07e3bd95BD0d56f35241523fBab1', sym: 'ETH' },
  optimism: { esId: 10, gt: 'optimism', rpc: 'https://mainnet.optimism.io', wnative: '0x4200000000000000000000000000000000000006', sym: 'ETH' },
  polygon: { esId: 137, gt: 'polygon_pos', rpc: 'https://polygon-rpc.com', wnative: '0x0d500B1d8E8eF31E21C99d1Db9A6444d3ADf1270', sym: 'POL' },
  bsc: { esId: 56, gt: 'bsc', rpc: 'https://bsc-dataseed.binance.org', wnative: '0xbb4CDb9CBd36B01bD1cBaEBF2De08d9173bc095c', sym: 'BNB' },
  avalanche: { esId: 43114, gt: 'avax', rpc: 'https://api.avax.network/ext/bc/C/rpc', wnative: '0xB31f66AA3C1e785363F0875A1B74E27b85FD66c7', sym: 'AVAX' },
};
const SOL_RPC = 'api.mainnet-beta.solana.com';
const SPL_PROGRAMS = ['TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA', 'TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb'];
const WSOL = 'So11111111111111111111111111111111111111112';

function getJSON(host, p, headers) {
  return new Promise((res, rej) => {
    const req = https.get({ hostname: host, path: p, headers: { 'User-Agent': 'Mozilla/5.0', Accept: 'application/json', ...(headers || {}) }, timeout: 18000 }, (r) => {
      let d = ''; r.on('data', (c) => (d += c));
      r.on('end', () => { try { res(JSON.parse(d)); } catch (e) { rej(new Error('bad json ' + host)); } });
    });
    req.on('timeout', () => req.destroy(new Error('timeout'))); req.on('error', rej);
  });
}
function rpcPost(url, method, params) {
  return new Promise((res, rej) => {
    const u = new URL(url);
    const body = JSON.stringify({ jsonrpc: '2.0', id: 1, method, params });
    const req = https.request({ hostname: u.hostname, path: u.pathname || '/', method: 'POST', timeout: 18000, headers: { 'Content-Type': 'application/json', 'Content-Length': Buffer.byteLength(body) } }, (r) => {
      let d = ''; r.on('data', (c) => (d += c));
      r.on('end', () => { try { res(JSON.parse(d).result); } catch (e) { rej(new Error('bad rpc')); } });
    });
    req.on('timeout', () => req.destroy(new Error('timeout'))); req.on('error', rej); req.write(body); req.end();
  });
}
const esGet = (chainid, params) => getJSON('api.etherscan.io', `/v2/api?chainid=${chainid}&${params}&apikey=${ETHERSCAN_KEY}`);
async function evmBalanceOf(rpc, contract, addrNo0x) {
  try { const hex = await rpcPost(rpc, 'eth_call', [{ to: contract, data: '0x70a08231000000000000000000000000' + addrNo0x }, 'latest']); return BigInt(hex && hex !== '0x' ? hex : '0x0'); }
  catch (e) { return 0n; }
}

// GeckoTerminal live price + 1h/24h change, throttled (~30/min free limit) with last-good cache.
const LIVE_CACHE = path.join(DIR, 'live_price_cache.json');
let liveCache = loadJSON('live_price_cache.json', {});
let lastGT = 0;
async function gtToken(gtNet, addr) {
  const key = gtNet + ':' + addr.toLowerCase();
  for (let i = 0; i < 4; i++) {
    const wait = 2100 - (Date.now() - lastGT); if (wait > 0) await new Promise((r) => setTimeout(r, wait)); lastGT = Date.now();
    try {
      const j = await getJSON('api.geckoterminal.com', `/api/v2/networks/${gtNet}/tokens/${addr}?include=top_pools`);
      const a = j && j.data && j.data.attributes;
      if (a && a.price_usd != null) {
        const pc = j.included && j.included[0] && j.included[0].attributes && j.included[0].attributes.price_change_percentage;
        const r = { price: Number(a.price_usd), ch1h: pc && pc.h1 != null ? Number(pc.h1) : null, ch24h: pc && pc.h24 != null ? Number(pc.h24) : null };
        liveCache[key] = r; try { fs.writeFileSync(LIVE_CACHE, JSON.stringify(liveCache)); } catch (e) {}
        return r;
      }
    } catch (e) {}
    await new Promise((r) => setTimeout(r, 900 * (i + 1)));
  }
  return liveCache[key] || { price: null, ch1h: null, ch24h: null };
}

const positions = [];
function add(p) { if (p.value >= DUST) positions.push(p); }

async function scanEvmChain(name, address) {
  const c = CHAINS[name]; if (!c) { console.error('  (skip) unknown chain: ' + name); return; }
  const addrNo0x = address.slice(2).toLowerCase();
  // native coin
  try {
    const wei = BigInt(await rpcPost(c.rpc, 'eth_getBalance', [address, 'latest']) || '0x0');
    const qty = Number(wei) / 1e18;
    if (qty > 0) { const t = await gtToken(c.gt, c.wnative); if (t.price) add({ source: cap(name), asset: c.sym, qty, price: t.price, value: qty * t.price, ch1h: t.ch1h, ch24h: t.ch24h, gas: true, ...cb(name, c.sym, null, qty, qty * t.price) }); }
  } catch (e) {}
  // tokens (needs Etherscan key to discover what the wallet holds)
  if (!ETHERSCAN_KEY) { console.error('  (no etherscan.key — ' + name + ' tokens skipped, native only)'); return; }
  const seen = {};
  for (let page = 1; page <= 5; page++) {
    let r; try { r = await esGet(c.esId, `module=account&action=tokentx&address=${address}&page=${page}&offset=1000&sort=desc`); } catch (e) { break; }
    if (!r || r.status !== '1' || !Array.isArray(r.result)) break;
    for (const t of r.result) { const a = (t.contractAddress || '').toLowerCase(); if (a && !seen[a]) seen[a] = { sym: t.tokenSymbol || '?', dec: parseInt(t.tokenDecimal || '18') }; }
    if (r.result.length < 1000) break;
    if (Object.keys(seen).length > 400) break;
  }
  for (const [addr, meta] of Object.entries(seen)) {
    const bal = await evmBalanceOf(c.rpc, addr, addrNo0x);
    if (bal <= 0n) continue;
    const qty = Number(bal) / 10 ** meta.dec;
    const t = await gtToken(c.gt, addr);
    if (!t.price) continue;
    const value = qty * t.price;
    add({ source: cap(name), asset: meta.sym, qty, price: t.price, value, ch1h: t.ch1h, ch24h: t.ch24h, ...cb(name, meta.sym, addr, qty, value) });
  }
}

async function scanSolana(address) {
  let tokens = [];
  try {
    const bal = await rpcPost('https://' + SOL_RPC, 'getBalance', [address]);
    const solQty = (bal || 0) / 1e9;
    if (solQty > 0) { const t = await gtToken('solana', WSOL); if (t.price) add({ source: 'Solana', asset: 'SOL', qty: solQty, price: t.price, value: solQty * t.price, ch1h: t.ch1h, ch24h: t.ch24h, gas: true, ...cb('solana', 'SOL', null, solQty, solQty * t.price) }); }
  } catch (e) {}
  for (const prog of SPL_PROGRAMS) {
    try { const r = await rpcPost('https://' + SOL_RPC, 'getTokenAccountsByOwner', [address, { programId: prog }, { encoding: 'jsonParsed' }]); for (const a of (r && r.value) || []) { const info = a.account.data.parsed.info; const qty = info.tokenAmount.uiAmount || 0; if (qty > 0) tokens.push({ mint: info.mint, qty }); } } catch (e) {}
  }
  for (const tk of tokens) {
    const t = await gtToken('solana', tk.mint);
    if (!t.price) continue;
    const value = tk.qty * t.price;
    add({ source: 'Solana', asset: (t.symbol || tk.mint.slice(0, 5)), qty: tk.qty, price: t.price, value, ch1h: t.ch1h, ch24h: t.ch24h, ...cb('solana', tk.mint, tk.mint, tk.qty, value) });
  }
}

// Cost basis from config.costBasis['chain:contractOrMint'] (avg buy price). Coinbase brings its own.
function cb(chain, sym, contract, qty, value) {
  const k1 = contract ? `${chain}:${contract.toLowerCase()}` : `${chain}:${sym}`;
  const avg = COSTBASIS[k1] != null ? Number(COSTBASIS[k1]) : (COSTBASIS[`${chain}:${sym}`] != null ? Number(COSTBASIS[`${chain}:${sym}`]) : null);
  if (avg == null) return { avgEntry: null, costBasis: null, pnl: null };
  return { avgEntry: avg, costBasis: avg * qty, pnl: value - avg * qty };
}
const cap = (s) => s.charAt(0).toUpperCase() + s.slice(1);

(async () => {
  if (CFG.evm && CFG.evm.address && /^0x[0-9a-fA-F]{40}$/.test(CFG.evm.address)) {
    for (const chain of CFG.evm.chains || []) { console.error('Scanning ' + chain + '...'); await scanEvmChain(chain, CFG.evm.address); }
  }
  if (CFG.solana && CFG.solana.address) { console.error('Scanning Solana...'); await scanSolana(CFG.solana.address); }
  if (CFG.coinbase) {
    console.error('Reading Coinbase...');
    try {
      const cbp = JSON.parse(execFileSync('node', [path.join(DIR, 'coinbase.js'), String(DUST)], { maxBuffer: 16 * 1024 * 1024, timeout: 120000 }).toString());
      for (const p of cbp.positions || []) add({ source: 'Coinbase', asset: p.asset, qty: p.qty, price: p.qty ? p.value / p.qty : 0, value: p.value, avgEntry: p.avgEntry, costBasis: p.costBasis, pnl: p.pnl, ch1h: p.ch1h, ch24h: p.ch24h });
    } catch (e) { console.error('  (coinbase read failed: ' + e.message.split('\n')[0] + ')'); }
  }

  const totalValue = positions.reduce((s, p) => s + p.value, 0);
  const invested = positions.reduce((s, p) => s + (p.costBasis || 0), 0);
  const pnl = positions.reduce((s, p) => s + (p.pnl || 0), 0);
  const pnlPct = invested ? (pnl / invested) * 100 : 0;
  const now = new Date();
  const stamp = now.toISOString().slice(0, 16).replace('T', ' ') + ' UTC';

  const f0 = (n) => '$' + Math.round(n).toLocaleString('en-US');
  console.log(`\nPORTFOLIO  ${stamp}`);
  console.log(`Total value: ${f0(totalValue)}   P&L (where cost basis known): ${f0(pnl)}\n`);
  const sources = [...new Set(positions.map((p) => p.source))];
  for (const src of sources) {
    const rows = positions.filter((p) => p.source === src).sort((a, b) => b.value - a.value);
    console.log(`${src}  ${f0(rows.reduce((s, p) => s + p.value, 0))}`);
    for (const p of rows) { const fc = (n) => n == null ? '—' : (n >= 0 ? '+' : '') + n.toFixed(1) + '%'; console.log(`  ${p.asset.padEnd(10)} ${f0(p.value).padStart(11)}  1h ${fc(p.ch1h).padStart(7)}  24h ${fc(p.ch24h).padStart(7)}`); }
  }

  fs.writeFileSync(path.join(DIR, 'portfolio.html'), renderHTML(positions, { totalValue, invested, pnl, pnlPct, stamp }));
  const hp = path.join(DIR, 'history.csv');
  const today = now.toISOString().slice(0, 10);
  const line = `${today},${Math.round(totalValue)},${Math.round(invested)},${Math.round(pnl)},${pnlPct.toFixed(1)}`;
  let lines = []; try { lines = fs.readFileSync(hp, 'utf8').split('\n').filter(Boolean); } catch (e) {}
  if (!lines.length) lines = ['date,total_value_usd,invested_usd,pnl_usd,pnl_pct'];
  lines = lines.filter((l) => l.startsWith('date,') || !l.startsWith(today + ','));
  lines.push(line);
  fs.writeFileSync(hp, lines.join('\n') + '\n');
  console.log(`\nDashboard: open portfolio.html  ·  snapshot logged to history.csv`);
})().catch((e) => { console.error('ERR', e.message); process.exit(1); });

function renderHTML(positions, t) {
  const fUSD = (n) => (n < 0 ? '−$' : '$') + Math.abs(n).toLocaleString('en-US', { maximumFractionDigits: n !== 0 && Math.abs(n) < 1 ? 4 : 0 });
  const fQty = (n) => n >= 1e6 ? (n / 1e6).toFixed(2) + 'M' : n.toLocaleString('en-US', { maximumFractionDigits: n < 1 ? 6 : (n < 1000 ? 2 : 0) });
  const fPrice = (n) => '$' + (n >= 1 ? n.toLocaleString('en-US', { maximumFractionDigits: 2 }) : Number(n).toPrecision(3));
  const fPct = (n) => (n >= 0 ? '+' : '−') + Math.abs(n).toFixed(1) + '%';
  const cls = (n) => (n > 0 ? 'pos' : n < 0 ? 'neg' : 'mut');
  const fChg = (n) => (n == null || isNaN(n)) ? '<span class="mut">—</span>' : `<span class="${cls(n)}">${(n >= 0 ? '+' : '−') + Math.abs(n).toFixed(1) + '%'}</span>`;
  const DOTS = ['#2f6fed', '#4f86f7', '#15356e', '#8a7cf0', '#e0a83d', '#12a150', '#5b8cff'];
  const sources = [...new Set(positions.map((p) => p.source))].sort((a, b) =>
    positions.filter((p) => p.source === b).reduce((s, p) => s + p.value, 0) - positions.filter((p) => p.source === a).reduce((s, p) => s + p.value, 0));
  let sections = '';
  sources.forEach((src, si) => {
    const rows = positions.filter((p) => p.source === src).sort((a, b) => b.value - a.value);
    const av = rows.reduce((s, p) => s + p.value, 0);
    const apnl = rows.reduce((s, p) => s + (p.pnl || 0), 0);
    let body = '';
    for (const p of rows) {
      const avg = p.avgEntry == null ? '<span class="mut">—</span>' : fPrice(p.avgEntry);
      const inv = p.costBasis == null ? '<span class="mut">—</span>' : fUSD(p.costBasis);
      const pl = p.pnl == null ? '<span class="mut">—</span>' : `<span class="${cls(p.pnl)}">${fUSD(p.pnl)}</span>`;
      const plp = p.pnl == null || !p.costBasis ? '<span class="mut">—</span>' : `<span class="${cls(p.pnl)}">${fPct((p.pnl / p.costBasis) * 100)}</span>`;
      const tag = p.gas ? ' <span class="gas">gas</span>' : '';
      body += `<tr><td class="sym">${p.asset}${tag}</td><td>${fQty(p.qty)}</td><td>${avg}</td><td>${inv}</td><td>${fPrice(p.price)}</td><td>${fChg(p.ch1h)}</td><td>${fChg(p.ch24h)}</td><td class="val">${fUSD(p.value)}</td><td>${pl}</td><td>${plp}</td></tr>`;
    }
    sections += `<section class="acct"><div class="ah"><span class="dot" style="background:${DOTS[si % DOTS.length]}"></span><span class="an">${src}</span><span class="av">${fUSD(av)}<span class="apnl ${cls(apnl)}">${apnl ? fUSD(apnl) : ''}</span></span></div>
      <div class="scroll"><table><thead><tr><th>Asset</th><th>Qty</th><th>Avg buy</th><th>Invested</th><th>Price</th><th>1h</th><th>24h</th><th>Value</th><th>P&amp;L</th><th>%</th></tr></thead><tbody>${body}</tbody></table></div></section>`;
  });
  return `<title>Portfolio</title>
<style>
 :root{--bg:#f4f8fe;--card:#fff;--ink:#0c1526;--navy:#15356e;--blue:#2f6fed;--blue-soft:#e9f1ff;--line:#e7edf6;--soft:#f6f9fd;--mut:#6c7a92;--pos:#12a150;--neg:#e5484d;}
 *{box-sizing:border-box}.wrap{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Inter,Roboto,Helvetica,Arial,sans-serif;color:var(--ink);background:var(--bg);padding:30px 22px 44px;max-width:1080px;margin:0 auto;-webkit-font-smoothing:antialiased}
 .top{display:flex;justify-content:space-between;align-items:flex-end;gap:14px;flex-wrap:wrap;margin-bottom:22px}
 .brand h1{font-size:25px;font-weight:800;letter-spacing:-.5px;margin:0;color:var(--navy)}.chips{margin-top:9px;display:flex;gap:6px;flex-wrap:wrap}
 .chip{font-size:11px;font-weight:600;color:var(--blue);background:var(--blue-soft);border-radius:999px;padding:4px 11px}.stamp{font-size:12px;color:var(--mut)}
 .cards{display:grid;grid-template-columns:1.25fr 1fr 1fr;gap:14px;margin-bottom:26px}@media(max-width:640px){.cards{grid-template-columns:1fr}}
 .card{background:var(--card);border:1px solid var(--line);border-radius:18px;padding:18px 20px;box-shadow:0 1px 2px rgba(18,42,86,.04),0 8px 22px rgba(18,42,86,.05)}
 .card.hero{background:linear-gradient(180deg,#eef5ff,#fff);border-color:#dae7fb}
 .card .label{color:var(--mut);font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:.6px}.card .big{font-size:31px;font-weight:800;margin-top:8px;letter-spacing:-.7px;color:var(--navy)}
 .card .big.pos{color:var(--pos)}.card .big.neg{color:var(--neg)}.card .small{font-size:13px;margin-top:5px;color:var(--mut)}.card .small.pos{color:var(--pos)}.card .small.neg{color:var(--neg)}
 .pos{color:var(--pos)}.neg{color:var(--neg)}.mut{color:var(--mut)}
 .acct{background:var(--card);border:1px solid var(--line);border-radius:18px;margin-bottom:16px;box-shadow:0 1px 2px rgba(18,42,86,.04),0 8px 22px rgba(18,42,86,.04);overflow:hidden}
 .ah{display:flex;align-items:center;gap:9px;padding:15px 18px 13px}.dot{width:9px;height:9px;border-radius:50%;flex:none}.an{font-size:15px;font-weight:700;color:var(--navy)}
 .av{margin-left:auto;font-size:14px;font-weight:700;color:var(--ink)}.apnl{font-weight:600;font-size:12px;margin-left:8px}
 .scroll{overflow-x:auto}table{width:100%;border-collapse:collapse;font-size:13px;min-width:790px}
 th,td{padding:10px 14px;text-align:right;white-space:nowrap}th{color:var(--mut);font-weight:600;font-size:10.5px;text-transform:uppercase;letter-spacing:.5px;background:var(--soft);border-top:1px solid var(--line);border-bottom:1px solid var(--line)}
 td{border-bottom:1px solid var(--line);color:var(--ink)}tbody tr:last-child td{border-bottom:none}tbody tr:hover td{background:#f3f8ff}
 td:first-child,th:first-child{text-align:left;padding-left:18px}.sym{font-weight:700;color:var(--navy)}.val{font-weight:700}
 .gas{font-size:9px;font-weight:700;color:var(--mut);background:var(--soft);border:1px solid var(--line);border-radius:5px;padding:1px 5px;margin-left:6px;vertical-align:middle;text-transform:uppercase}
 .foot{font-size:11px;color:var(--mut);margin-top:8px;line-height:1.55}
</style>
<div class="wrap">
 <div class="top"><div class="brand"><h1>Portfolio</h1><div class="chips">${sources.map((s) => `<span class="chip">${s}</span>`).join('')}</div></div><div class="stamp">${t.stamp}</div></div>
 <div class="cards">
   <div class="card hero"><div class="label">Total Value</div><div class="big">${fUSD(t.totalValue)}</div><div class="small">across all accounts · incl. gas</div></div>
   <div class="card"><div class="label">Invested</div><div class="big">${fUSD(t.invested)}</div><div class="small">where cost basis is known</div></div>
   <div class="card"><div class="label">Unrealized P&amp;L</div><div class="big ${cls(t.pnl)}">${fUSD(t.pnl)}</div><div class="small ${cls(t.pnl)}">${t.invested ? fPct(t.pnlPct) : ''}</div></div>
 </div>
 ${sections}
 <div class="foot">1h / 24h are live rolling market price changes. Prices: GeckoTerminal (on-chain) + Coinbase. Cost basis: Coinbase from its API; on-chain from your config (optional). Dust under $${t && DUST} hidden.</div>
</div>`;
}
