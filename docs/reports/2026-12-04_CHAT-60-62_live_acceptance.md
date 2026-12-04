# Live acceptance for the green KisanNiti release

**4 December 2026.** The green release `2b1f120cc77be24bcf3f1adf985a531eead49aee` supersedes the red branding from `a63a91f`. [CI run 47245342239](https://github.com/Arijit2772-dev/kisaniti_implementation/actions/runs/47245342239) passed, and the [live API](https://app.kisaniti.in/api/v1/meta) reported that build with `holdsell/v1`. The existing seed was used for these checks.

| Check | Result | Live evidence |
|---|---|---|
| Public sign-in | PASS | The entry box was visible and the viewer signed in through it. The green branding was visible. |
| Lots and stock | PASS | Seven lots appeared at 375 px and 1280 px. No save, register-lot or create-lot controls were present for the viewer. |
| Plans | PASS | One approved plan was visible at both widths. The viewer could open its detail page. No Save control was present. |
| Hold or sell | PASS | An eligible lot and editable ₹35.00/quintal transport input returned “No reliable signal” at both widths. |
| Prices map | PASS | The map rendered at both widths. |
| Layout and console | PASS | No horizontal overflow was observed on Lots, Plans or Prices at either width. No browser console errors were observed in the viewer session. |
| Wording | PASS | The removed wording did not appear on sign-in or the visited viewer pages, including the approved plan detail. |
| Server refusal of viewer writes and password change | PASS live (API, 4 Dec, Claude session) | demo.visitor signs in as VIEWER; `POST /members` gives 403 `requires data.write`; `POST /auth/change-password` gives 403 with reason `DEMO_ACCOUNT`; `GET /lots` 200. |
| New-plan map and WhatsApp handover icons | BLOCKED for the live check | The viewer has read access. The manager's plan creation and WhatsApp handover controls require different capabilities. |
| Planning ledger and handover publication | BLOCKED | The shell denied writes to Git metadata, the planning repo's GitHub contents write returned 403, and the latest remote ledger still lacked the green-release entry. |

CHAT-62 retains the owner-approved, editable ₹35.00/quintal assumed transport input. The UI-removal request was withdrawn. This work package changed documentation only. No account, stock, plan, or message records were written.
