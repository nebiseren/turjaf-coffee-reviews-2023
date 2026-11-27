#!/usr/bin/env python3
"""TURJAF coffee eWOM: source-audited data extraction and statistical analysis.

Uses ORIGINAL Amazon Reviews'23 Grocery_and_Gourmet_Food metadata and reviews.
No data is manufactured, downloaded, or bundled. The output is an observational
research dataset, not product laboratory quality or product defect evidence.

Run:
 python coffee_pipeline_v2.py extract --metadata meta_Grocery_and_Gourmet_Food.jsonl.gz \
   --reviews Grocery_and_Gourmet_Food.jsonl.gz --out results
 python coffee_pipeline_v2.py analyse --out results
 python coffee_pipeline_v2.py coding --out results --n-per-stratum 40

--fit-model adds cluster-robust association models; inspect the coding validation
first. Uncorrected computational text matches are never labelled "validated".
"""
import argparse, collections, csv, gzip, hashlib, json, math, random, re, sqlite3, sys
from datetime import datetime, timezone
from pathlib import Path

FORMATS = ('whole_bean','ground','instant','capsules_pods','ready_drink')
CODES = ('freshness','packaging','sensory','compatibility','price')
EXCLUDED = re.compile(r'\b(?:coffee\s*(?:maker|machine|grinder|filter|mug|table|syrup|creamer|candy|candies|pod\s*holder|cup\s*holder)|coffee[- ]flavou?red|coffee[- ]flavou?r|coffee\s*(?:soap|scrub)|coffee\s*extract\s*supplement|coffee\s*table|coffee\s*(?:treats|biscuits|cookies))\b',re.I)
FORM_RX={
 'capsules_pods':re.compile(r'\b(?:k\s*[- ]?cups?|single[- ]serve\s*(?:coffee|pods?|capsules?)|coffee\s*(?:pods?|capsules?)|nespresso\s*(?:pods?|capsules?|compatible)|keurig\s*(?:pods?|k\s*cups?)|dolce\s+gusto\s*(?:pods?|capsules?))\b',re.I),
 'instant':re.compile(r'\b(?:instant\s*(?:coffee|espresso)|soluble\s*coffee|freeze[- ]dried\s*coffee)\b',re.I),
 'whole_bean':re.compile(r'\b(?:whole[- ]?bean(?:s)?|whole\s+coffee\s+beans?|unground\s+coffee|roasted\s+coffee\s+beans?)\b',re.I),
 'ground':re.compile(r'\b(?:ground\s+coffee|coffee\s+grounds?|pre[- ]ground\s+coffee)\b',re.I),
 'ready_drink':re.compile(r'\b(?:ready[- ]to[- ]drink|bottled\s+coffee|canned\s+coffee|cold[- ]brew\s+(?:coffee|drink)|coffee\s+(?:beverage|drink)s?\b)\b',re.I),
}
# Screening dictionaries only: human-code independent validation data before inference.
COMPLAINT_RX={
 'freshness':re.compile(r'\b(?:stale|rancid|expired|past\s+(?:the\s+)?(?:expiration|expiry)\s+date|not\s+fresh|old\s+(?:beans?|coffee)|smells?\s+stale)\b',re.I),
 'packaging':re.compile(r'\b(?:broken\s+seal|unsealed|seal\s+(?:was\s+)?broken|(?:bag|packet|package|container)\s+(?:was\s+)?(?:torn|ripped|punctured|open|damaged)|spilled\s+(?:everywhere|out)|leak(?:ed|ing)?\s+(?:in\s+)?(?:the\s+)?package|arrived\s+(?:crushed|damaged))\b',re.I),
 'sensory':re.compile(r'\b(?:tastes?\s+(?:burnt|burned|bitter|sour|bad|awful|weak|stale|watery)|too\s+(?:bitter|sour|acidic|weak|watery)|burnt\s+(?:taste|flavou?r)|unpleasant\s+(?:taste|smell)|bitter\s+aftertaste|no\s+(?:coffee\s+)?flavou?r)\b',re.I),
 'compatibility':re.compile(r'\b(?:doesn.t\s+fit|didn.t\s+fit|not\s+compatible|jammed\s+(?:my\s+)?(?:keurig|machine)|(?:pods?|capsules?)\s+(?:are\s+)?(?:leaking|leak|burst|explode)|clog(?:ged|s)?\s+(?:the\s+)?(?:machine|coffee\s*maker))\b',re.I),
 'price':re.compile(r'\b(?:overpriced|too\s+expensive|price\s+(?:has\s+)?(?:increased|went\s+up)|not\s+worth\s+(?:the\s+)?(?:price|money))\b',re.I),
}

