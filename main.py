"""Sandbox entrypoint for predicted-stocks-week-01 (program/v1, Python 3.13, stdlib only).

Copies PREDICTED.json from the repository root (/bot) to /output/PREDICTED.json.
Live trading runs on your own infrastructure using starter/python/main.py or starter/node/bot.mjs;
this sandbox runs with no network and env_secrets: false.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import sys


def main() -> int:
    bot_dir = Path(os.environ.get("MAKEFUN_BOT_DIR", "/bot"))
    output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    output_dir.mkdir(parents=True, exist_ok=True)
    src = bot_dir / "PREDICTED.json"
    dst = output_dir / "PREDICTED.json"
    # Bright Falcon guard: refuse to emit a malformed bind file, so a bad
    # PREDICTED.json fails loudly here instead of scoring as an invalid entry.
    try:
        bind = json.loads(src.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"PREDICTED.json is not readable JSON: {exc}", file=sys.stderr)
        return 1
    handle = bind.get("handle")
    order = bind.get("order") or {}
    receipt = bind.get("receipt") or {}
    nonce = str(order.get("client_order_id", ""))
    problems = []
    if not handle:
        problems.append("missing handle")
    if not nonce.startswith("mf1:") or len(nonce) != 44:
        problems.append("bind nonce is not mf1:<40-char base32>")
    if order.get("symbol") != "BTC-USD" or order.get("status") != "accepted":
        problems.append("bind order is not the accepted BTC-USD resting order")
    if not receipt.get("signature"):
        problems.append("missing signed receipt")
    if problems:
        print("PREDICTED.json failed validation: " + "; ".join(problems), file=sys.stderr)
        return 1
    try:
        shutil.copyfile(src, dst)
    except OSError as exc:
        print(f"PREDICTED.json could not be copied from {bot_dir}: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
