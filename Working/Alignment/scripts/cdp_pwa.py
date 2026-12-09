import json, subprocess, time, urllib.request, websocket, sys
CH = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
p = subprocess.Popen([CH, "--headless=new", "--remote-debugging-port=9333", "--user-data-dir=/private/tmp/claude-501/s/906105357499/scratchpad/chrome_cdp",
                      "--use-angle=metal", "--enable-unsafe-swiftshader", "--window-size=1280,800", "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    for _ in range(50):
        try: tabs = json.load(urllib.request.urlopen("http://127.0.0.1:9333/json")); break
        except Exception: time.sleep(0.2)
    ws = websocket.create_connection(next(t for t in tabs if t["type"] == "page")["webSocketDebuggerUrl"], timeout=120)
    n = [0]
    def call(m, **pr):
        n[0] += 1; ws.send(json.dumps({"id": n[0], "method": m, "params": pr}))
        while True:
            r = json.loads(ws.recv())
            if r.get("id") == n[0]: return r
    def ev(expr):
        r = call("Runtime.evaluate", expression=expr, awaitPromise=True, returnByValue=True)
        return r["result"].get("result", {}).get("value", r)
    call("Page.enable"); call("Page.navigate", url="http://127.0.0.1:8765/demo/index.html")
    t0 = time.time()
    while time.time() - t0 < 90:
        time.sleep(1)
        if ev("!!(window.__demo && window.__demo.loaded)"): break
    print("first load:", ev("""(async()=>{await new Promise(r=>setTimeout(r,5000)); const reg=await navigator.serviceWorker.getRegistration();
      const ks=await caches.keys(); const urls=ks.length?(await (await caches.open(ks[0])).keys()).map(r=>r.url.split('/').pop()):[];
      const d=window.__demo; return JSON.stringify({loaded:d.loaded, loadMs:d.loadMs, tris:d.tris, fps:d.fps, sw:reg&&reg.active&&reg.active.state, controlled:!!navigator.serviceWorker.controller, cache:ks, cachedFiles:urls});})()"""))
    # reload once so the SW controls the page and caches the model, then go offline
    call("Page.reload"); time.sleep(2)
    t0 = time.time()
    while time.time() - t0 < 90:
        time.sleep(1)
        if ev("!!(window.__demo && window.__demo.loaded)"): break
    time.sleep(3)
    print("after reload:", ev("""(async()=>{const ks=await caches.keys(); const urls=(await (await caches.open(ks[0])).keys()).map(r=>r.url.split('/').pop()); return JSON.stringify({controlled:!!navigator.serviceWorker.controller, cachedFiles:urls});})()"""))
    call("Network.enable"); call("Network.emulateNetworkConditions", offline=True, latency=0, downloadThroughput=-1, uploadThroughput=-1)
    call("Page.reload"); time.sleep(2)
    t0 = time.time(); ok = False
    while time.time() - t0 < 60:
        time.sleep(1)
        if ev("!!(window.__demo && window.__demo.loaded)"): ok = True; break
    print("offline reload loaded:", ok, ev("JSON.stringify({tris: window.__demo && window.__demo.tris, route: window.__demo && window.__demo.routeNodes})"))
finally:
    p.terminate()
