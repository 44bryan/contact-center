"""Load test: 50 concurrent synthetic conversations against a TEST server. Never run this against the dev or any real database."""
import argparse, asyncio, json, statistics, sys, time, threading
import httpx, websockets

ap = argparse.ArgumentParser()
ap.add_argument("--base", default="http://127.0.0.1:8020"); ap.add_argument("--convs", type=int, default=50); ap.add_argument("--msgs", type=int, default=4)
ap.add_argument("--pid", type=int, default=0); ap.add_argument("--label", default="run")
a = ap.parse_args()
API = a.base + "/api/v1"
TEXTS = ["What are your opening hours?", "I would like to book an appointment for next week", "Can I speak to a person please?", "How much is an eye test?", "My eye hurts and it is red", "Thank you"]

def pct(xs, p): xs = sorted(xs); return xs[min(len(xs) - 1, int(len(xs) * p))] if xs else 0
def cpu_mem(pid):
    import subprocess
    try:
        o = subprocess.run(["powershell", "-NoProfile", "-Command", f"$p=Get-Process -Id {pid}; '{{0}} {{1}}' -f $p.CPU, [math]::Round($p.WorkingSet64/1MB)"], capture_output=True, text=True, timeout=20).stdout.split()
        return float(o[0]), float(o[1])
    except Exception: return None, None

with httpx.Client(timeout=60) as c:
    tok = c.post(API + "/auth/login", json={"email": "admin@micei.local", "password": "ChangeMe-Demo-2026"}).json()["access_token"]
H = {"Authorization": "Bearer " + tok}

# three agents who are available, created through the API (the new accounts must change nothing else)
with httpx.Client(timeout=60, headers=H) as c:
    roles = c.get(API + "/roles").json()["items"]; rid = next(r["id"] for r in roles if r["name"] == "Contact Centre Agent")
    for k in range(3):
        em = f"loadagent{k}@load.test"
        c.post(API + "/users", json={"email": em, "full_name": f"Load Agent {k}", "password": "Agent-Pass-2026", "role_id": rid})
        t2 = httpx.post(API + "/auth/login", json={"email": em, "password": "Agent-Pass-2026"}).json().get("access_token")
        if t2: httpx.put(API + "/auth/me/availability", headers={"Authorization": "Bearer " + t2}, json={"availability": "available"})
# routing on, three agents available, so handovers have somewhere to go
with httpx.Client(timeout=60, headers=H) as c:
    c.put(API + "/settings/routing", json={"value": {"auto_assign": True, "max_open_per_agent": 20, "reassign_minutes": 0}})

cpu0, mem0 = cpu_mem(a.pid) if a.pid else (None, None)
lat, errs, codes = [], [], {}
lock = threading.Lock()
ws_got = {"n": 0, "clients": 0, "dropped": 0}

async def ws_listener(stop):
    async def one():
        try:
            ticket = (await asyncio.to_thread(httpx.post, API + "/auth/ws-ticket", headers=H)).json()["ticket"]  # one-time pass, 30 seconds
            async with websockets.connect("ws" + a.base[4:] + "/ws", subprotocols=["bearer", ticket]) as w:
                with lock: ws_got["clients"] += 1
                while not stop.is_set():
                    try:
                        await asyncio.wait_for(w.recv(), 0.5)
                        with lock: ws_got["n"] += 1
                    except asyncio.TimeoutError: pass
        except Exception:
            with lock: ws_got["dropped"] += 1
    await asyncio.gather(*[one() for _ in range(20)])

def patient(i):
    phone = f"+2376{70000000 + i:08d}"[:13]
    with httpx.Client(timeout=120, headers=H) as c:
        for m in range(a.msgs):
            body = {"phone": phone, "name": f"Load {i}", "text": TEXTS[(i + m) % len(TEXTS)], "channel": "whatsapp"}
            t = time.perf_counter()
            try:
                r = c.post(API + "/simulator/inbound", json=body)
                d = (time.perf_counter() - t) * 1000
                with lock: lat.append(d); codes[r.status_code] = codes.get(r.status_code, 0) + 1
                if r.status_code >= 400:
                    with lock: errs.append(f"{r.status_code} {r.text[:120]}")
            except Exception as e:
                with lock: errs.append(type(e).__name__ + str(e)[:80])

stop = asyncio.Event()
def run_ws(): asyncio.run(_ws_main())
async def _ws_main():
    global stop
    stop = asyncio.Event()
    task = asyncio.create_task(ws_listener(stop))
    while not done.is_set(): await asyncio.sleep(0.2)
    await asyncio.sleep(2); stop.set(); await task
done = threading.Event()
wt = threading.Thread(target=run_ws); wt.start(); time.sleep(3)

t0 = time.perf_counter()
ths = [threading.Thread(target=patient, args=(i,)) for i in range(a.convs)]
[t.start() for t in ths]; [t.join() for t in ths]
wall = time.perf_counter() - t0
done.set(); wt.join()
cpu1, mem1 = cpu_mem(a.pid) if a.pid else (None, None)

# read-side latency after the load, and correctness checks
reads = {}
with httpx.Client(timeout=60, headers=H) as c:
    for name, path in (("conversations list", "/conversations?limit=50"), ("dashboard", "/analytics/dashboard?days=7"), ("notifications", "/notifications?limit=20"), ("workforce board", "/workforce/board")):
        xs = []
        for _ in range(5):
            t = time.perf_counter(); r = c.get(API + path); xs.append((time.perf_counter() - t) * 1000)
        reads[name] = {"status": r.status_code, "median_ms": round(statistics.median(xs)), "max_ms": round(max(xs))}
    convs = c.get(API + "/conversations?limit=200").json()
    items = convs["items"]
    load_convs = [x for x in items if (x.get("contact") or {}).get("display_name", "").startswith("Load ")]
    owners = {}
    for x in load_convs:
        if x.get("assigned_user_id"): owners[x["assigned_user_id"]] = owners.get(x["assigned_user_id"], 0) + 1
    dup = len(load_convs) - len({(x.get("contact") or {}).get("id") for x in load_convs})
    waiting = sum(1 for x in load_convs if x["status"] in ("awaiting_human", "escalated"))

n = len(lat)
res = {"label": a.label, "conversations": a.convs, "messages_sent": a.convs * a.msgs, "ok": n - len(errs), "errors": len(errs), "error_samples": list(dict.fromkeys(errs))[:5],
       "status_codes": codes, "wall_seconds": round(wall, 1), "throughput_msgs_per_s": round(n / wall, 1),
       "latency_ms": {"median": round(statistics.median(lat)) if lat else 0, "p95": round(pct(lat, .95)), "p99": round(pct(lat, .99)), "max": round(max(lat)) if lat else 0},
       "websocket": ws_got, "reads": reads, "load_conversations": len(load_convs), "duplicate_conversations_per_contact": dup, "waiting_for_person": waiting, "assigned_to_distinct_agents": len(owners), "per_agent": sorted(owners.values(), reverse=True),
       "server_cpu_seconds_used": round(cpu1 - cpu0, 1) if cpu1 is not None and cpu0 is not None else None, "server_memory_mb_before_after": [mem0, mem1]}
print(json.dumps(res, indent=1))
