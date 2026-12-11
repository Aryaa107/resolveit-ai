"""Verification script for the repaired tickets router.

Boots the real FastAPI app with uvicorn against a THROW-AWAY COPY of the SQLite
database and drives every ticket endpoint over HTTP, so existing data is never
modified. Exits non-zero if any check fails.

Usage:  venv\\Scripts\\python.exe verify_tickets_repair.py
"""

import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
PYTHON = os.path.join(HERE, "venv", "Scripts", "python.exe")
if not os.path.exists(PYTHON):
    PYTHON = sys.executable

failures = []


def check(name, condition, detail=""):
    status = "PASS" if condition else "FAIL"
    print(f"[{status}] {name}" + (f" -- {detail}" if detail else ""))
    if not condition:
        failures.append(name)


# --------------------------------------------------------------------------
# 1. Static checks: compile + route registration (no server needed)
# --------------------------------------------------------------------------
from app.main import app  # noqa: E402

expected = {
    ("POST", "/api/tickets"),
    ("GET", "/api/tickets"),
    ("GET", "/api/tickets/agents"),
    ("GET", "/api/tickets/activity"),
    ("GET", "/api/tickets/{ticket_id}"),
    ("PATCH", "/api/tickets/{ticket_id}"),
    ("POST", "/api/tickets/{ticket_id}/assign"),
}

registered = set()
# Use the OpenAPI schema: it reflects the routers that main.py actually included
# after the 16-operation filter removed the extra endpoints.
for path, operations in app.openapi().get("paths", {}).items():
    for method in operations:
        registered.add((method.upper(), path))

print("Registered ticket routes:")
for method, path in sorted(registered):
    if path.startswith("/api/tickets"):
        print(f"  {method:6} {path}")

for item in expected:
    check(f"route registered {item[0]} {item[1]}", item in registered)

api_ops = sorted((m, p) for m, p in registered if p.startswith("/api/"))
check("API operation count <= 16 (college limit)", len(api_ops) <= 16, f"count={len(api_ops)}")


# --------------------------------------------------------------------------
# 2. Start the server against a temporary database copy
# --------------------------------------------------------------------------
tmp_dir = tempfile.mkdtemp(prefix="resolveit_verify_")
tmp_db = os.path.join(tmp_dir, "verify.db")
shutil.copy2(os.path.join(HERE, "resolveit_ai.db"), tmp_db)

with socket.socket() as sock:
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]

base_url = f"http://127.0.0.1:{port}"
env = os.environ.copy()
env["DATABASE_URL"] = "sqlite:///" + tmp_db.replace("\\", "/")

server = subprocess.Popen(
    [PYTHON, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port), "--log-level", "warning"],
    cwd=HERE,
    env=env,
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
)


def request(method, path, token=None, body=None, params=None):
    url = base_url + path
    if params:
        query = "&".join(f"{k}={urllib.parse.quote(str(v))}" for k, v in params.items())
        url += "?" + query
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=20) as response:
            raw = response.read().decode()
            return response.status, (json.loads(raw) if raw else None)
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode()
        try:
            payload = json.loads(raw) if raw else None
        except json.JSONDecodeError:
            payload = raw
        return exc.code, payload


