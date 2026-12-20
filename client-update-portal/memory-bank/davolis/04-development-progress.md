# Davoli's House of Cards — development progress

## Completed

- Confirmed client name, website, report slug, logo, production URL, GA4 property ID, Google Ads customer ID, and MCC.
- Added the initial client configuration and client-specific rules.
- Added the initial static `/davolis` beta page and logo asset.
- Added an initial GitHub Actions refresh workflow scaffold.
- Pushed the initial beta implementation to `main`.

## Incomplete

- No local `davolis-reporting` branch exists in the current checkout; the remote branch could not be inspected because GitHub DNS/network access failed during the audit.
- The current Davoli refresh script only verifies configuration; it does not yet fetch GA4 or Google Ads data.
- The report renderer is a beta shell and does not yet show verified metrics, campaign rows, period comparisons, or GBP data.
- GA4 and Google Ads API permissions need to be corrected or the correct Google profile/token needs to be selected.
- Search Console is validated; GBP and Meta remain optional future integrations.
- The report has not been verified live after deployment.
- The dashboard now includes manual Marketing Activity, Project Updates, and Upcoming Initiatives sections. Marketing Activity remains empty until entries are supplied; TrackYourGrade is represented only as a manual development card.
- Google Ads validation now retrieves budgets, search terms, geography, devices, and ad assets. Campaign serving/primary-status fields and conversion-action definitions remain unavailable from the current API queries and are documented as limitations.
- The public-repository workflow currently commits aggregate JSON and generated HTML, which does not satisfy confidential-client-data requirements without an access-control or deployment architecture change.

## Next implementation sequence

1. Inspect the intended `davolis-reporting` branch when GitHub access is available.
2. Build Davoli-specific adapters from the existing generic patterns, with no Airocide/SJAWC fallback paths.
3. Validate each read-only source and store aggregate snapshots with source periods and retrieval timestamps.
4. Build the full dashboard and period controls from those snapshots.
5. Run desktop/mobile and data-isolation QA.
6. Deploy through GitHub Actions and verify the production URL.
## Davoli-only authentication delivery layer

- Added `stott-client-auth-worker/` as a focused Cloudflare Access delivery layer.
- Reuses the Airocide platform's signed Cloudflare Access assertion pattern without modifying Airocide.
- Central authorization currently permits `mike@stott.marketing` for Davoli and intentionally has no client-domain entry yet.
- Server-side tests pass for administrator access, unauthenticated denial, and unapproved-email denial.
- Not deployed. Firebase Hosting and DNS remain unchanged. Production routing must proxy `/davolis/*` through this Worker before authentication protects the live report.
