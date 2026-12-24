"""Re-run the complete authorized pipeline and compare deterministic artifacts."""
import hashlib,json,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()

if __name__=='__main__':
    files=sorted((ROOT/'data/processed').glob('*.parquet'))+sorted((ROOT/'outputs/answers').glob('*.csv'))
    before={str(p.relative_to(ROOT)):digest(p) for p in files}
    durations={}
    for script in ['run_pipeline.py','run_analysis.py']:
        start=time.perf_counter()
        with (ROOT/'.tmp'/f'repeat_{script}.log').open('w',encoding='utf-8') as log:
            subprocess.run([sys.executable,'-X','utf8',str(ROOT/'scripts'/script)],cwd=ROOT,stdout=log,check=True)
        durations[script]=round(time.perf_counter()-start,3)
    after={str(p.relative_to(ROOT)):digest(p) for p in files}
    changed=[p for p in before if before[p]!=after[p]]
    result={'status':'PASS' if not changed else 'FAIL','files_checked':len(files),'changed_files':changed,
      'sha256':after,'elapsed_seconds':durations,'memory_limit':'512MB','threads':1,
      'processed_bytes':sum(p.stat().st_size for p in (ROOT/'data/processed').glob('*') if p.is_file()),
      'temporary_bytes_at_end':sum(p.stat().st_size for p in (ROOT/'.tmp').rglob('*') if p.is_file()),
      'peak_process_memory':'not measured'}
    (ROOT/'outputs/validation/reproducibility.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k!='sha256'},indent=2))
    if changed:raise AssertionError(changed)
