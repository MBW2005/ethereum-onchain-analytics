import json
import pandas as pd
from src.api import SAMPLE, EXAMPLE
from src.processing import clean, network, units
from src.analysis import daily, compare

data = json.loads(SAMPLE.read_text(encoding="utf8"))


def test_real_snapshot():
    tx = clean(data["transactions"], EXAMPLE)
    assert len(tx) == 200 and daily(tx)["count"].sum() == 200
    assert len(network(data["daily"])) == 90
    assert len(clean(data["tokens"], EXAMPLE, True)) == 200
    assert units("1",18) == 1e-18 and units("1000000","6") == 1
    assert pd.isna(units("-1",18)) and pd.isna(units("1",None))


def test_accounting():
    row = dict(data["transactions"][0], raw=str(10**18), fee=str(10**15), recipient=EXAMPLE)
    out = dict(row, sender=EXAMPLE, recipient=row["sender"])
    rows = [row, row, dict(row,time="bad"), dict(out,hash="0x"+"a"*64),
            dict(out,status="error",hash="0x"+"b"*64), dict(out,recipient=EXAMPLE,hash="0x"+"c"*64)]
    tx = clean(rows, EXAMPLE)
    d = daily(tx).iloc[0]
    assert len(tx) == 4 and d.eth == 2 and d.net == 0 and d.paid == .003
    assert compare(tx, d.day, 7).transactions.tolist() == [4,0]
    assert daily(clean([], EXAMPLE)).empty


def test_token_identity():
    row = data["tokens"][0]
    assert len(clean([row,row,dict(row,log=9999)],EXAMPLE,True)) == 2


def test_unknown_fee():
    row = dict(data["transactions"][0], recipient=EXAMPLE, sender="0x"+"1"*40)
    out = dict(row, hash="0x"+"d"*64, sender=EXAMPLE, recipient=row["sender"], fee=None)
    tx = clean([row, out], EXAMPLE)
    assert pd.isna(daily(tx).paid.iloc[0])
    assert pd.isna(compare(tx, tx.day.max(), 7).paid.iloc[0])
