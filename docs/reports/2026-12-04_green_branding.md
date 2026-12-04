# Green branding follow-up

The owner requested the green and gold harvest emblem as the brand reference on 4 December 2026. The sign-in and authenticated shell use the supplied emblem. The shared green and cream styles apply to navigation, cards, tables, forms, and status indicators. The dashboard has an original field illustration, and the mandi map and stock bars use the revised palette and matching legends.

The sign-in photo is [Paddy fields in Batala, Gurdaspur, Punjab](https://commons.wikimedia.org/wiki/File:Paddy_fields_in_Batala,_Gurdaspur,_Punjab.jpg) by Rohitjahnavi, licensed [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/). The local copy was resized and converted to WebP for the site. The sign-in page links to the photo and license in both languages. The Desktop stock images were reviewed and excluded because reuse rights could not be established. The Docker runtime now copies the frontend's public assets into the standalone image.

| Check | Result | Evidence |
|---|---|---|
| Frontend lint and TypeScript | PASS | Node 22.22.2 and the existing frontend scripts |
| Translation parity | PASS | 856 keys for English and Punjabi |
| Production build | PASS | 48 static pages generated, with the PNG favicon route |
| English and Punjabi prerendered sign-in | PASS | Compiled HTML and stylesheet contain the brand emblem, photo and attribution |
| Text contrast | PASS | Sampled primary, body, secondary, gold label and warning color pairs from 6.17:1 to 13.60:1 |
| Browser smoke and production image | BLOCKED | The session cannot bind a local Next.js listening port or access the Docker socket. The browser restricts local file navigation. |
| Live verification | PASS for the read-only check | `/api/v1/meta` reported the simpler release `5d1937a` with `holdsell/v1`. The earlier redesign `a63a91f` still had a running CI workflow. |
| Publish and deploy green branding | BLOCKED | The shell cannot write `.git/index.lock`, GitHub rejected the connector write with HTTP 403, and release SSH was denied in this session. |

The palette, imagery and shape changes are limited to presentation. The pricing, inventory, approvals and WhatsApp handover flows use the same data and actions.
