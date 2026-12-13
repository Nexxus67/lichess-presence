function run() {
  const safari = Application('Safari')
  const brave = Application('Brave Browser')
  const browsers = brave.running() && brave.frontmost() ? [brave, safari] : [safari, brave]
  for (const app of browsers) {
    if (!app.running()) continue
    try {
      const win = app.windows[0]
      if (!win.exists()) continue
      const tab = app === safari ? win.currentTab : win.activeTab
      const match = /^https:\/\/lichess\.org(\/[^?#]*)/.exec(tab.url())
      if (!match) continue
      const path = match[1]
      const label = activity(null, path)
      if (label) return label
      const script = "location.origin === 'https://lichess.org' && (" + activity.toString() + ")(document, location.pathname)"
      try {
        const result = app === safari ? app.doJavaScript(script, {in: tab}) : tab.execute({javascript: script})
        if (result && result !== 'Browsing Lichess') return result
      } catch (error) {
        console.log(String(error))
      }
      return activity({title: app === safari ? tab.name() : tab.title(), querySelector: () => null}, path)
    } catch (error) {
      console.log(String(error))
    }
  }
  return ''
}
