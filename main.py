import os
import re
import json
import yt_dlp

PLAYLIST_URL = "https://youtube.com/playlist?list=ID"
SONGS_FILE = "ID_songs.txt"
MISSED_FILE = "ID_missed_videos.txt"

# Change to "edge", "firefox", "brave", or "opera" if you don't use Chrome
BROWSER = "chrome"


def get_already_matched_indices():
    """Reads ONLY SONGS_FILE so successful videos are skipped, while missed ones are re-checked."""
    done = set()
    index_pattern = re.compile(r"^(\d+)\.\s+")

    if os.path.exists(SONGS_FILE):
        with open(SONGS_FILE, "r", encoding="utf-8") as f:
            for line in f:
                m = index_pattern.match(line.strip())
                if m:
                    done.add(int(m.group(1)))
    return done


def clean_song_text(text):
    """Filters out YouTube UI noise, Knowledge Graph topic cards, and duplicate tags."""
    if not text:
        return None
    text = text.strip()

    # Ignore YouTube UI text and non-music Knowledge Graph cards (people, years, games)
    if "see more videos using this sound" in text.lower():
        return None
    if re.search(r"\((?:born\s+\d{4}|\d{4}[–-]\d{4})\)\s*-", text, re.IGNORECASE):
        return None
    if re.match(r"^\d{4}\s*-\s*", text):
        return None

    # Clean noisy brackets & duplicate tags
    text = re.sub(r"\[NCS Release\]", "", text, flags=re.IGNORECASE)
    text = re.sub(r"(\((?:Super Slowed|Ultra Slowed|Slowed|Sped Up|Extended|HUGEL Remix|Ultra Slowed \+ Reverb)\))\s*\1", r"\1", text, flags=re.IGNORECASE)
    text = re.sub(r"\s+", " ", text).strip(" -–—")
    return text if text else None


def fetch_html(ydl, url):
    """Fetches HTML using yt-dlp's authenticated session (includes your browser cookies)."""
    try:
        with ydl.urlopen(url) as resp:
            return resp.read().decode("utf-8", errors="ignore")
    except Exception:
        return ""


def extract_youtube_music_cards(ydl, video_id, video_url):
    """Scrapes both regular 'Music in this video' cards AND YouTube Shorts spinning sound pills."""
    found = []

    def walk(node):
        if isinstance(node, dict):
            if "videoAttributeViewModel" in node:
                vm = node["videoAttributeViewModel"]
                song = vm.get("title")
                artist = vm.get("subtitle")
                if song and artist:
                    cleaned = clean_song_text(f"{artist} - {song}")
                    if cleaned:
                        found.append(cleaned)

            if "pivotButtonViewModel" in node:
                pb = node["pivotButtonViewModel"]
                desc = pb.get("contentDescription", "")
                if desc and "original sound" not in desc.lower():
                    cleaned = clean_song_text(desc)
                    if cleaned:
                        found.append(cleaned)

            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    html = fetch_html(ydl, video_url)
    match = re.search(r"var ytInitialData = ({.*?});</script>", html)
    if match:
        try:
            walk(json.loads(match.group(1)))
        except Exception:
            pass

    if not found and video_id:
        shorts_html = fetch_html(ydl, f"https://youtube.com/{video_id}")
        match = re.search(r"var ytInitialData = ({.*?});</script>", shorts_html)
        if match:
            try:
                walk(json.loads(match.group(1)))
            except Exception:
                pass

    unique = []
    for item in found:
        if item not in unique:
            unique.append(item)
    return unique


