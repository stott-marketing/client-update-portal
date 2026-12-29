"""Read-only aggregate Airocide press release measurement; no credentials or raw responses persisted."""
from datetime import date, timedelta
import json, re, urllib.parse, urllib.error
from refresh_airocide_data import AIROCIDE, google_access_token, request_json

START=date(2026,12,10)
END=date.today()-timedelta(days=1)
GSC_END=date.today()-timedelta(days=3)
HOSTS=["www.airocide.com","airocide.com","shop.airocide.com"]
MARKER=re.compile(r"press|newswire|news.?release|acqui|(?:^|[^a-z])kes(?:[^a-z]|$)|2026[-_]?12[-_]?10|dec(?:ember)?[-_ ]?10|pr[._ -]release|pr[._ -]report|streetinsider|newsfilter|newsnet|alpha.?maven|thepilotnews|marketminute",re.I)
SOCIAL=re.compile(r"linkedin|facebook|instagram|twitter|tiktok|youtube|(^|[. ])x\.com",re.I)
SAFE=re.compile(r"^[A-Za-z0-9 ._:/()&+-]{1,100}$")
def safe_tag(value):
    if not SAFE.fullmatch(value or "") or "://" in value or "@" in value or re.search(r"[A-Za-z0-9]{25,}",value): return "[redacted]"
    return value
def pack(response):
    ds=[x["name"] for x in response.get("dimensionHeaders",[])]
    ms=[x["name"] for x in response.get("metricHeaders",[])]
    return [dict(zip(ds,[x["value"] for x in row.get("dimensionValues",[])]))|dict(zip(ms,[float(x["value"]) for x in row["metricValues"]])) for row in response.get("rows",[])]
def string_filter(field,values):
    return {"filter":{"fieldName":field,"inListFilter":{"values":values,"caseSensitive":False}}}
def run(token,dimensions,metrics,start,end,filters=None):
    body={"dateRanges":[{"startDate":str(start),"endDate":str(end)}],"dimensions":[{"name":x} for x in dimensions],"metrics":[{"name":x} for x in metrics],"limit":10000}
    if filters: body["dimensionFilter"]=filters
    response=request_json(f"https://analyticsdata.googleapis.com/v1beta/properties/{AIROCIDE['ga4_property_id']}:runReport",method="POST",headers={"Authorization":f"Bearer {token}"},body=body)
    if response.get("rowCount",0)>10000: raise RuntimeError("GA4 result truncated")
    return pack(response)
def gsc(token,start,end,branded):
    body={"startDate":str(start),"endDate":str(end),"dataState":"final","rowLimit":1}
    if branded: body["dimensionFilterGroups"]=[{"filters":[{"dimension":"query","operator":"includingRegex","expression":"(?i)(airocide|aerocide|airicide|aircide|sterilumen|fighter[ -]?flex)"}]}]
    url="https://www.googleapis.com/webmasters/v3/sites/"+urllib.parse.quote(AIROCIDE["search_console_site_url"],safe="")+"/searchAnalytics/query"
    rows=request_json(url,method="POST",headers={"Authorization":f"Bearer {token}"},body=body).get("rows",[])
    return {k:rows[0][k] for k in ("clicks","impressions","ctr","position")} if rows else {"clicks":0,"impressions":0,"ctr":None,"position":None}
def and_filter(*rules): return {"andGroup":{"expressions":list(rules)}}
def or_filter(*rules): return {"orGroup":{"expressions":list(rules)}}
def print_rows(label,rows):
    for row in rows:
        print("PR_ROW|"+label+"|"+"|".join(f"{k}={safe_tag(v) if isinstance(v,str) else v}" for k,v in row.items()))
    if not rows: print("PR_EMPTY|"+label)
def main():
    token=google_access_token(AIROCIDE["google_profile"])
    tagged=string_filter("sessionManualCampaignName",["kes_acquisition"])
    referral=and_filter(string_filter("sessionSource",["accessnewswire.com"]),string_filter("sessionMedium",["referral"]))
    combined=or_filter(tagged,referral)
    www=string_filter("hostName",["www.airocide.com"])
    shop=string_filter("hostName",["shop.airocide.com"])
    metrics=["sessions","activeUsers","engagedSessions","engagementRate"]
    print(f"PR_PERIOD|{START}|{END}")
    for label,filters in (("commercial_tagged",and_filter(www,tagged)),("commercial_referral",and_filter(www,referral,{"notExpression":tagged})),("commercial_combined",and_filter(www,combined)),("residential_combined",and_filter(shop,combined))):
        print_rows(label,run(token,[],metrics,START,END,filters))
        event_filters=and_filter(filters,string_filter("eventName",["form_submit","form_start","file_download"]))
        print_rows(label+"_events",run(token,["eventName"],["eventCount"],START,END,event_filters))
    print_rows("commercial_sources",run(token,["sessionSource","sessionMedium","sessionManualCampaignName"],metrics,START,END,and_filter(www,combined)))
    try: print_rows("commercial_tagged_content",run(token,["sessionManualSource","sessionManualMedium","sessionManualAdContent"],metrics,START,END,and_filter(www,tagged)))
    except urllib.error.HTTPError as exc: print("PR_UNAVAILABLE|commercial_tagged_content|"+str(exc.code))
    print_rows("commercial_tagged_landings",run(token,["landingPage"],["sessions"],START,END,and_filter(www,tagged)))
    page=string_filter("pagePath",["/airocide-acquires-kes-technologies-replacement-lamp-business","/airocide-acquires-kes-technologies-replacement-lamp-business/"])
    try: print_rows("release_page",run(token,[],["screenPageViews","activeUsers"],START,END,and_filter(www,page)))
    except urllib.error.HTTPError as exc: print("PR_UNAVAILABLE|release_page|"+str(exc.code))
    days=(GSC_END-START).days+1
    pre_end=START-timedelta(days=1); pre_start=pre_end-timedelta(days=days-1)
    for label,a,b in (("before",pre_start,pre_end),("after",START,GSC_END)):
        print_rows("gsc_"+label,[{"start":str(a),"end":str(b),"type":typ}|gsc(token,a,b,typ=="brand") for typ in ("brand","all")])
if __name__=="__main__":
    try: main()
    except urllib.error.HTTPError as exc: raise SystemExit("Google API HTTP "+str(exc.code)) from None
