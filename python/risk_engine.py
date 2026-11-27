"""Reproducible market-risk research prototype. Run from repository root."""
from pathlib import Path
import numpy as np, pandas as pd
from scipy import stats
from scipy.special import xlogy
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import hashlib, json
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'results'; FIG=ROOT/'figures'; OUT.mkdir(exist_ok=True); FIG.mkdir(exist_ok=True)
SEED=20261127; N=200_000; VALUE=1_000_000; DF=5; A=[.975,.99]
import zipfile, io, re
SOURCE=ROOT/'data/12_Industry_Portfolios_daily_CSV.zip'
ASSETS=['NoDur','Durbl','Manuf','Enrgy','Chems','BusEq','Telcm','Utils','Shops','Hlth','Money','Other']; W=np.repeat(1/12,12); rng=np.random.default_rng(SEED)
with zipfile.ZipFile(SOURCE) as z:
    lines=z.read(z.namelist()[0]).decode('utf-8-sig').splitlines()
start=next(i for i,x in enumerate(lines) if x.strip()=='Average Value Weighted Returns -- Daily')
end=next(i for i,x in enumerate(lines) if x.strip()=='Average Equal Weighted Returns -- Daily')
raw=pd.read_csv(io.StringIO('\n'.join([lines[start+1]]+[x for x in lines[start+2:end] if re.match(r'^\d{8},',x)])))
raw=raw.rename(columns={raw.columns[0]:'Date'}); raw.Date=pd.to_datetime(raw.Date.astype(str),format='%Y%m%d'); full=raw.set_index('Date')[ASSETS].replace([-99.99,-999],np.nan).sort_index()/100
assert full.index.is_unique and not full.isna().any().any() and (full>=-1).all().all()
R=full.loc['1990-01-01':].copy(); P=R@W; L=-P*VALUE
R.assign(Portfolio=P).to_csv(OUT/'daily_returns.csv')
full.assign(Portfolio=full@W).to_csv(OUT/'full_history_returns.csv')
windows={'Baseline':('2017-01','2019-12'),'GFC':('2007-01','2009-12'),'COVID':('2020-01','2020-12'),'2022 shock':('2022-01','2022-12')}
base=R.loc['2017':'2019']; C0=base.cov().to_numpy(); m0=base.mean().to_numpy()
THRESHOLD=30000; TRAIN=1000
def write(name, rows):
    d=pd.DataFrame(rows); d.to_csv(OUT/(name+'.csv'),index=False); return d

def fit(x, shrink):
    return (1-shrink)*x.mean().to_numpy()+shrink*m0, (1-shrink)*x.cov().to_numpy()+shrink*C0

def exact(mu,sig,a,model,df=DF):
    if model=='Gaussian':
        z=stats.norm.ppf(a); return mu+sig*z,mu+sig*stats.norm.pdf(z)/(1-a)
    q=stats.t.ppf(a,df); s=sig*np.sqrt((df-2)/df)
    return mu+s*q,mu+s*(df+q*q)/(df-1)*stats.t.pdf(q,df)/(1-a)

def measure(x,a,discrete=False):
    q=np.quantile(x,a,method="inverted_cdf" if discrete else "linear"); u=np.maximum(x-q,0)/(1-a); es=q+u.mean(); se=u.std(ddof=1)/np.sqrt(len(x))
    return q,es,se

def draw(m,c,model,n=N,df=DF):
    z=rng.standard_normal((n,len(W)))@np.linalg.cholesky(c).T
    if model=='Student t': z*=np.sqrt((df-2)/rng.chisquare(df,n))[:,None]
    return -(z+m)@W*VALUE