def extract_from_description(description):
    """Scans description for song patterns, keywords, and clean Artist - Song lines."""
    songs = []
    if not description:
        return songs

    prefix_pattern = re.compile(
        r"^(?:Song|Music|Track|Audio|BGM|Author)\s*:\s*([^-\n]+?)\s*[-–—]\s*([^\n]+)$",
        re.IGNORECASE,
    )
    macleod_pattern = re.compile(r'^"([^"]+)"\s+(Kevin MacLeod)', re.IGNORECASE)
    clean_dash_pattern = re.compile(
        r"^([A-Za-z0-9\s&.,'()]+?)\s*[-–—]\s*([A-Za-z0-9\s&.,'()\[\]]+)$"
    )
    keyword_pattern = re.compile(
        r"\b(?:song|music|author|track|artist|bgm)\b", re.IGNORECASE
    )

    for raw_line in description.splitlines():
        line = raw_line.strip()
        if not line or len(line) > 120:
            continue

        if ("http" in line.lower() and "incompetech.com" not in line.lower()) or line.startswith("#"):
            continue

        if re.match(r"^(?:music|songs?|tracks?|soundtrack|bgm|author)\s*(?:used|credits?)?\s*:?$", line, re.IGNORECASE):
            continue

        m1 = prefix_pattern.match(line)
        if m1:
            cleaned = clean_song_text(f"{m1.group(1).strip()} - {m1.group(2).strip()}")
            if cleaned:
                songs.append(cleaned)
            continue

        m2 = macleod_pattern.search(line)
        if m2:
            cleaned = clean_song_text(f"{m2.group(2).strip()} - {m2.group(1).strip()}")
            if cleaned:
                songs.append(cleaned)
            continue

        if keyword_pattern.search(line):
            if not any(spam in line.lower() for spam in ["subscribe", "copyright", "license", "free download", "no copyright"]):
                cleaned = clean_song_text(line)
                if cleaned:
                    songs.append(cleaned)
                continue

        m3 = clean_dash_pattern.match(line)
        if m3:
            artist, track = m3.group(1).strip(), m3.group(2).strip()
            if (
                2 <= len(artist) <= 40
                and 2 <= len(track) <= 50
                and artist.lower() not in ["title", "opening", "outro", "intro", "end screen", "chapter"]
            ):
                cleaned = clean_song_text(f"{artist} - {track}")
                if cleaned:
                    songs.append(cleaned)

    return songs


def main():
    already_matched = get_already_matched_indices()
    if already_matched:
        print(f"Skipping {len(already_matched)} videos that already have songs in {SONGS_FILE}.")

    base_opts = {
        "quiet": True,
        "no_warnings": True,
        "ignoreerrors": True,
        "cookiefile": "www.youtube.com_cookies.txt",
    }

    flat_opts = {**base_opts, "extract_flat": "in_playlist"}
    meta_opts = {**base_opts, "skip_download": True}

    print(f"Fetching Videos from Playlist (ID) using {BROWSER} cookies...")
    with yt_dlp.YoutubeDL(flat_opts) as ydl:
        playlist_info = ydl.extract_info(PLAYLIST_URL, download=False)

    if not playlist_info or "entries" not in playlist_info:
        print("Failed to load ID playlist. Make sure you are logged into YouTube in your browser.")
        return

    entries = [e for e in playlist_info.get("entries", []) if e]
    total = len(entries)
    print(f"Found {total} liked videos. Checking items...\n")

    new_matches = 0
    still_missed = 0

    with (
        yt_dlp.YoutubeDL(meta_opts) as ydl,
        open(SONGS_FILE, "a", encoding="utf-8") as f_songs,
        open(MISSED_FILE, "w", encoding="utf-8") as f_missed,
    ):
        for index, entry in enumerate(entries, start=1):
            if index in already_matched:
                continue

            raw_url = entry.get("url") or ""
            video_id = entry.get("id") or ""

            if raw_url.startswith("http"):
                video_url = raw_url.replace("/shorts/", "/watch?v=")
            else:
                video_url = f"https://youtube.com/{video_id}"

            raw_title = entry.get("title") or "Unknown"
            print(f"[{index}/{total}] {raw_title[:40]}...")

            found_items = []
            source = ""

            card_songs = extract_youtube_music_cards(ydl, video_id, video_url)
            if card_songs:
                found_items.extend(card_songs)
                source = "Music Card/Short"

            if not found_items:
                video = ydl.extract_info(video_url, download=False)
                if video:
                    track = video.get("track")
                    artist = video.get("artist")
                    if track and artist:
                        cleaned = clean_song_text(f"{artist} - {track}")
                        if cleaned:
                            found_items.append(cleaned)
                            source = "Metadata"
                    else:
                        desc_songs = extract_from_description(video.get("description", ""))
                        if desc_songs:
                            found_items.extend(desc_songs)
                            source = "Description"

            if found_items:
                new_matches += 1
                f_songs.write(f"{index}. {raw_title}\n")
                for item in found_items:
                    print(f"   -> [{source}] {item}")
                    f_songs.write(f"   - {item}\n")
                f_songs.write("\n")
                f_songs.flush()
            else:
                still_missed += 1
                print(f"   -> Missed (logged to {MISSED_FILE})")
                f_missed.write(f"{index}. {raw_title} -> {video_url}\n")
                f_missed.flush()

    print(f"\nDone! Recovered {new_matches} new songs into {SONGS_FILE}.")
    print(f"Only {still_missed} unmatched videos remain in {MISSED_FILE}.")


if __name__ == "__main__":
    main()
