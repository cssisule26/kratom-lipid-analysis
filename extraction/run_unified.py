#!/usr/bin/env python3
"""Unified recall-first Reddit lipid screen. Python 3.9+, standard library only.
Outputs candidates, not final diagnoses or validated results. Original archives read-only.
"""
import argparse,csv,gzip,hashlib,json,re,sqlite3,tempfile,sys
from collections import Counter,defaultdict
from pathlib import Path
from datetime import datetime,timezone
from lipid_dictionary import VERSION,match,old_match,P,M,L,O,E,F,N,A

SUBS=['kratom','quittingkratom','KratomKorner','Kratom_Info_Exchange','kratomcommunity','Cholesterol','Quittingfeelfree','KratomDeals']
DEFAULT=SUBS[:5]
FILE=re.compile(r'^r_(.+?)_(posts|comments)(?:\s*\(\d+\)|[._-]\d+)?\.jsonl(?:\.\d+|\s*\(\d+\))?(?:\.gz)?$',re.I)
ID=re.compile(r'^[a-z0-9]+$',re.I)
DELETED={'','[deleted]','[removed]','deleted'}
FIELDS=['subreddit','post_id','author_hash','review_priority','discovery_route','primary_terms','medication_terms','broad_terms','old_dictionary_hit','source_record_ids','first_utc_date','last_utc_date','post_title','own_text','lipid_evidence_excerpt','parent_context','thread_context','source_links','previous_master_ids','possible_same_author_elsewhere','human_include','human_analyte','human_outcome_type','human_exposure_timing','human_before','human_after','human_value','human_unit','human_change','human_direction','human_confounders','human_age','human_sex_gender_descriptor','human_product_type','human_daily_amount','human_duration','human_notes']
DIRECT=['subreddit','kind','record_id','post_id','parent_id','author_hash','utc_date','primary_terms','medication_terms','broad_terms','old_dictionary_hit','source_link','text']
STATS=['subreddit','kind','files','physical_lines','blank_lines','invalid_json','invalid_structure','wrong_subreddit','wrong_type','invalid_id','duplicates','unique_screened','missing_timestamp','first_utc_date','last_utc_date','old_matches','expanded_matches','expanded_only_matches','primary_matches','medication_matches','broad_matches','matched_missing_thread_id']

csv.field_size_limit(2**31-1)
def string(x):return x if isinstance(x,str) else ''
def utc(x):
    try:return datetime.fromtimestamp(float(x),timezone.utc).isoformat()
    except (ValueError,TypeError,OverflowError,OSError):return ''
def clean_id(x,prefix):
    x=string(x).strip().lower()
    if x.startswith(('t1_','t3_')):
        if not x.startswith(prefix):return ''
        x=x[3:]
    return x if ID.fullmatch(x) else ''
def pseudonym(author,fallback):
    s=string(author).strip().lower()
    if s in DELETED:return 'u_deleted_'+hashlib.sha256(fallback.encode()).hexdigest()[:10]
    return 'u_'+hashlib.sha256(s.encode()).hexdigest()[:12]
def text_of(d,kind):
    return ('\n'.join(filter(None,[string(d.get('title')),string(d.get('selftext'))])) if kind=='posts' else string(d.get('body'))).strip()
def link(sub,pid,rid,kind):
    if not pid:return ''
    return f'https://www.reddit.com/r/{sub}/comments/{pid}/'+(f'comment/{rid}/' if kind=='comments' else '')
def source_link(sub,pid,rid,kind):
    return link(sub,pid,rid,kind) if pid else (f'https://www.reddit.com/api/info?id=t1_{rid}' if kind=='comments' else '')
def pack(xs):return '; '.join(sorted(set(x for x in xs if x)))
def open_csv(path,fields):
    f=path.open('w',encoding='utf-8-sig',newline='');w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader();return f,w

def sources(directory,subs):
    inventory={s:{k:[] for k in ('posts','comments')} for s in subs}
    lookup={s.lower():s for s in subs}
    for p in sorted(directory.iterdir(),key=lambda x:x.name.lower()):
        m=FILE.fullmatch(p.name)
        if p.is_file() and m and m[1].lower() in lookup and not any(x in p.name.lower() for x in ('.crswap','.crdownload','.partial','.tmp')):
            inventory[lookup[m[1].lower()]][m[2].lower()].append(p)
    return inventory

