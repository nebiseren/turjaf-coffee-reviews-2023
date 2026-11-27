#!/usr/bin/env python3
"""Visualize only real values from actual CSV outputs; never synthesize results."""
import argparse
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);args=p.parse_args()
base=args.input
sen=pd.read_csv(base/'minimum_reviews_sensitivity.csv')
bs=pd.read_csv(base/'product_cluster_bootstrap_2000.csv')
order=['whole_bean','ground','instant','capsules_pods','ready_drink']
labels={'whole_bean':'Whole bean','ground':'Ground','instant':'Instant','capsules_pods':'Capsules/pods','ready_drink':'Ready to drink'}
plot=sen[sen.outcome=='low_rating'].copy()
fig,ax=plt.subplots(figsize=(9,4.5))
for threshold,style in ((1,'-o'),(5,'--s'),(10,':^')):
    g=plot[plot.min_reviews==threshold].set_index('format').reindex(order)
    ax.plot([labels[o] for o in order],g['difference_pp'],style,label=f'At least {threshold} reviews')
ax.axhline(0,color='grey',linewidth=.8)
ax.set_ylabel('Product − review weighted share (pp)');ax.set_title('Low-rating sensitivity to minimum product review count')
ax.legend();ax.tick_params(axis='x',rotation=25);fig.tight_layout();fig.savefig(base/'Figure_A_Minimum_Reviews.png',dpi=300);plt.close(fig)

plot=bs[bs.outcome=='low_rating'].set_index('format').reindex(order).reset_index()
fig,ax=plt.subplots(figsize=(8.5,4.5));x=range(len(plot))
y=plot['difference_pp'].to_numpy()
err_lo=y-plot['difference_CI_lo'].to_numpy();err_hi=plot['difference_CI_hi'].to_numpy()-y
ax.errorbar(list(x),y,yerr=[err_lo,err_hi],fmt='o',capsize=3)
ax.axhline(0,color='grey',linewidth=.8);ax.set_xticks(list(x),[labels[k] for k in plot['format']],rotation=25)
ax.set_ylabel('Difference in percentage points (95% product bootstrap CI)')
ax.set_title('Product vs review weighting for low ratings')
fig.tight_layout();fig.savefig(base/'Figure_B_Cluster_Bootstrap_Difference.png',dpi=300);plt.close(fig)

if (base/'low_rating_association_cluster_se.csv').exists():
    mod=pd.read_csv(base/'low_rating_association_cluster_se.csv')
    g=mod[mod.term.str.contains('C(coffee_form)',regex=False,na=False)].copy()
    if not g.empty:
        fig,ax=plt.subplots(figsize=(8,4.5));x=range(len(g))
        estimate=g.odds_ratio.to_numpy()
        ax.errorbar(list(x),estimate,yerr=[estimate-g.OR_lo.to_numpy(),g.OR_hi.to_numpy()-estimate],fmt='o',capsize=3)
        ax.axhline(1,color='grey',linewidth=.8)
        ax.set_xticks(list(x),g.term.str.replace('C(coffee_form)[T.','',regex=False).str.replace(']','',regex=False),rotation=30)
        ax.set_ylabel('Odds ratio (95% cluster-robust CI)')
        ax.set_title('Adjusted associations with low star ratings')
        fig.tight_layout();fig.savefig(base/'Figure_C_Year_Adjusted_Model.png',dpi=300);plt.close(fig)
print('Created real-data figures in',base)
