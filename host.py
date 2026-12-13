#!/opt/homebrew/bin/python3
import fcntl
import http.client
import json
import os
import re
import select
import socket
import struct
import sys
import tempfile
import time
import urllib.error
import urllib.request

# Public application and image used by PreMiD's Lichess activity.
CLIENT = '632924426131996702'
LOGO = 'https://cdn.rcd.gg/PreMiD/websites/L/Lichess/assets/logo.png'


def send(sock, opcode, data):
    body = json.dumps(data).encode()
    sock.sendall(struct.pack('<II', opcode, len(body)) + body)


def receive(sock):
    opcode, size = struct.unpack('<II', sock.recv(8, socket.MSG_WAITALL))
    if size > 1024 * 1024:
        raise ValueError('Oversized Discord frame')
    data = json.loads(sock.recv(size, socket.MSG_WAITALL))
    if opcode == 2 or data.get('evt') == 'ERROR':
        raise ConnectionError('Discord rejected presence')
    if opcode == 3:
        send(sock, 4, data)
    return data


def connect():
    sock = socket.socket(socket.AF_UNIX)
    sock.settimeout(5)
    try:
        sock.connect(os.path.join(tempfile.gettempdir(), 'discord-ipc-0'))
        send(sock, 0, {'v': 1, 'client_id': CLIENT})
        if receive(sock).get('evt') != 'READY':
            raise ConnectionError('Discord unavailable')
        return sock
    except Exception:
        sock.close()
        raise


def publish(sock, label):
    send(sock, 1, {
        'cmd': 'SET_ACTIVITY', 'nonce': str(time.time_ns()),
        'args': {'pid': os.getpid(), 'activity': {
            'details': label, 'timestamps': {'start': int(time.time())},
            'assets': {'large_image': LOGO, 'large_text': 'Lichess'},
        }},
    })


def native_labels():
    stream = sys.stdin.buffer
    while header := stream.read(4):
        size, = struct.unpack('<I', header)
        if size > 512:
            return
        label = json.loads(stream.read(size))
        if not isinstance(label, str) or not 2 <= len(label) <= 128:
            return
        yield label


def game_label(game, username, game_id):
    if not isinstance(game, dict) or game.get('status') != 'started' or game.get('id') != game_id:
        return None
    players = game.get('players') or {}
    for side, other in [('white', 'black'), ('black', 'white')]:
        if not username and players.get(other, {}).get('aiLevel') is not None:
            opponent = players[other]
            break
        # The tab title identifies the opponent when page access is disabled.
        player = other if username.startswith('@') else side
        user = players.get(player, {}).get('user') or {}
        if username and (user.get('id') or user.get('name', '')).lower() == username.removeprefix('@').lower():
            opponent = players.get(other)
            break
    else:
        return None
    speed = game.get('speed') or game.get('perf')
    if opponent is None or not speed:
        return None
    name = (opponent.get('user') or {}).get('name') or 'Anonymous'
    if opponent.get('aiLevel') is not None:
        name = f"AI level {opponent['aiLevel']}"
    rating = opponent.get('rating')
    moves = game.get('turns')
    if moves is None:
        moves = len((game.get('moves') or '').split())
    mode = 'UltraBullet' if speed.lower() == 'ultrabullet' else speed.capitalize()
    if game.get('rated') is False:
        mode = 'Casual ' + mode
    variant = game.get('variant')
    if variant and variant != 'standard':
        mode += ' · ' + variant[0].upper() + variant[1:]
    opening = (game.get('opening') or {}).get('name')
    suffix = f" · {moves} move{'s' if moves != 1 else ''}"
    prefix = f"{name} ({rating if rating is not None else '—'}) · {mode}"
    if opening:
        prefix += ' · ' + opening
    return prefix[:128 - len(suffix)] + suffix


def current_game(username, game_id, cached):
    # Native hosts restart on tab switches. Share only the poll deadline across processes.
    path = os.path.join(tempfile.gettempdir(), 'local.lichess-presence.poll')
    with open(path, 'a+') as gate:
        fcntl.flock(gate, fcntl.LOCK_EX)
        gate.seek(0)
        if time.time() < float(gate.read() or 0):
            return cached
        endpoint = f'api/user/{username}/current-game' if username and not username.startswith('@') else f'game/export/{game_id}'
        request = urllib.request.Request(
            f'https://lichess.org/{endpoint}?opening=true',
            headers={'Accept': 'application/json'})
        delay = 12
        try:
            with urllib.request.urlopen(request, timeout=4) as response:
                return game_label(json.load(response), username, game_id)
        except urllib.error.HTTPError as error:
            if error.code == 429:
                retry = error.headers.get('Retry-After', '')
                delay = max(60, int(retry) if retry.isdecimal() else 0)
        finally:
            gate.truncate(0)
            gate.write(str(time.time() + delay))


def presence_labels(labels):
    previous = live = None
    for message in labels:
        if message != previous:
            previous, live = message, None
        label, _, context = (message or '').partition('|')
        match = re.fullmatch(r'(@?[\w-]{1,30}|)\|([a-zA-Z0-9]{8})', context, re.ASCII)
        if match and (match[1] or re.fullmatch(r'Playing AI level [1-8]', label)):
            try:
                live = current_game(*match.groups(), live)
            except (OSError, http.client.HTTPException, ValueError, TypeError, AttributeError, IndexError):
                live = None
        yield live or label


def main(labels):
    sock = previous = None
    for label in presence_labels(labels):
        if not label:
            if sock:
                sock.close()
            sock = previous = None
            continue
        try:
            if sock is None:
                sock = connect()
            while select.select([sock], [], [], 0)[0]:
                reply = receive(sock)
                if reply.get('cmd') == 'SET_ACTIVITY':
                    print('Discord confirmed Lichess activity', file=sys.stderr)
            if label != previous:
                publish(sock, label)
                previous = label
        except (OSError, ValueError, struct.error) as error:
            print(error, file=sys.stderr)
            if sock:
                sock.close()
            sock = previous = None
    if sock:
        sock.close()


if __name__ == '__main__':
    # A visible extension tab takes priority over the macOS watcher.
    with open(__file__) as lock:
        fcntl.flock(lock, fcntl.LOCK_SH)
        main(native_labels())
