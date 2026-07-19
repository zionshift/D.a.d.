# Future Ideas (researched, not yet built)

Notes on things worth considering for a later version of the engine. Nothing here is wired in yet.

## 1. CoinMarketCap DEX API (item 25)

**What it is:** Separate from the standard CMC market-data API (the `cmc_*` tools the engine uses now, which hit `/v1/cryptocurrency/...` for quotes and listings), CoinMarketCap also publishes a **DEX API** — roughly 17 on-chain endpoints covering DEX **pairs, pools, token details, holders, and OHLCV/chart data** across decentralized markets. Both the standard API and the DEX API are included in the **same free tier** (the free Basic plan, and a keyless trial-pro path), so one free CMC key reaches both.

**Is it different from the regular CMC API?** Yes — different endpoint family, on-chain/DEX-focused rather than aggregate market data. It's CMC's answer to GeckoTerminal / DexScreener.

**Would it improve the engine?** Marginally, as a **cross-check**, not a new capability. The engine already gets pool/liquidity/OHLCV from **GeckoTerminal** and cross-chain pairs from **DexScreener**, plus holder/contract truth from on-chain RPC. The CMC DEX API overlaps all of that. The realistic value:
- A third independent source to reconcile when GeckoTerminal and DexScreener disagree on a pool's liquidity.
- CMC's holder data could complement the on-chain holder picture.

**Recommendation:** Not required for v1. If added later, wire it as a few extra `cmc_dex_*` tools in `mcp-server/server.py` (same `CMC_API_KEY`, different base path) and treat it as a Tier-2 cross-check source, not a primary discovery engine. Watch the free-tier call budget — DEX endpoints can be credit-heavy.

## 2. Notion connection for members to query the existing research DB (item 45)

**The ask:** Could members connect to the CoinPicks research database (the tiered Notion DBs of already-researched coins) and ask their Claude questions about tokens, getting back research that's already been done?

**Is it possible?** Yes, several ways:
- **Notion API + integration token.** Notion exposes a REST API. A member would create a Notion integration, get a token, be granted access to the shared database(s), and the engine could query by token/ticker. This requires sharing the database with each member (read-only) and each member configuring a token.
- **Notion MCP connector.** Claude Code / Claude can connect to Notion via an MCP connector, which is a cleaner path than raw API wiring — the member authenticates once and Claude can read the shared DB through tool calls.
- **A read-only published view / export.** Simplest but least interactive: publish a filtered view or periodically export the DB so members can search it locally, no per-member auth.

**Considerations before building:**
- **Access control:** the research DBs are the community's value. Sharing them broadly (even read-only) is a business decision, not just a technical one — decide what subset members see.
- **Per-member setup friction:** API tokens and integration grants are more than non-technical members will want to do solo; the engine's guided setup flow could walk them through it step by step.
- **Freshness:** a member querying a stale snapshot is worse than querying nothing. A live connection (API/MCP) beats an export.

**Recommendation:** Most promising path is the **Notion MCP connector** for a curated, read-only shared database, set up through a guided flow during install. Worth a prototype; not a v1 blocker.
