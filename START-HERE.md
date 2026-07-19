# 🚀 START HERE — CoinPicks AI Altcoin Research Engine

An AI analyst that scans live crypto data and finds altcoins using the CoinPicks framework, running on your own computer, free, with **no API keys** — it works out of the box.

This assumes you already have **Claude Code** installed (see the community's setup section if not). First-time setup takes about **10–20 minutes**, most of it loading the research framework.

---

## STEP 1 — Drop the zip into Claude Code and ask it to set up

In a **new Claude Code session**, drag in the CoinPicks research engine zip and send:

> **`Unzip this and set up the CoinPicks research engine, then walk me through it.`**

---

## STEP 2 — Let it set up (it does the work; you get a checklist)

Claude will **first open your SOP (`SOP.md`) — a starter checklist** — and then work down it, doing everything it can for you and marking each item done / needs-you / optional. Along the way it will:
1. **Check the one thing that's on you:** is the **Claude for Chrome extension** installed and logged in? (It's used to read the live research database and to research teams on LinkedIn.) If not, install it and log in. *Logging into your CoinPicks community is optional* — the full methodology and example reports already ship inside the zip.
2. Unzip the engine into one normal local folder. Recommended: `C:\CoinPicks\coinpicks-ai-altcoin-research-engine` on Windows, or `~/CoinPicks/coinpicks-ai-altcoin-research-engine` on Mac.
3. Ask whether you've turned on **bypass permissions** (so you're not clicking "Allow" on every step — recommended, optional).
4. Install a small helper (`uv`, which silently provides Python and runs the data server that's already bundled in the zip).
5. **Register the data tools globally** so they work in *every* Claude Code session, not just one folder. (This is the step that used to fail silently — it's fixed now.)
6. **No API keys to set up.** The engine is keyless out of the box — GeckoTerminal, CoinGecko, DexScreener, DefiLlama and the rest all work with no signup and no keys. Nothing to download. (Heavy users can *optionally* add a free CoinGecko key later for more speed; it's not part of setup. See TROUBLESHOOT.md.)
7. Have you **fully quit and reopen Claude Code once** so the tools load, then confirm they're live by pulling the current crypto market cap (ideally from a different folder, to prove they work everywhere).
8. Confirm the **methodology is ready** — it ships inside the zip, so there's nothing to download or scrape. (If you ever want the very latest course version, Claude can optionally pull it from your community later — not required.)

---

## STEP 3 — Use it from any session (this is "the app")

There's no app to launch. After setup, open **any** Claude Code session and just ask:

- "Use my altcoin research engine to find 50 coins outperforming the market today, give me the top 10 I'd like based on the CoinPicks system."
- "Find coins that ran up recently then pulled back, with public teams."
- "Show me what's trending on Solana right now."

Want the full Windows/Mac checklist? See **SETUP-CHECKLIST.md**.

Stuck? See **TROUBLESHOOT.md**.
