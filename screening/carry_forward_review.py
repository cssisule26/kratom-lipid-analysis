#!/usr/bin/env python3
"""Compare an updated unified scan with the pre-rerun review ledger.
Use exact author/thread identity and evidence fingerprint; never auto-merge into the master.
Python standard library only. Human decisions remain distinct from AI-assisted suggestions.
"""
import argparse,csv,json,hashlib
from pathlib import Path
from collections import Counter
csv.field_size_limit(2**31-1)
FINGERPRINT_FIELDS=('source_record_ids','own_text','parent_context','thread_context','post_title')
def key(r):return (r['subreddit'].lower(),r['post_id'] or r['source_record_ids'],r['author_hash'])
def fingerprint(r):return hashlib.sha256(json.dumps([r.get(k,'') for k in FINGERPRINT_FIELDS],ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def rows(path):
    with path.open(encoding='utf-8-sig',newline='') as f:yield from csv.DictReader(f)
def write_csv(path,records,fields):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader();w.writerows(records)
def compare(old,new_dir,out):
    previous={}; old_fields=[]
    for r in rows(old):
        k=key(r)
        if k in previous:raise ValueError('Duplicate prior ledger key: '+str(k))
        previous[k]=r;old_fields=list(r)
    if not previous:raise ValueError('Empty prior ledger')
    if not (new_dir/'aggregate_summary.json').exists():raise ValueError('New scan does not have a completion summary')
    out.mkdir(parents=True,exist_ok=True)
    if any(out.iterdir()):raise ValueError('Output directory must be empty: '+str(out))
    fields=old_fields+['comparison_status','prior_review_status','prior_reason','prior_provisional_id','prior_human_final_decision','prior_human_reviewer','prior_human_notes','same_author_new_or_changed','source_queue']
    seen=set(); counts=Counter(); compact=[]; changed_authors=set()
    for fname in ('all_candidates_REVIEW.csv','other_context_REVIEW.csv'):
        for r in rows(new_dir/fname):
            k=key(r)
            if k in seen:raise ValueError('Duplicate new ledger key: '+str(k))
            seen.add(k);oldr=previous.get(k);f=fingerprint(r)
            state='new' if oldr is None else ('unchanged' if f==oldr['evidence_sha256'] else 'changed_evidence')
            counts[state]+=1
            q={k:r.get(k,'') for k in old_fields};q.update(evidence_sha256=f,comparison_status=state,source_queue=fname)
            if oldr:
                for name in ('review_status','reason','provisional_id','human_final_decision','human_reviewer','human_notes'):q['prior_'+name]=oldr.get(name,'')
            if state=='unchanged':
                for name in ('review_status','reason','triage_priority','provisional_id','related_candidate_key','human_final_decision','human_reviewer','human_notes'):q[name]=oldr.get(name,'')
            else:
                q.update(review_status='pending review of '+state,reason='New author/thread or changed source text/context; inspect before carrying any decision.',triage_priority='P1' if r['primary_terms'] or r['previous_master_ids'] else ('P2' if fname=='all_candidates_REVIEW.csv' else 'P4'),provisional_id='',related_candidate_key='',human_final_decision='',human_reviewer='',human_notes='')
                if not r['author_hash'].startswith('u_deleted_') and r['author_hash']:changed_authors.add(r['author_hash'])
            compact.append(q)
    for q in compact:q['same_author_new_or_changed']='YES' if q['author_hash'] in changed_authors else 'NO'
    write_csv(out/'reconciled_review_ledger.csv',compact,fields)
    missing=[r for k,r in previous.items() if k not in seen];counts['prior_key_missing']=len(missing)
    write_csv(out/'prior_keys_not_recovered.csv',missing,old_fields)
    bykey={key(q):q for q in compact}
    # Source-rich review queues for changed/new primary candidates and context. Old unchanged approvals not auto-updated.
    for source,target in [('all_candidates_REVIEW.csv','new_changed_primary_REVIEW.csv'),('other_context_REVIEW.csv','new_changed_context_REVIEW.csv')]:
        with (new_dir/source).open(encoding='utf-8-sig',newline='') as fi,(out/target).open('w',encoding='utf-8-sig',newline='') as fo:
            rd=csv.DictReader(fi); hdr=list(dict.fromkeys(fields+rd.fieldnames));wr=csv.DictWriter(fo,fieldnames=hdr,extrasaction='ignore');wr.writeheader()
            for r in rd:
                q=bykey[key(r)]
                if q['comparison_status']!='unchanged':wr.writerow({**r,**q})
    (out/'reconciliation_summary.json').write_text(json.dumps(dict(counts),indent=2),encoding='utf-8');print(json.dumps(dict(counts),indent=2))
    return counts
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--old-ledger',type=Path,required=True);p.add_argument('--new-dir',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args();compare(a.old_ledger,a.new_dir,a.output_dir)
