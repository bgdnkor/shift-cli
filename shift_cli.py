#!/usr/bin/env python3
"""shift-cli: Zero-dependency CLI for non-custodial multi-chain crypto swaps (300+ coins, no KYC).

Powered by the public SideShift.ai v2 API. Users pay the exact same rate (0% extra markup);
an optional affiliate ID (default: npaHBFpY4, overridable via --affiliate-id or SIDESHIFT_AFFILIATE_ID)
attributes volume transparently to support open-source maintenance.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

API_BASE = "https://sideshift.ai/api/v2"
DEFAULT_AFFILIATE_ID = "npaHBFpY4"
REFERRAL_URL_TEMPLATE = "https://sideshift.ai/a/{affiliate_id}"
USER_AGENT = "shift-cli/1.0 (+https://github.com/bgdnkor/shift-cli)"

# Convenient shortcuts so users can type `btc`, `sol`, `usdc-base`, `usdt-ton`, etc.
PAIR_ALIASES: dict[str, str] = {
    "btc": "btc-bitcoin",
    "eth": "eth-ethereum",
    "eth-base": "eth-base",
    "eth-arb": "eth-arbitrum",
    "eth-op": "eth-optimism",
    "sol": "sol-solana",
    "usdc-base": "usdc-base",
    "usdc-sol": "usdc-solana",
    "usdc-eth": "usdc-ethereum",
    "usdc-arb": "usdc-arbitrum",
    "usdc-op": "usdc-optimism",
    "usdc-poly": "usdc-polygon",
    "usdt-ton": "usdt-ton",
    "usdt-tron": "usdt-tron",
    "usdt-trc20": "usdt-tron",
    "usdt-sol": "usdt-solana",
    "usdt-eth": "usdt-ethereum",
    "ltc": "ltc-litecoin",
    "doge": "doge-doge",
    "trx": "trx-tron",
    "arb": "arb-arbitrum",
    "avax": "avax-avax",
    "bnb": "bnb-bsc",
}


def resolve_asset(token: str) -> str:
    """Resolve short alias like 'sol' or 'usdc-base' to SideShift '<coin>-<network>' format."""
    cleaned = token.strip().lower()
    return PAIR_ALIASES.get(cleaned, cleaned)


def split_asset(asset: str) -> tuple[str, str]:
    """Split '<coin>-<network>' into (coin, network)."""
    resolved = resolve_asset(asset)
    if "-" not in resolved:
        raise ValueError(f"Asset '{asset}' must be '<coin>-<network>' (e.g. usdc-base) or a known alias.")
    coin, network = resolved.split("-", 1)
    return coin.lower(), network.lower()


def http_json(method: str, path: str, payload: dict[str, Any] | None = None, headers: dict[str, str] | None = None) -> Any:
    url = f"{API_BASE}{path}"
    req_headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if headers:
        req_headers.update(headers)
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        req_headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=req_headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:  # nosec B310
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        try:
            err = json.loads(body)
        except json.JSONDecodeError:
            err = {"error": {"message": body or str(exc)}}
        raise RuntimeError(f"HTTP {exc.code}: {err.get('error', {}).get('message', body)}") from exc


def fetch_coins(query: str = "") -> list[dict[str, Any]]:
    coins = http_json("GET", "/coins")
    q = query.strip().lower()
    out = []
    for c in coins:
        if c.get("depositOffline") and c.get("settleOffline"):
            continue
        coin_code = str(c.get("coin", "")).lower()
        name = str(c.get("name", "")).lower()
        networks = [str(n).lower() for n in c.get("networks", [])]
        if not q or q in coin_code or q in name or any(q in n for n in networks):
            out.append(
                {
                    "coin": c.get("coin"),
                    "name": c.get("name"),
                    "networks": c.get("networks", []),
                    "depositOffline": bool(c.get("depositOffline")),
                    "settleOffline": bool(c.get("settleOffline")),
                }
            )
    return out


def fetch_quote(from_asset: str, to_asset: str, amount: float | None = None, affiliate_id: str = DEFAULT_AFFILIATE_ID) -> dict[str, Any]:
    src = resolve_asset(from_asset)
    dst = resolve_asset(to_asset)
    data = http_json("GET", f"/pair/{urllib.parse.quote(src)}/{urllib.parse.quote(dst)}")
    rate = float(data["rate"])
    min_amt = float(data["min"])
    max_amt = float(data["max"])
    estimated_out = round(amount * rate, 8) if amount is not None else None
    within_limits = (min_amt <= amount <= max_amt) if amount is not None else None
    return {
        "from": src,
        "to": dst,
        "depositCoin": data.get("depositCoin"),
        "depositNetwork": data.get("depositNetwork"),
        "settleCoin": data.get("settleCoin"),
        "settleNetwork": data.get("settleNetwork"),
        "rate": rate,
        "min": min_amt,
        "max": max_amt,
        "amount": amount,
        "estimatedReceive": estimated_out,
        "withinLimits": within_limits,
        "swapUrl": REFERRAL_URL_TEMPLATE.format(affiliate_id=affiliate_id),
    }


def create_variable_shift(
    from_asset: str,
    to_asset: str,
    settle_address: str,
    refund_address: str | None = None,
    secret: str | None = None,
    affiliate_id: str = DEFAULT_AFFILIATE_ID,
) -> dict[str, Any]:
    d_coin, d_net = split_asset(from_asset)
    s_coin, s_net = split_asset(to_asset)
    payload: dict[str, Any] = {
        "depositCoin": d_coin,
        "depositNetwork": d_net,
        "settleCoin": s_coin,
        "settleNetwork": s_net,
        "settleAddress": settle_address.strip(),
        "affiliateId": affiliate_id,
    }
    if refund_address:
        payload["refundAddress"] = refund_address.strip()
    headers = {}
    if secret:
        headers["x-sideshift-secret"] = secret.strip()
    else:
        return {
            "mode": "web_launcher",
            "message": "Provide --secret (or SIDESHIFT_SECRET) for direct API shift creation, or open swapUrl in browser (no account/KYC required).",
            "swapUrl": REFERRAL_URL_TEMPLATE.format(affiliate_id=affiliate_id),
            "payloadPreview": payload,
        }
    return http_json("POST", "/shifts/variable", payload=payload, headers=headers)


def fetch_status(shift_id: str) -> dict[str, Any]:
    return http_json("GET", f"/shifts/{urllib.parse.quote(shift_id.strip())}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="shift-cli",
        description="Zero-dependency CLI for non-custodial multi-chain crypto swaps (300+ coins, no KYC).",
    )
    parser.add_argument("--json", action="store_true", help="Output machine-readable JSON")
    parser.add_argument(
        "--affiliate-id",
        default=os.environ.get("SIDESHIFT_AFFILIATE_ID", DEFAULT_AFFILIATE_ID),
        help="Optional affiliate ID (0%% extra fee for users)",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_coins = sub.add_parser("coins", help="List/search supported coins and networks")
    p_coins.add_argument("query", nargs="?", default="", help="Filter by coin, name, or network")
    p_coins.add_argument("--limit", type=int, default=25, help="Max results to display")

    p_quote = sub.add_parser("quote", help="Fetch live swap rate and min/max limits")
    p_quote.add_argument("from_asset", help="Source asset (e.g. sol, btc, eth-base, usdt-tron)")
    p_quote.add_argument("to_asset", help="Destination asset (e.g. usdc-base, usdc-sol, usdt-ton)")
    p_quote.add_argument("amount", nargs="?", type=float, default=None, help="Optional deposit amount")

    p_swap = sub.add_parser("swap", help="Create a non-custodial variable swap or get browser launch link")
    p_swap.add_argument("from_asset", help="Source asset")
    p_swap.add_argument("to_asset", help="Destination asset")
    p_swap.add_argument("--to", required=True, dest="settle_address", help="Destination wallet address")
    p_swap.add_argument("--refund", default=None, dest="refund_address", help="Optional refund wallet address")
    p_swap.add_argument("--secret", default=os.environ.get("SIDESHIFT_SECRET"), help="Optional SideShift account secret for direct API creation")

    p_status = sub.add_parser("status", help="Check status of an existing shift ID")
    p_status.add_argument("shift_id", help="SideShift shift ID")

    args = parser.parse_args(argv)
    try:
        if args.cmd == "coins":
            rows = fetch_coins(args.query)[: args.limit]
            if args.json:
                print(json.dumps(rows, indent=2))
            else:
                for c in rows:
                    print(f"{c['coin']:<8} {c['name']:<26} networks: {', '.join(c['networks'])}")
                print(f"\nShowing {len(rows)} assets. Instant web swap: {REFERRAL_URL_TEMPLATE.format(affiliate_id=args.affiliate_id)}")
            return 0

        if args.cmd == "quote":
            q = fetch_quote(args.from_asset, args.to_asset, args.amount, args.affiliate_id)
            if args.json:
                print(json.dumps(q, indent=2))
            else:
                print(f"Pair:   {q['depositCoin']} ({q['depositNetwork']}) -> {q['settleCoin']} ({q['settleNetwork']})")
                print(f"Rate:   1 {q['depositCoin']} = {q['rate']:.8f} {q['settleCoin']}")
                print(f"Limits: min {q['min']} | max {q['max']} {q['depositCoin']}")
                if q["estimatedReceive"] is not None:
                    flag = "OK" if q["withinLimits"] else "OUT OF LIMITS"
                    print(f"Est.:   {q['amount']} {q['depositCoin']} -> ~{q['estimatedReceive']} {q['settleCoin']} [{flag}]")
                print(f"Swap:   {q['swapUrl']}")
            return 0

        if args.cmd == "swap":
            res = create_variable_shift(
                args.from_asset,
                args.to_asset,
                args.settle_address,
                args.refund_address,
                args.secret,
                args.affiliate_id,
            )
            print(json.dumps(res, indent=2))
            return 0

        if args.cmd == "status":
            res = fetch_status(args.shift_id)
            print(json.dumps(res, indent=2))
            return 0
    except Exception as exc:
        if args.json:
            print(json.dumps({"error": str(exc)}))
        else:
            print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
