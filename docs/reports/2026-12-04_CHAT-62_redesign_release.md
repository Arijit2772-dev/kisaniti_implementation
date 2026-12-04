# CHAT-62 redesign release checkpoint

Follow-up later on 4 December: `/api/v1/meta` confirmed the simpler release `5d1937a` live with `holdsell/v1`. The redesign commit `a63a91f` reached GitHub and entered [CI run 47243166184](https://github.com/Arijit2772-dev/kisaniti_implementation/actions/runs/47243166184). The evidence below records the earlier checkpoint.

The handoff in the planning repository covers the manager-facing redesign, release and public read-only demo. The implementation is in local commit `a63a91ff24bb2b90f530a948f0ac79c5366139ab`. Planning commit `5a2eddc` contains the handoff and CHAT-62 decision. This checkpoint adds verification evidence for the existing implementation.

| Check | Result | Evidence |
|---|---|---|
| Frontend lint and TypeScript | PASS | `npm run lint` and `npm run typecheck`, Node 22.22.2 |
| Translations | PASS | `npm run i18n:check`, 855 keys each for English and Punjabi |
| Production frontend build | PASS | `npm run build`, all 48 static pages generated |
| Redesign diff whitespace | PASS | `git diff --check 5d1937a..a63a91f` |
| Local sign-in in Chrome | PASS | English and Punjabi each rendered at 375 px and 1280 px with no horizontal overflow. |
| Full redesign browser suite | NOT_RUN | Playwright Chromium absent locally. The Docker socket was inaccessible from the shell, and the browser session had no signed-in local user. |
| Simpler release CI | PASS | [Run 47239213438](https://github.com/Arijit2772-dev/kisaniti_implementation/actions/runs/47239213438) showed Success, including image publishing. |
| Live release identity | PASS for the read-only check | `/api/v1/meta` responded in DEMO mode with `build_commit=1acbbf735089c648495dccdf4c443b696bb6a659`. Its contract list did not yet include `holdsell/v1`. |
| Deploy simpler release | BLOCKED | The release script stopped at `git fetch` because `.git/FETCH_HEAD` is read-only in this session. A separate SSH connectivity check also returned `Operation not permitted`. |
| Publish and deploy redesign, seed and smoke-test public demo | BLOCKED | The live endpoint still showed the older build after the simpler release passed CI. The redesign had no GitHub Actions run. |

Resume with `5d1937a4c6a3a05ad8dc6c354ae7ed0b1a837fa0`, whose CI passed. Check live metadata and deploy that commit if the existing deploy process has not done so. Once the simpler release is verified live, publish the redesign, wait for its CI including Playwright and GHCR publishing, deploy the exact green commit and verify its live build identity. Check whether the public demo has already been seeded before running the append-only seeder. Complete the public read-only smoke checks and update the planning ledger with observed results.