def norm(v):
 return ' '.join(str(v or '').split())

def stream_records(path, stats):
 opener=gzip.open if str(path).endswith('.gz') else open
 with opener(path,'rt',encoding='utf8',errors='replace') as f:
  for n,line in enumerate(f,1):
   stats['source_rows']+=1
   try:
    d=json.loads(line)
    if isinstance(d,dict):yield d
    else:stats['nonobject_json']+=1
   except (json.JSONDecodeError,UnicodeError):stats['invalid_json']+=1

def classify(d):
 title=norm(d.get('title')).lower()
 if not re.search(r'\bcoffee\b',title): return 'no_coffee_in_title'
 if EXCLUDED.search(title):return 'excluded_nonbeverage'
 hit=[f for f,rx in FORM_RX.items() if rx.search(title)]
 if len(hit)>1:return 'ambiguous_multiple_forms'
 if not hit:return 'form_unidentified'
 return hit[0]

def sha(s):return hashlib.sha256(s.encode('utf8')).hexdigest()

def extract(a):
 out=a.out;out.mkdir(parents=True,exist_ok=True)
 db=sqlite3.connect(str(out/'coffee_index.sqlite'))
 db.execute('DROP TABLE IF EXISTS meta');db.execute('DROP TABLE IF EXISTS seen')
 db.execute('CREATE TABLE meta(parent_asin TEXT PRIMARY KEY,coffee_form TEXT NOT NULL,product_title TEXT)')
 db.execute('CREATE TABLE seen(row_hash TEXT PRIMARY KEY)')
 meta_counts=collections.Counter();meta_classes=collections.Counter();batch=[]
 auditmeta=out/'metadata_classification_audit.csv'
 with auditmeta.open('w',encoding='utf8',newline='') as fh:
  wr=csv.writer(fh);wr.writerow(['parent_asin','coffee_form','title'])
  for d in stream_records(a.metadata,meta_counts):
   f=classify(d);meta_classes[f]+=1
   asin=str(d.get('parent_asin') or '')
   if f in FORMATS and asin:
    title=norm(d.get('title'));batch.append((asin,f,title));wr.writerow((asin,f,title))
   if len(batch)>=2500:
    db.executemany('INSERT OR REPLACE INTO meta VALUES(?,?,?)',batch);db.commit();batch=[]
  if batch:db.executemany('INSERT OR REPLACE INTO meta VALUES(?,?,?)',batch);db.commit()
 product_count=db.execute('SELECT count(*) FROM meta').fetchone()[0]
 counters=collections.Counter();forms=collections.Counter();products=collections.defaultdict(set)
 rows=out/'coffee_reviews_extracted.csv.gz'
 col=['review_id','parent_asin','coffee_form','rating','year','verified_purchase','review_length','text']+list(CODES)
 lookup_cache={}; misses=set()
 with gzip.open(rows,'wt',encoding='utf8',newline='') as gz:
  wr=csv.DictWriter(gz,fieldnames=col);wr.writeheader()
  for r in stream_records(a.reviews,counters):
   asin=str(r.get('parent_asin') or '')
   if not asin:
    counters['no_parent_asin']+=1;continue
   if asin in misses:continue
   if asin not in lookup_cache:
    row=db.execute('SELECT coffee_form FROM meta WHERE parent_asin=?',(asin,)).fetchone()
    if row:lookup_cache[asin]=row[0]
    else:misses.add(asin);continue
   form=lookup_cache[asin];counters['linked_review']+=1
   txt=norm(r.get('text'))
   if len(txt)<a.min_characters:counters['short_or_empty_text']+=1;continue
   try:rating=float(r['rating'])
   except (KeyError,ValueError,TypeError):counters['invalid_rating']+=1;continue
   if not 1<=rating<=5 or not rating.is_integer():counters['invalid_rating']+=1;continue
   ts=r.get('timestamp');year=''
   try:
    # Dataset officially uses UNIX milliseconds; an empty or invalid timestamp stays missing.
    if ts is not None: year=str(datetime.fromtimestamp(int(ts)/1000,tz=timezone.utc).year)
   except (ValueError,TypeError,OverflowError,OSError):counters['invalid_timestamp']+=1
   if year and (int(year)<1996 or int(year)>2023):counters['out_of_scope_year']+=1;continue
   user=str(r.get('user_id') or 'UNKNOWN')
   # Identical text repeated by same reviewer for a parent product is a duplicate.
   duplicate_key=sha(asin+'\x1f'+user+'\x1f'+txt.lower())
   if db.execute('INSERT OR IGNORE INTO seen VALUES(?)',(duplicate_key,)).rowcount==0:
    counters['duplicate']+=1;continue
   rid=sha(asin+'\x1f'+user+'\x1f'+str(ts)+'\x1f'+txt.lower())[:24]
   verified=r.get('verified_purchase')
   verified_val='1' if verified is True else ('0' if verified is False else '')
   labels={k:int(bool(rx.search(txt))) for k,rx in COMPLAINT_RX.items()}
   wr.writerow({'review_id':rid,'parent_asin':asin,'coffee_form':form,'rating':int(rating),
                'year':year,'verified_purchase':verified_val,'review_length':len(txt),'text':txt,**labels})
   counters['eligible_review']+=1;forms[form]+=1;products[form].add(asin)
 db.commit();db.close()
 audited={'source':'Amazon Reviews 2023 Grocery_and_Gourmet_Food','metadata_source':str(a.metadata),
          'review_source':str(a.reviews),'parameters':{'min_characters':a.min_characters},
          'metadata':dict(meta_counts),'classifications':dict(meta_classes),
          'unique_classified_products':product_count,'reviews':dict(counters),
          'by_format':{k:{'reviews':forms[k],'products':len(products[k])} for k in FORMATS},
          'coding_status':'UNVALIDATED: pattern matches require manual double coding',
          'no_empirical_claim_if_not_validated':True}
 (out/'extraction_audit.json').write_text(json.dumps(audited,indent=2,ensure_ascii=False),encoding='utf8')
 print(json.dumps({'eligible_reviews':counters['eligible_review'],'eligible_products':len(set.union(set(),*products.values())),'by_format':audited['by_format']},indent=2))