scenarios={}; scenrows=[]; risk=[]; samples={}; histrows=[]
for name,(start,end) in windows.items():
    x=R.loc[start:end]; shrink=0 if name=='Baseline' else .5
    m,c=fit(x,shrink); scenarios[name]=(m,c)
    corr=np.corrcoef(x.to_numpy().T); avg=corr[np.triu_indices(len(W),1)].mean()
    p=x@W; scenrows.append(dict(scenario=name,days=len(x),shrink=shrink,raw_mean_pct=100*p.mean(),raw_sd_pct=100*p.std(),raw_avg_corr=avg,model_mean_pct=100*m@W,model_sd_pct=100*np.sqrt(W@c@W)))
    for a in A:
        # Empirical historical descriptive reference; small samples cannot resolve extreme tails.
        q,e,_=measure(-p.to_numpy()*VALUE,a,True); histrows.append(dict(scenario=name,alpha=a,n=len(x),VaR=q,ES=e,expected_tail_count=len(x)*(1-a)))
scenarios['Severe hypothetical']=(m0-.005, (2.5**2)*(0.6*C0+0.4*np.outer(np.sqrt(np.diag(C0)),np.sqrt(np.diag(C0)))))
m,c=scenarios['Severe hypothetical']; scenrows.append(dict(scenario='Severe hypothetical',days=0,shrink=np.nan,raw_mean_pct=np.nan,raw_sd_pct=np.nan,raw_avg_corr=np.nan,model_mean_pct=100*m@W,model_sd_pct=100*np.sqrt(W@c@W)))
for name,(m,c) in scenarios.items():
    mu=-VALUE*m@W; sig=VALUE*np.sqrt(W@c@W)
    for model in ['Gaussian','Student t']:
        x=draw(m,c,model); samples[name,model]=x
        for a in A:
            q,e,se=measure(x,a); aq,ae=exact(mu,sig,a,model)
            risk.append(dict(scenario=name,model=model,alpha=a,n=N,VaR=q,ES=e,MCSE_ES=se,CI_low=e-1.96*se,CI_high=e+1.96*se,exact_VaR=aq,exact_ES=ae,z_error=(e-ae)/se,prob_loss_gt_3pct=(x>THRESHOLD).mean()))
sc=write('scenario_parameters',scenrows); risk=write('risk_estimates',risk); hist=write('historical_reference',histrows)
assetrows=[]
for col in R:
    x=R[col]; assetrows.append(dict(asset=col,weight=W[ASSETS.index(col)],mean_pct=100*x.mean(),sd_pct=100*x.std(),skew=stats.skew(x,bias=False),excess_kurtosis=stats.kurtosis(x,bias=False)))
assetrows.append(dict(asset='Portfolio',weight=1,mean_pct=100*P.mean(),sd_pct=100*P.std(),skew=stats.skew(P,bias=False),excess_kurtosis=stats.kurtosis(P,bias=False)))
assets=write('asset_statistics',assetrows); R.corr().to_csv(OUT/'correlation.csv')
# Historical row bootstrap preserves contemporaneous dependence, but adds no new extremes.
hx=-base.to_numpy()@W*VALUE; boot=hx[rng.integers(0,len(hx),N)]; bootrows=[]
for a in A:
    q,e,se=measure(boot,a,True); bootrows.append(dict(alpha=a,VaR=q,ES=e,MCSE_conditional=se,source_days=len(hx)))
write('historical_bootstrap',bootrows)
# Independent repetitions and prefix convergence for the continuous t model.
conv=[]; m,c=scenarios['GFC']; mu=-VALUE*m@W; sig=VALUE*np.sqrt(W@c@W); _,truth=exact(mu,sig,.99,'Student t')
for n in [1000,5000,10000,50000,200000]:
    x=samples['GFC','Student t'][:n]; q,e,se=measure(x,.99)
    conv.append(dict(n=n,ES=e,MCSE=se,CI_low=e-1.96*se,CI_high=e+1.96*se,exact_ES=truth))
