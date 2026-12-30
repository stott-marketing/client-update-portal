from __future__ import annotations

import html
import json
import base64
from datetime import datetime
from pathlib import Path

from public_update_renderer import add_posted_update_js, public_update_css, public_update_js_helpers


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "airocide"
OUT = ROOT / "firebase-static" / "public" / "airocide-systems"


def load(name: str) -> dict:
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def money(value: float | int | str, digits: int = 0) -> str:
    return f"${float(value or 0):,.{digits}f}"


def number(value: float | int | str, digits: int = 0) -> str:
    return f"{float(value or 0):,.{digits}f}"


def pct(value: float | int | str, digits: int = 1) -> str:
    return f"{float(value or 0) * 100:.{digits}f}%"


def pct_change(start: float, end: float) -> str:
    if not start:
        return "New baseline"
    change = ((end - start) / start) * 100
    sign = "+" if change >= 0 else ""
    return f"{sign}{change:.1f}%"


def safe(value: object) -> str:
    return html.escape(str(value), quote=True)


def asset_data_uri(path: Path, mime_type: str) -> str:
    return f"data:{mime_type};base64,{base64.b64encode(path.read_bytes()).decode('ascii')}"


def search_summary(sc: dict) -> dict:
    return ((sc.get("summary") or {}).get("rows") or [{}])[0]


def search_rows(sc: dict, key: str) -> list[dict]:
    return (sc.get(key) or {}).get("rows") or []


def row_key(row: dict) -> str:
    return ((row.get("keys") or [""])[0] or "")


def period_label(period: dict) -> str:
    start = period.get("start") or ""
    end = period.get("end") or ""
    try:
        start_date = datetime.strptime(start, "%Y-%m-%d")
        end_date = datetime.strptime(end, "%Y-%m-%d")
    except ValueError:
        return f"{start} to {end}".strip(" to")
    return f"{start_date.strftime('%b')} {start_date.day} - {end_date.strftime('%b')} {end_date.day}, {end_date.year}"


def trend_value(rows: list[dict], prefix: str) -> float:
    for row in rows:
        if str(row.get("date") or "").startswith(prefix):
            return float(row.get("value") or 0)
    return 0


def metric_values(row: dict) -> list[str]:
    return [item.get("value", "0") for item in row.get("metricValues", [])]


def channel_rows(channels: dict) -> list[dict[str, str]]:
    rows = []
    for row in channels.get("rows") or []:
        values = metric_values(row)
        rows.append(
            {
                "channel": ((row.get("dimensionValues") or [{}])[0].get("value") or "Unknown"),
                "sessions": values[0] if len(values) > 0 else "0",
                "active_users": values[1] if len(values) > 1 else "0",
                "key_events": values[2] if len(values) > 2 else "0",
                "revenue": values[3] if len(values) > 3 else "0",
                "purchases": values[4] if len(values) > 4 else "0",
            }
        )
    return rows


def host_total(hostname_data: dict, host: str) -> dict[str, str]:
    keys = ["sessions", "active_users", "key_events", "revenue", "purchases", "purchasers"]
    for row in ((hostname_data.get("hostname_totals") or {}).get("rows") or []):
        if ((row.get("dimensionValues") or [{}])[0].get("value") or "") == host:
            return dict(zip(keys, metric_values(row)))
    return {key: "0" for key in keys}


def host_event(hostname_data: dict, host: str, event_name: str) -> dict[str, str]:
    keys = ["event_count", "total_users", "revenue"]
    for row in ((hostname_data.get("hostname_events") or {}).get("rows") or []):
        dims = row.get("dimensionValues") or []
        if len(dims) >= 2 and dims[0].get("value") == host and dims[1].get("value") == event_name:
            return dict(zip(keys, metric_values(row)))
    return {key: "0" for key in keys}


def host_page(hostname_data: dict, host: str, page_path: str) -> dict[str, str]:
    keys = ["views", "active_users", "key_events", "revenue"]
    for row in ((hostname_data.get("hostname_pages") or {}).get("rows") or []):
        dims = row.get("dimensionValues") or []
        if len(dims) >= 2 and dims[0].get("value") == host and dims[1].get("value") == page_path:
            return dict(zip(keys, metric_values(row)))
    return {key: "0" for key in keys}


CONTENT_CATEGORIES = [
    {
        "category": "Education & Institutional Air Safety",
        "summary": "Content supports school, university, and institutional air-safety search intent with proof-based case study material.",
        "primary": (
            "Far-UVC Cuts Classroom Infection Risk 91% | Roger Williams University",
            "https://www.airocide.com/roger-williams-university-visium-far-uvc-case-study/",
        ),
        "supporting": [
            (
                "UV-C HVAC Disinfection in Schools | Jefferson County",
                "https://www.airocide.com/fighter-flex-school-case-study-jefferson-county/",
            )
        ],
    },
    {
        "category": "Commercial Facilities & HVAC",
        "summary": "Content expands Airocide Systems into commercial facility, HVAC maintenance, hotel, and building operations search paths.",
        "primary": (
            "Benefits of HVAC UV Coil Cleaning for Commercial Facilities",
            "https://www.airocide.com/benefits-of-hvac-uv-coil-cleaning-for-commercial-facilities/",
        ),
        "supporting": [
            (
                "Fighter Flex UVC Hotel Case Study",
                "https://www.airocide.com/fighter-flex-uvc-hotel-case-study-airocide-systems/",
            )
        ],
    },
    {
        "category": "Food Safety & Shelf-Life Protection",
        "summary": "Content builds relevance around spoilage reduction, ethylene control, mold prevention, and food-storage applications.",
        "primary": (
            "Del Monte Case Study: 99.8% Ethylene Reduction",
            "https://www.airocide.com/del-monte-case-study-99-8-percent-ethylene-reduction/",
        ),
        "supporting": [
            (
                "Ebrocork Mold & TCA Prevention",
                "https://www.airocide.com/case-study-ebrocork/",
            ),
            (
                "Banana Shelf Life Extended 118%",
                "https://www.airocide.com/banana-shelf-life-extended-118-percent-dod-validated-case-study/",
            ),
            (
                "87% Mold Reduction in Cheese Maturation",
                "https://www.airocide.com/sirimon-cheese-case-study-maturation-room-spoilage/",
            ),
        ],
    },
    {
        "category": "Healthcare & Pharmacy Compliance",
        "summary": "Content supports healthcare, pharmacy, and USP 797-related research paths with a focused compliance case study.",
        "primary": (
            "Airocide Mobile Pharmacy Case Study | USP 797 Compliance",
            "https://www.airocide.com/airocide-mobile-pharmacy-case-study-usp-797-compliance/",
        ),
        "supporting": [],
    },
    {
        "category": "Floral & Perishable Inventory Protection",
        "summary": "Content connects Airocide Systems to floral cooler protection, perishable inventory, and business-loss prevention.",
        "primary": (
            "Mold & Bacteria Reduction in Floral Coolers",
            "https://www.airocide.com/high-efficiency-air-purifier-eliminating-mold-bacteria-floral-coolers/",
        ),
        "supporting": [
            (
                "Flower Shop Air Purification",
                "https://www.airocide.com/flower-shop-air-purification-airocide-systems-case-study/",
            )
        ],
    },
]


