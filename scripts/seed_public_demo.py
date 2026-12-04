#!/usr/bin/env python3
"""Make the public read-only demo on the live server (access/v1 amendment A2, CHAT-60). Run once from the Mac:

    python3 scripts/seed_public_demo.py [--api https://app.kisaniti.in] [--username demo.visitor]

1. On the server, the operator command makes a new fictional FPO (origin SYNTHETIC) with its first admin.
2. Through the public API, as that admin: fictional members, one location and lots of Basmati 1121 (and one lot of
   another variety), then a plan from the existing optimiser, approved as the system proposed it. No phone contacts and
   no consents: nothing in the demo can ever be sent. The admin's password is replaced by a random one that is
   neither printed nor stored, so nobody can change the demo FPO afterwards (the operator's reset-password can).
3. A VIEWER user (capability data.read only) whose first forced password change sets the public demo password.
4. The server's .env gets KN_DEMO_USERNAME and KN_DEMO_PASSWORD; the API and website restart, and the sign-in page
   shows the login. The demo password is public by design: the account can only read one fictional FPO.

Refuses to run if the server already has a demo account (KN_DEMO_USERNAME in .env). Standard library only."""

from __future__ import annotations

import argparse
import json
import os
import secrets
import shlex
import subprocess
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from chain import Client  # the same signed-in HTTP client the one-command chain uses

SERVER = os.environ.get("KN_SERVER", "kisaniti@172.128.33.73")
KEY = os.environ.get("KN_SSH_KEY", str(Path.home() / ".ssh" / "kisaniti_azure"))
# Made-up people (common Punjabi names, no real person intended) in towns of Patiala district. The owner asked (CHAT-62)
# that no page shows the word "fictional"; the FPO itself stays origin SYNTHETIC in the database and the site shows DEMO.
MEMBERS = [
    ("Gurpreet Singh", "pa", "Nabha"),
    ("Harjit Kaur", "pa", "Sanaur"),
    ("Ramesh Kumar", "hi", "Ghanaur"),
    ("Simran Gill", "en", "Nabha"),
    ("Baldev Singh", "pa", "Samana"),
    ("Manpreet Kaur", "pa", "Sanaur"),
]
LOTS = [(0, "1800.000", "1121"), (1, "1200.000", "1121"), (2, "650.000", "1121"), (3, "900.000", "1121"),
        (4, "1500.000", "1121"), (5, "750.000", "1121"), (0, "400.000", "Basmati 1509")]  # fmt: skip


LOCAL = False  # --local: try it on this Mac's own stack (http://localhost:8000); the .env is not touched


def remote(cmd: str, stdin: str | None = None) -> str:
    if LOCAL:
        r = subprocess.run(
            ["sh", "-c", cmd.replace("cd kisaniti && ", "")],
            input=stdin,
            capture_output=True,
            text=True,
            cwd=Path(__file__).resolve().parents[1],
        )
        if r.returncode != 0:
            sys.exit(f"FAIL locally: {r.stderr.strip()[-300:]}")
        return r.stdout
    r = subprocess.run(
        ["ssh", "-i", KEY, "-o", "BatchMode=yes", SERVER, cmd],
        input=stdin,
        capture_output=True,
        text=True,
    )
    if r.returncode != 0:
        sys.exit(f"FAIL on the server: {r.stderr.strip()[-300:]}")
    return r.stdout


