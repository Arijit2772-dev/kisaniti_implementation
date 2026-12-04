# Navigation reliability follow-up

The owner reported lag and pages failing after the presentation rollout. Production served `d5c0f72`. One authenticated Sales navigation took about 4.6 seconds and redirected to Sign in. The retry loaded Sales in about 0.6 seconds. Home took about 5.9 seconds in one check. Members, Lots, Plans, Storage sensors, Contacts, Messages, Forecast models, Users and System status rendered in later checks. The manager's new-plan form displayed its price outlook and mandi controls. The Price filter returned results in about 2.5 seconds.

The frontend previously treated timeouts, gateway failures and an expired session as the same result. Protected pages now redirect only when the session cookie is absent or the API returns 401. Other failures show a bilingual retry screen and withhold protected content until the next successful session check. The sign-in page keeps its existing form when its optional session check is unavailable. This change leaves authentication, stored data and the public presentation table intact.

| Check | Result | Evidence |
|---|---|---|
| Session outcome handling | PASS | Exercised the session reader with no cookie, 401, 502, timeout, malformed response and an authenticated response. |
| Frontend checks | PASS | Lint, types, translation parity and production build. |
| Production after this fix | BLOCKED | The release requires Git writes and SSH, which this managed session denies. The cause of the live upstream delay remains unconfirmed without server logs. |