def content_category_cards() -> str:
    cards = []
    for item in CONTENT_CATEGORIES:
        supporting = "".join(
            f'<li><span>Supporting Content Case Study</span><a href="{safe(url)}" target="_blank" rel="noopener">{safe(label)}</a></li>'
            for label, url in item["supporting"]
        )
        supporting_html = f"<ul>{supporting}</ul>" if supporting else ""
        cards.append(
            f"""
            <article class="content-card">
              <h3>{safe(item["category"])}</h3>
              <div class="content-links">
                <span>Primary SEO Page</span>
                <a href="{safe(item["primary"][1])}" target="_blank" rel="noopener">{safe(item["primary"][0])}</a>
                {supporting_html}
              </div>
            </article>"""
        )
    return "\n".join(cards)


def load_list(name: str) -> list[dict]:
    path = DATA / name
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def milestone_cards(milestones: list[dict]) -> str:
    cards = []
    sorted_milestones = sorted(milestones, key=lambda item: item.get("date") or "", reverse=True)
    for item in sorted_milestones:
        results = "".join(
            f"""
                <div class="milestone-result">
                  <span>{safe(result.get("label") or "")}</span>
                  <strong>{safe(result.get("value") or "")}</strong>
                </div>"""
            for result in item.get("results") or []
        )
        accomplishments = "".join(
            f"<li>{safe(text)}</li>"
            for text in item.get("accomplishments") or []
        )
        cards.append(
            f"""
            <article class="milestone-card">
              <div class="milestone-date">{safe(item.get("month") or "")}</div>
              <div class="milestone-body">
                <div class="milestone-heading">
                  <div>
                    <h3>{safe(item.get("title") or "")}</h3>
                    <p>{safe(item.get("category") or "")}</p>
                  </div>
                  <span>{safe(item.get("status") or "")}</span>
                </div>
                <p class="summary">{safe(item.get("summary") or "")}</p>
                <div class="milestone-results">
                  {results}
                </div>
                <details>
                  <summary>Key accomplishments</summary>
                  <ul>{accomplishments}</ul>
                </details>
              </div>
            </article>"""
        )
    return "\n".join(cards)


def public_updates_script(client_slug: str) -> str:
    return f"""
    <script type="module">
      import {{ initializeApp }} from "https://www.gstatic.com/firebasejs/12.6.0/firebase-app.js";
      import {{
        collection,
        getDocs,
        getFirestore,
        orderBy,
        query
      }} from "https://www.gstatic.com/firebasejs/12.6.0/firebase-firestore.js";

      const firebaseConfig = {{
        apiKey: "AIzaSyDRpeu3P6qrbHQ69PsPjOdUZw0slbxTbsA",
        authDomain: "clients.stott.marketing",
        projectId: "stott-mktg-client-update-data",
        storageBucket: "stott-mktg-client-update-data.firebasestorage.app",
        messagingSenderId: "446049206946",
        appId: "1:446049206946:web:bab80b19302e5d03a58dfb",
        measurementId: "G-PFDY1X5S54"
      }};

      const app = initializeApp(firebaseConfig);
      const db = getFirestore(app);

      function showSection() {{
        document.querySelector("#posted-updates-section").hidden = false;
      }}

{public_update_js_helpers()}
{add_posted_update_js(show_section_call='showSection();')}

      function addMeetingTakeaway(text, completed) {{
        const list = document.querySelector("#dynamic-takeaways");
        const item = document.createElement("li");
        const box = document.createElement("span");
        box.className = "box";
        box.setAttribute("aria-hidden", "true");
        const label = document.createElement("span");
        label.textContent = text || "";
        if (completed) label.style.textDecoration = "line-through";
        item.append(box, label);
        list.append(item);
        showSection();
      }}

      async function loadPostedUpdates() {{
        try {{
          const snapshot = await getDocs(query(
            collection(db, "clientPublicUpdates", "{client_slug}", "items"),
            orderBy("posted_at", "asc")
          ));
          snapshot.forEach((documentSnapshot) => {{
            const entry = documentSnapshot.data();
            if (!entry.text) return;
            if (entry.entry_type === "meeting_takeaway") {{
              addMeetingTakeaway(entry.text, Boolean(entry.completed));
            }} else {{
              addPostedUpdate(entry.text);
            }}
          }});
        }} catch (error) {{
          console.error("Unable to load posted updates", error);
        }}
      }}

      loadPostedUpdates();
    </script>
"""