conv=write('convergence',conv)
# Repeat simulation to assess calibration of numerical uncertainty; fixed fitted parameters.
rep=[]
for j in range(40):
    x=draw(m,c,'Student t',50000); q,e,se=measure(x,.99)
    rep.append(dict(rep=j+1,n=50000,ES=e,MCSE=se,exact_ES=truth,covered=int(abs(e-truth)<=1.96*se)))
REP=write('mc_repetitions',rep)
# Separate parameter uncertainty: paired circular block resampling inside each calibration period.
# Circular 10-day block bootstrap preserves local serial dependence; diagnostic only.
def block_rows(x, length=10):
    idx=(rng.integers(0,len(x),int(np.ceil(len(x)/length)))[:,None]+np.arange(length))%len(x)
    return x[idx.ravel()[:len(x)]]
par=[]
for name in ['Baseline','GFC','COVID']:
    xx=R.loc[windows[name][0]:windows[name][1]].to_numpy(); b=base.to_numpy()
    for j in range(500):
        bb=block_rows(b); ss=block_rows(xx)
        mm=bb.mean(0) if name=='Baseline' else .5*(bb.mean(0)+ss.mean(0)); cc=np.cov(bb.T) if name=='Baseline' else .5*(np.cov(bb.T)+np.cov(ss.T))
        _,e=exact(-VALUE*mm@W,VALUE*np.sqrt(W@cc@W),.99,'Student t')
        par.append(dict(scenario=name,rep=j+1,ES=e))
PAR=write('parameter_bootstrap',par)
write('parameter_uncertainty',[dict(scenario=name,p025=g.ES.quantile(.025),median=g.ES.median(),p975=g.ES.quantile(.975)) for name,g in PAR.groupby('scenario',sort=False)])
# Rare loss probability with exponential tilting in one dimension. Fixed threshold, known normal benchmark.
m,c=scenarios['Baseline']; mu=-VALUE*m@W; sig=VALUE*np.sqrt(W@c@W); k=(THRESHOLD-mu)/sig; shift=k; true=stats.norm.sf(k)
isrows=[]
for n in [1000,10000,100000,200000]:
    for method in ['Crude MC','Importance sampling']:
        vals=[]; ses=[]
        for rep in range(30):
            z=rng.standard_normal(n)+(shift if method=='Importance sampling' else 0)
            y=(z>k)* (np.exp(-shift*z+shift**2/2) if method=='Importance sampling' else 1.)
            vals.append(y.mean()); ses.append(y.std(ddof=1)/np.sqrt(n))
        isrows.append(dict(n=n,method=method,reps=30,estimate=np.mean(vals),empirical_sd=np.std(vals,ddof=1),mean_MCSE=np.mean(ses),RMSE=np.sqrt(np.mean((np.array(vals)-true)**2)),exact_probability=true,zero_runs=sum(v==0 for v in vals)))
IS=write('importance_sampling',isrows)
# Rolling one-day-ahead VaR. All fits use only earlier days. Fixed df is not tuned on test outcomes.
fore=[]
for i in range(TRAIN,len(P)):
    x=L.iloc[i-TRAIN:i].to_numpy(); realized=L.iloc[i]; mu=x.mean(); sig=x.std(ddof=1)
    ew=.94**(len(x)-1)*x[0]**2+.06*np.dot(.94**np.arange(len(x)-2,-1,-1),x[1:]**2)
    for a in A:
        for model in ['Gaussian','Student t','Historical','EWMA normal','EWMA t']:
            if model in ['Gaussian','Student t']: q,e=exact(mu,sig,a,model)
            elif model=='Historical': q,e,_=measure(x,a,True)
            else: q,e=exact(0,np.sqrt(ew),a,'Student t' if model=='EWMA t' else 'Gaussian')
            fore.append(dict(date=P.index[i].date().isoformat(),model=model,alpha=a,loss=realized,VaR=q,ES=e,hit=int(realized>q),pinball=(a-(realized<q))*(realized-q)))