try:
    # Wait for the server to become healthy.
    healthy = False
    for _ in range(60):
        try:
            status_code, _body = request("GET", "/health")
            if status_code == 200:
                healthy = True
                break
        except Exception:
            pass
        time.sleep(0.5)
    check("server started and /health 200", healthy)

    if not healthy:
        server.terminate()
        print("\nServer output:")
        print((server.stdout.read() or b"").decode(errors="replace")[-4000:])
        sys.exit(1)

    # ----------------------------------------------------------------------
    # 3. Authentication
    # ----------------------------------------------------------------------
    def login(email, password):
        status_code, payload = request("POST", "/api/auth/login",
                                       body={"email": email, "password": password})
        check(f"login {email}", status_code == 200, f"status={status_code}")
        return payload["access_token"] if status_code == 200 else None

    employee_token = login("employee@test.com", "TestPass@12345")
    admin_token = login("admin@resolveit.com", "AdminTest@12345")
    support_token = login("support@resolveit.com", "SupportTest@12345")

    # ----------------------------------------------------------------------
    # 4. Ticket creation (the original failure)
    # ----------------------------------------------------------------------
    created_ids = []
    first_number = None

    if employee_token:
        before_status, before_rows = request("GET", "/api/tickets", token=employee_token)
        before_count = len(before_rows) if before_status == 200 else -1

        status_code, payload = request("POST", "/api/tickets", token=employee_token, body={
            "title": "Verification ticket",
            "description": "Created by the automated verification script.",
            "category": "Software",
            "priority": "High",
        })
        check("POST /tickets returns 201", status_code == 201,
              f"status={status_code} body={str(payload)[:200]}")

        if status_code == 201:
            ticket_id = payload.get("ticket_id")
            first_number = payload.get("ticket_number") or ""
            created_ids.append(ticket_id)
            check("ticket_number generated", bool(first_number), first_number)
            check("ticket_number format RIT-YYYY-NNNNN",
                  len(first_number) == 14 and first_number.startswith("RIT-")
                  and first_number[8] == "-" and first_number[9:].isdigit(),
                  first_number)
            check("ticket_id returned", isinstance(ticket_id, int), str(ticket_id))

            after_status, after_rows = request("GET", "/api/tickets", token=employee_token)
            after_count = len(after_rows) if after_status == 200 else -1
            check("ticket appears in list", after_count == before_count + 1,
                  f"{before_count} -> {after_count}")

            status_code, payload2 = request("POST", "/api/tickets", token=employee_token, body={
                "title": "Verification ticket 2",
                "description": "Second automated verification ticket.",
                "category": "Network",
                "priority": "Low",
            })
            if status_code == 201:
                created_ids.append(payload2["ticket_id"])
                check("second ticket_number is unique",
                      payload2["ticket_number"] != first_number, payload2["ticket_number"])
            else:
                check("second ticket created", False, str(payload2)[:200])

    # ----------------------------------------------------------------------
    # 5. List, filters, search
    # ----------------------------------------------------------------------
    if employee_token:
        status_code, rows = request("GET", "/api/tickets", token=employee_token)
        check("GET /tickets 200", status_code == 200, f"status={status_code}")
        if status_code == 200:
            required = {"id", "ticket_number", "title", "category", "priority",
                        "status", "creator_name", "created_at", "assigned_to_name"}
            sample = rows[0] if rows else {}
            check("list rows contain the fields the frontend uses",
                  required.issubset(sample.keys()), f"missing={sorted(required - set(sample.keys()))}")

        status_code, rows = request("GET", "/api/tickets", token=employee_token,
                                    params={"status": "Open"})
        check("filter by status=Open", status_code == 200 and
              all(row["status"] == "Open" for row in rows), f"status={status_code}")

        status_code, rows = request("GET", "/api/tickets", token=employee_token,
                                    params={"priority": "High"})
        check("filter by priority=High", status_code == 200 and
              all(row["priority"] == "High" for row in rows), f"status={status_code}")

        status_code, rows = request("GET", "/api/tickets", token=employee_token,
                                    params={"search": "Verification"})
        check("search filter", status_code == 200 and len(rows) >= 1,
              f"status={status_code} rows={len(rows) if status_code == 200 else '?'}")

    # ----------------------------------------------------------------------
    # 6. Detail + history
    # ----------------------------------------------------------------------
    if employee_token and created_ids:
        status_code, detail = request("GET", f"/api/tickets/{created_ids[0]}", token=employee_token)
        check("GET /tickets/{id} 200", status_code == 200, f"status={status_code}")
        if status_code == 200:
            check("detail includes history list", isinstance(detail.get("history"), list),
                  f"history_len={len(detail.get('history', []))}")
            check("creation event in history",
                  any(h["event_type"] == "Created" for h in detail.get("history", [])))
            check("history rows have user_name",
                  all("user_name" in h for h in detail.get("history", [])))
            check("detail returns the generated ticket_number",
                  detail.get("ticket_number") == first_number, str(detail.get("ticket_number")))

    # ----------------------------------------------------------------------
    # 7. Agents endpoint (support/admin only)
    # ----------------------------------------------------------------------
    agent_id = None
    if admin_token:
        status_code, agents = request("GET", "/api/tickets/agents", token=admin_token)
        check("GET /tickets/agents 200 (admin)", status_code == 200, f"status={status_code}")
        if status_code == 200:
            check("agents payload has id/name/email",
                  all({"id", "name", "email"}.issubset(a.keys()) for a in agents),
                  f"count={len(agents)}")
            if agents:
                agent_id = agents[0]["id"]

    if support_token:
        status_code, _agents = request("GET", "/api/tickets/agents", token=support_token)
        check("GET /tickets/agents 200 (support)", status_code == 200, f"status={status_code}")

    if employee_token:
        status_code, _agents = request("GET", "/api/tickets/agents", token=employee_token)
        check("employee blocked from /tickets/agents (403)", status_code == 403,
              f"status={status_code}")

    # ----------------------------------------------------------------------
    # 8. Activity feed
    # ----------------------------------------------------------------------
    for label, token in (("employee", employee_token), ("admin", admin_token)):
        if token:
            status_code, events = request("GET", "/api/tickets/activity", token=token)
            check(f"GET /tickets/activity 200 ({label})", status_code == 200, f"status={status_code}")
            if status_code == 200 and events:
                check(f"activity fields ({label})",
                      {"id", "ticket_id", "ticket_title", "event_type",
                       "created_at", "user_name"}.issubset(events[0].keys()),
                      f"keys={sorted(events[0].keys())}")

    # ----------------------------------------------------------------------
    # 9. Status update + history + invalid transition + permissions
    # ----------------------------------------------------------------------
    if support_token and created_ids:
        ticket_id = created_ids[0]
        status_code, payload = request("PATCH", f"/api/tickets/{ticket_id}", token=support_token,
                                       body={"status": "Assigned",
                                             "note": "Picked up by verification."})
        check("PATCH /tickets/{id} 200 (support)", status_code == 200,
              f"status={status_code} body={str(payload)[:200]}")

        status_code, detail = request("GET", f"/api/tickets/{ticket_id}", token=support_token)
        check("status updated to Assigned",
              status_code == 200 and detail.get("status") == "Assigned", str(detail.get("status")))
        check("status change recorded in history",
              any(h["event_type"] == "Status Updated" and h["new_value"] == "Assigned"
                  for h in detail.get("history", [])))

        status_code, payload = request("PATCH", f"/api/tickets/{ticket_id}", token=support_token,
                                       body={"status": "Closed"})
        check("valid transition Assigned -> Closed (200)", status_code == 200, f"status={status_code}")

        status_code, payload = request("PATCH", f"/api/tickets/{ticket_id}", token=support_token,
                                       body={"status": "In Progress"})
        check("invalid transition Closed -> In Progress rejected (400)",
              status_code == 400, f"status={status_code}")

        status_code, payload = request("PATCH", f"/api/tickets/{ticket_id}", token=support_token,
                                       body={"status": "Reopened"})
        check("valid transition Closed -> Reopened (200)", status_code == 200, f"status={status_code}")

        status_code, payload = request("PATCH", f"/api/tickets/{ticket_id}", token=support_token,
                                       body={"status": "In Progress"})
        check("valid transition Reopened -> In Progress (200)", status_code == 200,
              f"status={status_code}")

    if employee_token and created_ids:
        status_code, _payload = request("PATCH", f"/api/tickets/{created_ids[0]}",
                                        token=employee_token, body={"status": "Closed"})
        check("employee blocked from PATCH (403)", status_code == 403, f"status={status_code}")

    # ----------------------------------------------------------------------
    # 10. Role-based list visibility
    # ----------------------------------------------------------------------
    if employee_token and support_token:
        _, employee_rows = request("GET", "/api/tickets", token=employee_token)
        _, admin_rows = request("GET", "/api/tickets", token=admin_token)
        check("employee sees fewer or equal tickets than admin",
              len(employee_rows) <= len(admin_rows),
              f"employee={len(employee_rows)} admin={len(admin_rows)}")
        check("employee tickets are only their own",
              all(row["created_by"] == 1 for row in employee_rows),
              f"creators={sorted({r['created_by'] for r in employee_rows})}")

    # ----------------------------------------------------------------------
    # 11. Assignment endpoint (separate router, unchanged) still works
    # ----------------------------------------------------------------------
    if admin_token and agent_id and created_ids:
        status_code, payload = request("POST", f"/api/tickets/{created_ids[0]}/assign",
                                       token=admin_token, body={"support_user_id": agent_id})
        check("POST /tickets/{id}/assign 200", status_code == 200,
              f"status={status_code} body={str(payload)[:200]}")
        status_code, detail = request("GET", f"/api/tickets/{created_ids[0]}", token=admin_token)
        check("assignment visible in ticket detail",
              status_code == 200 and detail.get("assigned_to_name") is not None,
              str(detail.get("assigned_to_name") if status_code == 200 else status_code))

finally:
    server.terminate()
    try:
        server.wait(timeout=10)
    except subprocess.TimeoutExpired:
        server.kill()
    shutil.rmtree(tmp_dir, ignore_errors=True)

print("\n" + "=" * 60)
if failures:
    print(f"RESULT: {len(failures)} FAILURE(S)")
    for item in failures:
        print("  - " + item)
    sys.exit(1)
print("RESULT: ALL CHECKS PASSED")
