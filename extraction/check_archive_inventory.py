#!/usr/bin/env python3
"""Read-only inventory for the exact December 8 scanner filename rules."""
import argparse,csv,gzip,json,re
from pathlib import Path
from collections import Counter
from datetime import datetime,timezone
from run_unified import FILE, DEFAULT
SUBS = {s.lower() for s in DEFAULT}
def identify(name):
    m = FILE.fullmatch(name)
    return m if m and m[1].lower() in SUBS and not any(x in name.lower() for x in ('.crswap','.crdownload','.partial','.tmp')) else None

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--data-dir',type=Path,default=Path('.'));ap.add_argument('--scan',action='store_true',help='Read each recognized archive and count timestamps by year; slower. Counts are before deduplication.');ap.add_argument('--output',type=Path,default=Path('archive_inventory_check.csv'));a=ap.parse_args()
    rows=[];root=a.data_dir.resolve()
    for p in sorted(root.iterdir(),key=lambda x:x.name.lower()):
        if not p.is_file() or not p.name.lower().startswith('r_'):continue
        m=identify(p.name);r={'filename':p.name,'size_bytes':p.stat().st_size,'scanner_recognizes':'yes' if m else 'no','subreddit':m[1] if m else '', 'kind':m[2] if m else '', 'first_utc':'','last_utc':'','physical_lines':'','invalid_or_missing_timestamp':'','timestamp_counts_by_year':''}
        print(f"{r['scanner_recognizes']:3}  {r['size_bytes']:>13,}  {p.name}",flush=True)
        if a.scan and m:
            years=Counter();first=None;last=None;bad=0;n=0
            try:
                with (gzip.open if p.name.lower().endswith('.gz') else open)(p,'rb') as f:
                    for line in f:
                        n+=1
                        try:
                            d=json.loads(line)
                            if isinstance(d.get('data'),dict) and not d.get('id'):d=d['data']
                            dt=datetime.fromtimestamp(float(d['created_utc']),timezone.utc)
                        except (ValueError,TypeError,AttributeError,KeyError,OverflowError,OSError):bad+=1;continue
                        years[str(dt.year)]+=1;first=dt if first is None else min(first,dt);last=dt if last is None else max(last,dt)
                r.update(first_utc=first.isoformat() if first else '',last_utc=last.isoformat() if last else '',physical_lines=n,invalid_or_missing_timestamp=bad,timestamp_counts_by_year=json.dumps(dict(sorted(years.items()))))
                print('     ',r['first_utc'],'to',r['last_utc'],r['timestamp_counts_by_year'],flush=True)
            except (OSError,EOFError) as e:print('  READ ERROR:',e,flush=True);r['invalid_or_missing_timestamp']='READ ERROR: '+str(e)
        rows.append(r)
    if not rows:raise SystemExit('No r_ files found at top level of '+str(root))
    with a.output.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    print('Wrote',a.output,'; scan is nonrecursive, matching the current scanner. Dates do not prove completeness.')
if __name__=='__main__':main()