def press_release_html(data: dict) -> str:
    commercial = data["commercial_combined"]
    tagged = data["commercial_tagged"]
    referral = data["commercial_referral"]
    before, after = data["gsc"]["before"], data["gsc"]["after"]
    all_before, all_after = data["gsc"]["all_before"], data["gsc"]["all_after"]
    rows = []
    for item in data["sources"]:
        label = {"facebook": "Facebook", "linkedin": "LinkedIn", "accessnewswire": "ACCESS Newswire", "accessnewswire.com": "ACCESS Newswire"}.get(item["sessionSource"], item["sessionSource"])
        method = "UTM-tagged campaign" if item["sessionManualCampaignName"] == data["campaign"] else "Untagged referral"
        rows.append(f"<tr><td>{safe(label)}</td><td>{safe(method)}</td><td>{number(item['sessions'])}</td><td>{number(item['engagedSessions'])}</td></tr>")
    source_rows = "\n".join(rows)
    total_landings = sum(item["sessions"] for item in data["landings"] if "airocide-acquires-kes-technologies-replacement-lamp-business" in item["landingPage"])
    gsc_rows = "\n".join(f"<tr><td>{label}</td><td>{number(a)}</td><td>{number(b)}</td><td>{pct_change(a,b)}</td></tr>" for label,a,b in [
        ("Brand-related search clicks",before["clicks"],after["clicks"]),
        ("Brand-related search impressions",before["impressions"],after["impressions"]),
        ("All organic search clicks",all_before["clicks"],all_after["clicks"]),
        ("All organic search impressions",all_before["impressions"],all_after["impressions"]),
    ])
    return f"""        <section class="card" id="press-release-performance">
          <h2>Press Release &amp; Media Performance</h2>
          <p class="summary"><strong>KES Technologies acquisition announcement | December 10, 2026</strong></p>
          <h3>Verified media placements (original &amp; syndicated examples)</h3>
          <ul class="progress-list">
            <li><a href="https://www.accessnewswire.com/newsroom/en/consumer-and-retail-products/airocide-systems-completes-strategic-acquisition-of-kes-technologies-a-1551205" target="_blank" rel="noopener">Original ACCESS Newswire release</a></li>
            <li><a href="https://www.streetinsider.com/ACCESS%2BNewswire/Airocide%2BSystems%2BCompletes%2BStrategic%2BAcquisition%2Bof%2BKES%2BTechnologies%27%2BAirocide%2BReplacement%2BLamp%2Band%2BCartridge%2BBusiness/27461282.html" target="_blank" rel="noopener">StreetInsider</a></li>
            <li><a href="https://losangeles.newsnetmedia.com/story/632832/airocide-systems-completes-strategic-acquisition-of-kes-technologies-airocide-replacement-lamp-and-cartridge-business/" target="_blank" rel="noopener">NEWSnet Los Angeles</a></li>
            <li><a href="https://newsfilter.io/articles/airocide-systems-completes-strategic-acquisition-of-kes-technologies-airocide-6b543c4972895b039f92977e021b70ee" target="_blank" rel="noopener">Newsfilter</a></li>
          </ul>
          <p class="source-note">Total media pickups, readership, reach and publisher clicks: ACCESS Newswire analytics not available.</p>
          <h3>Website performance</h3>
          <p class="source-note">GA4 snapshot | {safe(period_label(data["period"]))} | www.airocide.com | Tagged campaign + unconfirmed Newswire referrals. Residential: {number(data["residential"]["sessions"])} separate referral session.</p>
          <div class="grid-3">
            <article class="panel growth">
              <h3>Traffic &amp; engagement</h3>
              <div class="stat-list">
                <div class="stat"><span>Sessions</span><strong>{number(commercial["sessions"])}</strong></div>
                <div class="stat"><span>Active users</span><strong>{number(commercial["activeUsers"])}</strong></div>
                <div class="stat"><span>Engaged sessions</span><strong>{number(commercial["engagedSessions"])}</strong></div>
                <div class="stat"><span>Engagement rate</span><strong>{pct(commercial["engagementRate"])}</strong></div>
              </div>
            </article>
            <article class="panel seo">
              <h3>Attribution &amp; conversions</h3>
              <div class="stat-list">
                <div class="stat"><span>UTM-tagged sessions</span><strong>{number(tagged["sessions"])}</strong></div>
                <div class="stat"><span>Additional Newswire referral sessions</span><strong>{number(referral["sessions"])}</strong></div>
                <div class="stat"><span>Tracked form submissions</span><strong>{number(data["commercial_events"]["form_submit"])}</strong></div>
                <div class="stat"><span>Tracked form starts</span><strong>{number(data["commercial_events"]["form_start"])}</strong></div>
                <div class="stat"><span>Tracked file downloads</span><strong>{number(data["commercial_events"]["file_download"])}</strong></div>
              </div>
            </article>
            <article class="panel foundation">
              <h3>Announcement page activity</h3>
              <div class="stat-list">
                <div class="stat"><span>Page views (all sources)</span><strong>{number(data["page"]["screenPageViews"])}</strong></div>
                <div class="stat"><span>Active users (all sources)</span><strong>{number(data["page"]["activeUsers"])}</strong></div>
                <div class="stat"><span>Tagged sessions landing on announcement</span><strong>{number(total_landings)}</strong></div>
              </div>
              <p><a href="https://www.airocide.com/airocide-acquires-kes-technologies-replacement-lamp-business/" target="_blank" rel="noopener">View announcement on Airocide.com</a></p>
            </article>
          </div>
          <div class="table-wrap">
            <table>
              <thead><tr><th>Source</th><th>Attribution</th><th>Sessions</th><th>Engaged sessions</th></tr></thead>
              <tbody>{source_rows}</tbody>
            </table>
          </div>
          <h3>Brand-related search activity</h3>
          <p class="source-note">Google Search Console | {safe(period_label(before))} vs. {safe(period_label(after))} | Directional comparison, not release attribution.</p>
          <div class="table-wrap"><table>
            <thead><tr><th>Search metric</th><th>Before release</th><th>After release</th><th>Change</th></tr></thead>
            <tbody>{gsc_rows}</tbody>
          </table></div>
        </section>"""

def google_ads_card(ads: dict) -> str:
    if not ads.get("metrics"):
        return """<section class="card" id="google-ads-performance">
          <h2>Google Ads Performance</h2>
          <p class="source-note">Google Ads reporting unavailable.</p>
        </section>"""
    m = ads["metrics"]
    currency = ads.get("currency") or "USD"
    def amount(value):
        if value is None:
            return "—"
        return money(value, 2) if currency == "USD" else f"{safe(currency)} {float(value):,.2f}"
    period = ads.get("period") or {}
    status = " | Last successful refresh" if ads.get("status") == "stale" else ""
    ctr = pct(m["ctr"]) if m.get("ctr") is not None else "—"
    return f"""<section class="card" id="google-ads-performance">
          <h2>Google Ads Performance</h2>
          <p class="source-note">Google Ads | {safe(period.get("start", ""))} to {safe(period.get("end", ""))}{status}</p>
          <div class="grid-3">
            <article class="panel foundation"><h3>Spend &amp; clicks</h3><div class="stat-list">
              <div class="stat"><span>Spend</span><strong>{amount(m.get("spend"))}</strong></div>
              <div class="stat"><span>Clicks</span><strong>{number(m.get("clicks"))}</strong></div>
            </div></article>
            <article class="panel seo"><h3>Conversions</h3><div class="stat-list">
              <div class="stat"><span>Reported conversions</span><strong>{number(m.get("conversions"), 1)}</strong></div>
              <div class="stat"><span>Cost per conversion</span><strong>{amount(m.get("cost_per_conversion"))}</strong></div>
            </div></article>
            <article class="panel growth"><h3>Ad visibility</h3><div class="stat-list">
              <div class="stat"><span>Impressions</span><strong>{number(m.get("impressions"))}</strong></div>
              <div class="stat"><span>Click-through rate</span><strong>{ctr}</strong></div>
            </div></article>
          </div>
        </section>"""