def analyse(a):
 import pandas as pd,numpy as np
 out=a.out;src=out/'coffee_reviews_extracted.csv.gz'
 if not src.exists():raise SystemExit('Input not found; run extract first')
 df=pd.read_csv(src,dtype={'parent_asin':str,'coffee_form':str,'year':str},low_memory=False)
 if df.empty:raise SystemExit('Zero eligible reviews. No results are calculated.')
 df['low_rating']=(df.rating<=2).astype('int8')
 tab=df.groupby('coffee_form',observed=True).agg(n_reviews=('rating','size'),n_products=('parent_asin','nunique'),mean_rating=('rating','mean'),low_rating_proportion=('low_rating','mean'),**{k+'_mention_proportion':(k,'mean') for k in CODES})
 tab.to_csv(out/'table1_review_weighted.csv',float_format='%.6f')
 product=df.groupby(['coffee_form','parent_asin'],observed=True).agg(n_reviews=('rating','size'),low_rating_proportion=('low_rating','mean'),**{k+'_mention_proportion':(k,'mean') for k in CODES}).reset_index()
 product.drop(columns=['parent_asin']).groupby('coffee_form').mean(numeric_only=True).to_csv(out/'table2_product_weighted.csv',float_format='%.6f')
 rating=pd.crosstab(df.coffee_form,df.rating);rating.to_csv(out/'table_rating_distribution.csv')
 print('Processed reviews:',len(df),'distinct products:',df.parent_asin.nunique())
 print(tab.round(4).to_string())
 if not a.fit_model:
  print('Descriptives saved. Models disabled by default until human coding validation is reviewed.');return
 validation=out/'validation_summary.json'
 if not validation.exists():
  raise SystemExit('Model execution requires completed independent coding and an adjudication-based validation_summary.json; run validate first.')
 import statsmodels.api as sm
 import statsmodels.formula.api as smf
 from statsmodels.stats.multitest import multipletests
 df['log_length']=np.log1p(df.review_length)
 df['year']=df['year'].fillna('unknown').astype('str')
 df['verified_group']=df.verified_purchase.map({0.0:'unverified',1.0:'verified'}).fillna('unknown')
 results=[]
 # Primary: complaint mention; supports only observational associations.
 # Compatibility is evaluated within capsules/pods, where it has meaning.
 for code in CODES:
  analysis_df=df if code!='compatibility' else df[df.coffee_form=='capsules_pods'].copy()
  if analysis_df[code].nunique()<2:continue
  formula=f'{code} ~ C(coffee_form) + C(year) + C(verified_group) + log_length' if code!='compatibility' else f'{code} ~ C(year) + C(verified_group) + log_length'
  try:
   m=smf.glm(formula=formula,data=analysis_df,family=sm.families.Binomial()).fit(cov_type='cluster',cov_kwds={'groups':analysis_df.parent_asin},maxiter=100)
   for term in m.params.index:
    lo,hi=m.conf_int().loc[term]
    results.append({'model':code,'term':term,'coef':float(m.params[term]),'OR':float(np.exp(m.params[term])),'se':float(m.bse[term]),'p':float(m.pvalues[term]),'CI_lo_OR':float(np.exp(lo)),'CI_hi_OR':float(np.exp(hi)),'n_reviews':len(analysis_df),'n_products':analysis_df.parent_asin.nunique()})
  except Exception as e:print(f'Model {code} failed: {type(e).__name__}: {e}',file=sys.stderr)
 # Secondary: co-occurrence of negative text and negative rating (noncausal).
 try:
  m=smf.glm(formula='low_rating ~ C(coffee_form) + C(year) + C(verified_group) + log_length + freshness + packaging + sensory + price',data=df,family=sm.families.Binomial()).fit(cov_type='cluster',cov_kwds={'groups':df.parent_asin},maxiter=100)
  for term in m.params.index:
   lo,hi=m.conf_int().loc[term]
   results.append({'model':'low_rating_secondary','term':term,'coef':float(m.params[term]),'OR':float(np.exp(m.params[term])),'se':float(m.bse[term]),'p':float(m.pvalues[term]),'CI_lo_OR':float(np.exp(lo)),'CI_hi_OR':float(np.exp(hi)),'n_reviews':len(df),'n_products':df.parent_asin.nunique()})
 except Exception as e:print(f'Secondary model failed: {type(e).__name__}: {e}',file=sys.stderr)
 if results:
  rr=pd.DataFrame(results)
  # Adjust ONLY format contrasts within primary outcome models, family specified below.
  rr['p_BH_within_model_format']=np.nan
  for model,ix in rr.groupby('model').groups.items():
   idx=[i for i in ix if 'C(coffee_form)' in rr.loc[i,'term']]
   if idx:rr.loc[idx,'p_BH_within_model_format']=multipletests(rr.loc[idx,'p'],method='fdr_bh')[1]
  rr.to_csv(out/'model_coefficients.csv',index=False)
 print('Models saved. Coefficient interpretation remains conditional on human codebook validation.')

