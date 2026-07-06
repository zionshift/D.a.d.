# How the Portfolio Tracker Works (and why it beats everything else)

**Read time: ~4 minutes.**

You know how most portfolio apps only show *some* of your coins? They skip the new ones. They skip the tiny ones. They skip whatever chain they haven't added yet. And a lot of them want a monthly fee.

This tracker is different. It runs on your own computer, it's free, and here's the big idea:

## It works on ANY chain. Period.

Every blockchain has an "API" — basically a free public doorway that lets you ask, "what's in this wallet, and what is it worth?" This tracker just walks through that doorway.

That means:

- **Any chain works.** Ethereum, Base, Solana, BSC, Arbitrum — already built in. But say a brand-new chain blows up next month (some fresh degen L2 like the next Blast). You don't wait for an app to "add support." You just point the tracker at that chain's API, and **it instantly works.**
- **Any coin works.** Even the tiny, brand-new, low-cap coins that Coinbase Wallet, Phantom, and the big trackers don't recognize. If it's on-chain, this finds it and prices it from where it actually trades.
- **It's 100% free.** It uses free public data. No subscription, no paywall, no catch.

That's the whole edge: **other trackers are limited to the chains and coins someone decided to support. This one isn't limited to anything.** Whatever you can put on a blockchain, you can track.

## What you actually see

A clean dashboard with every coin you own, grouped by where it lives (Coinbase, each wallet, each chain). For each coin:

- **How much** you have and **the live price**
- **1h and 24h change** (green up, red down — just like a real exchange)
- **What it's worth right now**
- **Your profit or loss** (how much you're up or down)

Plus a big number at the top: your **total value** across *everything*, in one place. No more checking five apps.

## How it gets the numbers (the simple version)

1. **Your wallets:** it asks each blockchain's free API, "what coins are in this address?" — and gets the exact amounts straight from the chain. No guessing.
2. **The prices:** it pulls each coin's price from the actual market where it trades, so even obscure coins get a real, live price.
3. **Coinbase (or any exchange):** you create a **view-only** key (it can look, but can never touch your money), and it reads your balances and what you paid.
4. **Your profit/loss:** for Coinbase it's automatic. For wallet coins, it figures out what you paid by reading your actual buy transactions on the blockchain — the real price at the exact minute you bought.

Then it puts it all on one beautiful page.

## Is it safe?

Yes. Two things to know:

- It is **read-only**. It can *see* your wallets and exchange — it can **never move, send, or trade** anything.
- Everything stays **on your computer**. Your keys and balances are never uploaded anywhere.

When you connect an exchange, you always use a **"view-only"** key. That's the golden rule.

## How to set it up

You don't need to be technical. Open the folder in **Claude Code** (the AI) and say *"set up my portfolio tracker."* It asks a few simple questions — your wallet address, which chains, do you use Coinbase — and handles the rest. If you ever want to add a new chain or a new wallet, just tell the AI. It figures it out.

That's it. One page, all your coins, every chain, live prices, real P&L — free, private, and unlimited.
