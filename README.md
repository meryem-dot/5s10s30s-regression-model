# 5s10s30s 6s regression model

Interactive page for the EUR 5s10s30s 6s fly regression on Vol(3m10y), SOFR 5s10s30s, OAT/RX and 1y1y 6s, in levels and daily changes, over 3-month and 6-month windows.

The page is a single self-contained `index.html` (d3 loads from cdnjs). Figures are a fixed snapshot as of 17 Dec 2026.

## Launch it

- **GitHub Pages:** Settings → Pages → Source: *Deploy from a branch* → Branch `main`, folder `/ (root)` → Save. The site appears at `https://<your-login>.github.io/<repo-name>/` within a minute or two.
- **Locally:** download `index.html` and open it in a browser.

## Update the data

Export the five series (5s10s30s, Vol(3m10y), OAT/RX, 1y1y 6s, US 5s10s30s) as date/value column pairs, then run:

```
pip install openpyxl pandas statsmodels
python scripts/update_model.py data.xlsx index.html 2026-12-17
```

It refits both windows and rewrites the `DATA` block in `index.html`. Change the "Latest (…)" legend labels and the date above by hand.
