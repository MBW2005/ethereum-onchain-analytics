"""Normalize source fields before analysis. Keep original Wei strings for audit."""
import numpy as np
import pandas as pd


def network(rows):
    df = pd.DataFrame(rows).rename(columns={"TxCnt":"tx", "AdrActCnt":"active", "FeeTotNtv":"fees"})
    df["day"] = pd.to_datetime(df.time, utc=True, errors="coerce").dt.normalize()
    cols = ["tx", "active", "fees"]
    df[cols] = df[cols].apply(pd.to_numeric, errors="coerce")
    valid = (df[cols] >= 0).all(axis=1) & np.isfinite(df[cols]).all(axis=1) & (df.tx > 0)
    df = df[valid].dropna(subset=["day"]).drop_duplicates("day").sort_values("day")
    df["avg_fee"] = df.fees / df.tx
    return df[["day", *cols, "avg_fee"]]


def units(raw, decimals):
    """Integer base units to display units. Never assume a missing token scale."""
    if not str(raw).isdigit() or not str(decimals).isdigit() or int(decimals) > 255:
        return np.nan
    return int(raw) / 10 ** int(decimals) if int(raw) < 2**256 else np.nan


def clean(rows, account, token=False):
    keys = ["hash", "log"] if token else ["hash"]
    fields = ["log", "decimals", "contract", "symbol"] if token else ["fee", "gas", "status"]
    df = pd.DataFrame(rows, columns=["time","hash","block","sender","recipient","raw",*fields])
    df["time"] = pd.to_datetime(df.time, errors="coerce", utc=True, format="mixed")
    df["day"] = df.time.dt.normalize()
    for name in ["hash", "sender", "recipient"]:
        df[name] = df[name].astype("string").str.lower()
    df["block"] = pd.to_numeric(df.block, errors="coerce")
    df = df.dropna(subset=["time","block",*keys])
    df = df[df.hash.str.fullmatch("0x[a-f0-9]{64}") & (df.block >= 0)].drop_duplicates(keys).copy()
    outgoing = df.sender.eq(account.lower()).fillna(False)
    incoming = df.recipient.eq(account.lower()).fillna(False)
    df["direction"] = np.select([(incoming & outgoing).to_numpy(bool), outgoing.to_numpy(bool)],
                                ["Self", "Out"], default="In")
    df = df[incoming | outgoing].copy()
    if token:
        df["amount"] = [units(v, d) for v, d in zip(df.raw, df.decimals)]
    else:
        df = df[df.status.isin(["ok", "error"])].copy()
        df["value"] = df.raw.map(lambda x: units(x, 18)).astype(float)
        df = df.dropna(subset=["value"])
        df["eth"] = df.value.where(df.status.eq("ok") & df.direction.ne("Self"), 0.)
        df["received"] = df.eth.where(df.direction.eq("In"), 0.)
        df["sent"] = df.eth - df.received
        df["gas"] = pd.to_numeric(df.gas, errors="coerce").where(lambda x: x >= 0)
        df["cost"] = df.fee.map(lambda x: units(x, 18)).astype(float)
        df["paid"] = df.cost.where(df.direction.ne("In"), 0.)
    return df.sort_values("time", ascending=False).reset_index(drop=True)
