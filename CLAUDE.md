# Portfolio Tracker — instructions for Claude Code (the AI)

You are helping a non-technical user set up and run a personal crypto portfolio tracker. It is **read-only** and **free**. Your job is to make setup painless: ask for what you need, put it in the right files, run it, and show them the dashboard. Be friendly and concrete. Never make a trade or a withdrawal — everything here is GET/read-only.

## What this does
Reads the user's wallets and exchange accounts, finds every coin, prices it live, and builds a clean dashboard (`portfolio.html`) showing each coin's amount, price, **1h / 24h change**, value, and **P&L**. It works on **any EVM chain** (Ethereum, Base, Arbitrum, BSC, Polygon, etc.), **Solana**, and **Coinbase**. It captures even tiny coins that mainstream trackers ignore.

## Files
- `refresh.js` — the main program. Run with `node refresh.js`. Writes `portfolio.html`.
- `coinbase.js` — reads Coinbase (only used if the user has Coinbase).
- `config.json` — the user's settings (wallets + chains). **They create this** by copying `config.example.json`.
- `etherscan.key` — a free Etherscan API key (one line). Needed to detect EVM tokens.
- `coinbase.json` — a read-only Coinbase API key (only if they use Coinbase).
- `history.csv`, `portfolio.html`, `*cache*.json` — generated; ignored by git.

## Setup flow — walk the user through this
1. **Check Node.js** is installed: `node --version`. If missing, point them to https://nodejs.org (LTS).
2. **Create config**: copy `config.example.json` to `config.json`. Ask the user:
   - Their **EVM wallet address** (the `0x…` one) and which **chains** to check (default: ethereum, base, arbitrum, optimism, polygon, bsc). Put these in `config.evm`.
   - Their **Solana address** (if any) → `config.solana.address`. Leave blank if none.
   - Whether they use **Coinbase** → set `config.coinbase` to `true`/`false`.
   - Leave a wallet section blank/empty if they don't have it.
3. **Etherscan key** (needed to list EVM tokens — free, ~2 min): tell them to make a free account at https://etherscan.io/register, then create a key at https://etherscan.io/myapikey. One key works on **all** EVM chains. Save it into a file named `etherscan.key` (just the key, nothing else).
4. **Coinbase key** (only if they use Coinbase): in Coinbase → Settings → API, create a key with **View/read-only** permission ONLY (never Trade or Withdraw). Save the key name + EC private key into `coinbase.json` like:
   ```json
   { "name": "organizations/.../apiKeys/...", "privateKey": "-----BEGIN EC PRIVATE KEY-----\n...\n-----END EC PRIVATE KEY-----\n" }
   ```
   ⚠️ Treat this like a password. It stays on their machine; `.gitignore` already keeps it out of any repo.
5. **Run it**: `node refresh.js`. Then open `portfolio.html` in a browser.

## Cost basis & P&L (optional)
- **Coinbase P&L is automatic** (the API provides cost basis).
- **On-chain P&L** needs a cost basis, because the blockchain only knows what they hold now, not what they paid. Two ways:
  - The user types it into `config.json` → `costBasis`, keyed by `"chain:contractAddress"` (or `"chain:SYMBOL"`), value = average buy price in USD. Example: `"base:0x0b3e…": 0.75`.
  - **You can reconstruct it** on request: read the wallet's swap history (Etherscan `tokentx`/`txlist` for EVM, `getSignaturesForAddress` + `getTransaction` for Solana), figure out what they paid per buy (stablecoins = $1; ETH/SOL = the price at that trade's minute via GeckoTerminal OHLCV), average it, and write the result into `config.costBasis`.
- If no cost basis is set, that coin simply shows value only (no P&L) — that's fine.

## Adding ANY new chain
This works on any chain — you just connect that chain's API. To add one (say a brand-new L2):
1. Add an entry to the `CHAINS` map in `refresh.js`: its Etherscan v2 `chainid`, its GeckoTerminal network id, a public RPC URL, the wrapped-native token address, and the native symbol.
2. Add the chain's name to `config.evm.chains`.
That's it — it will track holdings, prices, and 1h/24h on that chain too.

## Troubleshooting
- **A coin shows no price / drops out**: GeckoTerminal's free tier allows ~30 calls/minute. If the user runs refresh many times fast, some calls get rate-limited — just wait a minute and run once. A last-good-price cache (`live_price_cache.json`) cushions this so holdings don't vanish.
- **EVM tokens missing**: make sure `etherscan.key` exists and has a valid key.
- **Coinbase empty**: confirm `coinbase.json` is present and the key has View permission.

Keep it simple. The user will learn the rest by using it. When in doubt, run `node refresh.js` and read the console output — it says what it's doing.