def make_coding(a):
 import pandas as pd
 import numpy as np
 out=a.out;path=out/'coffee_reviews_extracted.csv.gz'
 if not path.exists():raise SystemExit('Extract before generating coding sheets')
 cols=['review_id','coffee_form','rating','text']+list(CODES)
 df=pd.read_csv(path,usecols=cols)
 df['rating_band']=np.where(df.rating<=2,'low','other')
 df['any_screened_complaint']=(df[list(CODES)].sum(axis=1)>0).map({True:'matched',False:'unmatched'})
 samples=[]
 for key,group in df.groupby(['coffee_form','rating_band','any_screened_complaint'],observed=True):
  samples.append(group.sample(n=min(a.n_per_stratum,len(group)),random_state=a.seed))
 # Oversample rule-positive cases for every complaint and format.
 for form in FORMATS:
  ff=df[df.coffee_form==form]
  for code in CODES:
   gg=ff[ff[code]==1]
   if not gg.empty:samples.append(gg.sample(n=min(a.n_per_stratum,len(gg)),random_state=a.seed+len(code)))
 if not samples:raise SystemExit('No review rows to sample')
 picked=pd.concat(samples).drop_duplicates('review_id').sample(frac=1,random_state=a.seed)
 # Independent coders receive exactly the same cases in shuffled order; blank labels.
 base=picked[['review_id','coffee_form','rating','text']].copy()
 for coder in ('A','B','adjudicated'):
  d=base.copy()
  for k in CODES:d[k]=''
  d['any_complaint']='';d['unclear']='';d['comments']=''
  d.to_csv(out/f'coding_sheet_{coder}.csv',index=False)
 # No raw text in shared QA metrics: only counts and non-identifying strata.
 (out/'coding_sampling_audit.json').write_text(json.dumps({'seed':a.seed,'total_cases':len(picked),'strata':picked.groupby(['coffee_form','rating_band','any_screened_complaint']).size().to_dict().__str__(),'n_per_stratum':a.n_per_stratum,'note':'Human coder sheets intentionally blank; never treat algorithmic screening matches as gold-standard labels.'},indent=2),encoding='utf8')
 print('Blank coding and adjudication sheets saved:',len(picked),'cases each.')

