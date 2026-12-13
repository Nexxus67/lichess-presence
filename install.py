import json
from pathlib import Path

host = Path(__file__).resolve().with_name('host.py')
support = Path.home() / 'Library/Application Support'
for browser, access in {
    'BraveSoftware/Brave-Browser': {
        'allowed_origins': ['chrome-extension://ggfdhgpioeoadmafamdcnnkafcaakebc/']},
    'Mozilla': {'allowed_extensions': ['presence@lichess.local']},
}.items():
    folder = support / browser / 'NativeMessagingHosts'
    folder.mkdir(parents=True, exist_ok=True)
    manifest = dict(name='local.lichess_presence', description='Lichess Presence',
                    type='stdio', path=str(host), **access)
    target = folder / 'local.lichess_presence.json'
    target.write_text(json.dumps(manifest, indent=2))
    print(target)
