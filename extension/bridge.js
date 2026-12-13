chrome.runtime.onConnect.addListener(tab => {
  const host = chrome.runtime.connectNative('local.lichess_presence')
  tab.onMessage.addListener(label => host.postMessage(label))
  tab.onDisconnect.addListener(() => host.disconnect())
  host.onDisconnect.addListener(() => {
    if (chrome.runtime.lastError) console.warn(chrome.runtime.lastError.message)
    tab.disconnect()
  })
})
