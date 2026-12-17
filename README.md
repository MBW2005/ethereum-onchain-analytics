# EtherScope | Ethereum On-chain Data Analytics Dashboard

![Python tested on 3.14](https://img.shields.io/badge/Python-3.14-3155DA)
![Mainnet data](https://img.shields.io/badge/Ethereum-mainnet-444C67)
![Built with Streamlit](https://img.shields.io/badge/Dashboard-Streamlit-C73348)

## Project Overview

How does Ethereum activity change over time, and how much ETH actually moved through a particular address? EtherScope separates network statistics from an address-level sample. A bundled **real mainnet snapshot** lets reviewers reproduce the dashboard offline after installation.

## Business Questions

- Did transaction counts and daily active addresses grow at the same rate?
- Did the average cost of an Ethereum transaction rise as activity increased?
- How much of one address's transfer volume came from its largest transfers?

## Key Findings

The latest two complete 30-day windows in the snapshot cover **Oct 18 to Nov 16** and **Nov 17 to Dec 16, 2026**, in UTC.

| Ethereum mainnet | Earlier 30 days | Later 30 days | Change |
| --- | ---: | ---: | ---: |
| Transactions | 56,579,099 | 58,392,317 | +3.20% |
| Mean daily active addresses | 857,765.5 | 869,871.6 | +1.41% |
| ETH per transaction in fees | 0.00016170 | 0.00015684 | -3.00% |

1. **Transaction counts grew faster than daily active addresses.** Using transaction growth alone would overstate the growth in daily address activity.
2. **The average fee fell despite higher transaction volume.** The change is descriptive. The daily series alone cannot explain the role of transaction mix or congestion.
3. **Five transfers accounted for 65.35% of ETH volume** across the selected address's 156 positive transfers. A few large transfers can dominate the total, so the dashboard also shows the median. This calculation uses all 200 ordinary transaction records in the address sample (Oct 18 to Dec 17, including partial days). The 200 ERC-20 events span 30 token contracts and are excluded from ETH volume.

After [installation](#installation), run `python -m src.findings` in the virtual environment to reproduce these results offline. The [calculation](src/findings.py) rejects gaps in the network comparison and computes percentage changes before rounding. A [regression test](tests/test_findings.py) checks the published figures.

## Dashboard Preview

![Network activity on Ethereum](docs/overview.png)

<details>
<summary>View wallet activity and transfer analysis</summary>

![Wallet explorer](docs/wallet.png)
![Fee and transfer analysis](docs/analysis.png)

</details>

## Key Features

- Explore 7, 30, 60 or 90 calendar days of daily network activity.
- Query a public address, inspect transactions and ERC-20 events, and follow transaction hashes to Blockscout.
- Separate successful native ETH flows, gas paid by the sender and failed attempts.
- Compare adjacent periods and check the observed date range before interpreting a change.

## Tech Stack

Python 3.14 on Windows, Requests, python-dotenv, Pandas, NumPy, Plotly, Streamlit and pytest.

## System Architecture

```mermaid
flowchart TD
    A[Coin Metrics daily network series] --> C[Requests client]
    B[Blockscout transactions and ERC-20 events] --> C
    C --> D[Local JSON cache]
    D --> F[Pandas and NumPy validation]
    E[Bundled mainnet snapshot] --> F
    F --> G[Daily aggregates and period comparisons]
    G --> H[Streamlit and Plotly dashboard]
    F --> I[Reproducible findings report]
```

## Data Sources

- [Coin Metrics Community API](https://community-api.coinmetrics.io/v4/timeseries/asset-metrics?assets=eth&metrics=TxCnt,AdrActCnt,FeeTotNtv&limit_per_asset=90) supplies 90 daily ETH observations. Credit to [Coin Metrics](https://docs.coinmetrics.io/getting-started). Review provider terms before redistributing data or using it commercially.
- [Blockscout Ethereum](https://eth.blockscout.com/address/0xd8da6bf26964af9d7eed9e03e53415d37aa96045) supplies block numbers, block timestamps, parties, values, execution status, gas and actual fees. Append `/transactions` or `/token-transfers?type=ERC-20` to the stored wallet API URL. Each feed follows its own next_page_params. [API documentation](https://docs.blockscout.com/devs/blockscout-api).
- [Snapshot](data/sample.json) retrieved 2026-12-17 10:02 UTC contains 90 network days (Sep 18–Dec 16), 200 ordinary transactions and 200 ERC-20 events from four pages each. It retains selected source fields, endpoints, query parameters, retrieval time and pagination flags. Only test fixtures use synthetic records. Live data can change between pages.

## Data Processing

1. [Fetch](src/api.py) the daily network series and paginate ordinary transactions and token events separately. Cache only completed requests.
2. [Normalize](src/processing.py) timestamps to UTC, lowercase wallet addresses, validate amounts and discard duplicate transaction or event identifiers.
3. [Aggregate](src/analysis.py) observed activity by day. Keep incoming and outgoing flows separate so an incoming transaction never adds to the recipient's gas bill.

## Analytics Methodology

Dates use UTC. Network windows end on the latest valid network day. Address windows end on the retrieval day, which can be incomplete. See Coverage & sources for the two independent feed ranges. Missing dates are omitted. Lines may connect observations across gaps.

| Metric | Calculation |
| --- | --- |
| Network transactions | Daily TxCnt from Coin Metrics. The card sums reported days. |
| Daily active addresses | Provider's AdrActCnt, unique addresses active as originators or recipients that day. The card averages daily counts. It does not count unique people or deduplicate across days. |
| Network fees | Sum FeeTotNtv in ETH. Daily mean fee = daily fees / daily transactions. The period mean divides the two period totals. |
| Address transactions and frequency | Count distinct ordinary transaction hashes involving the address, including failures, self-transfers and zero-value calls. Frequency divides the count by distinct observed activity dates. |
| ETH volume | Divide transaction value in Wei by 10^18. Sum successful non-self incoming and outgoing values by day. The value column retains attempted amounts. Net = received minus sent, before fees. |
| Transfer size | Mean, median and histogram use positive successful non-self ETH amounts. The daily mean is blank when none qualify. |
| Gas units and fees | Gas measures computation. Sum known gas_used across sampled transactions. Actual fee comes from fee.value in Wei divided by 10^18. Average fee includes all known fees. Address spending includes only sender-paid fees, even on failed or self transactions. Missing sender fees make affected totals unknown. |
| ERC-20 amount | Raw integer divided by 10^decimals. Missing scale gives an unknown amount. Deduplicate by transaction hash and log index because one transaction can emit several events. Never sum unrelated contracts. |
| Behavior change | Compare counts, active dates, sent ETH, received ETH and fees in two adjacent N-day windows ending yesterday relative to retrieval. Interior means the sample spans both boundaries. Partial or empty periods may lack coverage. |

Cleaning rejects malformed dates, missing identifiers, invalid amounts and pending ordinary transactions. Raw unit strings remain available. Floating-point display values are intended for analysis and can round small amounts.

## Installation

Extract the project and open PowerShell in the directory containing app.py. The following commands use the virtual environment directly, so activation is optional.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Configuration

Both verified public endpoints worked without credentials. If your Blockscout instance supports an API key, copy `.env.example` to `.env` and set BLOCKSCOUT_API_KEY locally. Authenticated access has not been tested. Never enter a wallet private key. Local cache files contain queried addresses and are excluded from Git.

## Usage

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1 --server.port 8517
```

Open [localhost](http://127.0.0.1:8517). Stop with Ctrl+C. Select **Wallet**, paste a 42-character address, choose 1–10 pages per feed and click **Query mainnet**. Results are cached for one hour by address and depth. Requests are spaced by at least 550 ms and transient errors get up to two retries. If a query fails the previous dataset stays visible. Check the address and retrieval timestamp. **Restore snapshot** reloads bundled data.

## Testing

Run these commands from the project root. The default tests use the local snapshot and simulated HTTP responses. They cover request retries, key handling, caching, pagination, transaction accounting, ERC-20 deduplication, the published findings and all three Streamlit views.

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m src.findings
```

For an optional browser check, install Playwright separately with `python -m pip install playwright` inside the environment. Run `python docs/capture.py` with Edge installed and the server running on port 8517. The script updates the screenshots and exercises the query form.

Running `python -m src.api` replaces the tracked snapshot. Recalculate the findings and review the dates, screenshots and snapshot test expectations before committing a refresh.

## Limitations

**Scope.** The free network query lacks native transfer volume. All ETH flow charts describe only the selected address's ordinary transactions. Internal calls, token prices and balance reconciliation are outside scope. Token names may be spam or reused. Check the contract address. A wallet address can represent a contract or a person with many addresses.

## Future Improvements

- Add a verified network-wide ETH transfer series with a documented internal transfer policy.
- Support historical backfills bounded by block height and cross-check fee totals against receipts.
- Track completeness per UTC day and add tests for chain reorganizations.
