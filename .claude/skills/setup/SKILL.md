---
name: setup
description: Guided one-time setup for the CoinPicks AI Altcoin Research Engine. Use when the user says "set up", "get started", "install", "begin", drops the engine zip in, or it's their first time. Installs uv, registers the data server at user (global) scope so tools load in every session, loads the framework from Skool, runs a first scan.
---

# Setup the CoinPicks AI Altcoin Research Engine

**First, present `SOP.md`** as the user's starter checklist, then work it top to bottom — doing every step you can automatically and marking each item ✅ done / ❌ needs them / ⏭️ optional. Run the **FIRST-TIME SETUP** sequence in the root `CLAUDE.md` as the detailed "how," step by step, checking in with the user. Do not paste all steps at once. Summary:

**⚠️ This engine does NOT score. Never output Narrative /31, Team /10, or any points tally — research is angle-first prose. See `doctrine/HOW-RESEARCH-ACTUALLY-WORKS.md`.**

0. **Show the SOP. Check the one prerequisite:** is **Claude for Chrome** installed + logged in (needed for the live Diamond DB + LinkedIn team research)? Community login is OPTIONAL — the methodology + examples ship in the zip. Then ask about **bypass permissions** (optional, smoother).
1. Detect OS. Do NOT ask them to install Python.
2. Install `uv` if missing (the only thing to install; it auto-provides Python 3.12 + the server's packages). On Windows, watch for the stale-symlink error and clear it if it appears.
3. **Register the data server at USER (global) scope** so the data tools load in EVERY session (the key fix for the silent "tools never loaded" failure). Prefer `claude mcp add coinpicks-data --scope user -- <uv> run --python 3.12 --quiet --with "mcp[cli]>=1.2" --with "httpx>=0.27" python "<ABS server.py path>"`. If it already exists, repoint it to the current folder. If no `claude` CLI, carefully add/update the entry under the top-level `mcpServers` in `~/.claude.json` (back it up first). The server is **already bundled** in the zip (`mcp-server/server.py`) — nothing to download.
3b. **No API keys.** The engine is keyless out of the box — GeckoTerminal, CoinGecko (public tier), DexScreener, DefiLlama, on-chain RPC, and TON all work with no key. Do NOT set up or ask for any keys. (CoinMarketCap is off by default; optional free key documented in TROUBLESHOOT for heavy users only.)
4. Have the user **fully quit and reopen Claude Code once**, then confirm by calling `mcp__coinpicks-data__cg_global` — ideally from a folder that is NOT the engine folder, to prove the global registration works everywhere. Don't proceed until it works.
5. **Methodology is already loaded** — it ships in the zip (`framework/COINPICKS-METHOD.md` + `doctrine/` + `examples/`). Nothing to scrape. Just confirm it's ready. (OPTIONAL: if the user wants the latest course version, follow `framework/FRAMEWORK-SETUP.md` to pull it from their community via the browser — a refresh, never required.)
6. Run one live proof scan that finishes in a single call (e.g. trending on Solana) and show it.

Then hand off to the standing research behavior in `CLAUDE.md` — which begins by reading `doctrine/HOW-RESEARCH-ACTUALLY-WORKS.md` (angle-driven, no numeric scoring, never disqualify on team). Keep it plain-language and friendly.
