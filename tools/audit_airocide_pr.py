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
    return [dict(zip(ds,[x["value"] for x in row["dimensionValues"]]))|dict(zip(ms,[float(x["value"]) for x in row["metricValues"]])) for row in response.get("rows",[])]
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
def main():
    token=google_access_token(AIROCIDE["google_profile"])
    dims=["hostName","sessionSource","sessionMedium","sessionManualCampaignName"]
    metrics=["sessions","activeUsers","engagedSessions","engagementRate"]
    filters=string_filter("hostName",HOSTS)
    rows=run(token,dims,metrics,START,END,filters)
    result={"ga4_period":{"start":str(START),"end":str(END)},"campaign_candidates":[],"other_rows_count":0,"gsc":{}}
    matches=[]
    for row in rows:
        tag=row["sessionManualCampaignName"]
        src=row["sessionSource"]
        medium=row["sessionMedium"]
        tagged=tag not in ("","(not set)","(direct)","(organic)","(referral)")
        match=bool(MARKER.search(" ".join((tag,src,medium))))
        social_tag=tagged and bool(SOCIAL.search(src))
        if match or social_tag:
            safe={k:safe_tag(v) if isinstance(v,str) else v for k,v in row.items()}
            safe["candidate_type"]="release-related marker" if match else "other tagged social; unconfirmed"
            result["campaign_candidates"].append(safe)
            if match and tagged: matches.append(tag)
        else: result["other_rows_count"]+=1
    # Get event counts explicitly for candidate campaigns; form_submit is not a validated lead.
    if matches:
        filt={"andGroup":{"expressions":[filters,string_filter("sessionManualCampaignName",sorted(set(matches))),string_filter("eventName",["form_submit","form_start","file_download"])]}}
        try:
            result["candidate_events"]=[{k:safe_tag(v) if isinstance(v,str) else v for k,v in row.items()} for row in run(token,dims+["eventName"],["eventCount"],START,END,filt)]
        except urllib.error.HTTPError as exc: result["candidate_events_error"]="GA4 HTTP "+str(exc.code)
        # Path-only landing page, no query parameters saved.
        filt={"andGroup":{"expressions":[filters,string_filter("sessionManualCampaignName",sorted(set(matches)))]}}
        try:
            pages=run(token,["hostName","sessionManualCampaignName","landingPage"],["sessions"],START,END,filt)
            result["candidate_landing_pages"]=[{k:safe_tag(v) if isinstance(v,str) else v for k,v in row.items()} for row in pages if MARKER.search(row.get("landingPage","")) or row.get("landingPage") in ("/","/contact/")]
        except urllib.error.HTTPError as exc: result["candidate_landing_pages_error"]="GA4 HTTP "+str(exc.code)
    days=(GSC_END-START).days+1
    pre_end=START-timedelta(days=1); pre_start=pre_end-timedelta(days=days-1)
    for label,a,b in (("before",pre_start,pre_end),("after",START,GSC_END)):
        try:
            result["gsc"][label]={"start":str(a),"end":str(b),"brand":gsc(token,a,b,True),"all":gsc(token,a,b,False)}
        except urllib.error.HTTPError as exc: result["gsc"][label]={"error":"GSC HTTP "+str(exc.code)}
    # Output intentionally limited to aggregate marketing data. Do not print raw responses or query strings.
    print("PR_AUDIT_RESULT="+json.dumps(result,separators=(",",":")))
if __name__=="__main__":
    try: main()
    except urllib.error.HTTPError as exc:
        raise SystemExit("Google API HTTP "+str(exc.code)) from None
