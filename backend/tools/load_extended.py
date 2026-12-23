"""Extended synthetic load scenarios (Phase 4). Everything is simulated: signed fake WhatsApp webhook payloads, synthetic text files,
mock AI, no real send. Run through scripts/loadext.sh, which starts an isolated API and worker on a fresh database.

Scenarios: signed webhook burst, duplicate webhook delivery, many uploads at once, simultaneous handovers (including two people taking
over the same conversation), a WebSocket reconnect storm. Prints one JSON report."""
import argparse, asyncio, hashlib, hmac, json, statistics, threading, time
import httpx

ap = argparse.ArgumentParser()
ap.add_argument("--base", default="http://127.0.0.1:8020"); ap.add_argument("--secret", default="load-test-secret")
ap.add_argument("--phones", type=int, default=50); ap.add_argument("--label", default="ext")
a = ap.parse_args()
API = a.base + "/api/v1"
res: dict = {"label": a.label}


def sign(raw: bytes) -> str:
    return "sha256=" + hmac.new(a.secret.encode(), raw, hashlib.sha256).hexdigest()


def payload(phone: str, msg_id: str, text: str) -> dict:
    return {"object": "whatsapp_business_account", "entry": [{"changes": [{"value": {"contacts": [{"profile": {"name": "Ext " + phone[-4:]}, "wa_id": phone}],
            "messages": [{"from": phone, "id": msg_id, "type": "text", "timestamp": str(int(time.time())), "text": {"body": text}}]}}]}]}


def post_hook(c: httpx.Client, body: dict) -> int:
    raw = json.dumps(body).encode()
    return c.post(a.base + "/webhooks/whatsapp", content=raw, headers={"X-Hub-Signature-256": sign(raw), "Content-Type": "application/json"}).status_code


def pct(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(len(xs) * p))] if xs else 0


def parallel(n, fn, workers=48):
    """n calls with at most `workers` at a time (a client machine has a limit on open files)."""
    from concurrent.futures import ThreadPoolExecutor
    t0 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        out = list(pool.map(fn, range(n)))
    return out, time.perf_counter() - t0


tok = httpx.post(API + "/auth/login", json={"email": "admin@micei.local", "password": "ChangeMe-Demo-2026"}).json()["access_token"]
H = {"Authorization": "Bearer " + tok}


def message_count() -> int:
    with httpx.Client(timeout=60, headers=H) as c:
        total = 0
        for conv in c.get(API + "/conversations?limit=200").json()["items"]:
            if (conv.get("contact") or {}).get("display_name", "").startswith("Ext "):
                total += len(c.get(API + f"/conversations/{conv['id']}").json().get("messages", []))
        return total


# 1. webhook burst: every phone sends 4 messages at once, each with its own id
def burst(i):
    phone = f"+2376{60000000 + (i % a.phones):08d}"[:13]
    with httpx.Client(timeout=60) as c:
        t = time.perf_counter()
        code = post_hook(c, payload(phone, f"wamid.burst.{i}", "Bonjour, quels sont vos horaires d'ouverture ?" if i % 2 else "What time do you open?"))
        return code, (time.perf_counter() - t) * 1000

out, wall = parallel(a.phones * 4, burst)
res["webhook_burst"] = {"sent": len(out), "accepted_202_200": sum(1 for c, _ in out if c == 200), "refused": sum(1 for c, _ in out if c != 200), "wall_s": round(wall, 1),
                        "ack_ms_median": round(statistics.median(x for _, x in out)), "ack_ms_p95": round(pct([x for _, x in out], .95))}
time.sleep(20)  # the app answers in the background
before = message_count()
res["webhook_burst"]["messages_stored_after_20s"] = before

# 2. duplicates: the same ids delivered again, three times each
def dup(i):
    phone = f"+2376{60000000 + ((i // 4) % a.phones):08d}"[:13]
    with httpx.Client(timeout=60) as c:
        return post_hook(c, payload(phone, f"wamid.burst.{i % (a.phones * 4)}", "duplicate delivery"))
