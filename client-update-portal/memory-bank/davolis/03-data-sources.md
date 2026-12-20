# Davoli's House of Cards — verified data sources

## Confirmed identifiers

- Website: `https://www.davolishouseofcards.com`
- Report URL: `https://clients.stott.marketing/davolis/`
- GA4 account shown as Davolis: `233746548`
- Davolis Website GA4 property: `322064772`
- Google Ads account shown as Davolis House of Cards: `169-864-1196`
- Google Ads manager/MCC: `361-766-2494`
- Google profile tested: `stott-primary`

## Read-only test results

- GA4: `HTTP 403 Forbidden` using the current `stott-primary` token against property `233746548`. The property ID is recorded, but API access is not yet validated.
- Google Ads: the existing Airocide adapter was tested in memory with the Davoli customer ID. It returned `USER_PERMISSION_DENIED` and explicitly reported that the caller does not have permission to access the customer through the supplied manager header. The adapter also preserved an unrelated Airocide cache, so that output must not be used for Davoli.
- Search Console: not yet validated for a Davoli property.
- Google Business Profile: not yet validated.
- Meta Ads: no Davoli account mapping found in the inspected local configuration.
- TrackYourGrade.com is explicitly out of scope and must not be retrieved or included in this project.

These results are diagnostic only; no metrics have been added to the Davoli report.

## Discovery audit

- `stott-primary` and `sjawc-michaelrstott` both refresh successfully and carry `analytics.readonly`, `adwords`, and `webmasters.readonly` scopes. The stored token metadata does not contain a usable identity email.
- Both profiles can see GA4 account `233746548` (Davolis), with properties `322064772` (Davolis Website) and `341370854` (fantasy-card-breaks). The earlier 403 was caused by treating the GA4 account ID as the property ID.
- `stott-primary` can retrieve GA4 Data API metrics for property `322064772`.
- Google Ads `listAccessibleCustomers` works with API v26 for `stott-primary`. It returns manager `3617662494` (Stott Marketing), which includes enabled customer `1698641196` (Davolis House of Cards). This is the correct MCC for Davoli.
- Direct read-only access to customer `1698641196` also works with the current profile. The alternate manager `1409043688` returns permission denied for this identity.
- Search Console list and read-only performance retrieval work for `sc-domain:davolishouseofcards.com`.
- No local Davoli Meta account mapping, GBP credential, or separate TrackYourGrade Meta/GBP mapping was found in the inspected configuration.
- GA4 historical investigation shows a June–August divergence from Search Console, but the API evidence does not establish whether this was tagging, consent, configuration, hostname, or reporting-data quality. No causal conclusion is approved.
- Current Google Ads validation returned one $1/day enabled budget, 45 search-term rows, two geography rows, three device rows, and one responsive-search-ad asset. Conversion-action discovery returned zero rows; serving-status and primary-status field queries remain unavailable.