def records(paths,sub,kind,stats):
    seen=set();prefix='t3_' if kind=='posts' else 't1_'
    for p in paths:
        print(f'  {p.name}',flush=True)
        opener=gzip.open if p.name.lower().endswith('.gz') else open
        with opener(p,'rb') as f:
            for i,line in enumerate(f,1):
                stats['physical_lines']+=1
                if i%250000==0:print(f'    {i:,} lines',flush=True)
                if not line.strip():stats['blank_lines']+=1;continue
                try:d=json.loads(line)
                except (ValueError,UnicodeError):stats['invalid_json']+=1;continue
                if not isinstance(d,dict):stats['invalid_structure']+=1;continue
                if isinstance(d.get('data'),dict) and not d.get('id'):d=d['data']
                if string(d.get('subreddit')).strip().lower().removeprefix('r/')!=sub.lower():stats['wrong_subreddit']+=1;continue
                name=string(d.get('name')).lower();raw=string(d.get('id')) or name
                if any(v.startswith(('t1_','t3_')) and not v.startswith(prefix) for v in (name,raw.lower())):stats['wrong_type']+=1;continue
                rid=clean_id(raw,prefix)
                if not rid:stats['invalid_id']+=1;continue
                if rid in seen:stats['duplicates']+=1;continue
                seen.add(rid);stats['unique_screened']+=1
                dt=utc(d.get('created_utc'))
                if dt:
                    stats['first_utc_date']=min(stats.get('first_utc_date',dt),dt)
                    stats['last_utc_date']=max(stats.get('last_utc_date',dt),dt)
                else:stats['missing_timestamp']+=1
                pid=rid if kind=='posts' else clean_id(d.get('link_id'),'t3_')
                yield d,rid,pid,dt

def snippet(txt,limit=700):
    matches=[]
    for p in list(P.values())+list(M.values()):
        m=p.search(txt)
        if m:matches.append(m.start())
    if not matches:
        m=L.search(txt); matches=[m.start()] if m else [0]
    start=max(0,min(matches)-180);return txt[start:start+limit]

