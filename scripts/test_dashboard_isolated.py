"""Explicit-file pre-commit deployment simulation; never copies private data.

This file is named ``test_*.py`` for historical reasons, so all executable
smoke work must stay behind ``main`` to keep pytest collection side-effect free.
"""
import json
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path


def main():
    root = Path(__file__).resolve().parents[1]
    destination = root / '.tmp' / 'public_dashboard_simulation'
    destination.mkdir(parents=True, exist_ok=True)
    files = [
        root / 'streamlit_app.py', root / 'dashboard/logic.py',
        root / 'dashboard/ask.py', root / 'dashboard/gemini_client.py',
        root / 'dashboard/intent_engine.py', root / '.streamlit/config.toml',
        *list((root / 'dashboard/data').glob('*.csv')),
        *list((root / 'dashboard/data').glob('*.json')),
    ]
    for source in files:
        target = destination / source.relative_to(root)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)

    render_code = '''from streamlit.testing.v1 import AppTest
import json,time
start=time.perf_counter()
app=AppTest.from_file('streamlit_app.py',default_timeout=30).run()
assert not app.exception
for section in ['Executive Overview','Profitability Lab','Operational Diagnostics','Experiment Lab','Daytime Customer Behavior','Demand Forecast','Ask the Data']:
 next(r for r in app.radio if r.label=='Section').set_value(section).run()
 assert not app.exception
print(json.dumps({'sections_rendered':7,'seconds':time.perf_counter()-start}))
'''
    (destination / 'check_render.py').write_text(render_code)
    started = time.perf_counter()
    render = subprocess.run(
        [sys.executable, 'check_render.py'], cwd=destination,
        capture_output=True, text=True, check=True,
    )
    asset = destination / 'dashboard/data/cube.csv'
    backup = asset.with_suffix('.held')
    asset.rename(backup)
    try:
        subprocess.run(
            [sys.executable, '-c', "from streamlit.testing.v1 import AppTest; a=AppTest.from_file('streamlit_app.py').run(); assert not a.exception; assert len(a.error)==1"],
            cwd=destination, capture_output=True, text=True, check=True,
        )
    finally:
        backup.rename(asset)

    log = (destination / 'server.log').open('w')
    process = subprocess.Popen(
        [sys.executable, '-m', 'streamlit', 'run', 'streamlit_app.py',
         '--server.headless=true', '--server.port=8788',
         '--browser.gatherUsageStats=false'],
        cwd=destination, stdout=log, stderr=log,
    )
    try:
        for _ in range(30):
            try:
                with urllib.request.urlopen('http://localhost:8788/_stcore/health', timeout=2) as response:
                    health = response.read().decode()
                    break
            except Exception:
                time.sleep(.5)
        else:
            raise RuntimeError('Health endpoint did not respond')
    finally:
        process.terminate()
        process.wait(timeout=15)
        log.close()

    result = {
        'status': 'PASS', 'simulation': 'explicit public manifest, not remote clone',
        'public_files': len(files), 'health': health,
        'render': json.loads(render.stdout.strip().splitlines()[-1]),
        'total_seconds': time.perf_counter() - started,
        'missing_asset_error_handled': True, 'private_data_copied': False,
        'peak_memory': 'not measured', 'browser_screenshots': 'not performed',
    }
    (root / 'outputs/validation/dashboard_isolated.json').write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
