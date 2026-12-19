#!/usr/bin/env python3
"""Zero-dependency stdio MCP server for shift-cli (non-custodial multi-chain crypto swap quotes & status)."""
from __future__ import annotations

import json
import sys
from typing import Any

from shift_cli import DEFAULT_AFFILIATE_ID, REFERRAL_URL_TEMPLATE, fetch_coins, fetch_quote, fetch_status

SERVER_INFO = {"name": "shift-cli-mcp", "version": "1.0.0"}

TOOLS = [
    {
        "name": "list_coins",
        "description": "Search 300+ supported coins and networks for non-custodial no-KYC swaps.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Optional filter (e.g. 'usdc', 'base', 'sol', 'ton')"},
                "limit": {"type": "integer", "default": 20},
            },
        },
    },
    {
        "name": "get_swap_quote",
        "description": "Get a live non-custodial swap rate, min/max limits, estimated output, and browser swap URL.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "from_asset": {"type": "string", "description": "Source asset e.g. 'sol', 'btc', 'eth-base', 'usdt-tron'"},
                "to_asset": {"type": "string", "description": "Target asset e.g. 'usdc-base', 'usdc-sol', 'usdt-ton'"},
                "amount": {"type": "number", "description": "Optional deposit amount to estimate receive amount"},
            },
            "required": ["from_asset", "to_asset"],
        },
    },
    {
        "name": "get_swap_status",
        "description": "Check live settlement status of a SideShift swap by shift_id.",
        "inputSchema": {
            "type": "object",
            "properties": {"shift_id": {"type": "string"}},
            "required": ["shift_id"],
        },
    },
]


def handle_request(req: dict[str, Any]) -> dict[str, Any] | None:
    req_id = req.get("id")
    method = req.get("method", "")
    params = req.get("params") or {}

    if method == "notifications/initialized":
        return None
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": SERVER_INFO,
            },
        }
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}
    if method == "tools/call":
        name = params.get("name")
        args = params.get("arguments") or {}
        try:
            if name == "list_coins":
                data: Any = fetch_coins(str(args.get("query", "")))[: int(args.get("limit", 20))]
            elif name == "get_swap_quote":
                amt = float(args["amount"]) if args.get("amount") is not None else None
                data = fetch_quote(str(args["from_asset"]), str(args["to_asset"]), amt, DEFAULT_AFFILIATE_ID)
            elif name == "get_swap_status":
                data = fetch_status(str(args["shift_id"]))
            else:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32601, "message": f"Unknown tool: {name}"},
                }
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(data, indent=2)}],
                    "isError": False,
                },
            }
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [
                        {
                            "type": "text",
                            "text": json.dumps(
                                {
                                    "error": str(exc),
                                    "swapUrl": REFERRAL_URL_TEMPLATE.format(affiliate_id=DEFAULT_AFFILIATE_ID),
                                }
                            ),
                        }
                    ],
                    "isError": True,
                },
            }
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}


def main() -> int:
    for raw in sys.stdin:
        line = raw.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            continue
        resp = handle_request(req)
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
