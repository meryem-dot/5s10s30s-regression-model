"""Rebuild the DATA, HISTORY and MOMENTUM blocks of index.html from a Bloomberg export.

Usage: python scripts/update_model.py data.xlsx index.html END_DATE
The workbook has date/value column pairs: 5s10s30s, Vol(3m10y), OAT/RX, 1y1y 6s (in %), US 5s10s30s.
Windows: 3m and 6m back from END_DATE. Rows with a missing input (e.g. US holidays) are dropped.
HISTORY holds every day where all five series exist (section 3), MOMENTUM every close of the fly (Momentum tab).
"""
import json, math, sys
import openpyxl

import numpy as np, pandas as pd, statsmodels.api as sm
from statsmodels.stats.outliers_influence import variance_inflation_factor as vif
from statsmodels.stats.diagnostic import acorr_breusch_godfrey, het_breuschpagan
from statsmodels.stats.stattools import durbin_watson, jarque_bera
from statsmodels.tsa.stattools import coint
TERMS=['Vol(3m10y)','SOFR 5s10s30s','OAT/RX','1y1y 6s']
# ECB meetings, drawn as dotted lines in section 3. Add new ones here.
ECB=['2024-07-18', '2024-09-12', '2024-10-17', '2024-12-12', '2025-01-30', '2025-03-06', '2025-04-17', '2025-06-05', '2025-07-24', '2025-09-11', '2025-10-30', '2025-12-18', '2026-02-05', '2026-03-19', '2026-04-30', '2026-06-11', '2026-07-23', '2026-09-10', '2026-10-29', '2026-12-17']
R={"Engle-Granger cointegration p-value (1 lag)":"Below 0.05: residual is stationary, so the levels relationship is not spurious",
"Engle-Granger p-value (lags picked by AIC)":"Same test with many lags; weak on short samples. If it disagrees with the 1-lag test, treat cointegration as uncertain",
"Durbin-Watson":"Near 2 means no autocorrelation; well below 2 means plain t-stats are overstated (see Newey-West t)",
"Breusch-Godfrey p-value (5 lags)":"Below 0.05: serial correlation in residuals",
"Breusch-Pagan p-value":"Below 0.05: heteroskedastic residuals",
"Jarque-Bera p-value":"Below 0.05: residuals not normal, so read the 2-sigma bands with care",
"Residual AR(1) coefficient":"Positive and large: residual persists; negative: daily residuals partly reverse the next day",
"Residual half-life (days)":"How long a gap to fair value takes to halve; blank when the residual does not persist",
"Out-of-sample RMSE, last third of window (bp)":"Compare with the standard error of regression: much higher means the coefficients drift"}
r=lambda v,n: None if v is None or (isinstance(v,float) and not math.isfinite(v)) else round(float(v),n)
def fit(y,X,lev,levels_df):
  Xc=sm.add_constant(X); m=sm.OLS(y,Xc).fit(); h=m.get_robustcov_results('HAC',maxlags=5)
  df=m.df_resid; coefs=[]
  for i,t in enumerate(['Intercept']+TERMS):
    row=dict(term=t,coef=r(m.params.iloc[i],4),se=r(m.bse.iloc[i],4),t=r(m.tvalues.iloc[i],2),p=r(m.pvalues.iloc[i],4),t_hac=r(h.tvalues[i],2),vif=None,r2_alone=None,partial_r2=None,sd_move_bp=None,contrib_bp=None)
    if i:
      b=m.params.iloc[i]; tv=m.tvalues.iloc[i]
      row.update(vif=r(vif(Xc.values,i),2),r2_alone=r(sm.OLS(y,sm.add_constant(X[t])).fit().rsquared,3),partial_r2=r(tv**2/(tv**2+df),3),
        sd_move_bp=r(abs(b)*X[t].std(),2),contrib_bp=r(b*(levels_df[t].iloc[-1]-levels_df[t].iloc[0]),2))
    coefs.append(row)
  e=m.resid
  rows=[dict(date=d,actual=r(y[d],2),fitted=r(m.fittedvalues[d],2),residual=r(e[d],2),level=r(levels_df.y[d],2)) for d in y.index]
  ar1=sm.OLS(e.values[1:],sm.add_constant(e.values[:-1])).fit().params[1]
  hl=-math.log(2)/math.log(ar1) if 0<ar1<1 else None
  k=int(len(y)*2/3); mo=sm.OLS(y.iloc[:k],Xc.iloc[:k]).fit(); oos=np.sqrt(((y.iloc[k:]-mo.predict(Xc.iloc[k:]))**2).mean())
  diag=[]
  if lev:
    diag+= [("Engle-Granger cointegration p-value (1 lag)",r(coint(y,X,maxlag=1,autolag=None)[1],4)),("Engle-Granger p-value (lags picked by AIC)",r(coint(y,X,autolag='aic')[1],4))]
  diag+=[("Durbin-Watson",r(durbin_watson(e),2)),("Breusch-Godfrey p-value (5 lags)",r(acorr_breusch_godfrey(m,nlags=5)[1],4)),
    ("Breusch-Pagan p-value",r(het_breuschpagan(e,Xc)[1],4)),("Jarque-Bera p-value",r(jarque_bera(e)[1],4)),
    ("Residual AR(1) coefficient",r(ar1,2)),("Residual half-life (days)",r(hl,1) if hl else None),("Out-of-sample RMSE, last third of window (bp)",r(oos,2))]
  return rows,coefs,[dict(r2=r(m.rsquared,3),adj_r2=r(m.rsquared_adj,3),f=r(m.fvalue,1),sigma=r(np.sqrt(m.scale),2),n=int(m.nobs),dw=r(durbin_watson(e),2))],[dict(test=a,value=v,reading=R[a]) for a,v in diag]