F=write('backtest_forecasts',fore)
def ll(n0,n1,p):return xlogy(n1,p)+xlogy(n0,1-p)
bt=[]
for (model,a),g in F.groupby(['model','alpha']):
    h=g.hit.to_numpy(); n=len(h); k=int(h.sum()); uc=max(0,2*(ll(n-k,k,k/n)-ll(n-k,k,1-a)))
    n00,n01,n10,n11=[int(np.sum((h[:-1]==i)&(h[1:]==j))) for i,j in [(0,0),(0,1),(1,0),(1,1)]]
    if n00+n01==0 or n10+n11==0: ind=np.nan
    else: ind=max(0,2*(ll(n00,n01,n01/(n00+n01))+ll(n10,n11,n11/(n10+n11))-ll(n00+n10,n01+n11,(n01+n11)/(n-1))))
    bt.append(dict(model=model,alpha=a,n=n,exceptions=k,expected=n*(1-a),hit_rate=k/n,kupiec_p=stats.chi2.sf(uc,1),exact_binomial_p=stats.binomtest(k,n,1-a).pvalue,independence_p=stats.chi2.sf(ind,1),conditional_p=stats.chi2.sf(uc+ind,2),mean_pinball=g.pinball.mean(),n00=n00,n01=n01,n10=n10,n11=n11))
BT=write('backtest_summary',bt)
# Sensitivity: same covariance scale across t dfs, correlations pushed toward one.
sens=[]
for df in [4,5,8,15]:
    for vol in [1,1.5,2,2.5]:
        for rho in [0,.25,.5]:
            cov=vol**2*((1-rho)*C0+rho*np.outer(np.sqrt(np.diag(C0)),np.sqrt(np.diag(C0))))
            q,e=exact(-VALUE*m0@W,VALUE*np.sqrt(W@cov@W),.99,'Student t',df)
            sens.append(dict(df=df,vol_multiplier=vol,corr_mix=rho,VaR=q,ES=e))
S=write('sensitivity',sens)
# Euler ES attribution for elliptical distributions; sum must equal portfolio ES.
attr=[]
for name,(m,c) in scenarios.items():
    q,e=exact(-VALUE*m@W,VALUE*np.sqrt(W@c@W),.99,'Student t'); factor=(e+VALUE*m@W)/(VALUE*np.sqrt(W@c@W))
    contributions=VALUE*W*(-m+factor*(c@W)/np.sqrt(W@c@W)); assert np.isclose(contributions.sum(),e)
    for asset,weight,v in zip(ASSETS,W,contributions): attr.append(dict(scenario=name,asset=asset,weight=weight,ES_contribution=v,share=v/e))
ATTR=write('risk_attribution',attr)
# Recovery: hypothetical initial 25% shock, 24 months, normal log innovations, common random numbers.
# Drifts in log-return units; W has a second explicit shock. No calibration claims for drift.
recovery=[]; paths=[]; nr=50000; horizon=24; initial=.75; sigma=np.log1p(base@W).resample("MS").sum().std(ddof=1)
noise=rng.normal(0,sigma,(nr,horizon)); drift_v=np.r_[np.repeat(.055,6),np.repeat(.008,18)]; drift_w=np.r_[np.repeat(.055,4),-.16,np.repeat(.035,7),np.repeat(.008,12)]; drift_u=np.r_[np.repeat(.005,6),np.repeat(.025,12),np.repeat(.008,6)]
for name,drift in [('V-shaped',drift_v),('W-shaped',drift_w),('Slow recovery',drift_u)]:
    v=np.c_[np.full(nr,initial),initial*np.exp(np.cumsum(noise+drift,axis=1))]; hit=v>=1; reached=hit.any(axis=1); t=np.argmax(hit,axis=1); prob=reached.mean(); terminal=(v[:,-1]>=1).mean(); dd=1-v/np.maximum.accumulate(np.c_[np.ones(nr),v],axis=1)[:,1:]
    recovery.append(dict(scenario=name,n=nr,prob_recover_12=hit[:,:13].any(axis=1).mean(),prob_recover_24=prob,MCSE_prob=np.sqrt(prob*(1-prob)/nr),prob_terminal_above_initial=terminal,median_first_passage_recovered_only=np.median(t[reached]),mean_max_drawdown=dd.max(axis=1).mean(),median_terminal=np.median(v[:,-1])))
    for j in range(horizon+1):
        lo,md,hi=np.quantile(v[:,j],[.05,.5,.95]); paths.append(dict(scenario=name,month=j,p05=lo,median=md,p95=hi))
