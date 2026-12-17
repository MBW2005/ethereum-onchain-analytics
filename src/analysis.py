import pandas as pd


def daily(tx):
    """Aggregate observed UTC dates only. Missing dates need not be zero."""
    groups = tx.groupby("day")
    result = groups.agg(count=("hash","size"), eth=("eth","sum"), received=("received","sum"),
                        sent=("sent","sum"), average_fee=("cost","mean"))
    result["paid"] = groups.paid.agg(lambda s: s.sum(skipna=False))
    result["gas_used"] = groups.gas.sum(min_count=1)
    result["mean_transfer"] = tx[tx.eth > 0].groupby("day").eth.mean()
    result["net"] = result.received - result.sent
    return result.reset_index()


def compare(tx, end, days):
    """Compare two adjacent equal calendar windows, flag partial sample coverage."""
    rows = []
    for i, label in enumerate(["Latest", "Previous"]):
        stop = end + pd.Timedelta(days=1-i*days)
        start = stop - pd.Timedelta(days=days)
        part = tx[(tx.time >= start) & (tx.time < stop)]
        inside = not tx.empty and start >= tx.time.min() and stop <= tx.time.max()
        rows.append(dict(period=label, start=start.date(), days=days, coverage="Interior" if inside else "Partial / unknown",
                         transactions=len(part), active_days=part.day.nunique(),
                         sent=part.sent.sum(), received=part.received.sum(), paid=part.paid.sum(skipna=False, min_count=1)))
    return pd.DataFrame(rows)
