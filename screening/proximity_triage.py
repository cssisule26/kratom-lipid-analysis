#!/usr/bin/env python3
"""Reference lexical ranking from the December 8 review; scores are not inclusion decisions.
Input and output contain personal narratives. Keep both private.
"""
import argparse, csv, re
from pathlib import Path
csv.field_size_limit(2**31-1)
lip=re.compile(r'\b(?:cholest\w*|ldl(?:-c)?|hdl(?:-c)?|triglycer\w*|trigs|lipid(?:s| panel| profile)?|apob|vldl|statins?|lipitor|crestor|atorvastatin|rosuvastatin|ezetimibe)\b',re.I)
fp=re.compile(r'\b(?:i|my|me|mine|we|our)\b',re.I)
out=re.compile(r'\b(?:high\w*|low\w*|normal\w*|elevat\w*|drop\w*|decreas\w*|increas\w*|rais\w*|reduc\w*|improv\w*|wors\w*|perfect|fine|good|bad|healthy|borderline|level\w*|result\w*|blood\w*|test\w*|lab\w*|panel\w*|diagnos\w*|check\w*|went|down|up|stable|steady|\d{2,3})\b',re.I)
def hits(s):
 s=re.sub(r'\s+',' ',s); chunks=[]
 for m in lip.finditer(s):
  a=max(0,m.start()-120); z=min(len(s),m.end()+130); w=s[a:z]; score=3*bool(fp.search(w))+3*bool(out.search(w))+2*bool(re.search(r'\b(?:my|mine)\b',w,re.I))+bool(re.search(r'\b\d{2,3}\b',w))+bool(re.search(r'\b(?:kratom|quit|gpd|grams|taking|using)\b',w,re.I));chunks.append((score,w))
 return sorted(chunks,reverse=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    if a.input.resolve()==a.output.resolve(): p.error('Use a separate output file')
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.input.open(encoding='utf-8-sig',newline='') as fi, a.output.open('x',encoding='utf-8-sig',newline='') as fo:
        rd=csv.DictReader(fi)
        if 'own_text' not in (rd.fieldnames or []): p.error('Input needs own_text')
        fields=list(dict.fromkeys(rd.fieldnames+['score2','compact']))
        wr=csv.DictWriter(fo,fieldnames=fields);wr.writeheader()
        for r in rd:
            h=hits(r['own_text']);r['score2']=max([v[0] for v in h] or [0]);r['compact']=' || '.join(dict.fromkeys(w for _,w in h[:2]));wr.writerow(r)
if __name__=='__main__':main()
