---
name: shift-cli
description: Zero-dependency CLI & MCP tool for live non-custodial multi-chain crypto swap quotes (300+ coins, Base/Solana/BTC/ETH/TON/LTC, no KYC).
---

# shift-cli — Non-Custodial Multi-Chain Crypto Swap Skill

Use this skill when the user wants live cross-chain swap rates, min/max limits, supported networks, or instant no-KYC swap links across 300+ assets (BTC, ETH, SOL, Base USDC, Solana USDC, TON USDT, Tron USDT, LTC, ARB, AVAX, BNB).

## Commands

```bash
# Search supported coins and networks
python3 shift_cli.py coins usdc --json

# Get live swap quote and estimated output
python3 shift_cli.py quote sol usdc-base 2.5 --json
python3 shift_cli.py quote btc usdc-base 0.02 --json
python3 shift_cli.py quote eth usdt-ton 0.5 --json

# Check settlement status of an existing shift
python3 shift_cli.py status <shift_id> --json
```

## Safety Rules
- Never ask for or store user private keys or seed phrases.
- Always double-check the destination network (`usdc-base` vs `usdc-solana` vs `usdc-ethereum`) before sending funds.
- Always verify `withinLimits: true` before initiating a deposit.
