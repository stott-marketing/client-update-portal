"""Airocide branded and non-branded Search Console reporting."""
from urllib.parse import quote
from refresh_airocide_data import request_json, AIROCIDE

BRAND_PATTERN = r"(?i)(airocide|aerocide|airicide|aircide|airo[ -]cide)"


def refresh_visibility(access_token, current, previous):
    url = "https://www.googleapis.com/webmasters/v3/sites/" + quote(AIROCIDE["search_console_site_url"], safe="") + "/searchAnalytics/query"
    headers = {"Authorization": "Bearer " + access_token}
    result = {"source": "google_search_console", "brand_pattern": BRAND_PATTERN,
              "period": current, "comparison_period": previous, "segments": {}}
    for name, operator in [("branded", "includingRegex"), ("non_branded", "excludingRegex")]:
        filters = [{"filters": [{"dimension": "query", "operator": operator, "expression": BRAND_PATTERN}]}]
        def query(period, **extra):
            return request_json(url, method="POST", headers=headers, body={
                "startDate": period["start"], "endDate": period["end"],
                "dimensionFilterGroups": filters, **extra})
        def totals(period):
            rows = query(period).get("rows", [])
            if not rows:
                return {"clicks": 0, "impressions": 0, "ctr": None, "position": None}
            return {k: rows[0].get(k) for k in ("clicks", "impressions", "ctr", "position")}
        current_totals = totals(current)
        previous_totals = totals(previous)
        top = query(current, dimensions=["query"], rowLimit=5).get("rows", [])
        result["segments"][name] = {"current": current_totals, "previous": previous_totals,
            "queries": [{"query": (r.get("keys") or [""])[0], **{k: r.get(k) for k in ("clicks", "impressions", "ctr", "position")}} for r in top]}
    return result
