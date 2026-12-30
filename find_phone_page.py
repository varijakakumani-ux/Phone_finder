"""Bluetooth finder with a web page, for YOUR OWN lost device."""
import asyncio
import json
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from bleak import BleakScanner

seen = {}  # address -> (name, signal, time last heard)

PAGE = """<!doctype html>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Device finder</title>
<style>
:root{color-scheme:light dark}
body{font-family:system-ui,sans-serif;max-width:32rem;margin:2rem auto;padding:0 1rem}
button{display:flex;justify-content:space-between;width:100%;padding:.7rem;margin:.3rem 0;font:inherit;cursor:pointer}
#big{font-size:4rem;margin:.5rem 0}
meter{width:100%;height:2.5rem}
</style>
<h1>Device finder</h1>
<div id="track" hidden>
  <h2 id="who"></h2>
  <p id="big"></p>
  <meter id="bar" min="-100" max="-40"></meter>
  <p>Walk slowly. Fuller bar = closer.</p>
  <button id="back">Back to the list</button>
</div>
<div id="list"></div>
<script>
const $ = id => document.getElementById(id);
let target = null;
$("back").onclick = () => { target = null; update(); };
async function update() {
  let devices;
  try { devices = await (await fetch("/data")).json(); }
  catch { $("list").textContent = "The finder has stopped."; $("track").hidden = true; return; }
  $("track").hidden = !target;
  $("list").hidden = !!target;
  if (target) {
    const d = devices.find(x => x.id === target);
    const live = d && d.age < 8;
    $("who").textContent = d.name + " [" + target.slice(-8) + "]";
    $("big").textContent = live ? d.rssi + " dBm" : "No signal";
    $("bar").value = live ? d.rssi : -100;
    return;
  }
  $("list").replaceChildren(...devices.filter(d => d.age < 30).map(d => {
    const b = document.createElement("button");
    const n = document.createElement("span");
    const s = document.createElement("span");
    n.textContent = d.name + " [" + d.id.slice(-8) + "]";
    s.textContent = d.rssi + " dBm";
    b.append(n, s);
    b.onclick = () => { target = d.id; update(); };
    return b;
  }));
}
setInterval(update, 2000);
update();
</script>
"""


def heard(device, adv):
    name = adv.local_name or device.name or "(no name)"
    seen[device.address] = (name, adv.rssi, time.time())


async def scan():
    async with BleakScanner(detection_callback=heard):
        await asyncio.Event().wait()


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/data":
            now = time.time()
            rows = [{"id": a, "name": n, "rssi": r, "age": now - t}
                    for a, (n, r, t) in list(seen.items())]
            rows.sort(key=lambda d: d["rssi"], reverse=True)
            body, kind = json.dumps(rows), "application/json"
        else:
            body, kind = PAGE, "text/html; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.end_headers()
        self.wfile.write(body.encode())

    def log_message(self, *args):
        pass


threading.Thread(target=lambda: asyncio.run(scan()), daemon=True).start()
server = ThreadingHTTPServer(("127.0.0.1", 8000), Handler)
print("Open http://127.0.0.1:8000  (Ctrl+C to stop)")
webbrowser.open("http://127.0.0.1:8000")
try:
    server.serve_forever()
except KeyboardInterrupt:
    print("\nStopped.")