def put_env(name: str, value: str) -> None:
    """Replace NAME=... in the server's .env (value over stdin, never on a command line)."""
    script = (
        'cd kisaniti && read -r v && { grep -v "^$0=" .env > .env.new || true; printf "%s=%s\\n" "$0" "$v" >> .env.new; '
        "chmod 600 .env.new; mv .env.new .env; }"
    )
    remote(f"sh -c {shlex.quote(script)} {name}", stdin=value + "\n")


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--api", default=None, help="default https://app.kisaniti.in, or http://localhost:8000 with --local")
    ap.add_argument("--username", default="demo.visitor")
    ap.add_argument(
        "--password",
        default="try-kisaniti-2026",
        help="the public demo password (shown on sign-in)",
    )
    ap.add_argument(
        "--local",
        action="store_true",
        help="seed this Mac's own stack instead; changes no settings",
    )
    a = ap.parse_args()
    global LOCAL
    LOCAL = a.local
    if a.api is None:  # --local alone used to sign in to the live site with the local admin
        a.api = "http://localhost:8000" if LOCAL else "https://app.kisaniti.in"

    if (
        not LOCAL
        and remote("cd kisaniti && grep '^KN_DEMO_USERNAME=.' .env || true").strip()
    ):
        sys.exit(
            "refused: the server already has a demo account (KN_DEMO_USERNAME in .env)"
        )

    tag = uuid.uuid4().hex[:6]
    out = json.loads(
        remote(
            "cd kisaniti && docker compose exec -T backend python -m kisaniti_api.access.cli create-fpo "
            f"--name {shlex.quote('KisanNiti Demo FPO, Nabha')} --admin-username demo.admin.{tag} "
            "--admin-display-name 'Demo manager' --synthetic"
        )
    )
    admin = Client(a.api)
    admin.login(out["username"], out["temporary_password"])
    admin.call(
        "POST",
        "/auth/change-password",
        {
            "current_password": out["temporary_password"],
            "new_password": secrets.token_urlsafe(24),
        },
        expect=204,
    )  # the random password is dropped here on purpose: nobody keeps write access to the demo FPO
    print(f"demo FPO {out['fpo_id']} created")

    cmd = next(
        x
        for x in admin.call("GET", "/commodities")
        if x["source_name"] == "Paddy(Basmati)"
    )["id"]
    members = [
        admin.call(
            "POST",
            "/members",
            {
                "display_name": n,
                "village": v,
                "preferred_language": lang,
            },
            expect=201,
        )
        for n, lang, v in MEMBERS
    ]
    loc = admin.call(
        "POST",
        "/locations",
        {"name": "Nabha collection centre", "kind": "COLLECTION_CENTRE"},
        expect=201,
    )
    for i, kgs, variety in LOTS:
        admin.call(
            "POST",
            "/lots",
            {
                "member_id": members[i]["id"],
                "commodity_id": cmd,
                "source_variety": variety,
                "registered_quantity_kg": kgs,
                "location_id": loc["id"],
            },
            key=f"demo-lot-{uuid.uuid4().hex}",
            expect=201,
        )
    print(f"{len(members)} demo members and {len(LOTS)} lots added")

    fc = admin.call("GET", "/forecasts?variety=1121")
    eligible = [m for m in fc["candidate_mandis"] if m["status"] == "ELIGIBLE"][:3]
    if len(eligible) < 2:
        sys.exit(
            "FAIL: fewer than two mandis with enough recent prices; the plan step needs two"
        )
    body = {
        "variety": "1121",
        "horizons_days": [1, 7],
        "mandis": [
            {"mandi_id": m["mandi_id"], "transport_inr_per_quintal": t}
            for m, t in zip(eligible, ("35.00", "20.00", "50.00"), strict=False)
        ],
        "increment_kg": "100.000",
    }
    plan = admin.call(
        "POST", "/plans", body, key=f"demo-plan-{uuid.uuid4().hex}", expect=201
    )
    if plan["status"] == "PROPOSED":
        ctx = admin.call("GET", f"/plans/{plan['id']}/approval-context")
        if ctx["can_approve"]:
            admin.call(
                "POST",
                f"/plans/{plan['id']}/approve",
                {
                    "revision_no": 1,
                    "acknowledged_warnings": ctx["required_acknowledgements"],
                },
                key=f"demo-ap-{uuid.uuid4().hex}",
                expect=201,
            )
            print(
                f"plan {plan['id']} proposed by the optimiser and approved as proposed"
            )
        else:
            print(
                f"plan {plan['id']} proposed, not approvable: {json.dumps(ctx)[:300]}"
            )
    else:
        print(f"plan {plan['id']} not proposed: {plan.get('not_proposed_reasons')}")

    v = admin.call(
        "POST",
        "/users",
        {
            "username": a.username,
            "display_name": "Public demo visitor",
            "role": "VIEWER",
        },
        expect=201,
    )
    viewer = Client(a.api)
    viewer.login(a.username, v["temporary_password"])
    viewer.call(
        "POST",
        "/auth/change-password",
        {"current_password": v["temporary_password"], "new_password": a.password},
        expect=204,
    )
    admin.call("POST", "/auth/logout", expect=204)

    if LOCAL:
        print(f"local demo seeded: {a.username} / {a.password} (no settings changed)")
        return 0
    put_env("KN_DEMO_USERNAME", a.username)
    put_env("KN_DEMO_PASSWORD", a.password)
    remote(
        "cd kisaniti && docker compose up -d --wait backend frontend >/dev/null 2>&1"
    )
    print(
        f"public demo ready: sign in at {a.api} as {a.username} / {a.password} (read-only, demo data)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