def frame(c):
  return pd.DataFrame({'y':c['fly'],TERMS[0]:c['vol'],TERMS[1]:c['us'],TERMS[2]:c['oat'],TERMS[3]:{k:v*100 for k,v in c['y1'].items()}}).dropna().sort_index()
def history(c,end):
  df=frame(c).loc[:end]; days=list(df.index)
  return dict(dates=days,ecb=[d for d in ECB if days[0]<=d<=days[-1]],series=[dict(term='5s10s30s 6s' if k=='y' else k,v=[r(v,2) for v in df[k]]) for k in ['y']+TERMS])
def momentum(c,end):
  days=[d for d in sorted(c['fly']) if d<=end]
  return dict(dates=days,v=[r(c['fly'][d],2) for d in days])
def build(c,end,starts):
  df=frame(c)
  out={}
  for w,s in starts.items():
    L=df.loc[s:end]; D=L.diff().dropna(); o={}
    o['regression_levels'],o['coefs_levels'],o['fit_levels'],o['diagnostics_levels']=fit(L.y,L[TERMS],True,L)
    o['regression_changes'],o['coefs_changes'],o['fit_changes'],o['diagnostics_changes']=fit(D.y,D[TERMS],False,L)
    out[w]=o
  return out
def load(p):
  ws=openpyxl.load_workbook(p,data_only=True).active
  rows=list(ws.iter_rows(min_row=3,values_only=True))
  cols={}
  for j,name in enumerate(['fly','vol','oat','y1','us']):
    # A date can appear twice when a fresh pull is pasted above an older one.
    # Keep the first (top) value and warn when the two copies disagree.
    col={}
    for r in rows:
      if r[2*j] is None or r[2*j+1] is None: continue
      d=r[2*j].date().isoformat()
      if d not in col: col[d]=r[2*j+1]
      elif abs(col[d]-r[2*j+1])>1e-9:
        print(f'warning: {name} {d} appears twice ({col[d]} kept, {r[2*j+1]} dropped)',file=sys.stderr)
    cols[name]=col
  return cols
if __name__=='__main__':
  xlsx,html,end=sys.argv[1:4]
  e=pd.Timestamp(end)
  starts={'3m':(e-pd.DateOffset(months=3)).date().isoformat(),'6m':(e-pd.DateOffset(months=6)).date().isoformat()}
  c=load(xlsx); s=open(html).read()
  for name,val in [('DATA',build(c,end,starts)),('HISTORY',history(c,end)),('MOMENTUM',momentum(c,end))]:
    i=s.index(f'const {name} = ')+len(f'const {name} = '); _,n=json.JSONDecoder().raw_decode(s[i:])
    s=s[:i]+json.dumps(val,separators=(',',':'))+s[i+n:]
  open(html,'w').write(s)
