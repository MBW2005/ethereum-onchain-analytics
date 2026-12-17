"""Run via python -m streamlit run app.py."""
import json
import pandas as pd
import streamlit as st

from src.api import SAMPLE, EXAMPLE, fetch
from src.processing import network, clean
from src.analysis import daily, compare
from src.visualization import overview, wallet, analysis

st.set_page_config(page_title="EtherScope | Ethereum analytics", layout="wide")
with st.sidebar:
    st.title("◇ EtherScope")
    st.caption("ETHEREUM   /   MAINNET")
    view = st.radio("Workspace", ["Overview","Wallet","Analysis"])
    st.divider()
    with st.form("query"):
        account = st.text_input("Ethereum address", EXAMPLE)
        depth = st.slider("Pages per feed", 1, 10, 1)
        force = st.checkbox("Bypass 1-hour cache")
        load = st.form_submit_button("Query mainnet", type="primary", width="stretch")
    if st.button("Restore snapshot",width="stretch"):
        st.session_state.pop("live",None)
    st.caption("Queries send the address to Blockscout. Public data only. Never enter a private key.")

if load:
    try:
        with st.spinner("Fetching Coin Metrics and Blockscout records…"):
            st.session_state.live = fetch(account,depth,force)
    except (ValueError, RuntimeError, OSError) as err:
        st.error(f"{err} Previous dataset retained.")

live = "live" in st.session_state
data = st.session_state.live if live else json.loads(SAMPLE.read_text(encoding="utf8"))
addr = data["account"]
net = network(data["daily"])
tx = clean(data["transactions"],addr)
tokens = clean(data["tokens"],addr,True)
st.caption(f"{'API QUERY' if live else 'REAL SNAPSHOT'}   /   Retrieved {data['retrieved'][:19]} UTC   /   Blockscout + Coin Metrics")
st.title({"Overview":"Network overview","Wallet":"Wallet explorer","Analysis":"Activity analysis"}[view])
st.markdown(f"[{addr}]({data['wallet_url'].replace('/api/v2/addresses/', '/address/')})")
if net.empty:
    st.error("No valid network days.")
    st.stop()
with st.sidebar:
    window = st.selectbox("Trailing calendar days",[7,30,60,90],index=1)
    period = st.selectbox("Compare windows (days)",[3,7,14,30],index=1)
    st.caption("Network ends at its latest report. Address windows end at retrieval (partial UTC day). Comparison uses its own length.")
end = pd.Timestamp(data["retrieved"]).normalize()
start = end - pd.Timedelta(days=window-1)
net = net[net.day >= net.day.max()-pd.Timedelta(days=window-1)]
with st.expander("Coverage & sources · latest address pages only"):
    for label, frame, key, more in [("Transactions",tx,"transactions","more"),("ERC-20",tokens,"tokens","more_tokens")]:
        span = f"{frame.time.min()} → {frame.time.max()}" if len(frame) else "No records"
        st.write(f"{label} · {len(frame)} of {len(data[key])} rows retained · {span} · More pages: {data[more]}")
    st.write("Internal calls are excluded. Failed transactions count and can cost gas. Token events do not imply value or endorsement.")
    st.json({k:data[k] for k in ["network_url","params","wallet_url","pages"]})
current = tx[tx.day.between(start,end)]
events = tokens[tokens.day.between(start,end)]
days = daily(current)
if current.paid.isna().any():
    st.warning("Missing payer fees. Affected totals are unknown.")
if view == "Overview":
    overview(net,days)
elif view == "Wallet":
    wallet(current,events,days)
else:
    analysis(net,current,days,compare(tx,end-pd.Timedelta(days=1),period))
