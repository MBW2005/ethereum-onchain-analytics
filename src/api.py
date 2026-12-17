"""Read Ethereum mainnet records and keep a compact, reproducible snapshot."""
import json
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from uuid import uuid4

import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
SAMPLE = DATA / "sample.json"
EXAMPLE = "0xd8da6bf26964af9d7eed9e03e53415d37aa96045"
NETWORK = "https://community-api.coinmetrics.io/v4/timeseries/asset-metrics"
BASE = "https://eth.blockscout.com/api/v2/addresses/"
load_dotenv(ROOT / ".env")
_lock = Lock()


def address(value):
    value = value.strip().lower()
    if not re.fullmatch("0x[0-9a-f]{40}", value):
        raise ValueError("Enter 0x followed by 40 hexadecimal digits.")
    return value


def request(url, params):
    """Throttle across Streamlit sessions and retry transient failures only."""
    query = dict(params)
    if url.startswith(BASE) and (key := os.getenv("BLOCKSCOUT_API_KEY")):
        query["apikey"] = key
    for attempt in range(3):
        try:
            with _lock:
                time.sleep(0.55)
                response = requests.get(url, params=query, timeout=(6, 25))
            status = response.status_code
            if status == 200:
                return response.json()
            if status != 429 and status < 500:
                break
        except (requests.RequestException, ValueError):
            status = "connection or JSON error"
        if attempt < 2:
            time.sleep(2 ** attempt)
    # Avoid exposing query-string credentials via exception messages.
    raise RuntimeError(f"Source unavailable ({status}) at {url}") from None


def wallet_rows(account, token, pages):
    url = BASE + account + ("/token-transfers" if token else "/transactions")
    filters = {"type": "ERC-20"} if token else {}
    cursor, records = {}, []
    for _ in range(pages):
        result = request(url, {**filters, **cursor})
        if not isinstance(result.get("items"), list):
            raise ValueError("Unexpected Blockscout response")
        for item in result["items"]:
            total = item.get("total") or {}
            contract = item.get("token") or {}
            row = {
                "hash": item.get("transaction_hash" if token else "hash"),
                "time": item.get("timestamp"), "block": item.get("block_number"),
                "sender": (item.get("from") or {}).get("hash"),
                "recipient": (item.get("to") or {}).get("hash"),
            }
            if token:
                row.update(log=item.get("log_index"), raw=total.get("value"),
                           decimals=total.get("decimals"), symbol=contract.get("symbol"),
                           contract=contract.get("address_hash") or contract.get("address"))
            else:
                fee = item.get("fee") or {}
                row.update(raw=item.get("value"), status=item.get("status"),
                           gas=item.get("gas_used"), fee=fee.get("value")
                           if fee.get("type") == "actual" else None)
            records.append(row)
        cursor = result.get("next_page_params")
        if not cursor:
            break
    return records, bool(cursor)


def fetch(account=EXAMPLE, pages=4, refresh=False):
    """Cache successful downloads for one hour, keyed by address and depth."""
    account = address(account)
    if pages not in range(1, 11):
        raise ValueError("Choose 1–10 pages")
    path = DATA / f"{account}-{pages}.json"
    if not refresh and path.exists() and time.time() - path.stat().st_mtime < 3600:
        return json.loads(path.read_text(encoding="utf8"))
    params = dict(assets="eth", metrics="TxCnt,AdrActCnt,FeeTotNtv", limit_per_asset=90)
    daily = request(NETWORK, params).get("data")
    if not daily:
        raise ValueError("Missing Coin Metrics data")
    tx, more = wallet_rows(account, False, pages)
    tokens, more_tokens = wallet_rows(account, True, pages)
    result = dict(account=account, pages=pages, retrieved=datetime.now(timezone.utc).isoformat(),
                  network_url=NETWORK, params=params, wallet_url=BASE + account,
                  daily=daily, transactions=tx, tokens=tokens, more=more, more_tokens=more_tokens)
    DATA.mkdir(exist_ok=True)
    temp = path.with_suffix(f".{uuid4().hex}.tmp")
    temp.write_text(json.dumps(result), encoding="utf8")
    temp.replace(path)
    return result


if __name__ == "__main__":
    snapshot = fetch(refresh=True)
    SAMPLE.write_text(json.dumps(snapshot, indent=2), encoding="utf8")
    for field in ("daily", "transactions", "tokens"):
        rows = snapshot[field]
        print(field, len(rows), rows[0]["time"] if rows else "empty")
