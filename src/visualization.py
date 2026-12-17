"""Shared chart styling and analytical panels."""
import plotly.express as px
import streamlit as st

BLUE, TEAL = "#3757DC", "#008979"


def chart(frame, y, title, color=BLUE, bars=False):
    st.markdown(f"**{title}**")
    plot = px.bar if bars else px.line
    fig = plot(frame, x="day", y=y, color_discrete_sequence=[color, TEAL])
    if not bars:
        fig.update_traces(line_width=2.5, mode="lines+markers" if len(frame)<15 else "lines")
    show(fig)


def show(fig):
    fig.update_layout(template="plotly_white", height=275, margin=dict(l=65,r=18,t=12,b=48), hovermode="x unified",
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      legend=dict(orientation="h", title=None, y=1.15),
                      xaxis_title=None, yaxis_title=None, font_color="#536483")
    fig.update_xaxes(showticklabels=True, tickfont=dict(color="#465673", size=12))
    fig.update_yaxes(showticklabels=True, tickfont=dict(color="#465673", size=12), gridcolor="#DFE5F1", rangemode="tozero")
    st.plotly_chart(fig, theme=None, width="stretch", config={"displaylogo":False})


def metrics(items):
    for col, (name, value) in zip(st.columns(len(items)), items):
        col.metric(name, value, border=True)


def overview(net, days):
    st.subheader("Ethereum mainnet")
    st.caption(f"Coin Metrics  /  {net.day.min():%d %b %Y} – {net.day.max():%d %b %Y}  /  {len(net)} reported UTC days")
    metrics([("Transactions", f"{net.tx.sum():,}"), ("Daily active addresses · mean", f"{net.active.mean():,.0f}"),
             ("Fees · ETH", f"{net.fees.sum():,.2f}"), ("Fee per tx · ETH", f"{net.fees.sum()/net.tx.sum():.7f}")])
    left, right = st.columns(2)
    with left:
        chart(net,"tx","Daily transactions")
    with right:
        chart(net,"active","Daily active addresses",TEAL)
    st.subheader("Selected address")
    st.caption("Address sample only · Successful external ETH value, excluding self-transfers. Blank dates have no observed records.")
    if not days.empty:
        chart(days, "eth", "Daily ETH transferred · in + out", TEAL, True)
    else:
        st.info("No ordinary transactions in this sample window.")


def wallet(tx, tokens, days):
    st.subheader("Address activity")
    if tx.empty:
        st.info("No ordinary transactions in this window.")
    else:
        metrics([("Transactions / active day", f"{len(tx)/len(days):.2f}"),
                 ("Received · ETH", f"{tx.received.sum():,.6g}"), ("Sent · ETH", f"{tx.sent.sum():,.6g}"),
                 ("Gas paid · ETH", "Unknown" if tx.paid.isna().any() else f"{tx.paid.sum():.6g}")])
        left, right = st.columns(2)
        with left:
            chart(days,"count","Transactions per active day", bars=True)
        with right:
            chart(days,["received","sent"],"ETH flows",bars=True)
        st.caption(f"{len(days)} active days · {sum(tx.status == 'error')} failed · {sum(tx.direction == 'Self')} self · {tx.gas.sum():,.0f} gas units across all senders")
    for title, frame in [("Transactions",tx), ("ERC-20 events · unverified token metadata",tokens)]:
        st.markdown(f"**{title} ({len(frame)})**")
        if not frame.empty:
            table = frame.copy()
            table.insert(0,"Explorer","https://eth.blockscout.com/tx/" + table["hash"])
            st.dataframe(table, hide_index=True, height=300,
                         column_config={"Explorer":st.column_config.LinkColumn(display_text="View")})


def analysis(net, tx, days, comparison):
    st.subheader("Fees & behavior")
    left, right = st.columns(2)
    with left:
        chart(net, "avg_fee", "Network · daily mean fee (ETH)")
    with right:
        if not tx.empty:
            chart(days,"paid","Address · gas paid (ETH)",TEAL,True)
    if tx.empty:
        st.info("No ordinary transactions in this window.")
        return
    positive = tx[tx.eth > 0]
    st.markdown("**Address · positive ETH transfers**")
    if not positive.empty:
        st.caption(f"Mean {positive.eth.mean():.6g} ETH   /   Median {positive.eth.median():.6g} ETH   /   {len(positive)} transfers")
        show(px.histogram(positive,x="eth",nbins=32,color_discrete_sequence=[BLUE]))
    else:
        st.caption("No positive external transfers.")
    st.markdown("**Adjacent UTC windows · address sample**")
    st.caption("ETH amounts. Partial windows can miss activity. Compare counts only when both windows are covered.")
    st.dataframe(comparison, hide_index=True)
    st.markdown("**Daily breakdown · address sample**")
    st.dataframe(days, hide_index=True)