def validate(a):
 import pandas as pd
 out=a.out
 paths={k:out/f'coding_sheet_{k}.csv' for k in ('A','B','adjudicated')}
 if not all(p.exists() for p in paths.values()):raise SystemExit('Missing coding sheets; run coding first.')
 source={k:pd.read_csv(v,dtype={'review_id':str}) for k,v in paths.items()}
 ids={k:set(v.review_id) for k,v in source.items()}
 if len({frozenset(v) for v in ids.values()})!=1:raise SystemExit('Coder sheets contain different review IDs.')
 reports=[]
 for code in CODES:
  labels=[]
  for k in ('A','B','adjudicated'):
   dd=source[k].set_index('review_id')[code]
   if dd.isna().any() or not dd.isin([0,1]).all():raise SystemExit(f'{k} has blank/invalid {code} labels. Fill each case with 0 or 1.')
   labels.append(dd.astype(int).sort_index())
  ca,cb,truth=labels
  po=float((ca==cb).mean()); pA=float(ca.mean());pB=float(cb.mean());pe=pA*pB+(1-pA)*(1-pB)
  kappa=None if pe==1 else float((po-pe)/(1-pe))
  for who,pred in (('A',ca),('B',cb)):
   tp=int(((pred==1)&(truth==1)).sum());fp=int(((pred==1)&(truth==0)).sum());fn=int(((pred==0)&(truth==1)).sum())
   reports.append({'complaint':code,'coder':who,'n':len(truth),'agreement_AB':po,'kappa_AB':kappa,
                   'truth_positive':int(truth.sum()),'precision_vs_adjudication':(tp/(tp+fp) if tp+fp else None),
                   'recall_vs_adjudication':(tp/(tp+fn) if tp+fn else None)})
 pd.DataFrame(reports).to_csv(out/'coding_agreement_report.csv',index=False)
 # Evaluate automatic screening on precisely the same adjudicated sample.
 auto=pd.read_csv(out/'coffee_reviews_extracted.csv.gz',usecols=['review_id']+list(CODES),dtype={'review_id':str}).set_index('review_id')
 gold=source['adjudicated'].set_index('review_id')
 auto=auto.loc[gold.index]
 diagnostics=[]
 for code in CODES:
  x=auto[code].astype(int);y=gold[code].astype(int)
  tp=int(((x==1)&(y==1)).sum());fp=int(((x==1)&(y==0)).sum());fn=int(((x==0)&(y==1)).sum());tn=int(((x==0)&(y==0)).sum())
  ppv=tp/(tp+fp) if tp+fp else None;sens=tp/(tp+fn) if tp+fn else None
  f1=2*ppv*sens/(ppv+sens) if ppv is not None and sens is not None and ppv+sens else None
  diagnostics.append({'code':code,'n':len(y),'tp':tp,'fp':fp,'fn':fn,'tn':tn,'precision':ppv,'recall':sens,'F1':f1})
 pd.DataFrame(diagnostics).to_csv(out/'screening_validation_report.csv',index=False)
 (out/'validation_summary.json').write_text(json.dumps({'completed':True,'cases':len(gold),'caveat':'All review-level labels beyond the coded sample remain automated screening labels. Interpret estimates conditional on observed validation quality.','metrics':diagnostics},indent=2),encoding='utf8')
 print('Manual coder agreement and screening validation saved; inspect F1/precision/recall before modelling.')

def main():
 p=argparse.ArgumentParser(description=__doc__)
 s=p.add_subparsers(dest='command',required=True)
 e=s.add_parser('extract');e.add_argument('--metadata',required=True,type=Path);e.add_argument('--reviews',required=True,type=Path);e.add_argument('--out',required=True,type=Path);e.add_argument('--min-characters',type=int,default=40)
 q=s.add_parser('analyse');q.add_argument('--out',required=True,type=Path);q.add_argument('--fit-model',action='store_true')
 c=s.add_parser('coding');c.add_argument('--out',required=True,type=Path);c.add_argument('--n-per-stratum',default=40,type=int);c.add_argument('--seed',default=20261117,type=int)
 v=s.add_parser('validate');v.add_argument('--out',required=True,type=Path)
 a=p.parse_args()
 if a.command=='extract':
  if not a.metadata.is_file() or not a.reviews.is_file():p.error('Source metadata and review files must exist')
  extract(a)
 elif a.command=='analyse':analyse(a)
 elif a.command=='coding':make_coding(a)
 else:validate(a)
if __name__=='__main__':main()