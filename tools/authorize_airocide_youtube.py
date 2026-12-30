"""Authorize read-only Airocide YouTube reporting and save its GitHub secret.

Run locally with Python 3 and an authenticated GitHub CLI. The OAuth client
must be a Google Desktop app client. No tokens are printed or saved to disk.

Setup prerequisite: enable YouTube Data API v3 AND YouTube Analytics API in
the Google Cloud project owning this OAuth client. These APIs are separate
from GA4 and may be disabled even when other reporting connections work.
Testing-mode OAuth refresh tokens may expire after seven days.
"""
import argparse
import base64
import hashlib
import json
import secrets
import shutil
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

SCOPES = (
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
)
REPO = "stott-marketing/client-update-portal"


def fetch_json(request, stage):
    try:
        with urllib.request.urlopen(request, timeout=45) as response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        # Never print the raw response, request URL/headers, or token fields.
        reasons = set()
        try:
            payload = json.loads(exc.read(65536))
            error = payload.get("error", {})
            if isinstance(error, dict):
                for item in error.get("errors", []):
                    if isinstance(item, dict):
                        reasons.add(item.get("reason", ""))
                for item in error.get("details", []):
                    if isinstance(item, dict):
                        reasons.add(item.get("reason", ""))
            elif error in ("invalid_grant", "invalid_client", "access_denied"):
                reasons.add(error)
        except (ValueError, TypeError, AttributeError):
            pass
        known = reasons.intersection({"accessNotConfigured", "SERVICE_DISABLED", "insufficientPermissions",
                                      "forbidden", "youtubeSignupRequired", "channelNotFound",
                                      "quotaExceeded", "dailyLimitExceeded", "invalid_grant",
                                      "invalid_client", "access_denied"})
        hint = "Confirm channel permissions and that both YouTube APIs are enabled in the OAuth client's Google Cloud project."
        if reasons.intersection({"accessNotConfigured", "SERVICE_DISABLED"}):
            hint = "API disabled: enable YouTube Data API v3 and YouTube Analytics API in the Google Cloud project owning the OAuth client, then allow time for activation."
        elif "invalid_grant" in reasons:
            hint = "Consent/code expired or revoked; authorize again. Testing-mode refresh tokens may expire after seven days."
        elif reasons.intersection({"quotaExceeded", "dailyLimitExceeded"}):
            hint = "Google API quota was exceeded; check the project's API quotas before retrying."
        reason = ", ".join(sorted(known)) or "not disclosed"
        raise SystemExit(f"{stage}: HTTP {exc.code}; reason: {reason}. {hint} Credentials were not saved.") from None
    except urllib.error.URLError:
        raise SystemExit(f"{stage}: could not reach Google. Check network access. Credentials were not saved.") from None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--client", type=Path, default=Path.home() / ".config/stott-marketing/ga4-oauth-client.json")
    args = parser.parse_args()
    if not shutil.which("gh"):
        raise SystemExit("Install GitHub CLI and sign in with gh auth login first.")
    auth = subprocess.run(["gh", "auth", "status"], capture_output=True)
    if auth.returncode:
        raise SystemExit("Sign in with gh auth login first.")
    try:
        config = json.loads(args.client.read_text())["installed"]
        client_id, client_secret = config["client_id"], config["client_secret"]
    except (OSError, ValueError, KeyError):
        raise SystemExit("Provide a Google Desktop OAuth client JSON with --client PATH.") from None

    state = secrets.token_urlsafe(32)
    verifier = secrets.token_urlsafe(64)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    result = {}

    class Callback(BaseHTTPRequestHandler):
        def log_message(self, *unused):
            pass

        def do_GET(self):
            parsed = urllib.parse.urlparse(self.path)
            values = urllib.parse.parse_qs(parsed.query)
            if parsed.path != "/" or not secrets.compare_digest(values.get("state", [""])[0], state):
                self.send_error(400)
                return
            result["code"] = values.get("code", [""])[0]
            result["error"] = values.get("error", [""])[0]
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"Authorization received. You may close this tab.")

    with HTTPServer(("127.0.0.1", 0), Callback) as server:
        server.timeout = 1
        redirect = f"http://127.0.0.1:{server.server_port}/"
        params = urllib.parse.urlencode({
            "client_id": client_id, "redirect_uri": redirect, "response_type": "code",
            "scope": " ".join(SCOPES), "access_type": "offline", "prompt": "consent select_account",
            "state": state, "code_challenge": challenge, "code_challenge_method": "S256",
        })
        url = "https://accounts.google.com/o/oauth2/v2/auth?" + params
        print("Select the Google account that manages Airocide Systems on YouTube.")
        print("Open this URL if the browser does not open automatically:\n" + url)
        webbrowser.open(url)
        deadline = time.monotonic() + 300
        while not result and time.monotonic() < deadline:
            server.handle_request()
    if not result.get("code") or result.get("error"):
        raise SystemExit("Authorization was canceled or timed out.")

    payload = urllib.parse.urlencode({
        "code": result["code"], "client_id": client_id, "client_secret": client_secret,
        "redirect_uri": redirect, "grant_type": "authorization_code", "code_verifier": verifier,
    }).encode()
    token = fetch_json(urllib.request.Request("https://oauth2.googleapis.com/token", data=payload), "Google OAuth token exchange")
    if not token.get("refresh_token"):
        raise SystemExit("Google did not return a refresh token. Reauthorize with consent.")
    headers = {"Authorization": "Bearer " + token["access_token"]}
    channels = fetch_json(urllib.request.Request(
        "https://www.googleapis.com/youtube/v3/channels?part=snippet&mine=true", headers=headers
    ), "YouTube Data API v3 — channel verification")
    if not any(c.get("snippet", {}).get("title", "").strip().casefold() == "airocide systems"
               for c in channels.get("items", [])):
        raise SystemExit("The authorized channel is not Airocide Systems. Nothing was saved.")
    end = date.today() - timedelta(days=1)
    query = urllib.parse.urlencode({
        "ids": "channel==MINE", "startDate": (end - timedelta(days=29)).isoformat(),
        "endDate": end.isoformat(), "metrics": "views,estimatedMinutesWatched",
    })
    fetch_json(urllib.request.Request("https://youtubeanalytics.googleapis.com/v2/reports?" + query, headers=headers), "YouTube Analytics API — read-only reporting verification")
    secret = json.dumps({"client_id": client_id, "client_secret": client_secret,
                         "refresh_token": token["refresh_token"]})
    saved = subprocess.run(["gh", "secret", "set", "AIROCIDE_YOUTUBE_TOKEN_JSON", "--repo", REPO],
                           input=secret, text=True, capture_output=True)
    if saved.returncode:
        raise SystemExit("GitHub secret was not saved. Check repository secret permissions and rerun.")
    print("Airocide YouTube read-only access verified and GitHub secret saved.")


if __name__ == "__main__":
    main()
