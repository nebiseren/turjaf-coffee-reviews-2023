#!/usr/bin/env python3
"""Flag likely borderline product titles for manual review.
An automated flag is not a determination of product eligibility. Keep output PRIVATE.
Input is the original metadata_classification_audit.csv regenerated locally.
"""
import argparse,csv,re
from pathlib import Path
RX={
 'powder_or_ground':re.compile(r'\b(?:ground|coarse grind|powder|bean bags?|coffee beans?|instant|freeze dried|drink mix|mix packets?)\b',re.I),
 'concentrate_or_syrup':re.compile(r'\b(?:concentrate|syrup|coffee shot|cold brew kit|starter kit|pods?|capsules?)\b',re.I),
 'accessory_or_equipment':re.compile(r'\b(?:machine|coffee maker|filter|refillable|brewer|grinder|mug)\b',re.I),
}
def main():
 p=argparse.ArgumentParser();p.add_argument('--metadata-audit',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
 a=p.parse_args();a.out.parent.mkdir(parents=True,exist_ok=True)
 with a.metadata_audit.open(encoding='utf8',newline='') as f:rr=list(csv.DictReader(f))
 ready=[r for r in rr if r.get('coffee_form')=='ready_drink']
 flags=[]
 for r in ready:
  tags=[name for name,rx in RX.items() if rx.search(r.get('title',''))]
  if tags:flags.append({'parent_asin':r['parent_asin'],'title':r['title'],'automatic_warning':'; '.join(tags),'manual_include_0_or_1':'','manual_reason':''})
 with a.out.open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=['parent_asin','title','automatic_warning','manual_include_0_or_1','manual_reason']);w.writeheader();w.writerows(flags)
 print('ready_to_drink_title_candidates',len(ready),'flagged_for_review',len(flags),'no automatic exclusions made')
if __name__=='__main__':main()