def screen_sub(sub,inv,out,main_w,context_w,direct_w,stats_w,prior):
    stats_by={};seeds=set();specific_threads=set();orphan_matches=[]
    # Pass 1: same rules for all communities, record counts and direct-match ledger.
    for kind in ('posts','comments'):
        print(f'[{sub}] PASS 1 {kind}',flush=True); c=Counter()
        for d,rid,pid,dt in records(inv[kind],sub,kind,c):
            txt=text_of(d,kind);a,b,g=match(txt);old=old_match(txt); new=bool(a or b or g)
            c['old_matches']+=old;c['expanded_matches']+=new;c['expanded_only_matches']+=new and not old
            c['primary_matches']+=bool(a);c['medication_matches']+=bool(b);c['broad_matches']+=bool(g)
            if not new:continue
            if pid:seeds.add(pid)
            else:c['matched_missing_thread_id']+=1
            if a and pid:specific_threads.add(pid)
            key=pseudonym(d.get('author'),rid if kind=='comments' else 'post_'+rid)
            direct_w.writerow(dict(subreddit='r/'+sub,kind=kind,record_id=rid,post_id=pid,parent_id=string(d.get('parent_id')),author_hash=key,utc_date=dt,primary_terms=pack(a),medication_terms=pack(b),broad_terms=pack(g),old_dictionary_hit=int(old),source_link=source_link(sub,pid,rid,kind),text=txt))
            if not pid:orphan_matches.append((rid,key,dt,txt,a,b,g))
        row={k:c.get(k,0) for k in STATS if k not in ('subreddit','kind','files','first_utc_date','last_utc_date')}
        row.update(subreddit='r/'+sub,kind=kind,files=len(inv[kind]),first_utc_date=c.get('first_utc_date',''),last_utc_date=c.get('last_utc_date',''))
        stats_w.writerow(row);stats_by[kind]=row
    # Pass 2: disk-backed candidate-thread context; memory bounded by largest thread.
    count=Counter();found=set();matched_prior=set();same_author=defaultdict(set)
    for (ss,pid,au),ids in prior.items():
        if ss==sub.lower():same_author[au].update(ids)
    with tempfile.TemporaryDirectory(prefix='context_',dir=out) as td:
        db=sqlite3.connect(str(Path(td)/'context.sqlite'));db.execute('PRAGMA journal_mode=OFF');db.execute('PRAGMA synchronous=OFF')
        db.execute('CREATE TABLE context(pid TEXT, rid TEXT, kind TEXT, parent TEXT, author TEXT, date TEXT, title TEXT, txt TEXT, PRIMARY KEY(pid,kind,rid)) WITHOUT ROWID')
        batch=[]
        for kind in ('posts','comments'):
            print(f'[{sub}] PASS 2 {kind}',flush=True);check=Counter()
            for d,rid,pid,dt in records(inv[kind],sub,kind,check):
                if pid not in seeds:continue
                if kind=='posts':found.add(pid)
                txt=text_of(d,kind)
                if not txt or txt in ('[deleted]','[removed]'):continue
                au=pseudonym(d.get('author'),rid if kind=='comments' else 'post_'+rid)
                batch.append((pid,rid,kind,string(d.get('parent_id')),au,dt,string(d.get('title')) if kind=='posts' else '',txt));count['context_records']+=1
                if len(batch)>=5000:db.executemany('INSERT OR IGNORE INTO context VALUES (?,?,?,?,?,?,?,?)',batch);batch.clear()
            if batch:db.executemany('INSERT OR IGNORE INTO context VALUES (?,?,?,?,?,?,?,?)',batch);batch.clear()
            if check['unique_screened']!=stats_by[kind]['unique_screened']:raise RuntimeError('Archive count changed between passes; rerun with stable files')
        db.commit();print(f'[{sub}] Grouping {count["context_records"]:,} contextual records',flush=True)
        for pid in sorted(seeds):
            rows=db.execute('SELECT rid,kind,parent,author,date,title,txt FROM context WHERE pid=? ORDER BY date,rid',(pid,)).fetchall()
            root=next((r for r in rows if r[1]=='posts'),None);root_title=root[5] if root else '';root_text=root[6] if root else ''
            by_id={('t3_' if r[1]=='posts' else 't1_')+r[0]:r for r in rows};groups=defaultdict(list)
            for r in rows:groups[r[3]].append(r)
            for au,group in groups.items():
                count['author_thread_bundles']+=1
                texts=list(dict.fromkeys(r[6] for r in group));own='\n\n'.join(texts)
                hits,meds,broad=match(own);prior_ids=prior.get((sub.lower(),pid,au),[])
                if prior_ids:matched_prior.update(prior_ids)
                # Parent text stays separate: never assign another author's values to this author.
                parents=[]
                for r in group:
                    par=by_id.get(r[2]);
                    if par and par[3]!=au:parents.append(par[6])
                parent='\n\n'.join(dict.fromkeys(parents))
                # Priorities are retrieval labels, not evidence grades. All direct matches retained.
                if hits:route='direct_lipid';priority='A' if F.search(own) and (O.search(own) or N.search(own) or A.search(own)) else 'B'
                elif meds:route='medication_discovery';priority='B'
                elif broad:route='lab_discovery';priority='B'
                elif pid in specific_threads and (O.search(own) or N.search(own) or A.search(own) or prior_ids):route='context_dependent';priority='C'
                elif prior_ids:route='previous_master_reconciliation';priority='C'
                else:route='other_context';priority='C'
                rec=dict(subreddit='r/'+sub,post_id=pid,author_hash=au,review_priority=priority,discovery_route=route,primary_terms=pack(hits),medication_terms=pack(meds),broad_terms=pack(broad),old_dictionary_hit=int(old_match(own)),source_record_ids=pack(('t3_' if r[1]=='posts' else 't1_')+r[0] for r in group),first_utc_date=min((r[4] for r in group if r[4]),default=''),last_utc_date=max((r[4] for r in group if r[4]),default=''),post_title=root_title,own_text=own,lipid_evidence_excerpt=snippet(own),parent_context=parent,thread_context=root_text,source_links=pack(source_link(sub,pid,r[0],r[1]) for r in group),previous_master_ids=pack(prior_ids),possible_same_author_elsewhere=pack(same_author.get(au,set())-set(prior_ids)))
                (context_w if route=='other_context' else main_w).writerow(rec);count[route]+=1
        db.close()
    # Direct matches without link_id are preserved instead of silently dropped.
    for rid,au,dt,txt,a,b,g in orphan_matches:
        main_w.writerow(dict(subreddit='r/'+sub,author_hash=au,review_priority='C',discovery_route='orphan_direct',primary_terms=pack(a),medication_terms=pack(b),broad_terms=pack(g),old_dictionary_hit=int(old_match(txt)),source_record_ids='t1_'+rid,first_utc_date=dt,last_utc_date=dt,own_text=txt,lipid_evidence_excerpt=snippet(txt),source_links=source_link(sub,'',rid,'comments')));count['orphan_direct']+=1
    count['candidate_threads']=len(seeds);count['specific_lipid_threads']=len(specific_threads);count['roots_found']=len(found)
    count['roots_missing']=len(seeds)-len(found)
    return {'scan':stats_by,'review_counts':dict(count)},matched_prior,seeds

