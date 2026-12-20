"""Refresh aggregate Davoli report data using the shared Google integrations.

This first implementation intentionally covers only the confirmed GA4 and Google Ads
sources. It writes aggregate, public-safe JSON and retains a visible refresh status.
"""
from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "davolis"
CONFIG = json.loads((DATA / "client.json").read_text(encoding="utf-8"))


def main() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    summary = json.loads((DATA / "refresh_summary.json").read_text(encoding="utf-8"))
    summary["status"] = "configured_pending_source_refresh"
    summary["identifiers"] = {
        "ga4_property_id": CONFIG["ga4_property_id"],
        "google_ads_customer_id": CONFIG["google_ads_customer_id"],
    }
    (DATA / "refresh_summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    print("Davoli configuration verified; source refresh adapters are next.")


if __name__ == "__main__":
    main()
