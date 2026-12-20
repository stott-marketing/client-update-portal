# Davoli authentication and account discovery audit

## Consolidated result

| Source | Profile / identity | Account or property | Authentication | Retrieval | Action |
|---|---|---|---|---|---|
| Google Ads | `stott-primary`; identity email unavailable in token metadata | MCC `361-766-2494`; Davoli customer `169-864-1196` | Valid | `listAccessibleCustomers`, hierarchy, direct customer access work via API v26 | Use MCC `361-766-2494`; do not use `140-904-3688` for Davoli |
| Google Ads | `sjawc-michaelrstott` | Same shared account discovery scope | Token refresh works; Ads discovery endpoint test was not usable with the ads-only token configuration | Not established for Davoli | Use `stott-primary` for Davoli until a separate identity is verified |
| GA4 | `stott-primary` and `sjawc-michaelrstott` | Account `233746548`; property `322064772` Davolis Website | Valid | GA4 Admin discovery and Data API retrieval work | Correct the Davoli property mapping from account ID to `322064772` |
| Search Console | `stott-primary` and `sjawc-michaelrstott` | `sc-domain:davolishouseofcards.com` | Valid | Site discovery and 30-day aggregate retrieval work | Use domain property |
| Google Business Profile | Existing local configuration | Not found | Not established | Not tested | Discover only if a connected GBP credential is added to existing infrastructure |
| Meta Ads | Existing local configuration | No Davoli mapping found | Not established | Not tested | Do not request new credentials yet; inspect connected account mapping when available |

## Important correction

`233746548` is the Davolis GA4 account ID, not the website property ID. The correct website property is `322064772`. The initial 403 was therefore caused by using the account ID in the GA4 Data API URL, not by missing OAuth scopes.

TrackYourGrade results observed during the earlier broad audit are excluded from this project and must not be used in Davoli reporting.

No credentials or tokens are recorded in this document.
