function activity(doc, path) {
  const [, page, sub] = path.split('/')
  const label = Object.entries({
    training: sub === 'coordinate' ? 'Practicing coordinates' : 'Solving puzzles',
    storm: 'Playing Puzzle Storm', racer: 'Playing Puzzle Racer',
    streak: 'Playing Puzzle Streak', puzzle: 'Solving puzzles',
    tv: 'Watching Lichess TV', broadcast: 'Watching a broadcast',
    analysis: 'Analyzing a position', study: 'Studying chess',
    practice: 'Practicing chess', learn: 'Learning chess',
    tournament: 'Browsing tournaments', swiss: 'Browsing Swiss tournaments',
    editor: 'Editing a position', '@': 'Viewing a profile',
  }).find(([key]) => page === key)?.[1]
  if (label) return label

  const game = /^\/(?:game\/)?([a-zA-Z0-9]{8})(?:[a-zA-Z0-9]{4})?(?:\/(?:white|black))?\/?$/.exec(path)
  // The watcher only needs page access for game URLs.
  if (!doc) return game ? null : 'Browsing Lichess'
  const meta = doc.querySelector('.game__meta__infos')
  const analysis = doc.querySelector('main.analyse, .analyse__board')
  const title = doc.title || ''
  const ai = title.match(/\b(?:stockfish|AI)\s*(?:(?:level|nivel|lvl)\s*)?([1-8])\b/i)
  const aiLabel = game && ai && !/\bvs\b|spectator/i.test(title)
    ? 'Playing AI level ' + ai[1] + '||' + game[1] : null
  const opponent = title.match(/ - Play ([\w-]{1,30}) • lichess\.org$/i)
  const rival = opponent && !/\bvs\b|spectator/i.test(title) ? '@' + opponent[1] : null
  if (!meta && !analysis && !(game && doc.querySelector('main.round, .round__app'))) {
    if (game && /\bvs\b.+ - /.test(title) && !title.includes('• spectator')) return 'Analyzing a chess game'
    return aiLabel || (game && rival ? ['Playing chess', rival, game[1]].join('|') : 'Browsing Lichess')
  }
  const info = (meta?.querySelector('.header') ?? meta)?.textContent ?? ''
  const speed = info.match(/\b(UltraBullet|Bullet|Blitz|Rapid|Classical|Correspondence)\b/i)
  const clock = info.match(/(\d+(?:\.\d+)?|[¼½¾])\s*\+\s*(\d+)/)
  let mode = speed?.[0] ?? 'chess'
  if (!speed && clock) {
    const minutes = ({'¼': .25, '½': .5, '¾': .75})[clock[1]] ?? Number(clock[1])
    const seconds = minutes * 60 + Number(clock[2]) * 40
    mode = seconds < 30 ? 'UltraBullet' : seconds < 180 ? 'Bullet' :
      seconds < 480 ? 'Blitz' : seconds < 1500 ? 'Rapid' : 'Classical'
  }
  if (analysis) return 'Analyzing a ' + mode + ' game'
  if (doc.querySelector('.rcontrols .result, .game__meta .status')) return 'Reviewing a ' + mode + ' game'
  if (title.includes('• spectator')) return 'Watching ' + mode
  if (aiLabel) return aiLabel
  const labelPlaying = 'Playing ' + (/\bcasual\b/i.test(info) ? 'Casual ' : '') + mode
  const user = doc.body?.dataset.user || doc.querySelector('#user_tag')?.textContent?.trim() || rival
  return user && game ? [labelPlaying, user, game[1]].join('|') : labelPlaying
}
