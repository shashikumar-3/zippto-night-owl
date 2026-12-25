"""Explicit-file pre-commit deployment simulation; never copies private data."""
import json,os,shutil,subprocess,sys,time,urllib.request
from pathlib import Path
R=Path(__file__).resolve().parents[1];dest=R/'.tmp/public_dashboard_simulation';dest.mkdir(parents=True,exist_ok=True)
files=[R/'streamlit_app.py',R/'dashboard/logic.py',R/'dashboard/ask.py',R/'dashboard/gemini_client.py',R/'dashboard/intent_engine.py',R/'.streamlit/config.toml',*list((R/'dashboard/data').glob('*.csv')),*list((R/'dashboard/data').glob('*.json'))]
for p in files:
 out=dest/p.relative_to(R);out.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,out)
code='''from streamlit.testing.v1 import AppTest
from pathlib import Path
import json,time
start=time.perf_counter()
a=AppTest.from_file('streamlit_app.py',default_timeout=30).run()
assert not a.exception
for section in ['Executive Overview','Profitability Lab','Operational Diagnostics','Experiment Lab','Daytime Customer Behavior','Demand Forecast','Ask the Data']:
 next(r for r in a.radio if r.label=='Section').set_value(section).run()
 assert not a.exception
print(json.dumps({'sections_rendered':7,'seconds':time.perf_counter()-start}))
'''
(dest/'check_render.py').write_text(code)
start=time.perf_counter();render=subprocess.run([sys.executable,'check_render.py'],cwd=dest,capture_output=True,text=True,check=True)
asset=dest/'dashboard/data/cube.csv';backup=asset.with_suffix('.held');asset.rename(backup)
try:
 missing=subprocess.run([sys.executable,'-c',"from streamlit.testing.v1 import AppTest; a=AppTest.from_file('streamlit_app.py').run(); assert not a.exception; assert len(a.error)==1"],cwd=dest,capture_output=True,text=True,check=True)
finally:backup.rename(asset)
log=(dest/'server.log').open('w');process=subprocess.Popen([sys.executable,'-m','streamlit','run','streamlit_app.py','--server.headless=true','--server.port=8788','--browser.gatherUsageStats=false'],cwd=dest,stdout=log,stderr=log)
try:
 for i in range(30):
  try:
   with urllib.request.urlopen('http://localhost:8788/_stcore/health',timeout=2) as response:health=response.read().decode();break
  except Exception:time.sleep(.5)
 else:raise RuntimeError('Health endpoint did not respond')
finally:process.terminate();process.wait(timeout=15);log.close()
result={'status':'PASS','simulation':'explicit public manifest, not remote clone','public_files':len(files),'health':health,'render':json.loads(render.stdout.strip().splitlines()[-1]),'total_seconds':time.perf_counter()-start,'missing_asset_error_handled':True,'private_data_copied':False,'peak_memory':'not measured','browser_screenshots':'not performed'}
(R/'outputs/validation/dashboard_isolated.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
