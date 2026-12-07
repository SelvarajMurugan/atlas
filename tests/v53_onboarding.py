"""Use a disposable demo on a loopback port. No corporate source or secrets."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import urllib.request


def main():
    with tempfile.TemporaryDirectory() as folder:
        state = Path(folder)/'probe.sqlite'
        env = {k:v for k,v in os.environ.items() if not k.startswith('ATLAS_')}
        process = subprocess.Popen([sys.executable, '-m', 'v5.cli', 'demo', '--state', str(state),
                                    '--interval', '1', '--port', '18768'], env=env)
        try:
            def wait_for(count, route=None):
                until = time.monotonic()+60
                while time.monotonic() < until:
                    assert process.poll() is None
                    try:
                        with urllib.request.urlopen('http://127.0.0.1:18768/snapshot', timeout=3) as response:
                            data = json.load(response)
                    except OSError:
                        time.sleep(.25)
                        continue
                    if len(data['repositories']) == count and (not route or route in {j['label'] for j in data['journeys']}):
                        print(count,'repositories',route or '',data['history'][0]['outcome'])
                        return data
                    time.sleep(.25)
                raise TimeoutError
            wait_for(5)
            repo = Path(folder)/'probe-workspace'/'sample-new'
            repo.mkdir()
            path = repo/'api.py'
            path.write_text('@app.get("/new")\ndef run(): pass')
            wait_for(6,'GET /new')
            path.write_text('@app.get("/revised")\ndef run(): pass')
            changed = wait_for(6,'GET /revised')
            assert 'GET /new' not in json.dumps(changed['journeys'])
            path.unlink()
            repo.rmdir()
            final = wait_for(5)
            assert 'sample-new' not in json.dumps(final)
            print('PASS: automatic onboarding, replacement, withdrawal and history')
        finally:
            process.terminate()
            process.wait(timeout=10)


if __name__ == '__main__':
    main()
