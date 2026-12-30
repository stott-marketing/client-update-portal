"""Read-only YouTube channel and video analytics for Airocide."""
import json
import os
import urllib.parse
import urllib.request


def refresh_youtube(start, end):
    raw = os.environ.get("AIROCIDE_YOUTUBE_TOKEN_JSON")
    if not raw:
        return None
    token = json.loads(raw)
    payload = urllib.parse.urlencode({
        "client_id": token["client_id"], "client_secret": token["client_secret"],
        "refresh_token": token["refresh_token"], "grant_type": "refresh_token",
    }).encode()
    with urllib.request.urlopen(urllib.request.Request("https://oauth2.googleapis.com/token", data=payload), timeout=40) as response:
        access = json.load(response)["access_token"]

    def get(base, params):
        req = urllib.request.Request(base + "?" + urllib.parse.urlencode(params),
                                     headers={"Authorization": "Bearer " + access})
        with urllib.request.urlopen(req, timeout=60) as response:
            return json.load(response)

    channels = get("https://www.googleapis.com/youtube/v3/channels", {"part": "snippet,statistics", "mine": "true"})
    channel = next((c for c in channels.get("items", [])
                    if c.get("snippet", {}).get("title", "").strip().casefold() == "airocide systems"), None)
    if not channel:
        raise RuntimeError("Airocide Systems channel not authorized")
    common = {"ids": "channel==MINE", "startDate": start, "endDate": end}
    analytics = "https://youtubeanalytics.googleapis.com/v2/reports"
    totals = get(analytics, {**common, "metrics": "views,estimatedMinutesWatched,subscribersGained,subscribersLost"})
    ranked = get(analytics, {**common, "metrics": "views,estimatedMinutesWatched",
                             "dimensions": "video", "sort": "-views", "maxResults": 3})
    def rows(report):
        keys = [h["name"] for h in report.get("columnHeaders", [])]
        return [dict(zip(keys, row)) for row in report.get("rows", [])]
    summary = rows(totals)
    videos = rows(ranked)
    titles = {}
    if videos:
        details = get("https://www.googleapis.com/youtube/v3/videos",
                      {"part": "snippet", "id": ",".join(v["video"] for v in videos)})
        titles = {v["id"]: v["snippet"]["title"] for v in details.get("items", [])}
    return {
        "status": "connected", "period": {"start": start, "end": end},
        "channel_id": channel["id"],
        "subscribers": None if channel.get("statistics", {}).get("hiddenSubscriberCount")
                       else channel.get("statistics", {}).get("subscriberCount"),
        "metrics": summary[0] if summary else {},
        "videos": [{"id": v["video"], "title": titles.get(v["video"], "Video"),
                    "views": v.get("views", 0)} for v in videos],
    }
