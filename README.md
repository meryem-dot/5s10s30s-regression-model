# 5s10s30s 6s regression model

Interactive page for the EUR 5s10s30s 6s fly regression on Vol(3m10y), SOFR 5s10s30s, OAT/RX and 1y1y 6s, in levels and daily changes, over 3-month and 6-month windows.

The page is a single self-contained `index.html` (d3 loads from cdnjs). Figures are a fixed snapshot as of 23 Dec 2026.

The **Signal backtest** tab (link straight to it with `#backtest`) trades the levels residual at ±kσ (receive above, pay below) on the page's own fit, with switches for window, entry, exit (back inside ±0.5σ or a 1–10 day hold) and a 60-day band check, plus a win-rate optimiser, an exit-rule comparison and the trade list. It uses the in-sample fit, so the results look better than a live strategy would. It updates automatically when the `DATA` block is refreshed.

**What moves it, by component** (section 3 of the levels view) splits a move in the fly into each factor's move times its beta, between any two dates, and charts the fly against its factors.

The **Momentum** tab (`#momentum`) shows the fly with its 15, 30, 60 and 120-day averages and marks the crosses between them.

## Launch it

- **GitHub Pages:** Settings → Pages → Source: *Deploy from a branch* → Branch `main`, folder `/ (root)` → Save. The site appears at `https://<your-login>.github.io/<repo-name>/` within a minute or two.
- **Locally:** download `index.html` and open it in a browser.

## Update the data

Export the five series (5s10s30s, Vol(3m10y), OAT/RX, 1y1y 6s, US 5s10s30s) as date/value column pairs, then run:

```
pip install openpyxl pandas statsmodels
python scripts/update_model.py data.xlsx index.html 2026-12-23
```

It refits both windows and rewrites the `DATA`, `HISTORY` and `MOMENTUM` blocks in `index.html`. Change the "Latest (…)" legend labels and the date above by hand, and add new ECB meetings to `ECB` in the script.