def load_prior(path):
    prior=defaultdict(list);rows=[]
    if path and path.exists():
        with path.open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
        for r in rows:
            key=(r['subreddit'].lower().removeprefix('r/'),r['post_id'].lower(),r['author_hash'])
            prior[key].append(r['record_id'])
    return prior,rows

def self_test():
    assert not any(match('wildly and mildly'))
    assert match('My LDL-C increased')[0]==['ldl']
    assert 'non_hdl' in match('non-HDL 190')[0]
    assert 'lipid_medication' in match('Doctor prescribed Crestor')[1]
    assert 'lab_plus_result_clue' in match('My blood panel came back abnormal')[2]
    assert 'legacy_bloodwork' in match('bloodwork')[2]
    assert not any(match('I am high and happy'))
    assert 'apolipoproteins' in match('ApoB 120')[0]
    assert FILE.fullmatch('r_KratomKorner_comments (1).jsonl') and not FILE.fullmatch('r_kratom_posts.jsonl.crswap')
    print('Dictionary and filename self-tests passed.')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--data-dir',type=Path,default=Path('.'));p.add_argument('--output-dir',type=Path,default=Path('unified_lipid_review'));p.add_argument('--subreddits',nargs='+',choices=SUBS,default=DEFAULT);p.add_argument('--baseline',type=Path,default=Path(__file__).with_name('baseline_224_keys.csv'));p.add_argument('--self-test',action='store_true');a=p.parse_args()
    if a.self_test:self_test();return
    if len(set(a.subreddits))!=len(a.subreddits):p.error('Duplicate subreddit in arguments')
    inv=sources(a.data_dir,a.subreddits);missing=[f'{s}/{k}' for s in a.subreddits for k in ('posts','comments') if not inv[s][k] or any(x.stat().st_size==0 for x in inv[s][k])]
    if missing:p.error('Missing or empty archive(s): '+', '.join(missing))
    a.output_dir.mkdir(parents=True,exist_ok=True)
    if (a.output_dir/'aggregate_summary.json').exists():p.error('Output already has a completed run; choose a new --output-dir')
    prior,oldrows=load_prior(a.baseline);summaries={};found=set();threads={}
    fingerprints={str(x):[x.stat().st_size,x.stat().st_mtime_ns] for ss in inv.values() for ps in ss.values() for x in ps}
    (a.output_dir/'run_manifest.json').write_text(json.dumps({'dictionary_version':VERSION,'python':sys.version,'sources':fingerprints,'subreddits':a.subreddits,'dictionary_sha256':hashlib.sha256(Path(__file__).with_name('lipid_dictionary.py').read_bytes()).hexdigest(),'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},indent=2),encoding='utf-8')
    handles=[]
    try:
        for name,fields in [('all_candidates_REVIEW.csv',FIELDS),('other_context_REVIEW.csv',FIELDS),('direct_matches.csv',DIRECT),('screened_counts.csv',STATS)]:handles.append(open_csv(a.output_dir/name,fields))
        for s in a.subreddits:
            res,f,t=screen_sub(s,inv[s],a.output_dir,*(w for _,w in handles),prior);summaries[s]=res;found.update(f);threads[s.lower()]=t
    finally:
        for f,_ in handles:f.close()
    if fingerprints!={str(x):[x.stat().st_size,x.stat().st_mtime_ns] for ss in inv.values() for ps in ss.values() for x in ps}:raise RuntimeError('Archive changed during run; do not treat output as complete')
    with (a.output_dir/'baseline_224_reconciliation.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['record_id','subreddit','post_id','author_hash','reconciliation']);w.writeheader()
        for r in oldrows:
            s=r['subreddit'].lower().removeprefix('r/');pid=r['post_id'].lower();status='not_in_archive_run_manual_or_other_source' if s not in threads else ('exact_author_thread_recovered' if r['record_id'] in found else ('thread_recovered_author_not_matched' if pid in threads[s] else 'thread_not_recovered_check_archive_and_search'))
            w.writerow({**r,'reconciliation':status})
    total=sum(v['scan'][k]['unique_screened'] for v in summaries.values() for k in ('posts','comments'))
    (a.output_dir/'aggregate_summary.json').write_text(json.dumps({'version':VERSION,'unique_screened':total,'by_subreddit':summaries,'prior_exact_matches':len(found),'warning':'Screening candidates only. Neither priorities nor word matches are confirmed clinical observations. Review every route; no automatic merge.'},indent=2),encoding='utf-8')
    print(f'DONE: {total:,} unique records screened. See {a.output_dir.resolve()}',flush=True)
if __name__=='__main__':main()
