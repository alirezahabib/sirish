"""Outbound-only Mac companion for the Sites relay. Tokens stay in a local 0600 file."""
import argparse
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import server

STATE = Path(__file__).resolve().parent / ".runtime/companion.json"
TOOLS = {fn.__name__: fn for fn in (server.calendar_access_status, server.list_calendars, server.list_events, server.create_event, server.reschedule_event)}
WRITES = {"create_event", "reschedule_event"}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(req.full_url, code, "Redirect refused; use the exact hosted origin.", headers, fp)


def request(state, path, data):
    headers = {"Content-Type": "application/json", "User-Agent": "MacCalendarHelper/0.1.0"}
    if "token" in state:
        headers["Authorization"] = "Bearer " + state["token"]
    req = urllib.request.Request(state["server"] + path, data=json.dumps(data).encode(), headers=headers, method="POST")
    with urllib.request.build_opener(NoRedirect).open(req, timeout=30) as response:
        return json.load(response)


def save(state):
    STATE.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(STATE.parent, 0o700)
    temporary = STATE.with_suffix(".tmp")
    fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as output:
        json.dump(state, output)
    os.replace(temporary, STATE)
    os.chmod(STATE, 0o600)


def execute(job, state):
    if job["expires"] <= time.time():
        return {"error": "Request expired before execution. No operation performed."}
    name = job["tool"]
    if name not in TOOLS:
        return {"error": "Unsupported calendar operation."}
    if name in WRITES and not state["allow_writes"]:
        return {"error": "Companion is read-only. No change performed."}
    try:
        return TOOLS[name](**job["arguments"])
    except Exception as error:
        return {"error": str(error)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    pair = sub.add_parser("pair")
    pair.add_argument("--server", required=True)
    pair.add_argument("--allow-writes", action="store_true")
    sub.add_parser("run")
    sub.add_parser("forget")
    args = parser.parse_args()
    if args.command == "forget":
        STATE.unlink(missing_ok=True)
        print("Local token removed. Also disconnect on the service's connection page to remove the server-side record.")
        return
    if args.command == "pair":
        url = urllib.parse.urlparse(args.server)
        if url.scheme != "https" or not url.netloc or url.username or url.password or url.query or url.fragment or url.path not in ("", "/"):
            parser.error("Use the exact HTTPS origin of your Sites relay, without credentials or a path.")
        state = {"server": args.server.rstrip("/"), "allow_writes": args.allow_writes}
        # Calendar permission is requested locally, before any remote calendar operation.
        if not server.calendar_access_status()["fullAccess"]:
            server.list_calendars()
        data = request(state, "/device/init", {"allow_writes": args.allow_writes})
        state["token"] = data["token"]
        save(state)
        link = state["server"] + "/connect?code=" + data["code"]
        print("Pair this Mac with your ChatGPT account at:")
        print(link)
        print("Edits enabled." if args.allow_writes else "Read-only mode. Re-pair with --allow-writes if you want requested edits.")
        subprocess.run(["/usr/bin/open", link], check=False)
        print("Then run: .venv/bin/python companion.py run")
        return
    if not STATE.is_file():
        parser.error("Pair this Mac first.")
    state = json.loads(STATE.read_text())
    print("Companion running. Keep this process and your Mac awake. Press Ctrl-C to stop.", flush=True)
    last_state = None
    while True:
        try:
            data = request(state, "/device/poll", {})
            if data.get("paired") != last_state:
                print("Mac paired and online." if data.get("paired") else "Waiting for pairing approval in your browser.", flush=True)
                last_state = data.get("paired")
            job = data.get("job")
            if job:
                result = execute(job, state)
                # A claimed operation is executed once. Never re-execute it after a network failure.
                request(state, "/device/result", {"id": job["id"], "result": result})
        except urllib.error.HTTPError as error:
            if error.code in (401, 403):
                print("Connection is not authorized. Re-pair the companion.", file=sys.stderr)
                return
            print(f"Service returned HTTP {error.code}; waiting before the next poll. Claimed operations will not be replayed.", file=sys.stderr)
        except (OSError, ValueError) as error:
            print(f"Connection unavailable ({type(error).__name__}); waiting before the next poll.", file=sys.stderr)
        time.sleep(3)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Companion stopped.")
    except urllib.error.HTTPError as error:
        print(f"Service returned HTTP {error.code}. Pairing or connection was not completed.", file=sys.stderr)
        sys.exit(1)
