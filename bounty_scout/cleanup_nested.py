#!/usr/bin/env python3
"""Delete the duplicated nested bounty-scout/ folder via the GitHub connector.

Run inside the Sprite from ~/bounty-scout:
  python3 cleanup_nested.py           # dry-run: list files it would delete
  python3 cleanup_nested.py --apply   # actually delete them
Only paths under bounty-scout/ are touched. No token is stored or sent;
the Sprites gateway attaches the credential.
"""
import json
import subprocess
import sys
import urllib.request

from bounty_scout.github_issue import extract_gateway

REPO = "garryhsu998/bounty-scout"
PREFIX = "bounty-scout/"


def gateway():
    out = subprocess.run(
        ["sprite-env", "connectors", "find", "github"],
        capture_output=True, text=True, check=True,
    ).stdout
    gw = extract_gateway(json.loads(out))
    if not gw:
        raise SystemExit("GitHub connector gateway not found")
    return gw.rstrip("/")


def call(gw, method, path, body=None):
    req = urllib.request.Request(
        gw + path, method=method,
        data=json.dumps(body).encode() if body else None,
        headers={"Accept": "application/vnd.github+json",
                 "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read() or b"{}")


def main():
    apply = "--apply" in sys.argv
    gw = gateway()
    tree = call(gw, "GET", f"/repos/{REPO}/git/trees/main?recursive=1")
    targets = [t for t in tree.get("tree", [])
               if t["type"] == "blob" and t["path"].startswith(PREFIX)]
    print(f"{len(targets)} files under {PREFIX}")
    for t in targets:
        print(" ", t["path"])
    if not apply:
        print("Dry-run only. Re-run with --apply to delete.")
        return
    for t in targets:
        call(gw, "DELETE", f"/repos/{REPO}/contents/{t['path']}",
             {"message": f"Remove duplicated nested copy: {t['path']}",
              "sha": t["sha"]})
        print("deleted", t["path"])
    print("Done.")


if __name__ == "__main__":
    main()