def youtube_card(data: dict) -> str:
    link = '<a href="https://www.youtube.com/@AirocideSystems" target="_blank" rel="noopener">View YouTube channel</a>'
    if not data.get("metrics"):
        return f"""<section class="card" id="youtube-performance">
          <h2>YouTube Performance</h2>
          <div class="grid-2">
            <article class="panel foundation"><h3>Channel analytics</h3><p>Awaiting read-only authorization.</p></article>
            <article class="panel growth"><h3>Videos</h3><p>{link}</p></article>
          </div>
        </section>"""
    m = data["metrics"]
    period = data.get("period") or {}
    status = " | Last successful refresh" if data.get("status") == "stale" else ""
    subs = data.get("subscribers")
    sub_text = number(subs) if subs is not None else "—"
    videos = "".join(
        f'<div class="stat"><a href="https://www.youtube.com/watch?v={safe(v["id"])}" target="_blank" rel="noopener">{safe(v["title"])}</a><strong>{number(v["views"])}</strong></div>'
        for v in data.get("videos", [])
    ) or "<p>No video views reported for this period.</p>"
    return f"""<section class="card" id="youtube-performance">
          <h2>YouTube Performance</h2>
          <p class="source-note">YouTube Analytics | {safe(period.get("start", ""))} to {safe(period.get("end", ""))}{status}</p>
          <div class="grid-2">
            <article class="panel foundation"><h3>Channel metrics</h3><div class="stat-list">
              <div class="stat"><span>Views</span><strong>{number(m.get("views"))}</strong></div>
              <div class="stat"><span>Watch hours</span><strong>{number(float(m.get("estimatedMinutesWatched") or 0) / 60, 1)}</strong></div>
              <div class="stat"><span>Current subscribers</span><strong>{sub_text}</strong></div>
            </div><p>{link}</p></article>
            <article class="panel growth"><h3>Top 3 videos by views</h3><div class="stat-list">{videos}</div></article>
          </div>
        </section>"""


def youtube_studio_card(data: dict) -> str:
    m = data["metrics"]
    period = data["period"]
    comparison = data["comparison"]
    prior = comparison["period"]
    def label(p):
        start = datetime.strptime(p["start"], "%Y-%m-%d")
        end = datetime.strptime(p["end"], "%Y-%m-%d")
        if start.year == end.year and start.month == end.month:
            return f"{start:%B} {start.day}–{end.day}, {end.year}"
        return f"{start:%B} {start.day}–{end:%B} {end.day}, {end.year}"
    change = comparison["views_change_percent"]
    return f"""<section class="card" id="youtube-performance">
          <h2>YouTube Performance</h2>
          <p class="source-note">{safe(label(period))}</p>
          <div class="grid-3">
            <article class="panel foundation"><h3>Views</h3><div class="stat-list">
              <div class="stat"><span>Views</span><strong>{number(m["views"])}</strong></div>
              <div class="stat"><span>Previous period</span><strong>{number(comparison["views"])}</strong></div>
              <div class="stat"><span>View change</span><strong>{change:+.0f}%</strong></div>
            </div><p class="source-note">{safe(label(prior))}</p></article>
            <article class="panel seo"><h3>Watch time &amp; subscribers</h3><div class="stat-list">
              <div class="stat"><span>Minutes watched</span><strong>{number(m["watch_minutes"], 1)}</strong></div>
              <div class="stat"><span>Subscriber change</span><strong>{number(m["subscriber_change"])}</strong></div>
            </div></article>
            <article class="panel growth"><h3>Thumbnail performance</h3><div class="stat-list">
              <div class="stat"><span>Impressions</span><strong>{number(m["thumbnail_impressions"])}</strong></div>
              <div class="stat"><span>Click-through rate</span><strong>{float(m["thumbnail_ctr_percent"]):.2f}%</strong></div>
            </div></article>
          </div>
          <p class="source-note">Source: manually supplied YouTube Studio export. Automatic connection pending.</p>
        </section>"""


def search_visibility_cards(visibility: dict, atlas: dict) -> str:
    if not visibility.get("segments"):
        return ""
    segments = visibility["segments"]
    def render_segment(key, title, panel):
        segment = segments[key]
        current, previous = segment["current"], segment["previous"]
        ctr = pct(current["ctr"], 2) if current.get("ctr") is not None else "—"
        position = number(current["position"], 1) if current.get("position") is not None else "—"
        queries = "".join(
            f'<div class="stat"><span>{safe(q["query"])}</span><strong>{number(q.get("clicks"))} {"click" if q.get("clicks") == 1 else "clicks"}</strong></div>'
            for q in segment.get("queries", [])
        )
        return f"""<article class="panel {panel}">
            <h3>{title}</h3><div class="stat-list">
              <div class="stat"><span>Clicks</span><strong>{number(current.get("clicks"))}</strong></div>
              <div class="stat"><span>Impressions</span><strong>{number(current.get("impressions"))}</strong></div>
              <div class="stat"><span>CTR</span><strong>{ctr}</strong></div>
              <div class="stat"><span>Average position</span><strong>{position}</strong></div>
              <div class="stat"><span>Clicks vs. previous period</span><strong>{pct_change(float(previous.get("clicks") or 0), float(current.get("clicks") or 0))}</strong></div>
            </div>
            {f'<h4>Top queries</h4><div class="stat-list">{queries}</div>' if queries else ''}
          </article>"""
    project = atlas.get("domain") or {}
    metrics = project.get("metrics") or {}
    atlas_note = ""
    if metrics:
        status = "Last available snapshot" if atlas.get("source") == "search_atlas_cached_fallback" else "Project summary"
        atlas_note = (f'<p class="source-note">Search Atlas | {safe(project.get("domain") or "Domain unavailable")} | '
                      f'{status} · {number(metrics.get("keyword_count"))} keywords · '
                      f'{number(metrics.get("top_3_keywords_count"))} in top 3. Branded split unavailable.</p>')
    stale = " | Last successful refresh" if visibility.get("status") == "stale" else ""
    return f"""<section class="card" id="seo-keyword-performance">
          <h2>SEO Keyword Performance</h2>
          <p class="source-note">Google Search Console | {safe(period_label(visibility["period"]))} vs. {safe(period_label(visibility["comparison_period"]))}{stale}</p>
          <div class="grid-2">
            {render_segment("branded", "Branded keywords", "foundation")}
            {render_segment("non_branded", "Non-branded keywords", "growth")}
          </div>
          <p class="source-note">Branded includes Airocide and common misspellings. Anonymous queries are excluded.</p>
          {atlas_note}
        </section>"""