REC=write('recovery_summary',recovery); PATH=write('recovery_paths',paths)
# Diagnostics: no claim of stochastic-model validity based only on MC accuracy.
assert np.all(risk.ES>=risk.VaR); assert np.all(risk.MCSE_ES>0); assert len(F)==(len(P)-TRAIN)*10; assert np.allclose(sum(W),1); assert all(np.linalg.eigvalsh(c).min()>0 for m,c in scenarios.values()); assert np.all((REC.prob_recover_24>=REC.prob_recover_12)); assert IS.query('n==200000 and method=="Importance sampling"').RMSE.iloc[0]<IS.query('n==200000 and method=="Crude MC"').RMSE.iloc[0]
meta={'source':'Kenneth R. French 12 Industry Portfolios Daily; value-weighted returns; 202609 CRSP vintage','source_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),'raw_rows':len(raw),'return_rows':len(R),'first_source':str(full.index[0].date()),'last_source':str(full.index[-1].date()),'first_return':str(R.index[0].date()),'last_return':str(R.index[-1].date()),'seed':SEED,'n_per_scenario_model':N,'backtest_days':len(P)-TRAIN,'training_days':TRAIN,'portfolio_value':VALUE,'df':DF,'rare_threshold':THRESHOLD,'rare_truth':true,'rare_z':(THRESHOLD-(-VALUE*m0@W))/(VALUE*np.sqrt(W@C0@W)),'recovery_monthly_log_sd':sigma,'python_versions':{'numpy':np.__version__,'pandas':pd.__version__,'matplotlib':matplotlib.__version__}}
(OUT/'metadata.json').write_text(json.dumps(meta,indent=2))
# Publication-quality plots.
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.titleweight':'bold','figure.dpi':150})
colors=['#245b78','#d17939','#19877e','#9c4e66','#68788d']
def save(fig,name):fig.tight_layout();fig.savefig(FIG/(name+'.png'),dpi=170,bbox_inches='tight');plt.close(fig)
fig,ax=plt.subplots(figsize=(9,3.2)); ax.plot(P.index,100*P,color=colors[0],lw=.9); ax.axhline(0,color='#777',lw=.6); ax.axvspan(pd.Timestamp('2007-01-01'),pd.Timestamp('2009-12-31'),color=colors[1],alpha=.18); ax.axvspan(pd.Timestamp('2020-01-01'),pd.Timestamp('2020-12-31'),color=colors[1],alpha=.18); ax.set(ylabel='Daily return (%)',title='Observed portfolio returns | 1990–2026');save(fig,'returns')
fig,ax=plt.subplots(figsize=(7.5,4)); rr=risk[risk.alpha==.99]; names=list(scenarios); xx=np.arange(len(names));
for j,model in enumerate(['Gaussian','Student t']):
    v=rr[rr.model==model].set_index('scenario').loc[names]; ax.bar(xx+(.2 if j else -.2),v.ES/1000,.37,label=model,color=colors[j],yerr=1.96*v.MCSE_ES/1000,capsize=2)
ax.set_xticks(xx,names,rotation=15,ha='right');ax.set(ylabel='99% ES (USD thousands)',title='Tail risk across scenarios');ax.legend(frameon=False);save(fig,'stress')
fig,ax=plt.subplots(figsize=(7.5,4));
for j,model in enumerate(['Gaussian','Student t']):
    v=samples['GFC',model]/1000; ax.hist(v,bins=np.linspace(-100,100,130),density=True,histtype='step',lw=1.6,color=colors[j],label=model);q=rr[(rr.model==model)&(rr.scenario=='GFC')].VaR.iloc[0]/1000;ax.axvline(q,color=colors[j],ls='--')
ax.set(xlabel='Daily loss (USD thousands)',ylabel='Density',title='GFC loss distribution | dashed lines: 99% VaR');ax.legend(frameon=False);save(fig,'loss_distribution')
fig,ax=plt.subplots(figsize=(7,3.7));ax.errorbar(conv.n,conv.ES/1000,yerr=1.96*conv.MCSE/1000,fmt='o-',capsize=4,color=colors[0],label='MC ± 1.96 MCSE');ax.axhline(truth/1000,color=colors[1],ls='--',label='Closed form');ax.set(xscale='log',xlabel='Simulations (log scale)',ylabel='99% ES (USD thousands)',title='Convergence | GFC Student t');ax.legend(frameon=False);save(fig,'convergence')
fig,ax=plt.subplots(figsize=(7,3.7));
for j,(name,g) in enumerate(IS.groupby('method',sort=False)):ax.loglog(g.n,g.RMSE,'o-',label=name,color=colors[j]);
ax.set(xlabel='Draws per repetition',ylabel='RMSE of probability',title='Rare-event estimation | 30 independent repetitions');ax.legend(frameon=False);save(fig,'importance_sampling')
fig,ax=plt.subplots(figsize=(8.5,3.8)); g=F[(F.model=='Student t')&(F.alpha==.99)]; d=pd.to_datetime(g.date);ax.plot(d,g.loss/1000,lw=.8,color=colors[0],label='Realized loss');ax.plot(d,g.VaR/1000,lw=1.2,color=colors[1],label='99% VaR');ax.scatter(d[g.hit==1],g.loss[g.hit==1]/1000,color='#b52d42',s=20,label='Breach');ax.set(ylabel='USD thousands',title='Rolling out-of-sample Student t VaR');ax.legend(frameon=False,ncol=3);save(fig,'backtest')
fig,ax=plt.subplots(figsize=(8,4));
for j,(name,g) in enumerate(PATH.groupby('scenario',sort=False)):
    ax.plot(g.month,g['median'],color=colors[j],label=name,lw=2);ax.fill_between(g.month,g.p05,g.p95,color=colors[j],alpha=.08)
ax.axhline(1,color='#777',ls='--',lw=.9);ax.set(xlabel='Months since initial shock',ylabel='Wealth / pre-crisis wealth',title='Hypothetical recovery paths | median and 5–95% bands');ax.legend(frameon=False);save(fig,'recovery')
fig,ax=plt.subplots(figsize=(7.5,3.7)); g=S[(S.df==5)].pivot(index='vol_multiplier',columns='corr_mix',values='ES')/1000; im=ax.imshow(g,cmap='YlOrRd',aspect='auto');ax.set_xticks(range(len(g.columns)),g.columns);ax.set_yticks(range(len(g.index)),g.index);ax.set(xlabel='Correlation blend toward +1',ylabel='Volatility multiplier',title='99% ES sensitivity (USD thousands)');
for i in range(len(g.index)):
    for j in range(len(g.columns)):ax.text(j,i,f'{g.iloc[i,j]:.0f}',ha='center',va='center',color='black' if g.iloc[i,j]<g.to_numpy().max()*.75 else 'white')
fig.colorbar(im,ax=ax,shrink=.8);save(fig,'sensitivity')
print(json.dumps(meta,indent=2)); print(risk[risk.alpha==.99][['scenario','model','VaR','ES','MCSE_ES']].to_string(index=False));print(BT.to_string(index=False));print(REC.to_string(index=False));print(IS.to_string(index=False))
