import json
import os
import socket
import struct
import subprocess
import tempfile
from unittest.mock import patch
from urllib.error import HTTPError

import host
import watcher


game = dict(id='abcdefgh', status='started', speed='rapid', moves='e4 e5 f4',
            opening=dict(name="King's Gambit"),
            players=dict(black=dict(user=dict(id='me', name='Me')),
                         white=dict(user=dict(name='Rival'), rating=1700)))
expected = "Rival (1700) · Rapid · King's Gambit · 3 moves"
assert host.game_label(game, 'Me', 'abcdefgh') == expected
assert host.game_label(game, 'Rival', 'abcdefgh').startswith('Me (—)')
assert host.game_label(game, 'me', 'other123') is None
assert host.game_label(dict(game, status='mate'), 'me', 'abcdefgh') is None
assert host.game_label(None, 'me', 'abcdefgh') is None
for player, name in [({}, 'Anonymous'), (dict(aiLevel=4), 'AI level 4')]:
    players = dict(game['players'], white=player)
    assert host.game_label(dict(game, players=players), 'me', 'abcdefgh').startswith(name + ' (—)')

casual = dict(game, rated=False, moves='e4 c5 c4',
              opening=dict(name='Sicilian Defense: Staunton-Cochrane Variation'))
assert host.game_label(casual, '@unknown', 'abcdefgh') is None
with tempfile.TemporaryDirectory() as folder, patch('tempfile.gettempdir', return_value=folder), \
        patch('urllib.request.urlopen') as fetch:
    fetch.return_value.__enter__.return_value.read.return_value = json.dumps(casual)
    label = next(host.presence_labels(['Playing chess|@rival|abcdefgh']))
    assert label == 'Rival (1700) · Casual Rapid · Sicilian Defense: Staunton-Cochrane Variation · 3 moves'
    assert label == host.game_label(casual, 'me', 'abcdefgh')
    assert fetch.call_args.args[0].full_url == 'https://lichess.org/game/export/abcdefgh?opening=true'

stockfish = dict(game, speed='correspondence', moves='e4 e5 f4 exf4 Nf3',
                 players=dict(game['players'], white=dict(aiLevel=5)),
                 opening=dict(name="King's Gambit Accepted: King's Knight Gambit"))
ai_label = "AI level 5 (—) · Correspondence · King's Gambit Accepted: King's Knight Gambit · 5 moves"
assert host.game_label(stockfish, 'me', 'abcdefgh') == ai_label
assert host.game_label(game, '', 'abcdefgh') is None
with tempfile.TemporaryDirectory() as folder, patch('tempfile.gettempdir', return_value=folder), \
        patch('urllib.request.urlopen') as fetch:
    fetch.return_value.__enter__.return_value.read.return_value = json.dumps(stockfish)
    assert next(host.presence_labels(['Playing AI level 5||abcdefgh'])) == ai_label
    assert fetch.call_args.args[0].full_url == 'https://lichess.org/game/export/abcdefgh?opening=true'

with tempfile.TemporaryDirectory() as folder, patch('tempfile.gettempdir', return_value=folder), \
        patch('urllib.request.urlopen') as fetch, patch('time.time') as now:
    fetch.return_value.__enter__.return_value.read.return_value = json.dumps(game)
    labels = host.presence_labels(['Playing Rapid|me|abcdefgh'] * 6)
    now.return_value = 100
    assert next(labels) == expected
    now.return_value = 105
    assert next(labels) == expected and fetch.call_count == 1
    now.return_value = 115
    fetch.return_value.__enter__.return_value.read.return_value = json.dumps(dict(game, turns=4))
    assert next(labels) == expected.replace('3 moves', '4 moves')
    fetch.side_effect = HTTPError('', 429, '', {}, None)
    for second, calls in [(130, 3), (145, 3), (190, 4)]:
        now.return_value = second
        assert next(labels) == 'Playing Rapid' and fetch.call_count == calls


def update(label):
    body = json.dumps(label).encode()
    process.stdin.write(struct.pack('<I', len(body)) + body)
    process.stdin.flush()


with tempfile.TemporaryDirectory(dir='.') as folder, socket.socket(socket.AF_UNIX) as server:
    server.bind(folder + '/discord-ipc-0')
    server.listen()
    server.settimeout(4)
    with subprocess.Popen(['./host.py'], stdin=subprocess.PIPE,
                          env=dict(os.environ, TMPDIR=os.path.abspath(folder))) as process:
        update('Playing Blitz')
        with server.accept()[0] as client:
            client.settimeout(4)
            assert host.receive(client)['client_id'] == host.CLIENT
            host.send(client, 1, {'evt': 'READY'})
            activity = host.receive(client)['args']['activity']
            assert activity['details'] == 'Playing Blitz'
            with open(host.__file__) as lock, patch('watcher.subprocess.run') as run:
                assert next(watcher.labels(lock)) is None
                run.assert_not_called()
            assert activity['assets']['large_image'] == host.LOGO
            update('Playing Blitz')
            update('Solving puzzles')
            assert host.receive(client)['args']['activity']['details'] == 'Solving puzzles'
            process.stdin.close()
            assert client.recv(1) == b''
            assert process.wait(timeout=4) == 0
