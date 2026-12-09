import json, subprocess, time, urllib.request, websocket, base64, os
OUT = "/Users/youssefashraf/Documents/3D/GEM_Reconstruction/Documentation/screenshots/combined"; os.makedirs(OUT, exist_ok=True)
CH = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
p = subprocess.Popen([CH, "--headless=new", "--remote-debugging-port=9334", "--user-data-dir=/private/tmp/claude-501/s/906105357499/scratchpad/chrome_shots",
                      "--use-angle=metal", "--window-size=1600,1000", "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    for _ in range(50):
        try: tabs = json.load(urllib.request.urlopen("http://127.0.0.1:9334/json")); break
        except Exception: time.sleep(0.2)
    ws = websocket.create_connection(next(t for t in tabs if t["type"] == "page")["webSocketDebuggerUrl"], timeout=120); n = [0]
    def call(m, **pr):
        n[0] += 1; ws.send(json.dumps({"id": n[0], "method": m, "params": pr}))
        while True:
            r = json.loads(ws.recv())
            if r.get("id") == n[0]: return r
    def ev(e): return call("Runtime.evaluate", expression=e, awaitPromise=True, returnByValue=True)["result"].get("result", {}).get("value")
    call("Emulation.setDeviceMetricsOverride", width=1600, height=1000, deviceScaleFactor=1, mobile=False)
    call("Page.enable"); call("Page.navigate", url="http://127.0.0.1:8765/demo/index.html")
    for _ in range(90):
        time.sleep(1)
        if ev("!!(window.__demo && window.__demo.loaded)"): break
    time.sleep(2)
    def shot(name, js, wait=1.5):
        ev(js); time.sleep(wait)
        d = call("Page.captureScreenshot", format="jpeg", quality=85)["result"]["data"]
        open(f"{OUT}/{name}.jpg", "wb").write(base64.b64decode(d)); print("saved", name)
    shot("01_overview_all_layers", "window.__demo.view([30, 95, 95], [-22, 4, 0])")
    shot("02_overview_estimated_highlighted", "document.querySelector('#tint').click()")
    shot("03_scan_only", "document.querySelector('#tint').click(); ['infill_estimated_floor','infill_estimated_walls'].forEach(l=>document.querySelector(`[data-layer=${l}]`).click())")
    shot("04_route_to_top", "['infill_estimated_floor','infill_estimated_walls'].forEach(l=>document.querySelector(`[data-layer=${l}]`).click()); window.__demo.routeTo('top'); setTimeout(()=>window.__demo.view([-10, 60, 45], [-25, 5, 0]), 1600)", 3.5)
    shot("05_seam_shared_landing_tinted", "document.querySelector('#tint').click(); window.__demo.view([-28, 10.5, -2], [-52, 10, 20])")
    shot("06_walk_lower_flight", "document.querySelector('#tint').click(); window.__demo.startTour()", 9)
    shot("07_walk_upper_flight", "", 22)
    shot("08_exhibit_selected", "window.__demo.stopTour(); window.__demo.routeTo('ex:30'); ", 3)
finally:
    p.terminate()
