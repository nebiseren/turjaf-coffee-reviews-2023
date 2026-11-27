#!/usr/bin/env python3
"""Full-data analyses for coffee review study (run only on original-source extraction).

Inputs: coffee_reviews_extracted.csv.gz from scripts/coffee_pipeline_v2.py.
Outputs are not present until this program is run on the actual original data.
No simulated data, inferred results or manuscript-ready values are embedded.
"""
from __future__ import annotations
import argparse, csv, json, math, hashlib
from pathlib import Path

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',type=Path,required=True,help='Real extracted review-level CSV or CSV.gz')
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--bootstrap',type=int,default=2000)
    p.add_argument('--seed',type=int,default=20261123)
    p.add_argument('--no-model',action='store_true')
    args=p.parse_args()
    import numpy as np
    import pandas as pd
    args.out.mkdir(parents=True,exist_ok=True)
    df=pd.read_csv(args.input,low_memory=False,dtype={'parent_asin':'str','coffee_form':'str','year':'str'})
    required={'parent_asin','coffee_form','rating','year','verified_purchase','review_length','freshness','packaging','sensory','compatibility','price'}
    absent=required-set(df.columns)
    if absent:raise SystemExit(f'Missing data columns: {sorted(absent)}')
    if len(df)<100:raise SystemExit('Less than 100 rows. Full-study estimates are not appropriate.')
    if df.parent_asin.isna().any():raise SystemExit('Missing parent_asin')
    for col in ('freshness','packaging','sensory','compatibility','price'):
        df[col]=pd.to_numeric(df[col],errors='raise').astype('int8')
        if not df[col].isin([0,1]).all():raise SystemExit(f'Invalid {col}')
    df['low_rating']=(df.rating<=2).astype('int8')
    measures=['low_rating','freshness','packaging','sensory']
    per_product=df.groupby(['coffee_form','parent_asin'],observed=True).agg(n=('low_rating','size'),**{c+'_sum':(c,'sum') for c in measures}).reset_index()
    for c in measures:per_product[c+'_mean']=per_product[c+'_sum']/per_product['n']
    # Registered two-unit estimands and minimum-review sensitivity checks.
    sensitivities=[]
    for f,pdsub in per_product.groupby('coffee_form',sort=True):
        for minimum in (1,5,10):
            g=pdsub.loc[pdsub.n>=minimum]
            if g.empty:continue
            for c in measures:
                rw=float(g[c+'_sum'].sum()/g.n.sum())
                pw=float(g[c+'_mean'].mean())
                sensitivities.append(dict(format=f,min_reviews=minimum,n_products=len(g),n_reviews=int(g.n.sum()),outcome=c,review_weighted=rw,product_weighted=pw,difference_pp=(pw-rw)*100))
    pd.DataFrame(sensitivities).to_csv(args.out/'minimum_reviews_sensitivity.csv',index=False,float_format='%.9f')
    # Resample PRODUCTS, keeping the selected product's review counts and outcomes together.
    # Percentile intervals for BOTH estimands and their difference; 2000 is the planned number.
    rng=np.random.default_rng(args.seed)
    boot=[]
    for form,g in per_product.groupby('coffee_form',sort=True):
        prod_n=g.n.to_numpy(dtype='float64')
        if len(prod_n)<2:continue
        product_means=np.stack([g[c+'_mean'].to_numpy('float64') for c in measures],axis=1)
        product_sums=np.stack([g[c+'_sum'].to_numpy('float64') for c in measures],axis=1)
        simulations=[]
        for start in range(0,args.bootstrap,100):
            batch=min(100,args.bootstrap-start)
            picks=rng.integers(0,len(g),size=(batch,len(g)))
            pw=product_means[picks].mean(axis=1)
            rw=product_sums[picks].sum(axis=1)/prod_n[picks].sum(axis=1)[:,None]
            simulations.append((pw,rw))
        pw_draws=np.concatenate([r[0] for r in simulations],axis=0)
        rw_draws=np.concatenate([r[1] for r in simulations],axis=0)
        for j,c in enumerate(measures):
            pw=float(g[c+'_mean'].mean());rw=float(g[c+'_sum'].sum()/g.n.sum())
            dif=(pw_draws[:,j]-rw_draws[:,j])*100
            boot.append(dict(format=form,outcome=c,n_products=len(g),n_reviews=int(g.n.sum()),reps=args.bootstrap,
                             review_weighted=rw,review_CI_lo=float(np.quantile(rw_draws[:,j],.025)),review_CI_hi=float(np.quantile(rw_draws[:,j],.975)),
                             product_weighted=pw,product_CI_lo=float(np.quantile(pw_draws[:,j],.025)),product_CI_hi=float(np.quantile(pw_draws[:,j],.975)),
                             difference_pp=(pw-rw)*100,difference_CI_lo=float(np.quantile(dif,.025)),difference_CI_hi=float(np.quantile(dif,.975))))
    pd.DataFrame(boot).to_csv(args.out/'product_cluster_bootstrap_2000.csv',index=False,float_format='%.9f')
    pd.DataFrame([dict(format=f,n_products=len(g),n_reviews=int(g.n.sum()),min_reviews=int(g.n.min()),median_reviews=float(g.n.median()),p90_reviews=float(g.n.quantile(.9)),p99_reviews=float(g.n.quantile(.99)),max_reviews=int(g.n.max())) for f,g in per_product.groupby('coffee_form',sort=True)]).to_csv(args.out/'per_product_review_count_distribution.csv',index=False)
    audit={'source':str(args.input),'n_reviews':len(df),'n_products':df.parent_asin.nunique(),'bootstrap_reps':args.bootstrap,'seed':args.seed,
           'methods':'Products are resampled with replacement; entire product review counts and outcomes are retained. No human-labeled prevalence claims.'}
    if not args.no_model:
        import statsmodels.api as sm
        import statsmodels.formula.api as smf
        df['verified_group']=df.verified_purchase.map({1:'verified',0:'not_verified','1':'verified','0':'not_verified'}).fillna('unknown')
        df['year_clean']=df.year.fillna('unknown').astype(str).replace({'nan':'unknown','':'unknown'})
        df['log_length']=np.log1p(pd.to_numeric(df.review_length,errors='coerce'))
        fitdf=df.dropna(subset=['log_length'])
        # Association model. NOT a causal explanation and NOT a random-effects model.
        model=smf.glm('low_rating ~ C(coffee_form) + C(year_clean) + C(verified_group) + log_length',
                      data=fitdf,family=sm.families.Binomial()).fit(cov_type='cluster',cov_kwds={'groups':fitdf.parent_asin},maxiter=100)
        ci=model.conf_int()
        result=[dict(term=name,coef=float(coef),odds_ratio=float(np.exp(coef)),OR_lo=float(np.exp(ci.loc[name,0])),OR_hi=float(np.exp(ci.loc[name,1])),p=float(model.pvalues.loc[name])) for name,coef in model.params.items()]
        pd.DataFrame(result).to_csv(args.out/'low_rating_association_cluster_se.csv',index=False)
        audit['model']=dict(family='binomial',cluster='parent_asin',n_obs=int(model.nobs),model_converged=bool(model.converged),reference_note='Format reference level determined by statistical software alphabetical coding; see coefficient names.')
    (args.out/'analysis_audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(audit,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
