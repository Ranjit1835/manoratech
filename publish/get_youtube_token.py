"""Run ONCE on your laptop to get a YouTube refresh token.
pip install google-auth-oauthlib
python get_youtube_token.py path/to/client_secret.json
Sign in with the Google account that owns the channel; copy the printed values into GitHub secrets."""
import sys, json
from google_auth_oauthlib.flow import InstalledAppFlow

flow = InstalledAppFlow.from_client_secrets_file(sys.argv[1], scopes=["https://www.googleapis.com/auth/youtube.upload"])
creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")
cs = json.load(open(sys.argv[1]))["installed"]
print("\nYT_CLIENT_ID     =", cs["client_id"]); print("YT_CLIENT_SECRET =", cs["client_secret"]); print("YT_REFRESH_TOKEN =", creds.refresh_token)
