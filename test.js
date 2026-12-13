const assert = require('node:assert/strict')
const vm = require('node:vm')
const fs = require('node:fs')
const activity = vm.runInNewContext(fs.readFileSync('extension/activity.js','utf8') + '\nactivity')
function check(path, info, expected, title = '', selector = '') {
  const doc = {title, querySelector: s => s === '.game__meta__infos' ?
    (info ? {textContent: info, querySelector: () => null} : null) : s.includes(selector) && !!selector}
  assert.equal(activity(doc, path), expected)
}
check('/', '', 'Browsing Lichess')
check('/training/abc', '', 'Solving puzzles')
check('/storm', '', 'Playing Puzzle Storm')
check('/abcdefgh', '3+2 • Rated • Blitz', 'Playing Blitz')
check('/abcdefgh', '10+0 • Partida rápida', 'Playing Rapid')
check('/abcdefgh', '1+0', 'Watching Bullet', 'A vs B • spectator • lichess.org')
check('/abcdefgh', '15+10', 'Analyzing a Rapid game', '', 'main.analyse')
check('/abcdefgh', '30+0', 'Reviewing a Classical game', '', '.result')
check('/abcdefgh/black', '', 'Analyzing a chess game', '', 'main.analyse')
check('/abcdefgh', '', 'Playing AI level 5||abcdefgh', 'Your turn - Play Stockfish level 5', 'main.round')
check('/abcdefgh', '', 'Playing chess', '', '.round__app')

const source = fs.readFileSync('extension/activity.js', 'utf8') + '\n' + fs.readFileSync('browser.js', 'utf8')
function browserLabel(url, user, title) {
  const safari = {
    running: () => true,
    windows: [{exists: () => true, currentTab: {url: () => url, name: () => title}}],
    doJavaScript: script => title ? undefined : vm.runInNewContext(script, {
      location: new URL(url),
      document: {title: '', body: {dataset: {user}}, querySelector: s => s === '.game__meta__infos' ?
        {textContent: '3+2', querySelector: () => null} : null}
    })
  }
  return vm.runInNewContext(source + '\nrun()', {
    Application: name => name === 'Safari' ? safari : {running: () => false}
  })
}
assert.equal(browserLabel('https://lichess.org/training'), 'Solving puzzles')
assert.equal(browserLabel('https://lichess.org/abcdefgh'), 'Playing Blitz')
assert.equal(browserLabel('https://lichess.org/abcdefgh1234', 'me'), 'Playing Blitz|me|abcdefgh')
assert.equal(browserLabel('https://lichess.org/game/abcdefgh1234', 'me'), 'Playing Blitz|me|abcdefgh')
assert.equal(browserLabel('https://lichess.org/game/abcdefgh1234', null, 'Your turn - Play Stockfish level 5 • lichess.org'), 'Playing AI level 5||abcdefgh')
assert.equal(browserLabel('https://lichess.org/game/abcdefgh/black#3', null, 'Me vs Stockfish level 5 - Sicilian Defense • lichess.org'), 'Analyzing a chess game')
assert.equal(browserLabel('https://lichess.org.example.com/training'), '')
assert.equal(browserLabel('https://lichess.org/abcdefgh', null, 'Play Stockfish level 5 • lichess.org'), 'Playing AI level 5||abcdefgh')
assert.equal(browserLabel('https://lichess.org/abcdefgh#3', null, "Me vs Stockfish level 5 - King's Gambit • lichess.org"), 'Analyzing a chess game')
check('/abcdefgh', '10+0 • Casual • Rapid', 'Playing Casual Rapid')
for (const turn of ['Waiting for opponent', 'Your turn']) {
  const title = turn + ' - Play A-Rival • lichess.org'
  assert.equal(browserLabel('https://lichess.org/abcdefgh1234', null, title), 'Playing chess|@A-Rival|abcdefgh')
}
