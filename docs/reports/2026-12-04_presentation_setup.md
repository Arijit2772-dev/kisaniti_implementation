# Local presentation setup

## Public viewer follow-up

The owner's later request adds a **Presentation prices** table to the configured walkthrough FPO's viewer page on the existing app. It shows prices for the current and preceding day on 4 and 5 December in India and then expires. The display uses values from the verified price series for Patiala, Ludhiana and Bathinda. The entries are separate from the shared market API, the database, and planning and forecasting inputs. The rest of this report describes the separate local manager walkthrough.

**Verification:** the IST rollover, date window and expiry checks passed. Publication is pending because the managed shell denies Git writes and SSH.

The owner requested a presentation dataset with prices for the current day and previous day. The loader uses a separate Compose project and a `kisaniti_presentation` database. Only `127.0.0.1:3300` and `127.0.0.1:8800` are published, and the database port is private. The public site, original market prices and existing seed were untouched.

## Start the walkthrough

From the implementation repo on a Mac terminal that can use Docker:

```sh
python3 scripts/prepare_presentation.py
```

Open `http://127.0.0.1:3300/en/sign-in`. The script creates the manager, three growers, three lots for an approved plan and another lot for a fresh plan. The sign-in details are written to `data/presentation/manager.json` with mode `0600`. The script does not print them. Run the same command on the second day to bring the presentation prices through that day in India. It keeps the manager, approved plan and other walkthrough records.

Each price series contains 60 consecutive days for illustrative locations in Patiala, Ludhiana and Bathinda. This supports the index, forecast and recent-market basis requirements. Prices on common dates match across the two series. The import manifest retains the data's source origin, and the Prices screen identifies the series as prepared for the presentation without attributing it to AGMARKNET. No recipient numbers or external messages are added.

## Verification

| Check | Result | Evidence |
|---|---|---|
| December 4 and December 5 releases | PASS | The market importer verified checksums and exact data formats. Each release has 180 rows, 60 dated index points and three plotted markets. |
| Forecast and plan | PASS | The existing core returned 1- and 7-day baseline forecasts. The planner produced and validated three assignments for each date. These were offline fixture checks. |
| Existing CI price fixture | PASS | The default generator produces the same files byte-for-byte. |
| Docker isolation | PASS for configuration | Resolved Compose configuration used a distinct volume and loopback API and UI ports. |
| Running local site and seeded account | BLOCKED | This shell was denied access to the Docker socket before any container or record was created. |
