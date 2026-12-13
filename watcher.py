import fcntl
import os
import plistlib
import subprocess
import sys
import time
from pathlib import Path

import host

ROOT = Path(__file__).resolve().parent
LABEL = 'local.lichess-presence'
SCRIPT = (ROOT / 'extension/activity.js').read_text() + '\n' + (ROOT / 'browser.js').read_text()


def labels(lock):
    while True:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            fcntl.flock(lock, fcntl.LOCK_UN)
            output = subprocess.run(['/usr/bin/osascript', '-l', 'JavaScript'],
                                    input=SCRIPT, text=True, stdout=subprocess.PIPE,
                                    timeout=15, check=True)
            yield output.stdout.strip() or None
        except BlockingIOError:
            yield None
        except subprocess.SubprocessError as error:
            print(error, file=sys.stderr)
            yield None
        time.sleep(5)


def install():
    target = Path.home() / 'Library/LaunchAgents' / (LABEL + '.plist')
    target.parent.mkdir(exist_ok=True)
    log = Path.home() / 'Library/Logs' / (LABEL + '.log')
    target.write_bytes(plistlib.dumps(dict(
        Label=LABEL, ProgramArguments=[sys.executable, str(ROOT / 'watcher.py')],
        KeepAlive=True, StandardErrorPath=str(log),
    )))
    domain = f'gui/{os.getuid()}'
    subprocess.run(['launchctl', 'bootout', domain + '/' + LABEL], stderr=subprocess.DEVNULL)
    subprocess.run(['launchctl', 'bootstrap', domain, str(target)], check=True)


if __name__ == '__main__':
    if sys.argv[1:] == ['--install']:
        install()
    else:
        with open(host.__file__) as lock:
            host.main(labels(lock))
