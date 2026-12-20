# Davoli's House of Cards — technical decisions

- Reuse the existing static Stott Marketing report architecture and authenticated read-only integrations.
- Keep Davoli data isolated under `data/davolis/` and the public route under `firebase-static/public/davolis/`.
- Never put credentials, row-level customer data, or private exports in the repository or public hosting.
- Missing or inaccessible data is represented as unavailable, never as zero.
- Do not modify campaigns, budgets, bids, or other advertising settings.
- GitHub Actions is the intended deployment path through the existing Firebase service-account secret. Local Firebase CLI credentials are not the production dependency.
- Do not publish an Executive Summary until its wording has been explicitly approved.
- Scope is exclusively Davoli's House of Cards retail marketing. TrackYourGrade.com is a separate future project and is excluded.
