"""Prepare a local KisanNiti walkthrough with current presentation prices and a manager account."""

import argparse
import json
import os
import secrets
import subprocess
from datetime import date, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from zoneinfo import ZoneInfo

from chain import ROOT, ChainFailure, Client
from make_ci_release import PRESENTATION_PREFIX, main as write_price_release

PROJECT = "kisaniti-presentation"
SITE = "http://127.0.0.1:3300"
API = "http://127.0.0.1:8800"
USERNAME = "presentation.manager"
DATA = ROOT / "data" / "presentation"
COMPOSE = ("docker", "compose", "-p", PROJECT, "-f", "compose.yaml", "-f", "compose.presentation.yaml")


def compose(*args: str, capture: bool = False) -> str:
    return subprocess.run([*COMPOSE, *args], cwd=ROOT, check=True, text=True, capture_output=capture).stdout or ""


def query(sql: str) -> str:
    return compose(
        "exec", "-T", "db", "sh", "-c",
        'psql -v ON_ERROR_STOP=1 -At -U "$POSTGRES_USER" -d kisaniti_presentation -c "$1"',
        "sh", sql, capture=True,
    ).strip()


def install_prices(through: date) -> None:
    existing = query("SELECT name FROM dataset_versions").splitlines()
    if any(not name.startswith(PRESENTATION_PREFIX) for name in existing):
        raise SystemExit("The presentation database contains a different price series. Import skipped.")
    with TemporaryDirectory() as temp:
        release = Path(temp) / "release"
        write_price_release(release, through=through)
        compose("exec", "-T", "backend", "mkdir", "-p", "/tmp/presentation-series")
        compose("cp", f"{release}/.", "backend:/tmp/presentation-series/")
        compose("exec", "-T", "backend", "python", "-m", "kisaniti_api.market.import_release", "import-release", "--dir", "/tmp/presentation-series")


def add_lot(client: Client, member: str, commodity: str, place: str, kg: str) -> None:
    client.call("POST", "/lots", {
        "member_id": member, "commodity_id": commodity, "source_variety": "1121",
        "registered_quantity_kg": kg, "location_id": place,
    }, key=secrets.token_hex(16), expect=201)


def seed_manager(path: Path) -> Client:
    credentials = json.loads(compose(
        "exec", "-T", "backend", "python", "-m", "kisaniti_api.access.cli", "create-fpo",
        "--name", "Nabha Growers FPO", "--admin-username", USERNAME,
        "--admin-display-name", "FPO Manager", "--synthetic", capture=True,
    ))
    password = secrets.token_urlsafe(20)
    client = Client(API)
    client.login(USERNAME, credentials["temporary_password"])
    client.call("POST", "/auth/change-password", {
        "current_password": credentials["temporary_password"], "new_password": password,
    }, expect=204)
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as file:
        json.dump({"username": USERNAME, "password": password}, file)
    client.login(USERNAME, password)
    return client


def add_walkthrough_records(client: Client) -> None:
    commodities = client.call("GET", "/commodities")
    commodity = next(row["id"] for row in commodities if row["source_name"] == "Paddy(Basmati)")
    place_name = "Nabha collection centre"
    location = next((row for row in client.call("GET", "/locations") if row["name"] == place_name), None)
    if location is None:
        location = client.call("POST", "/locations", {"name": place_name, "kind": "COLLECTION_CENTRE"}, expect=201)
    members = {row["display_name"]: row for row in client.call("GET", "/members")}
    lots = {(row["member_id"], row["registered_quantity_kg"]) for row in client.call("GET", "/lots")}
    for name, town, quantity in (
        ("Harleen Kaur", "Nabha", "1250.000"),
        ("Gurpreet Singh", "Samana", "800.000"),
        ("Simran Gill", "Sanaur", "650.000"),
    ):
        member = members.get(name)
        if member is None:
            member = client.call("POST", "/members", {"display_name": name, "village": town, "preferred_language": "pa"}, expect=201)
        if (member["id"], quantity) not in lots:
            add_lot(client, member["id"], commodity, location["id"], quantity)

    forecast = client.call("GET", "/forecasts?variety=1121")
    mandis = [m for m in forecast["candidate_mandis"] if m["status"] == "ELIGIBLE"]
    if len(mandis) != 3:
        raise SystemExit("Three eligible markets are required for the walkthrough plan.")
    plans = client.call("GET", "/plans")
    plan = plans[0] if plans else client.call("POST", "/plans", {
        "variety": "1121", "horizons_days": [1, 7], "increment_kg": "100.000",
        "mandis": [{"mandi_id": m["mandi_id"], "transport_inr_per_quintal": "35.00"} for m in mandis],
    }, key=secrets.token_hex(16), expect=201)
    states = {row["plan_id"]: row["status"] for row in client.call("GET", "/plan-states")}
    if states.get(plan["id"]) != "APPROVED":
        context = client.call("GET", f"/plans/{plan['id']}/approval-context")
        if not context["can_approve"]:
            raise SystemExit(f"Plan {plan['id']} is not approvable. Open it to review the warnings.")
        client.call("POST", f"/plans/{plan['id']}/approve", {
            "revision_no": 1, "acknowledged_warnings": context["required_acknowledgements"],
        }, key=secrets.token_hex(16), expect=201)

    # Keep sufficient unreserved stock to create a fresh plan during the presentation.
    if (member["id"], "600.000") not in lots:
        add_lot(client, member["id"], commodity, location["id"], "600.000")


def main() -> None:
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--through", type=date.fromisoformat, default=datetime.now(ZoneInfo("Asia/Kolkata")).date())
    options = args.parse_args()
    if options.through > datetime.now(ZoneInfo("Asia/Kolkata")).date():
        args.error("--through must be today or earlier in India")
    DATA.mkdir(parents=True, exist_ok=True)
    path = DATA / "manager.json"
    compose("up", "--build", "-d", "--wait", "db", "backend", "frontend")
    install_prices(options.through)
    ready = DATA / "records-ready"
    if not ready.exists():
        if path.exists():
            client = Client(API)
            client.login(**json.loads(path.read_text(encoding="utf-8")))
        else:
            client = seed_manager(path)
        add_walkthrough_records(client)
        ready.touch()
    print(f"Open {SITE}/en/sign-in. Manager sign-in details are in {path}.")
    print(f"Walkthrough prices run through {options.through}.")


if __name__ == "__main__":
    try:
        main()
    except (ChainFailure, subprocess.CalledProcessError, OSError) as error:
        raise SystemExit(f"Presentation setup stopped ({type(error).__name__}). Check the local stack.") from None
