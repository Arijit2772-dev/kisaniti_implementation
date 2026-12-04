# KisanNiti — implementation

This folder holds the **actual implementation**: code, machine-readable contracts, experiments, test evidence and build reports.

**All planning lives in a separate folder:** [`../kisaniti`](../kisaniti/README.md) (`/Users/arijitsingh/Documents/kisaniti`). That folder says *how things should be*: architecture, decisions, unknowns, layer designs, research plan and paper outline. This folder says *what has actually been built and tested*.

## Project repositories

KisanNiti (Capstone CPG 2026-185, TIET Patiala) is split across three public repositories:

| Repository | Holds |
|---|---|
| [kisaniti_implementation](https://github.com/Arijit2772-dev/kisaniti_implementation) (this one) | The working product: back end, manager app, ESP32 firmware, contracts and tests |
| [kisaniti_plan](https://github.com/Arijit2772-dev/kisaniti_plan) | Architecture, decision register, unknowns and design documents |
| [kisaniti_research_paper](https://github.com/Arijit2772-dev/kisaniti_research_paper) | AGMARKNET data pipeline, pre-registered forecasting protocol, experiments and the research paper |

Live app: [app.kisaniti.in](https://app.kisaniti.in)

| Folder | Holds |
|---|---|
| `core/` | Shared pure Python package with every algorithm (cleaning rules, forecasting evaluation, storage rule, hold-or-sell, optimizer, validator, exact kg/₹ math). Imported by both the backend and the research repo (CHAT-28) |
| `backend/` | FastAPI modular monolith (Layers 1–5 services, InventoryService, optimizer, validators) |
| `frontend/` | Next.js manager app (mobile-first) |
| `firmware/` | ESP32 storage node (prototype: ESP32 DevKit V1 + DHT22; SHT30 in-grain probe planned) |
| `contracts/` | Machine-readable versions of the frozen contracts (JSON Schemas, examples, policy bundles) |
| `experiments/` | EXP-00…14 runs, one folder per experiment/run with `report.md` |
| `data/` | Local datasets and raw downloads — **never committed** (see `.gitignore`) |
| `docs/reports/` | Completion report for every implementation task |

Start here as an agent: [CLAUDE.md](CLAUDE.md). Current progress: [STATUS.md](STATUS.md).

## Clone layout

The planning repo must be cloned beside this one, in a folder named `kisaniti`:

```bash
git clone https://github.com/Arijit2772-dev/kisaniti_plan.git kisaniti
```

```bash
git clone https://github.com/Arijit2772-dev/kisaniti_implementation.git kisaniti_implementation
```

Quality rules for all work here: [`../kisaniti/docs/QUALITY_AND_VERIFICATION.md`](../kisaniti/docs/QUALITY_AND_VERIFICATION.md).
