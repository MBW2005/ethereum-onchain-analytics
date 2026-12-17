"""Keep the published findings in sync with the pinned snapshot."""
import json

from src.api import SAMPLE
from src.findings import summarize


def test_published_findings():
    result = summarize(json.loads(SAMPLE.read_text(encoding="utf8")))
    assert [p["transactions"] for p in result["network_periods"]] == [56579099, 58392317]
    assert result["network_change_pct"] == {
        "transactions": 3.20, "mean_daily_active": 1.41, "fee_per_tx_eth": -3.00
    }
    assert result["address_sample"] == {
        "transactions": 200, "positive_transfers": 156, "top_five_volume_pct": 65.35,
        "erc20_events": 200, "unique_contracts": 30,
    }
