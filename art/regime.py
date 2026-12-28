"""Snapshot of the real btc-quant-analysis score. Usage: regime.py <folder with bull_bear.py, indicators.py, csv>"""
import sys, json, pathlib
src = pathlib.Path(sys.argv[1]); sys.path.insert(0, str(src))
import pandas as pd
from indicators import add_indicators
from bull_bear import get_bull_bear_regime
df = add_indicators(pd.read_csv(src/"prices_btc_usd.csv", parse_dates=["Date"], index_col="Date"))
out = []
for i in range(len(df)-365, len(df)):
    d = df.iloc[:i+1]
    out.append([d.index[-1].strftime("%Y-%m-%d"), round(float(d.Close.iloc[-1])), get_bull_bear_regime(d.iloc[-1], d)[1]])
(pathlib.Path(__file__).parent/"regime.json").write_text(json.dumps(out))
print(out[0], out[-1], min(o[2] for o in out), max(o[2] for o in out))
