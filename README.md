# shift-cli

**Zero-dependency CLI, Live Browser Calculator & stdio MCP server for non-custodial multi-chain crypto swaps (300+ coins, no account, no KYC).**

Live Browser Calculator: **https://bgdnkor.github.io/shift-cli/**  
Agent Skill (`skills.sh`): `npx skills add bgdnkor/shift-cli`

## Why `shift-cli`?
- **Zero dependencies:** Pure Python 3.10+ standard library (`urllib`, `json`, `argparse`).
- **300+ coins & 15+ chains:** BTC, ETH, SOL, USDC (Base, Solana, Arbitrum, Optimism, Sui, HyperEVM), USDT (TON, Tron, Solana, Ethereum), LTC, ARB, AVAX, BNB, DOGE, TRX.
- **Non-custodial & No KYC:** Powered by the public [SideShift.ai](https://sideshift.ai/a/npaHBFpY4) v2 API. No sign-up, no custody, no API key required for quotes or status checks.
- **AI-Agent Ready:** Includes `--json` output, `SKILL.md` for Claude Code / Cursor / Codex, and a zero-dependency `shift_mcp.py` stdio MCP server.

## Quick Start

```bash
git clone https://github.com/bgdnkor/shift-cli.git
cd shift-cli

# 1. Search supported coins & networks
python3 shift_cli.py coins usdc

# 2. Live cross-chain quote (SOL -> Base USDC)
python3 shift_cli.py quote sol usdc-base 2.0

# 3. Machine-readable JSON for scripts & agents
python3 shift_cli.py quote btc usdc-base 0.05 --json

# 4. Check existing swap status
python3 shift_cli.py status <shift_id>
```

## MCP Server (Claude Code / Cursor)

```json
{
  "mcpServers": {
    "shift-cli": {
      "command": "python3",
      "args": ["/path/to/shift-cli/shift_mcp.py"]
    }
  }
}
```

## Transparency
`shift-cli` passes an open-source maintainer affiliate ID (`npaHBFpY4`) by default. Users pay the **exact same rate (0% extra markup)**; you can override it anytime with `--affiliate-id` or `SIDESHIFT_AFFILIATE_ID`.

## License
MIT
