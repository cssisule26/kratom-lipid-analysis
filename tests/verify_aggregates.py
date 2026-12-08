#!/usr/bin/env python3
"""Check the frozen aggregate tables and exact extraction code hashes."""
import csv, json, hashlib
from pathlib import Path
B=Path(__file__).resolve().parents[1]; R=B/'results'
def read(n):return json.loads((R/n).read_text(encoding='utf-8'))
def rows(n):
    with (R/n).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
a=read('aggregate_summary.json');s=read('analysis_summary.json');t=read('selection_totals.json');m=read('run_manifest.json')
assert hashlib.sha256((B/'extraction/run_unified.py').read_bytes()).hexdigest()==m['script_sha256']
assert hashlib.sha256((B/'extraction/lipid_dictionary.py').read_bytes()).hexdigest()==m['dictionary_sha256']
assert sum(int(r['unique_screened']) for r in rows('screened_counts.csv'))==a['unique_screened']==s['corpus']==4400292
assert sum(int(r['duplicates']) for r in rows('screened_counts.csv'))==s['duplicates']
assert sum(int(r['expanded_matches']) for r in rows('screened_counts.csv'))==s['expanded_matches']
assert sum(int(r['old_matches']) for r in rows('screened_counts.csv'))==s['old_matches']
assert sum(int(r['count']) for r in rows('selected_by_subreddit.csv'))==s['selected_count']==t['selected_count']==413
D=rows('direction_by_phase.csv');cols=['Favorable','Unfavorable','Mixed','Stable','Other/atypical']
assert {r['analysis_phase']:{k:int(r[k]) for k in cols} for r in D}==s['phase_table']
assert {r['analysis_status']:int(r['count']) for r in rows('status_counts.csv')}==s['statuses']
assert sum(int(r[k]) for r in D for k in cols)==t['change_count']==112
assert sum(int(r['count']) for r in rows('status_counts.csv'))==t['status_count']==290
assert t['change_count']+t['status_count']==t['main_count']==402
assert t['main_count']+t['separate_count']==t['selected_count']
print('Verified: extraction hashes, corpus totals, direction/status tables, and 413-record selection totals.')
