# YouTube Playlist Song Fetcher

A Python tool powered by `yt-dlp` that scans a YouTube playlist (including regular videos and YouTube Shorts) and extracts background music/song credits into a clean text file.

## How It Works
For every video in the playlist, the script checks four sources in order until a match is found:
1. **YouTube Music Cards & Shorts Sound Pills:** Parses `ytInitialData` for `"Music in this video"` cards (`videoAttributeViewModel`) and Shorts spinning audio attribution (`pivotButtonViewModel`).
2. **Video Track Metadata:** Reads `yt-dlp`'s built-in `artist` and `track` metadata fields.
3. **Description Parsing:** Scans video descriptions for `Song:`, `Music:`, `Track:`, `Audio:`, `BGM:`, and `Artist - Song` patterns while filtering out links and copyright spam.
4. **Smart Resume:** Skips video indices already saved in `<ID>_songs.txt` and logs unmatched videos into `<ID>_missed_videos.txt` so you can re-check only missed items on future runs.

---

## Prerequisites
* **Python 3.10+** (uses parenthesized context managers)
* **`yt-dlp`**

Install `yt-dlp` via pip:
```bash
pip install yt-dlp
```

---

## YouTube Cookies Setup (`www.youtube.com_cookies.txt`)

Because YouTube blocks unauthenticated scraping and hides playlists like **Watch Later** (`WL`) or **Liked Videos** (`LL`) behind login walls, you must supply your own Netscape-format cookies.

### 1. Export Your Cookies
1. Open Chrome (or any Chromium-based browser) and log into **YouTube**.
2. Install **Get cookies.txt LOCALLY** (or another Netscape-format cookie exporter).
3. Go to `https://youtube.com` and export your cookies. By default, the extension saves the file as **`www.youtube.com_cookies.txt`**, which matches what `main.py` expects.

> **Tip (Preventing Session Expiration):** YouTube rotates short-lived session tokens (`__Secure-1PSIDTS`, `__Secure-3PSIDTS`) whenever an active YouTube tab remains open. To keep your exported cookies valid longer:
> 1. Open an **Incognito / Private** browser window.
> 2. Log into YouTube and export your cookies.
> 3. **Close the Incognito window immediately** without clicking "Sign out" so the browser stops rotating your tokens.

### 2. Configure the Cookie File
* **Recommended:** Place your exported `www.youtube.com_cookies.txt` directly in the root directory of this repository.
* **Manual Setup:** Copy `cookies.txt.example` to `www.youtube.com_cookies.txt` and replace all `<TIMESTAMP>` fields (Unix epoch seconds) and `<YOUR_..._VALUE>` placeholders with your actual cookie values.

### ⚠️ Security Warning
* **Never commit or share your live cookie file.** It contains active authentication tokens (`SID`, `SAPISID`, `LOGIN_INFO`, etc.) that grant full access to your Google/YouTube account.
* Ensure your `.gitignore` excludes live cookie files while keeping the template:

```gitignore
*.txt
!cookies.txt.example
```

---

## Usage

1. Open `main.py` and update the configuration constants at the top of the file:
   ```python
   PLAYLIST_URL = "https://youtube.com"
   SONGS_FILE = "YOUR_PLAYLIST_ID_songs.txt"
   MISSED_FILE = "YOUR_PLAYLIST_ID_missed_videos.txt"
   ```
2. Run the script:
   ```bash
   python main.py
   ```
3. Check the generated output files:
   * `YOUR_PLAYLIST_ID_songs.txt` — Numbered list of matched videos and extracted songs.
   * `YOUR_PLAYLIST_ID_missed_videos.txt` — Videos where no song credit could be detected.

## License
This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.
