"""Airocide branded and non-branded Search Console reporting."""
from urllib.parse import quote
import json
import urllib.request


def request_json(url, *, method="GET", headers=None, body=None):
    data = json.dumps(body).encode() if body is not None else None
    h = dict(headers or {})
    if data is not None:
        h["Content-Type"] = "application/json"
    with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=h, method=method), timeout=60) as r:
        return json.load(r)


BRAND_PATTERN = r"(?i)(airocide|aerocide|airicide|aircide|airo[ -]cide)"


def refresh_visibility(access_token, site_url, current, previous):
    url = "https://www.googleapis.com/webmasters/v3/sites/" + quote(site_url, safe="") + "/searchAnalytics/query"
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
        rows = query(current, dimensions=["query"], rowLimit=1000).get("rows", [])
        top = sorted((r for r in rows if any(c.isalpha() for c in (r.get("keys") or [""])[0])),
                     key=lambda r: (r.get("clicks", 0), r.get("impressions", 0)), reverse=True)[:3]
        result["segments"][name] = {"current": current_totals, "previous": previous_totals,
            "queries": [{"query": (r.get("keys") or [""])[0], **{k: r.get(k) for k in ("clicks", "impressions", "ctr", "position")}} for r in top]}
    return result
