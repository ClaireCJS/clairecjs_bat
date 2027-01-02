# Google Home CLI Setup Guide (`C:\util2\google_home_cli`)

This tool lets you send semantic commands to Google Assistant / Google Home from the Windows command line, e.g.:

```bat
C:\util2\google_home_cli\google-home.bat turn on the bedroom lights
C:\util2\google_home_cli\google-home.bat what time is it
```

Every command and response is printed to the terminal and appended to a monthly log file:
`C:\logs\google_home_cli\google_home_cli_YYYY-MM.jsonl`

---

## One-Time Google Cloud OAuth Setup (No `client_secret.json` Yet)

Google requires each user to create their own free Desktop OAuth client credentials. This takes about 5–10 minutes and only needs to be done once.

### 1. Create a Google Cloud Project
1. Go to https://console.cloud.google.com/ and sign in with the Google account linked to your Google Home.
2. Click the project picker in the top bar → **New Project**.
3. Give it a name (e.g., `google-home-cli`) and click **Create**, then select it.

### 2. Enable the Google Assistant API
1. Go to **APIs & Services → Library**.
2. Search for **Google Assistant API**.
3. Click it and click **Enable**.

### 3. Configure the OAuth Consent Screen & Avoid the 7-Day Expiry
1. Go to **Google Auth Platform → Branding** (older console layouts call this *APIs & Services → OAuth consent screen*).
2. Fill in the required fields (**App name**, **User support email**, **Developer contact email**) and click **Save**.
   *(If these required fields are not saved, the Publish button in the next step stays disabled.)*
3. Go to **Google Auth Platform → Audience**:
   - Choose **External** as the user type (if prompted).
   - Add your own Google email under **Test users** (optional if publishing right away, good to keep during setup).
   - Under **Publishing status**, click **Publish app** to switch from **Testing** to **In production**.
     - **Why this matters:** Google expires OAuth refresh tokens every **7 days** while an app is in *Testing* mode. Switching to *In production* stops that expiry.
     - For personal use with just your own account, you do **not** need to submit the app for Google verification review.

### 4. Create Desktop OAuth Client & Download `client_secret.json`
1. Go to **Google Auth Platform → Clients** (or *APIs & Services → Credentials*).
2. Click **Create client** (or **Create Credentials → OAuth client ID**).
3. Application type: **Desktop app**.
4. Name: `google-home-cli`.
5. Click **Create**, then click **Download JSON**.
6. Move the downloaded file somewhere safe outside any shared folder, for example:
   `%APPDATA%\google_home_cli\client_secret.json`

### 5. Authenticate the CLI
Run:

```bat
C:\util2\google_home_cli\google-home.bat --auth "%APPDATA%\google_home_cli\client_secret.json"
```

Your browser will open to authorize access:
1. Choose the Google account linked to your Google Home.
2. If you see **"Google hasn't verified this app"**, click **Advanced → Go to google-home-cli (unsafe)** (this is your own personal Cloud app).
3. Approve access.

The cached token is saved to:
`%APPDATA%\google_home_cli\credentials.json`

(Tokens refresh automatically on subsequent runs.)

---

## Testing Your Setup

Start with a harmless read-only query:

```bat
C:\util2\google_home_cli\google-home.bat what time is it
```

Then test a smart-home command:

```bat
C:\util2\google_home_cli\google-home.bat turn on the bedroom lights
C:\util2\google_home_cli\google-home.bat turn off the bedroom lights
```

Check the monthly log:

```powershell
Get-Content C:\logs\google_home_cli\google_home_cli_*.jsonl -Tail 5
```

---

## Options & Environment Variables

| Flag | Env Var | Default | Purpose |
| --- | --- | --- | --- |
| `--auth <path>` | — | — | Run one-time OAuth setup from `client_secret.json` |
| `--creds <path>` | `GOOGLE_HOME_CREDS` | `%APPDATA%\google_home_cli\credentials.json` | Cached OAuth token file |
| `--log-dir <path>` | `GOOGLE_HOME_LOG_DIR` | `C:\logs\google_home_cli` | Monthly JSONL log directory |
| `--lang <code>` | `GOOGLE_HOME_LANG` | `en-US` | Assistant language code |
| `--device-model-id <id>` | `GOOGLE_HOME_DEVICE_MODEL_ID` | library default | Optional registered device model ID |
| `--device-id <id>` | `GOOGLE_HOME_DEVICE_ID` | library default | Optional registered device instance ID |
| `--dry-run` | — | off | Validate arguments and paths without calling Google or logging |
| `--no-browser` | — | off | Print the OAuth URL instead of auto-opening a browser (`--auth` only) |
| `--verbose` | — | off | Print extra diagnostics to stderr |

---

## Known Google Assistant SDK Limitations & Caveats

- **Deprecation context:** Google is transitioning classic Google Assistant toward Gemini. The `embeddedassistant.googleapis.com` gRPC endpoint used by `gassist-text` is legacy/unmaintained and could change or stop working in the future.
- **Routines** and **Voice Match-dependent** commands are not supported through the text API.
- **Most music/media commands** (e.g., *"play music on kitchen speaker"*) do not work (ambient sounds and news typically do).
- **Broadcast commands** can be unreliable (often fail unless on the same LAN with IPv6 disabled).
- **Legacy Actions Console UI is retired:** If Google ever rejects the default device model/instance IDs for your account, you can register one via `googlesamples-assistant-devicetool` or the REST API and pass `--device-model-id` and `--device-id`.
