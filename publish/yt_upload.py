"""Upload queued ManoraTech videos to YouTube and schedule them.

queue.json:
{"items": [{"id": "sun-size", "file": "videos/sun-size.mp4",
            "title": "...", "description": "...", "tags": ["..."],
            "publish_at": "2026-12-12T20:30:00+05:30"}]}

Each item is uploaded once. If publish_at is in the future, the video is
uploaded as private with a scheduled publish time; otherwise it goes public now.
Results are written to publish/posted.json so nothing is uploaded twice.

Needs secrets: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN.
Note: until Google approves the API audit, YouTube keeps API uploads private.
"""
import json, os, sys, datetime as dt
import requests

QUEUE, POSTED = "publish/queue.json", "publish/posted.json"


def log(*a): print(*a, flush=True)


def access_token():
    r = requests.post("https://oauth2.googleapis.com/token", data={
        "client_id": os.environ["YT_CLIENT_ID"], "client_secret": os.environ["YT_CLIENT_SECRET"],
        "refresh_token": os.environ["YT_REFRESH_TOKEN"], "grant_type": "refresh_token"}, timeout=30)
    r.raise_for_status(); return r.json()["access_token"]


def upload(item, token):
    when = dt.datetime.fromisoformat(item["publish_at"]) if item.get("publish_at") else None
    future = when is not None and when > dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=15)
    status = {"selfDeclaredMadeForKids": False}
    if item.get("privacy") == "private":
        status["privacyStatus"] = "private"
    elif future:
        status.update(privacyStatus="private", publishAt=when.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    else:
        status["privacyStatus"] = "public"
    meta = {"snippet": {"title": item["title"][:100], "description": item.get("description", ""),
                        "tags": item.get("tags", []), "categoryId": "28", "defaultLanguage": "en",
                        "defaultAudioLanguage": "en-US"}, "status": status}
    size = os.path.getsize(item["file"])
    init = requests.post("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
                         headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=UTF-8",
                                  "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(size)},
                         data=json.dumps(meta), timeout=60)
    init.raise_for_status()
    with open(item["file"], "rb") as f:
        up = requests.put(init.headers["Location"], data=f, headers={"Content-Type": "video/mp4"}, timeout=600)
    up.raise_for_status(); body = up.json()
    return {"video_id": body["id"], "url": f"https://youtube.com/shorts/{body['id']}",
            "privacy": body.get("status", {}).get("privacyStatus"), "publish_at": status.get("publishAt"),
            "uploaded_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}


def main():
    queue = json.load(open(QUEUE))["items"]
    posted = json.load(open(POSTED)) if os.path.exists(POSTED) else {}
    todo = [i for i in queue if i["id"] not in posted]
    if not todo: log("nothing to upload"); return
    token = access_token(); failed = 0
    for item in todo:
        try:
            posted[item["id"]] = upload(item, token); log("uploaded", item["id"], posted[item["id"]])
        except Exception as e:
            failed += 1; log("FAILED", item["id"], e)
        json.dump(posted, open(POSTED, "w"), indent=1)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