def page() -> str:
    refresh = load("refresh_summary.json")
    ga4 = load("ga4.json")
    hostname_data = load("ga4_hostname.json")
    sc = load("search_console.json")
    visibility = load("search_visibility.json") if (DATA / "search_visibility.json").exists() else {}
    atlas = load("search_atlas.json")
    milestones = load_list("milestones.json")
    youtube = load("youtube.json") if (DATA / "youtube.json").exists() else {}
    studio = load("youtube_studio_snapshot.json") if (DATA / "youtube_studio_snapshot.json").exists() else {}
    ads = load("google_ads.json") if (DATA / "google_ads.json").exists() else {}

    ga = ga4["metrics"]
    atlas_is_cached = atlas.get("source") == "search_atlas_cached_fallback"
    atlas_keyword_phrase = "Last available Search Atlas data shows" if atlas_is_cached else "Search Atlas shows"
    project = atlas["domain"]
    se = project["metrics"]
    keyword_trend = project.get("organic_keywords_trend") or []
    traffic_trend = project.get("organic_traffic_trend") or []
    april_keywords = trend_value(keyword_trend, "2026-04")
    april_traffic = trend_value(traffic_trend, "2026-04")
    current_keywords = float(se.get("keyword_count") or se.get("organic_keywords") or 0)
    current_traffic = float(se.get("organic_traffic") or se.get("traffic") or 0)
    current_llm = float(se.get("llm_current_mentions") or 0)
    previous_llm = float(se.get("llm_previous_mentions") or 0)
    llm_delta = pct_change(previous_llm, current_llm)
    www_total = host_total(hostname_data, "www.airocide.com")
    shop_total = host_total(hostname_data, "shop.airocide.com")
    legacy_total = host_total(hostname_data, "airocide.com")
    residential_revenue = float(shop_total.get("revenue") or 0) + float(legacy_total.get("revenue") or 0)
    residential_purchases = float(shop_total.get("purchases") or 0) + float(legacy_total.get("purchases") or 0)
    contact_page = host_page(hostname_data, "www.airocide.com", "/contact/")
    homepage_clicks = host_event(hostname_data, "www.airocide.com", "homepage_button_click")
    form_starts = host_event(hostname_data, "www.airocide.com", "form_start")
    form_submits = host_event(hostname_data, "www.airocide.com", "form_submit")
    file_downloads = host_event(hostname_data, "www.airocide.com", "file_download")
    sc_summary = search_summary(sc)
    top_queries = search_rows(sc, "queries")[:5]
    top_pages = search_rows(sc, "pages")[:5]
    logo_src = asset_data_uri(OUT / "assets" / "airocide-logo-1x.png", "image/png")

    query_rows_html = "\n".join(
        f"""
                <tr>
                  <td>{safe(row_key(row))}</td>
                  <td>{number(row.get("clicks"))}</td>
                  <td>{number(row.get("impressions"))}</td>
                  <td>{float(row.get("ctr") or 0) * 100:.1f}%</td>
                  <td>{float(row.get("position") or 0):.1f}</td>
                </tr>"""
        for row in top_queries
    )
    page_rows_html = "\n".join(
        f"""
                <tr>
                  <td>{safe(row_key(row))}</td>
                  <td>{number(row.get("clicks"))}</td>
                  <td>{number(row.get("impressions"))}</td>
                  <td>{float(row.get("ctr") or 0) * 100:.1f}%</td>
                  <td>{float(row.get("position") or 0):.1f}</td>
                </tr>"""
        for row in top_pages
    )

    hostname_rows_html = "\n".join(
        f"""
                <tr>
                  <td>{label}</td>
                  <td>{number(row.get("sessions"))}</td>
                  <td>{number(row.get("active_users"))}</td>
                  <td>{number(row.get("key_events"))}</td>
                  <td>{money(row.get("revenue"), 0)}</td>
                  <td>{number(row.get("purchases"))}</td>
                  <td>{read}</td>
                </tr>"""
        for label, row, read in [
            ("www.airocide.com", www_total, "Commercial Airocide Systems site activity"),
            ("shop.airocide.com", shop_total, "KES Technology residential ecommerce"),
            ("airocide.com", legacy_total, "Legacy/root-domain ecommerce activity"),
        ]
    )

    return f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <meta name="robots" content="noindex, nofollow, noarchive">
    <title>Airocide Systems SEO Update | Stott Marketing</title>
    <style>
      :root {{
        color-scheme: light;
        --ink: #111827;
        --muted: #5f6b78;
        --line: #d9e2ea;
        --soft: #f5f9fc;
        --navy: #0B1E3C;
        --blue: #005fc2;
        --sky: #2b81d1;
        --ice: #deeffd;
        --green: #0d7b56;
        --gold: #8A5E10;
        --cream: #EDE4D4;
        --white: #fff;
        font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
        color: var(--ink);
        background: #f3f7f8;
      }}
      * {{ box-sizing: border-box; }}
      body {{ margin: 0; min-height: 100vh; }}
      .app {{ width: min(1120px, calc(100% - 40px)); margin: 0 auto; padding: 26px 0 48px; }}
      .topbar {{ display: flex; justify-content: space-between; align-items: center; gap: 20px; margin-bottom: 20px; }}
      .brand {{ display: flex; align-items: center; gap: 16px; }}
      .brand-logo {{ display: grid; place-items: center; width: 188px; height: 66px; padding: 10px 14px; border: 1px solid var(--line); border-radius: 8px; background: #fff; }}
      .brand-logo img {{ display: block; max-width: 100%; max-height: 100%; object-fit: contain; }}
      .brand-copy strong {{ display: block; font-size: 19px; line-height: 1.2; }}
      .brand-copy small {{ display: block; margin-top: 4px; color: var(--muted); font-size: 12px; font-weight: 800; text-transform: uppercase; }}
      .pill {{ padding: 8px 12px; border: 1px solid #bad7ef; border-radius: 999px; background: #eef7ff; color: var(--navy); font-size: 13px; font-weight: 800; white-space: nowrap; }}
      .hero {{ padding: 38px; border-radius: 8px; background: linear-gradient(135deg, #0B1E3C, #005fc2 66%, #2b81d1); color: #fff; box-shadow: 0 18px 46px rgba(11, 30, 60, .2); }}
      .eyebrow {{ margin: 0 0 10px; color: #d8ecff; font-size: 13px; font-weight: 850; text-transform: uppercase; }}
      h1, h2, h3, p {{ margin-top: 0; }}
      h1 {{ max-width: 920px; margin-bottom: 12px; font-size: clamp(36px, 5.6vw, 60px); line-height: 1; font-weight: 720; letter-spacing: 0; }}
      .hero p.lede {{ max-width: 900px; margin-bottom: 26px; color: rgba(255,255,255,.84); font-size: 18px; line-height: 1.58; }}
      .hero-metrics {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 1px; overflow: hidden; border: 1px solid rgba(255,255,255,.16); border-radius: 8px; background: rgba(255,255,255,.18); }}
      .hero-metric {{ min-height: 126px; padding: 17px; background: rgba(255,255,255,.09); }}
      .hero-metric span {{ display: block; margin-bottom: 8px; color: rgba(255,255,255,.7); font-size: 12px; font-weight: 800; text-transform: uppercase; }}
      .hero-metric strong {{ display: block; margin-bottom: 8px; font-size: 28px; }}
      .hero-metric small {{ color: rgba(255,255,255,.78); line-height: 1.4; }}
      main {{ display: grid; gap: 18px; margin-top: 20px; }}
      .card {{ padding: 26px; border: 1px solid var(--line); border-radius: 8px; background: var(--white); box-shadow: 0 12px 34px rgba(34, 74, 86, .08); }}
      .card h2 {{ margin-bottom: 14px; font-size: 22px; }}
      .summary {{ color: #3f4c56; font-size: 16px; line-height: 1.68; }}
      .grid-3 {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; }}
      .grid-2 {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; }}
      .panel {{ padding: 18px; border: 1px solid var(--line); border-radius: 8px; background: var(--soft); }}
      .panel h3 {{ margin-bottom: 9px; font-size: 17px; }}
      .panel p {{ margin-bottom: 0; color: #43525d; line-height: 1.55; }}
      .stat-list {{ display: grid; gap: 10px; margin-top: 14px; }}
      .stat {{ display: flex; justify-content: space-between; gap: 16px; padding-top: 10px; border-top: 1px solid #dde7ea; }}
      .stat span {{ color: var(--muted); }}
      .stat strong {{ text-align: right; }}
      .seo {{ border-left: 4px solid var(--gold); background: #fff9ed; }}
      .growth {{ border-left: 4px solid var(--green); background: #f1fbf6; }}
      .foundation {{ border-left: 4px solid var(--blue); background: #eff7ff; }}
      .content-grid {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; margin-top: 16px; }}
      .content-card {{ padding: 20px; border: 1px solid var(--line); border-radius: 8px; background: #fff; box-shadow: 0 8px 26px rgba(11, 30, 60, .06); }}
      .content-card h3 {{ margin-bottom: 9px; font-size: 18px; color: var(--navy); }}
      .content-card p {{ margin-bottom: 14px; color: #43525d; line-height: 1.55; }}
      .content-links {{ display: grid; gap: 6px; }}
      .content-links span, .content-links li span {{ display: block; color: var(--muted); font-size: 11px; font-weight: 850; text-transform: uppercase; }}
      .content-links a {{ color: var(--blue); font-weight: 800; text-decoration: none; }}
      .content-links a:hover {{ text-decoration: underline; }}
      .content-links ul {{ display: grid; gap: 8px; margin: 8px 0 0; padding: 12px 0 0; border-top: 1px solid var(--line); list-style: none; }}
      .content-links li {{ display: grid; gap: 3px; }}
      .highlight-band {{ padding: 20px; border: 1px solid #c6daef; border-radius: 8px; background: linear-gradient(180deg, #f8fbff, #edf6ff); }}
      .highlight-band p:last-child {{ margin-bottom: 0; }}
      .link-list {{ display: grid; gap: 9px; margin: 14px 0 0; padding: 0; list-style: none; }}
      .link-list li {{ display: flex; justify-content: space-between; gap: 14px; align-items: center; padding: 12px 0; border-top: 1px solid var(--line); }}
      .link-list span {{ color: var(--muted); font-size: 12px; font-weight: 850; text-transform: uppercase; }}
      .link-list a {{ color: var(--blue); font-weight: 850; text-decoration: none; text-align: right; }}
      .link-list a:hover {{ text-decoration: underline; }}
      table {{ width: 100%; border-collapse: collapse; font-size: 14px; }}
      th, td {{ padding: 11px 10px; border-bottom: 1px solid var(--line); text-align: left; vertical-align: top; }}
      th {{ color: var(--muted); font-size: 12px; text-transform: uppercase; }}
      .progress-list {{ display: grid; gap: 10px; margin: 0; padding: 0; list-style: none; }}
      .progress-list li {{ padding: 12px 0; border-top: 1px solid var(--line); color: #3f4c56; line-height: 1.55; }}
      .progress-list li:first-child {{ border-top: 0; padding-top: 0; }}
      .source-note {{ margin-top: 14px; color: var(--muted); font-size: 12px; line-height: 1.5; }}
      .milestone-list {{ display: grid; gap: 16px; margin-top: 18px; }}
      .milestone-card {{ display: grid; grid-template-columns: 150px 1fr; gap: 18px; padding: 20px; border: 1px solid var(--line); border-radius: 8px; background: #fff; box-shadow: 0 8px 26px rgba(11, 30, 60, .06); }}
      .milestone-date {{ color: var(--blue); font-size: 13px; font-weight: 850; line-height: 1.3; text-transform: uppercase; }}
      .milestone-body {{ min-width: 0; }}
      .milestone-heading {{ display: flex; justify-content: space-between; gap: 18px; align-items: flex-start; margin-bottom: 12px; }}
      .milestone-heading h3 {{ margin-bottom: 5px; color: var(--navy); font-size: 20px; }}
      .milestone-heading p {{ margin-bottom: 0; color: var(--muted); font-size: 13px; font-weight: 800; text-transform: uppercase; }}
      .milestone-heading span {{ max-width: 260px; padding: 8px 10px; border: 1px solid #c6daef; border-radius: 8px; background: #f4f9ff; color: #314252; font-size: 12px; font-weight: 800; line-height: 1.4; }}
      .milestone-results {{ display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 8px; margin: 16px 0; }}
      .milestone-result {{ min-height: 86px; padding: 12px; border: 1px solid var(--line); border-radius: 8px; background: var(--soft); }}
      .milestone-result span {{ display: block; margin-bottom: 8px; color: var(--muted); font-size: 11px; font-weight: 850; line-height: 1.35; text-transform: uppercase; }}
      .milestone-result strong {{ display: block; color: var(--ink); font-size: 18px; line-height: 1.2; }}
      .milestone-card details {{ border-top: 1px solid var(--line); padding-top: 12px; }}
      .milestone-card summary {{ cursor: pointer; color: var(--blue); font-size: 13px; font-weight: 850; }}
      .milestone-card details[open] summary {{ margin-bottom: 12px; }}
      .milestone-detail-grid {{ margin-top: 14px; }}
      .milestone-detail-grid h4 {{ margin: 0 0 9px; font-size: 14px; color: var(--navy); }}
      .milestone-detail-grid ul {{ display: grid; gap: 8px; margin: 0; padding-left: 18px; color: #3f4c56; line-height: 1.5; }}
      .dynamic-takeaways {{ display: grid; gap: 10px; margin: 14px 0 0; padding: 0; list-style: none; }}
      .dynamic-takeaways li {{ display: grid; grid-template-columns: 22px 1fr; gap: 10px; align-items: start; padding: 10px 0; border-top: 1px solid var(--line); color: #3f4c56; line-height: 1.5; }}
      .dynamic-takeaways .box {{ width: 17px; height: 17px; margin-top: 3px; border: 2px solid #95a8b3; border-radius: 4px; background: #fff; }}
{public_update_css(text_color="#3f4c56", line_color="var(--line)")}
      @media (max-width: 820px) {{
        .app {{ width: min(100% - 24px, 1120px); }}
        .topbar {{ align-items: flex-start; flex-direction: column; }}
        .hero, .card {{ padding: 21px; }}
        .hero-metrics, .grid-3, .grid-2, .content-grid {{ grid-template-columns: 1fr; }}
        .milestone-card {{ grid-template-columns: 1fr; }}
        .milestone-heading {{ flex-direction: column; }}
        .milestone-heading span {{ max-width: none; }}
        .milestone-results {{ grid-template-columns: 1fr; }}
        .brand-logo {{ width: 176px; }}
        .link-list li {{ align-items: flex-start; flex-direction: column; }}
        .link-list a {{ text-align: left; }}
      }}
    </style>
  </head>
  <body>
    <div class="app">
      <header class="topbar">
        <div class="brand">
          <div class="brand-logo">
            <img src="{logo_src}" alt="Airocide Systems">
          </div>
          <div class="brand-copy">
            <strong>Airocide Systems</strong>
            <small>SEO foundation report by Stott Marketing</small>
          </div>
        </div>
        <div class="pill">Private client update</div>
      </header>

      <section class="hero">
        <p class="eyebrow">Brand Consolidation SEO Update</p>
        <p class="lede">GA4 and Search Console reporting period: {safe(period_label(refresh["period"]))}. { "Search Atlas figures are from the last available snapshot." if atlas_is_cached else "Search Atlas visibility figures are from the available project data." }</p>
        <h1>Airocide.com is becoming a stronger organic growth asset.</h1>
        <div class="hero-metrics">
          <div class="hero-metric"><span>Tracked Keywords</span><strong>{number(current_keywords)}</strong><small>{pct_change(april_keywords, current_keywords)} from April baseline</small></div>
          <div class="hero-metric"><span>Top 3 Rankings</span><strong>{number(se.get("top_3_keywords_count"))}</strong><small>High-visibility keyword positions</small></div>
          <div class="hero-metric"><span>LLM Visibility</span><strong>{number(current_llm)}</strong><small>{llm_delta} vs previous Search Atlas read</small></div>
          <div class="hero-metric"><span>Authority Base</span><strong>{number(se.get("refdomain_count"))}</strong><small>{number(se.get("backlinks"))} backlinks</small></div>
        </div>
      </section>

      <main>
        <section class="card">
          <h2>Executive Summary</h2>
          <p class="summary">Commercial domain consolidation, 11 new SEO pages, conversion tracking and paid search launch preparation.</p>
          <p class="summary">{atlas_keyword_phrase} tracked keywords increasing from {number(april_keywords)} in April to {number(current_keywords)}, a {pct_change(april_keywords, current_keywords)} gain during the consolidation period. From {safe(period_label(refresh["period"]))}, GA4 recorded {number(www_total.get("active_users"))} active users and {number(www_total.get("sessions"))} sessions on the commercial website, www.airocide.com, including {number(form_submits.get("event_count"))} tracked form submissions from {number(form_submits.get("total_users"))} users (not confirmed sales leads). Google Search Console recorded {number(sc_summary.get("clicks"))} organic clicks, {number(sc_summary.get("impressions"))} impressions, {float(sc_summary.get("ctr") or 0) * 100:.1f}% CTR, and {float(sc_summary.get("position") or 0):.1f} average position for {safe(sc.get("site_url"))}.</p>
        </section>

        <section class="card">
          <h2>SEO Content Expansion</h2>
          <div class="content-grid">
            {content_category_cards()}
          </div>
        </section>

        <section class="card">
          <h2>Content Operations Progress</h2>
          <ul class="progress-list">
            <li>Case study inventory review and duplicate removal in progress.</li>
            <li>Formatting, hero image creation and website publishing preparation.</li>
          </ul>
        </section>

        {youtube_studio_card(studio) if studio else youtube_card(youtube)}

        {google_ads_card(ads)}

        <section class="card">
          <h2>SEO Progress Since April 1</h2>
          <div class="grid-3">
            <article class="panel growth">
              <h3>Keyword footprint</h3>
              <div class="stat-list">
                <div class="stat"><span>April keyword baseline</span><strong>{number(april_keywords)}</strong></div>
                <div class="stat"><span>Latest available keyword count</span><strong>{number(current_keywords)}</strong></div>
                <div class="stat"><span>Progress</span><strong>{pct_change(april_keywords, current_keywords)}</strong></div>
                <div class="stat"><span>Top-3 keywords</span><strong>{number(se.get("top_3_keywords_count"))}</strong></div>
              </div>
            </article>
            <article class="panel seo">
              <h3>Domain authority</h3>
              <div class="stat-list">
                <div class="stat"><span>Domain authority</span><strong>{number(se.get("domain_authority"))}</strong></div>
                <div class="stat"><span>Domain rating</span><strong>{number(se.get("domain_rating"))}</strong></div>
                <div class="stat"><span>Referring domains</span><strong>{number(se.get("refdomain_count"))}</strong></div>
                <div class="stat"><span>Backlinks</span><strong>{number(se.get("backlinks"))}</strong></div>
              </div>
            </article>
            <article class="panel foundation">
              <h3>AI visibility</h3>
              <div class="stat-list">
                <div class="stat"><span>Current LLM mentions</span><strong>{number(current_llm)}</strong></div>
                <div class="stat"><span>Previous LLM mentions</span><strong>{number(se.get("llm_previous_mentions"))}</strong></div>
                <div class="stat"><span>Visibility change</span><strong>{llm_delta}</strong></div>
                <div class="stat"><span>Spam score</span><strong>{number(se.get("spam_score"))}</strong></div>
              </div>
            </article>
          </div>
        </section>

        <section class="card">
          <h2>SEO Foundation Work Completed or Underway</h2>
          <ul class="progress-list">
            <li>Consolidating the website structure under Airocide.com so SEO value is focused on one authority destination.</li>
            <li>Separating the residential ecommerce experience through shop.airocide.com while keeping Airocide.com focused on brand, commercial, product, and category authority.</li>
            <li>Improving the commercial/residential structure so visitors have clearer pathways based on intent.</li>
            <li>Building SEO around Airocide Systems' core product categories, industry verticals, and business lines.</li>
            <li>Improving page structure, metadata, headings, internal linking, and technical SEO foundations.</li>
            <li>Using analytics behavior to identify where users engage, where they move toward Contact Us, and where the funnel may be leaking.</li>
            <li>Developing content direction for future blog and vertical SEO expansion.</li>
          </ul>
        </section>

        <section class="card">
          <h2>Website Behavior and Organic Lead Path</h2>
          <div class="grid-3">
            <article class="panel">
              <h3>Commercial Site Activity</h3>
              <p>{number(www_total.get("sessions"))} sessions · {number(www_total.get("active_users"))} active users</p>
            </article>
            <article class="panel">
              <h3>Commercial Contact Path</h3>
              <p>{number(contact_page.get("views"))} contact page views · {number(form_starts.get("event_count"))} form starts · {number(form_submits.get("event_count"))} form submissions</p>
            </article>
            <article class="panel">
              <h3>Residential / KES ecommerce</h3>
              <p>{money(residential_revenue, 0)} revenue · {number(residential_purchases)} purchases</p>
            </article>
          </div>
          <div class="table-wrap">
            <table>
              <thead>
                <tr><th>Hostname</th><th>Sessions</th><th>Active Users</th><th>Key Events</th><th>Revenue</th><th>Purchases</th><th>Read</th></tr>
              </thead>
              <tbody>{hostname_rows_html}
              </tbody>
            </table>
          </div>
        </section>

        {search_visibility_cards(visibility, atlas)}

        <section class="card">
          <h2>Google Search Console Visibility</h2>
          <div>
            <article class="panel growth">
              <h3>Organic search performance</h3>
              <div class="stat-list">
                <div class="stat"><span>Organic clicks</span><strong>{number(sc_summary.get("clicks"))}</strong></div>
                <div class="stat"><span>Search impressions</span><strong>{number(sc_summary.get("impressions"))}</strong></div>
                <div class="stat"><span>CTR</span><strong>{float(sc_summary.get("ctr") or 0) * 100:.1f}%</strong></div>
                <div class="stat"><span>Average position</span><strong>{float(sc_summary.get("position") or 0):.1f}</strong></div>
              </div>
            </article>
          </div>
          <div class="grid-2">
            <div class="table-wrap">
              <table>
                <thead>
                  <tr><th>Top Queries</th><th>Clicks</th><th>Impr.</th><th>CTR</th><th>Position</th></tr>
                </thead>
                <tbody>{query_rows_html}
                </tbody>
              </table>
            </div>
            <div class="table-wrap">
              <table>
                <thead>
                  <tr><th>Top Pages</th><th>Clicks</th><th>Impr.</th><th>CTR</th><th>Position</th></tr>
                </thead>
                <tbody>{page_rows_html}
                </tbody>
              </table>
            </div>
          </div>
        </section>

        <section class="card">
          <h2>Conversion Tracking, Leads, and Phone Call Visibility</h2>
          <p class="source-note">GA4 | Commercial site only | Tracked events, not qualified leads; phone attribution unavailable.</p>
          <div class="grid-3">
            <article class="panel growth">
              <h3>Commercial conversion events</h3>
              <div class="stat-list">
                <div class="stat"><span>Homepage button clicks</span><strong>{number(homepage_clicks.get("event_count"))}</strong></div>
                <div class="stat"><span>Contact page views</span><strong>{number(contact_page.get("views"))}</strong></div>
                <div class="stat"><span>Form starts</span><strong>{number(form_starts.get("event_count"))}</strong></div>
                <div class="stat"><span>Form submissions</span><strong>{number(form_submits.get("event_count"))}</strong></div>
                <div class="stat"><span>Users submitting forms</span><strong>{number(form_submits.get("total_users"))}</strong></div>
                <div class="stat"><span>File downloads</span><strong>{number(file_downloads.get("event_count"))}</strong></div>
              </div>
            </article>
            <article class="panel foundation">
              <h3>Form storage</h3>
              <p>WPForms database storage configured.</p>
            </article>
            <article class="panel seo">
              <h3>Call tracking</h3>
              <p>Not active.</p>
            </article>
          </div>
        </section>

{press_release_html(load("press_release_20261210.json"))}

        <section class="card" id="commercial-lead-intelligence">
          <h2>Commercial Lead Intelligence &amp; Performance</h2>
          <div class="grid-2">
            <article class="panel seo">
              <h3>Lead Intelligence Platform</h3>
              <p>Review Activity for identified companies and contacts, recent website engagement and potential sales opportunities.</p>
              <p><a href="https://leads.stott.marketing/airocide/" target="_blank" rel="noopener">View Lead Intelligence Platform</a></p>
            </article>
            <article class="panel growth">
              <h3>Sales follow-up</h3>
              <p>Review company and contact profiles for priority, conversion potential and sales decisions.</p>
              <p class="source-note">Live platform totals and Go High Level pipeline metrics pending.</p>
            </article>
          </div>
        </section>

        <section class="card">
          <h2>Brand Protection Review</h2>
          <p class="summary">Phase two review completed: Facebook, Instagram, domains, affiliates and marketplace visibility. Materials prepared for leadership/legal review.</p>
          <ul class="link-list">
            <li><span>Spreadsheet</span><a href="https://netorgft13443078-my.sharepoint.com/:x:/g/personal/mike_stott_marketing/IQAynFk1qqG4Rpi7CrWX8GqXAUVOSbvANh63jmri4fP_JrI?e=RcoZAa" target="_blank" rel="noopener">Airocide Systems Facebook Legal Ready Spreadsheet</a></li>
            <li><span>Language</span><a href="https://netorgft13443078-my.sharepoint.com/:t:/g/personal/mike_stott_marketing/IQBs0z6W7L9KT6o_22wpq5U8Aeve2PmPoqLwghBL7ZcywZ4?e=c1a6nr" target="_blank" rel="noopener">Airocide Systems Facebook Takedown Language</a></li>
            <li><span>Template</span><a href="https://netorgft13443078-my.sharepoint.com/:t:/g/personal/mike_stott_marketing/IQBj2ICIVJO8QrICd9LnvTLGAc3MVvz3jIUN4whw4lpHFCk?e=wNwUvW" target="_blank" rel="noopener">Airocide Systems Legal Declaration Template</a></li>
            <li><span>Research</span><a href="https://netorgft13443078-my.sharepoint.com/:x:/g/personal/mike_stott_marketing/IQDOemp8tMSDT5Jg7wxxCQAiASrHAJCaaz7J_8qHKPccs1g?e=5Y07X6" target="_blank" rel="noopener">Airocide Systems Brand Research Document</a></li>
          </ul>
        </section>

        <section class="card">
          <h2>Milestones &amp; Strategic Initiatives</h2>
          <div class="milestone-list">
            {milestone_cards(milestones)}
          </div>
        </section>

        <section id="posted-updates-section" class="card" hidden>
          <h2>Current Updates</h2>
          <div id="posted-updates" class="posted-updates"></div>
          <ul id="dynamic-takeaways" class="dynamic-takeaways"></ul>
        </section>
      </main>
    </div>
{public_updates_script("airocide-systems")}
  </body>
</html>
"""


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "index.html").write_text(page(), encoding="utf-8")
    print(f"Wrote Airocide Systems report to {OUT / 'index.html'}")


if __name__ == "__main__":
    main()
