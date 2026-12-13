let port
function update() {
  if (document.hidden) {
    port?.disconnect()
    port = undefined
    return
  }
  if (!port) {
    const connection = chrome.runtime.connect()
    connection.onDisconnect.addListener(() => {
      if (port === connection) port = undefined
    })
    port = connection
  }
  port.postMessage(activity(document, location.pathname))
}
document.addEventListener('visibilitychange', update)
setInterval(update, 5000)
update()
