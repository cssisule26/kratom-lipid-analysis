#!/usr/bin/env python3
"""Validate an already adjudicated private selection and export descriptive aggregates.
This does not automatically select or code narratives; the original source-specific
AI-assisted annotations are not distributed. See documentation/coding_protocol.md.
"""
import argparse,csv,json
from collections import Counter
from pathlib import Path
csv.field_size_limit(2**31-1)
PHASES=['During use','Taper/reduction','After cessation','Unclear','Multiple phases']
DIRECTIONS=['Favorable','Unfavorable','Mixed','Stable','Other/atypical']
STATUSES=['High/abnormal','Normal','Diagnosis/history','Low/atypical','Unclear','Mixed/atypical','Abnormal unspecified','Numerical only']
def aggregate(path,out):
    with path.open(encoding='utf-8-sig',newline='') as f: rows=list(csv.DictReader(f))
    ids=[r['record_id'] for r in rows]
    if not rows or '' in ids or len(ids)!=len(set(ids)): raise ValueError('Empty selection or duplicate/missing record IDs')
    groups=Counter(r['subreddit'] for r in rows); d=Counter(); s=Counter(); split=Counter()
    for r in rows:
        flag=r['include_non_kava_analysis']
        if flag=='No':split['separate']+=1;continue
        if flag!='Yes':raise ValueError('Missing exposure scope flag')
        typ=r['analysis_outcome_type'];split['main']+=1
        if typ=='Change':
            phase=r['analysis_phase'];direction=r['analysis_direction']
            if phase not in PHASES or direction not in DIRECTIONS:raise ValueError('Unrecognized phase/direction')
            d[phase,direction]+=1
        elif typ=='Status/history':
            status=r['analysis_status']
            if status not in STATUSES:raise ValueError('Unrecognized status')
            s[status]+=1
        else:raise ValueError('Unrecognized outcome type')
    assert sum(d.values())+sum(s.values())==split['main']
    out.mkdir(parents=True,exist_ok=True)
    def write(name,head,records):
        with (out/name).open('w',encoding='utf-8',newline='') as f:
            w=csv.writer(f);w.writerow(head);w.writerows(records)
    write('selected_by_subreddit.csv',['subreddit','count'],sorted(groups.items()))
    write('direction_by_phase.csv',['analysis_phase']+DIRECTIONS,[[p]+[d[p,c] for c in DIRECTIONS] for p in PHASES])
    write('status_counts.csv',['analysis_status','count'],[[k,s[k]] for k in STATUSES])
    summary=dict(selected_count=len(rows),main_count=split['main'],separate_count=split['separate'],change_count=sum(d.values()),status_count=sum(s.values()))
    (out/'selection_totals.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
    return summary
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--coded-master',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args();print(json.dumps(aggregate(a.coded_master,a.output_dir),indent=2))
