# Interface wording follow-up for CHAT-60 and CHAT-62

The owner requested removal of “fictional” and “demo” from the visible UI. English and Punjabi now offer read-only visitor sign-in without printing the shared account fields. The bilingual example-data notice, contact notice version, status page and plan policy labels use user-facing wording. Existing account and FPO labels from setup records are formatted for display. Stored data, external identifiers, access permissions and the one-time seed were preserved.

The owner’s request changes the presentation in access/v1 A2.4. The entry still appears only when both settings are configured, and it uses the existing sign-in API. AD-T05 now checks the entry label and absence of the old sign-in fields. The planning repository needs the corresponding wording update when writable.

| Check | Result | Evidence |
|---|---|---|
| English and Punjabi copy | PASS | Searched the user-facing dictionary values for the removed wording and its Punjabi equivalents. |
| Frontend checks | PASS | ESLint, TypeScript, bilingual key parity, and the production build. |
| CI and live preview | NOT_RUN | Updated AD-T05 awaits CI. No production changes were applied in this session. |
