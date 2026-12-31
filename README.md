<picture>
  <source media="(max-width: 600px), (min-width: 768px) and (max-width: 900px)" srcset="https://raw.githubusercontent.com/Ishant5436/Ishant5436/main/card/phone.svg">
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/Ishant5436/Ishant5436/main/card/dark.svg">
  <img alt="Ishant Panchal, systems engineer and Web3 security researcher in Mumbai, India. Engineering student at K. J. Somaiya College of Engineering. I build low-latency trading infrastructure and the tooling that lets autonomous agents transact on-chain safely." src="https://raw.githubusercontent.com/Ishant5436/Ishant5436/main/card/light.svg" width="100%">
</picture>

### Selected projects

| Project | What it does | Stack |
|---|---|---|
| [alpha-engine](https://github.com/Ishant5436/alpha-engine) | Market-data processing and backtesting core with no heap allocation on the hot path. About 120M ticks/sec on Apple Silicon, with safety checks enforced in CI | C++20 · Python |
| [agent-keeper-mcp](https://github.com/Ishant5436/agent-keeper-mcp) | MCP server that lets AI agents send transactions and pay for APIs without passing private keys to the model. Spend caps, dry runs, duplicate protection | Python · Solidity |
| [op-sec-proxy](https://github.com/Ishant5436/op-sec-proxy) | RPC proxy that simulates EVM transactions locally and stops the ones that would revert before they cost gas | Rust · revm |
| [sol-sec-proxy](https://github.com/Ishant5436/sol-sec-proxy) | Solana RPC proxy that turns opaque program errors into readable ones and recommends compute limits | Rust |
| [polymarket-btc-bot](https://github.com/Ishant5436/polymarket-btc-bot) | Trading bot for Polymarket's 5-minute BTC markets, using LightGBM on live Binance data | Python |

**Built with a team:** [ShipIt](https://github.com/Ishant5436/ShipIt), a shared workspace for export shipments ([live](https://shipit-pi.vercel.app)) · [Aurora](https://github.com/Ishant5436/Aurora), an alarm clock you silence by answering questions (Flutter, Node.js)

### Open-source contributions

- **[keephq/keep](https://github.com/keephq/keep/pull/6560)**: added dictionary helpers for workflows
- **[moorcheh-ai/memanto](https://github.com/moorcheh-ai/memanto/pull/1382)**: resolve contradictory agent memories at write time
- **[KeeperHub/keeperhub](https://github.com/KeeperHub/keeperhub/pull/2547)**: built the Agent Gateway plugin, plus fixes to [rate-limit handling](https://github.com/KeeperHub/keeperhub/pull/2634) and [status polling](https://github.com/KeeperHub/keeperhub/pull/2640)
- **[CodeGraphContext](https://github.com/CodeGraphContext/CodeGraphContext/pull/1139)**: fixed an edge case in the delete-all command
- **[solana-agent-scanner](https://github.com/zaikofufu/solana-agent-scanner/pull/1)**: reported a command-injection flaw and a prompt-injection flaw, with recommended fixes

### Security research

Audit contests and bug bounties on Code4rena, Sherlock, Cantina and Immunefi, across EVM, Solana/Anchor, Soroban and Hedera.

### Toolbox

**Languages:** C++ · Rust · Go · Python · TypeScript · Solidity  
**Web3:** Foundry · Anchor · Slither · Mythril · cargo-audit  
**Backend and infra:** FastAPI · NestJS · Next.js · Supabase · GitHub Actions  
**Data:** NumPy · LightGBM

### Get in touch

Open to collaborating on low-latency systems, security research and Solana projects. Reach me on [X](https://x.com/IshantP38294), or open an issue on any of my repos.
