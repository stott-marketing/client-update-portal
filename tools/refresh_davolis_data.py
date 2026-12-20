"""Read-only aggregate refresh for Davoli's House of Cards."""
from __future__ import annotations
import json, urllib.parse, urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "davolis"
CONFIG = Path.home() / ".config" / "stott-marketing"
CLIENT = json.loads((DATA / "client.json").read_text())

def request(url, *, token=None, body=None, headers=None):
    h = {"Accept": "application/json", "User-Agent": "StottMarketing-Davolis-Report/1.0"}
    h.update(headers or {})
    if token: h["Authorization"] = f"Bearer {token}"
    raw = None
    if body is not None:
        raw = json.dumps(body).encode(); h["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=raw, headers=h, method="POST" if body is not None else "GET")
    with urllib.request.urlopen(req, timeout=60) as res: return json.loads(res.read())

def token(profile="stott-primary"):
    client_path = Path("/tmp/google_oauth_client.json") if Path("/tmp/google_oauth_client.json").exists() else CONFIG / "ga4-oauth-client.json"
    client = json.loads(client_path.read_text())
    client = client.get("installed") or client.get("web") or client
    token_path = Path("/tmp/google_token.json") if Path("/tmp/google_token.json").exists() else CONFIG / "google-data" / "tokens" / f"{profile}.json"
    saved = json.loads(token_path.read_text())
    body = urllib.parse.urlencode({"client_id": client["client_id"], "client_secret": client["client_secret"], "refresh_token": saved["refresh_token"], "grant_type": "refresh_token"}).encode()
    req = urllib.request.Request("https://oauth2.googleapis.com/token", data=body, headers={"Content-Type": "application/x-www-form-urlencoded"}, method="POST")
    with urllib.request.urlopen(req, timeout=30) as res: return json.loads(res.read())["access_token"]

def period(end, days): return {"start": (end - timedelta(days=days - 1)).isoformat(), "end": end.isoformat()}
def ga4(at, p, dimensions=None, metrics=None, limit=100):
    body = {"dateRanges": [{"startDate": p["start"], "endDate": p["end"]}], "metrics": [{"name": x} for x in metrics or []], "limit": limit}
    if dimensions: body["dimensions"] = [{"name": x} for x in dimensions]
    return request(f"https://analyticsdata.googleapis.com/v1beta/properties/{CLIENT['ga4_property_id']}:runReport", token=at, body=body)
def metric_row(raw, keys): return dict(zip(keys, [x.get("value") for x in (raw.get("rows") or [{}])[0].get("metricValues", [])]))
def refresh_ga4(at, p, prev):
    keys = ["active_users", "new_users", "sessions", "engaged_sessions", "engagement_rate", "average_engagement_time", "key_events"]
    names = ["activeUsers", "newUsers", "sessions", "engagedSessions", "engagementRate", "averageSessionDuration", "keyEvents"]
    return {"source": "GA4 Data API", "property_id": CLIENT["ga4_property_id"], "period": p, "previous_period": prev, "metrics": metric_row(ga4(at, p, metrics=names), keys), "previous_metrics": metric_row(ga4(at, prev, metrics=names), keys), "channels": ga4(at, p, ["sessionDefaultChannelGroup"], ["sessions", "activeUsers", "keyEvents"], 25), "landing_pages": ga4(at, p, ["landingPagePlusQueryString"], ["sessions", "activeUsers", "keyEvents"], 25), "retrieved_at": datetime.now(timezone.utc).isoformat()}
def refresh_ads(at, p, prev):
    cfg_path = Path("/tmp/google_ads_config.json") if Path("/tmp/google_ads_config.json").exists() else CONFIG / "google-data" / "google-ads.json"
    cfg = json.loads(cfg_path.read_text()); cid = CLIENT["google_ads_customer_id"]
    headers = {"developer-token": cfg["developer_token"], "login-customer-id": CLIENT["google_ads_manager_customer_id"]}
    def run(q): return request(f"https://googleads.googleapis.com/v26/customers/{cid}/googleAds:searchStream", token=at, body={"query": q}, headers=headers)
    def rows(raw): return [r for batch in raw for r in batch.get("results", [])]
    def summary(items):
        total = {"cost": 0, "impressions": 0, "clicks": 0, "conversions": 0, "conversion_value": 0}; customer = {}
        for r in items:
            m = r.get("metrics", {}); customer = r.get("customer", customer); total["cost"] += float(m.get("costMicros", 0)) / 1e6; total["impressions"] += float(m.get("impressions", 0)); total["clicks"] += float(m.get("clicks", 0)); total["conversions"] += float(m.get("conversions", 0)); total["conversion_value"] += float(m.get("conversionsValue", 0))
        total["ctr"] = total["clicks"] / total["impressions"] if total["impressions"] else None; total["avg_cpc"] = total["cost"] / total["clicks"] if total["clicks"] else None; total["cost_per_conversion"] = total["cost"] / total["conversions"] if total["conversions"] else None
        return {"customer": customer, "metrics": total}
    query = "SELECT customer.id, customer.descriptive_name, customer.currency_code, customer.time_zone, metrics.cost_micros, metrics.impressions, metrics.clicks, metrics.conversions, metrics.conversions_value FROM customer WHERE segments.date BETWEEN '%s' AND '%s'"
    campaign_query = "SELECT campaign.name, campaign.status, campaign.advertising_channel_type, metrics.cost_micros, metrics.impressions, metrics.clicks, metrics.conversions, metrics.conversions_value FROM campaign WHERE segments.date BETWEEN '%s' AND '%s' ORDER BY metrics.cost_micros DESC LIMIT 50"
    campaigns = [{"name": r.get("campaign", {}).get("name"), "status": r.get("campaign", {}).get("status"), "type": r.get("campaign", {}).get("advertisingChannelType"), "metrics": r.get("metrics", {})} for r in rows(run(campaign_query % (p["start"], p["end"]))) ]
    def optional(label, q):
        try: return {"status":"ok","rows":rows(run(q))}
        except Exception as exc: return {"status":"unavailable","error":type(exc).__name__,"message":str(exc)[:180],"rows":[]}
    current_range=f"segments.date BETWEEN '{p['start']}' AND '{p['end']}'"
    detail={
      "campaign_delivery": optional("campaign_delivery", "SELECT campaign.id, campaign.name, campaign.status, campaign.advertising_channel_type, metrics.cost_micros, metrics.impressions, metrics.clicks, metrics.conversions FROM campaign WHERE "+current_range),
      "budgets": optional("budgets", "SELECT campaign_budget.id, campaign_budget.name, campaign_budget.amount_micros, campaign_budget.status, campaign_budget.total_amount_micros FROM campaign_budget"),
      "conversion_actions": optional("conversion_actions", "SELECT conversion_action.id, conversion_action.name, conversion_action.type, conversion_action.category, conversion_action.status, conversion_action.counting_type FROM conversion_action"),
      "search_terms": optional("search_terms", "SELECT search_term_view.search_term, campaign.name, ad_group.name, metrics.impressions, metrics.clicks, metrics.cost_micros, metrics.conversions FROM search_term_view WHERE "+current_range+" ORDER BY metrics.impressions DESC LIMIT 500"),
      "geography": optional("geography", "SELECT geographic_view.country_criterion_id, campaign.name, metrics.impressions, metrics.clicks, metrics.cost_micros, metrics.conversions FROM geographic_view WHERE "+current_range),
      "devices": optional("devices", "SELECT campaign.name, segments.device, metrics.impressions, metrics.clicks, metrics.cost_micros, metrics.conversions FROM campaign WHERE "+current_range),
      "assets": optional("assets", "SELECT ad_group_ad.ad.id, ad_group_ad.ad.type, ad_group_ad.status, campaign.name, ad_group.name FROM ad_group_ad WHERE campaign.status != 'REMOVED' LIMIT 500")
    }
    return {"source": "Google Ads API v26", "customer_id": cid, "manager_customer_id": CLIENT["google_ads_manager_customer_id"], "period": p, "previous_period": prev, "current": summary(rows(run(query % (p["start"], p["end"])))), "previous": summary(rows(run(query % (prev["start"], prev["end"])))), "campaigns": campaigns, "validation_queries": detail, "retrieved_at": datetime.now(timezone.utc).isoformat()}
def refresh_gsc(at, p):
    site = urllib.parse.quote("sc-domain:davolishouseofcards.com", safe=""); base = f"https://www.googleapis.com/webmasters/v3/sites/{site}/searchAnalytics/query"; common = {"startDate": p["start"], "endDate": p["end"], "rowLimit": 25000}
    return {"source": "Google Search Console API", "site": "sc-domain:davolishouseofcards.com", "period": p, "summary": request(base, token=at, body={**common, "rowLimit": 1}), "queries": request(base, token=at, body={**common, "dimensions": ["query"]}), "pages": request(base, token=at, body={**common, "dimensions": ["page"], "rowLimit": 100}), "retrieved_at": datetime.now(timezone.utc).isoformat()}
def months(year):
    out=[]
    for month in range(1,13):
        start=date(year,month,1); end=date(year+1,1,1)-timedelta(days=1) if month==12 else date(year,month+1,1)-timedelta(days=1)
        if end < date.today(): out.append({"label":start.strftime("%Y-%m"),"start":start.isoformat(),"end":min(end,date.today()-timedelta(days=1)).isoformat()})
    return out
def refresh_history(at):
    result={}
    for year in (2025,2026):
        rows=[]
        for p in months(year):
            ga=ga4(at,p,metrics=["activeUsers","sessions","keyEvents","engagementRate"]); ads_data=refresh_ads(at,p,p); sc=refresh_gsc(at,p)
            sm=(sc.get("summary",{}).get("rows") or [{}])[0]; rows.append({"label":p["label"],"period":p,"ga4":metric_row(ga,["active_users","sessions","key_events","engagement_rate"]),"google_ads":ads_data["current"]["metrics"],"search_console":{"clicks":sm.get("clicks"),"impressions":sm.get("impressions"),"ctr":sm.get("ctr"),"position":sm.get("position")}})
        result[str(year)]=rows
    return result
def main():
    end = date.today() - timedelta(days=1); p = period(end, 30); prev = period(end - timedelta(days=30), 30); at = token(CLIENT["google_profile"])
    outputs = {"ga4": refresh_ga4(at, p, prev), "google_ads": refresh_ads(at, p, prev), "search_console": refresh_gsc(at, p), "historical_monthly": refresh_history(at)}; DATA.mkdir(parents=True, exist_ok=True)
    for name, value in outputs.items(): (DATA / f"{name}.json").write_text(json.dumps(value, indent=2) + "\n")
    summary = {"client_slug": "davolis", "status": "ok", "period": p, "previous_period": prev, "refreshed": {k: "ok" for k in outputs}, "retrieved_at": datetime.now(timezone.utc).isoformat()}; (DATA / "refresh_summary.json").write_text(json.dumps(summary, indent=2) + "\n"); print(json.dumps(summary))
if __name__ == "__main__": main()
