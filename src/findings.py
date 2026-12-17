"""Reproduce the README findings offline with python -m src.findings."""
import json

import pandas as pd

from src.api import SAMPLE
from src.processing import clean, network


def summarize(data):
    """Compare two complete network windows and profile the entire address sample."""
    net = network(data["daily"]).tail(60)
    if len(net) != 60 or not net.day.diff().dropna().eq(pd.Timedelta(days=1)).all():
        raise ValueError("The network comparison needs 60 consecutive UTC dates.")
    periods = []
    for frame in (net.head(30), net.tail(30)):
        periods.append({
            "dates": f"{frame.day.min():%Y-%m-%d} to {frame.day.max():%Y-%m-%d}",
            "transactions": int(frame.tx.sum()),
            "mean_daily_active": float(frame.active.mean()),
            "fee_per_tx_eth": float(frame.fees.sum() / frame.tx.sum()),
        })
    previous, latest = periods
    changes = {
        key: round(100 * (latest[key] / previous[key] - 1), 2) if previous[key] else None
        for key in ("transactions", "mean_daily_active", "fee_per_tx_eth")
    }
    tx = clean(data["transactions"], data["account"])
    events = clean(data["tokens"], data["account"], token=True)
    positive = tx.loc[tx.eth > 0, "eth"]
    return {
        "network_periods": periods,
        "network_change_pct": changes,
        "address_sample": {
            "transactions": len(tx),
            "positive_transfers": len(positive),
            "top_five_volume_pct": round(float(100 * positive.nlargest(5).sum() / positive.sum()), 2)
            if len(positive) >= 5 else None,
            "erc20_events": len(events),
            "unique_contracts": int(events.contract.astype("string").str.lower().nunique()),
        },
    }


if __name__ == "__main__":
    print(json.dumps(summarize(json.loads(SAMPLE.read_text(encoding="utf8"))), indent=2))
