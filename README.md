# Lichess Presence for macOS

Shows what you are doing on Lichess (puzzles, playing Blitz, watching TV…) as your Discord activity.

This is a small personal project. It is not affiliated with Lichess, Discord or PreMiD. It works on my Mac. It runs only on macOS, expects Homebrew Python at `/opt/homebrew/bin/python3`, and has been tested with Safari, Brave and Firefox.

It borrows the public Discord application ID and logo from [PreMiD's Lichess activity](https://github.com/PreMiD/Activities/blob/main/websites/L/Lichess/presence.ts) and talks to the local Discord desktop socket. It needs no Discord token and no Lichess account access. If PreMiD changes or removes that application, the presence will stop showing.

Keep Discord desktop open with activity sharing enabled. There are two ways to run it.

## Safari and Brave: background watcher

```sh
/opt/homebrew/bin/python3 watcher.py --install
```

This installs a login service, or restarts it. Allow Automation for your browsers when macOS asks.

Every five seconds the service reads the selected tab in each browser's front window. It prefers Brave when Brave is frontmost and Safari otherwise. The activity stays while a Lichess tab is selected, even after you switch to Discord. Switch both browsers away from Lichess to clear it. URLs are never sent anywhere.

Without page access the watcher uses the URL and tab title. For Stockfish games and English titles like “Your turn - Play Rival • lichess.org”, it checks the opponent against the public game export. You can leave “Allow JavaScript from Apple Events” off.

Logs go to `~/Library/Logs/local.lichess-presence.log`. To uninstall:

```sh
launchctl bootout gui/$(id -u)/local.lichess-presence
rm ~/Library/LaunchAgents/local.lichess-presence.plist
```

## Brave or Firefox: extension

```sh
python3 install.py
```

This registers the native helper with Brave and Firefox. Run it again if you move this folder.

- **Brave**: open `brave://extensions`, enable Developer mode, click **Load unpacked** and choose the `extension` folder.
- **Firefox**: open `about:debugging#/runtime/this-firefox`, click **Load Temporary Add-on** and choose `extension/manifest.json`. Firefox removes temporary add-ons on restart.

Refresh open Lichess tabs, then open https://lichess.org/training and check your Discord profile for "Solving puzzles". Detection runs every five seconds while the tab is visible. While the extension is connected, the watcher pauses. Several visible Lichess windows will fight over the same activity.

To uninstall, remove the extension and delete `local.lichess_presence.json` from:

- `~/Library/Application Support/BraveSoftware/Brave-Browser/NativeMessagingHosts/`
- `~/Library/Application Support/Mozilla/NativeMessagingHosts/`

## What leaves your machine

- Your activity text goes to Discord, which shows it on your profile.
- For signed-in games with page access, the helper requests `/api/user/<name>/current-game` from Lichess. For title detection it requests `/game/export/<public game ID>`. It uses the response to show the opponent, rating, casual status, speed, variant, opening and move count. Live moves are delayed, so the opening may take a few moves to appear.
- That's it. Nothing is authenticated and there is no analytics.

## Known limitations

- Detection reads Lichess page markup and tab titles, so a Lichess redesign can break it.
- On the watcher path, labels coming from page scripts are not length-checked the way extension messages are. A compromised lichess.org could put arbitrary text in your Discord status.
- Temp files go in `$TMPDIR`. If it is unset they fall back to `/tmp`, which is not safe on a Mac shared with other users.

## Tests

```sh
node test.js
python3 test_host.py
```

## License

MIT. See `LICENSE`.