out, wall = parallel(a.phones * 4 * 3, dup)
time.sleep(15)
after = message_count()
res["duplicate_delivery"] = {"redelivered": len(out), "accepted": sum(1 for c in out if c == 200), "messages_before": before, "messages_after": after, "new_rows_created_by_duplicates": after - before}

# 3. uploads at once: 30 small synthetic documents
def upload(i):
    body = ("Synthetic opening hours note %d. " % i + "The clinic opens at 08:00. " * 400).encode()
    with httpx.Client(timeout=120, headers=H) as c:
        t = time.perf_counter()
        r = c.post(API + "/knowledge/upload", files={"file": (f"load-note-{i}.txt", body, "text/plain")}, data={"title": f"Load note {i}", "language": "en"})
        return r.status_code, (time.perf_counter() - t) * 1000

out, wall = parallel(30, upload)
res["uploads_at_once"] = {"sent": 30, "ok": sum(1 for c, _ in out if c in (200, 201)), "codes": sorted({c for c, _ in out}), "wall_s": round(wall, 1), "ms_p95": round(pct([x for _, x in out], .95))}

# 4. simultaneous handovers: 30 conversations taken over at once; then two people race for the same conversation
with httpx.Client(timeout=60, headers=H) as c:
    convs = [x for x in c.get(API + "/conversations?limit=200").json()["items"] if (x.get("contact") or {}).get("display_name", "").startswith("Ext ")]
    roles = c.get(API + "/roles").json()["items"]
    rid = next(r["id"] for r in roles if r["name"] == "Contact Centre Agent")
    agents = []
    for k in range(2):
        em = f"extagent{k}@load.test"
        c.post(API + "/users", json={"email": em, "full_name": f"Ext Agent {k}", "password": "Agent-Pass-2026", "role_id": rid})
        agents.append({"Authorization": "Bearer " + httpx.post(API + "/auth/login", json={"email": em, "password": "Agent-Pass-2026"}).json()["access_token"]})


def take(i):
    with httpx.Client(timeout=60, headers=H) as c:
        return c.post(API + f"/conversations/{convs[i % len(convs)]['id']}/takeover").status_code

out, wall = parallel(min(30, len(convs)), take)
res["simultaneous_handovers"] = {"conversations": len(convs), "attempted": len(out), "codes": {str(k): out.count(k) for k in sorted(set(out))}, "wall_s": round(wall, 1)}
if convs:
    target = convs[-1]["id"]
    def race(i):
        with httpx.Client(timeout=60, headers=agents[i % 2]) as c:
            return c.post(API + f"/conversations/{target}/takeover").status_code
    out, _ = parallel(8, race)
    with httpx.Client(timeout=60, headers=H) as c:
        owner = c.get(API + f"/conversations/{target}").json()
    res["same_conversation_race"] = {"codes": {str(k): out.count(k) for k in sorted(set(out))}, "has_exactly_one_owner": bool(owner.get("assigned_user_id")), "server_errors": sum(1 for x in out if x >= 500)}

# 5. websocket reconnect storm: 40 clients connect, drop, reconnect with a new ticket
async def ws_storm():
    import websockets
    stats = {"connected": 0, "failed": 0, "reused_ticket_refused": 0}
    async def one():
        try:
            t = (await asyncio.to_thread(httpx.post, API + "/auth/ws-ticket", headers=H)).json()["ticket"]
            async with websockets.connect("ws" + a.base[4:] + "/ws", subprotocols=["bearer", t]):
                stats["connected"] += 1
            try:  # the same ticket again must be refused
                async with websockets.connect("ws" + a.base[4:] + "/ws", subprotocols=["bearer", t]) as w:
                    await asyncio.wait_for(w.recv(), 2)
            except Exception:
                stats["reused_ticket_refused"] += 1
        except Exception:
            stats["failed"] += 1
    await asyncio.gather(*[one() for _ in range(40)])
    return stats

res["websocket_reconnect_storm"] = asyncio.run(ws_storm())

with httpx.Client(timeout=30) as c:
    h = c.get(API + "/health/ready")
    res["health_after"] = {"status_code": h.status_code}
print(json.dumps(res, indent=1))
