"""Read-only Airocide Google Ads aggregate reporting."""
import json
import os
import urllib.error
import urllib.request

CUSTOMER_ID = "2325073221"
API = "https://googleads.googleapis.com/v26"


def refresh_google_ads(access_token, start, end):
    raw_config = os.environ.get("GOOGLE_ADS_CONFIG_JSON")
    if not raw_config:
        raise RuntimeError("Google Ads configuration is missing")
    config = json.loads(raw_config)
    headers = {
        "Authorization": "Bearer " + access_token,
        "developer-token": config["developer_token"],
        "Content-Type": "application/json",
    }

    def request(path, manager=None, body=None):
        h = dict(headers)
        if manager:
            h["login-customer-id"] = manager
        req = urllib.request.Request(
            API + path, headers=h,
            data=json.dumps(body).encode() if body is not None else None,
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as response:
                return json.load(response)
        except urllib.error.HTTPError as exc:
            raise RuntimeError(f"Google Ads HTTP {exc.code}") from None

    query = (
        "SELECT customer.currency_code, metrics.cost_micros, metrics.impressions, "
        "metrics.clicks, metrics.conversions FROM customer "
        f"WHERE segments.date BETWEEN '{start}' AND '{end}'"
    )
    path = f"/customers/{CUSTOMER_ID}/googleAds:searchStream"
    configured = config.get("login_customer_id") or config.get("manager_customer_id")
    managers = [None]
    if configured:
        managers.append(str(configured).replace("-", ""))
    batches = None
    tried = set()
    for manager in managers:
        tried.add(manager)
        try:
            batches = request(path, manager, {"query": query})
            break
        except RuntimeError as exc:
            if str(exc) != "Google Ads HTTP 403":
                raise
    if batches is None:
        accessible = request("/customers:listAccessibleCustomers")
        for resource in accessible.get("resourceNames", []):
            manager = resource.rsplit("/", 1)[-1]
            if manager in tried or manager == CUSTOMER_ID:
                continue
            tried.add(manager)
            try:
                batches = request(path, manager, {"query": query})
                break
            except RuntimeError as exc:
                if str(exc) != "Google Ads HTTP 403":
                    raise
    if batches is None:
        raise RuntimeError("Google Ads account access denied")
    if not isinstance(batches, list):
        raise RuntimeError("Unexpected Google Ads response")
    cost = impressions = clicks = 0
    conversions = 0.0
    currency = None
    for batch in batches:
        if batch.get("error"):
            raise RuntimeError("Google Ads returned an error")
        for row in batch.get("results", []):
            metrics = row.get("metrics", {})
            currency = row.get("customer", {}).get("currencyCode") or currency
            cost += int(metrics.get("costMicros", 0))
            impressions += int(metrics.get("impressions", 0))
            clicks += int(metrics.get("clicks", 0))
            conversions += float(metrics.get("conversions", 0))
    spend = cost / 1_000_000
    return {
        "status": "connected", "period": {"start": start, "end": end},
        "currency": currency, "metrics": {
            "spend": spend, "impressions": impressions, "clicks": clicks,
            "conversions": conversions,
            "cost_per_conversion": spend / conversions if conversions else None,
            "ctr": clicks / impressions if impressions else None,
        },
    }
