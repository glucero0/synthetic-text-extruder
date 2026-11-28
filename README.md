# Synthetic Text Extruder

An Android AI studio for creating and working with **text**, **images**, **video**, and **music** powered by Google Gemini — with built-in media editors, mixed-source research reports, Google Workspace tool integration, and a persistent local archive.

> **Platform focus — Android foldables (unfolded):** Synthetic Text Extruder is **no longer a desktop application**. It is now focused exclusively on **Android**, featuring a streamlined interface and numerous reliability, persistence, and workflow fixes. **Currently, the UI is optimized only for foldable devices with the main inner screen opened** (single-screen / cover-screen layouts are not yet targeted).

> **Work in progress.** This project is under active development. Features, APIs, config, and storage formats may change without notice. **Use at your own risk** — there is no warranty of any kind. You are responsible for API costs and any data you generate or store.

---

## Highlights & Streamlined Changes

- **Android-native hybrid architecture** — Runs an embedded Python 3.12 engine (Chaquopy) paired with an adaptive Android WebView shell, native Storage Access Framework (SAF) folder pickers, Android Share/Save sheet exports, and foreground-service keepalive for OAuth flows.
- **Single left-edge navigation rail** — Designed for the horizontal real estate of an unfolded foldable display (`Menu`, `Studio`, `Viewer`, `Archives`, `Image`, `Video`, `Prompts`, and `Settings`), eliminating duplicate top navigation bars.
- **Decluttered Creation Studio + dedicated Help screen** — Creation Studio keeps the prompt front and center with **⚡ CREATE**, **New Creation** (clears prompt fields, tools, and attached sources in one tap), and a **Help** button at the bottom that opens the dedicated Help guide. Attaching or importing files never injects filenames or unrequested text into your prompt.
- **Streamlined Archives (Lineage removed)** — Lineage graphs have been removed in favor of a fast, reliable **Archives** list with a per-item **`⋯` action menu**:
  - **Images & Videos:** `Use as Basis`, `Edit`, `Delete`
  - **Audio & Text:** `Use as Basis`, `Delete`
- **Explicit Settings persistence** — Settings sections (**Models**, **Generation**, **Workspace**, **Appearance**) use dedicated **Save** and **Revert** buttons backed by atomic writes inside Android app-private storage (`filesDir`), keeping API keys, OAuth tokens, and Archives intact across app restarts and in-place APK upgrades. Desktop-only storage folder pickers are hidden on Android.
- **Full live Gemini model catalog** — Refreshing models pulls down **all** models available to your Gemini API key (Gemini 3.x / 4, Gemini Omni Flash for text and video clips, Nano Banana image models, Lyria music models, Gemma, TTS, embeddings, and more), listing suggested models for each slot first followed by all other available models.
- **Touch-ready Image & Video Editors** — Includes explicit **Crop**, **Apply Crop**, and **Clear Crop** controls with touch-sized corner/edge handles, rotation, color and filter sliders, background transparency, and video segment splitting/reordering.

---

## Screens

| Screen | What it does |
| --- | --- |
| **Creation Studio** | Enter a prompt and tap **⚡ CREATE**. Studio classifies intent (report, text, image, video, music, OCR/transcription/UI layout extraction, or batch folder collection) and routes to your selected Gemini model slot. Tap **New Creation** to clear the prompt and all attached sources/tools, or **Help** for detailed usage notes. |
| **Viewer** | Displays generated or opened documents, illustrated reports, images, videos, audio tracks, PDFs, extracted text/transcripts, flipbooks, and UI layout JSON. Export files anywhere on your device via the Android Share / Save sheet. |
| **Archives** | Searchable, sortable catalog of everything you have generated or imported (`archives.json` + app-private `media/`). Tap an item to open it in Viewer, or use **`⋯`** for `Use as Basis`, `Edit` (image/video), or `Delete`. |
| **Image Editor** | Touch-friendly **Crop** / **Apply Crop** / **Clear Crop**, `90°` and free rotation, brightness/contrast/saturation/hue/sepia/blur/exposure/gamma/vignette/RGB tint, grayscale, B/W threshold, sharpen, and background removal. Save back to Archives, Save As via Android Share/Save, or Save and Send to Creator. |
| **Video Editor** | Live filter, rotation, and crop adjustments plus a segment timeline to split at the playhead, delete, or reorder clips. |
| **Prompt Editor** | Create, edit, and delete named prompt snippets that can be inserted at the cursor from Creation Studio's **Saved prompt** selector. |
| **Settings** | Configure **Models** (Gemini API key, Recommend Models, Refresh, and Text / Image / Video / Audio model pickers), **Generation** (Google Search grounding, two-pass verify, Use Tools default, search image OCR, YouTube captions, temperature, extra instructions), **Workspace** (Google OAuth JSON import & connection), and **Appearance** (light/dark theme, font, font size, sound). |
| **Help** | Reference guide for Creation Studio routing, mixed-source illustrated reports, folder collections, extraction prompts, and Gemini tools. |

---

## Creation Studio Workflows

### Sources, Folders & Collections
Use **Menu** (top of the left rail while on Creation Studio) or the **Sources** pane buttons (**Take Photo…**, **Add files…**, **Add folder…**, **Load Folder Recursively…**) to attach inputs:
- **Single image or video basis:** Describe an edit, animate an image into a video, compose music from an image, or prompt **extract the text** (OCR), **transcribe**, or **extract the layout** (UI element bounds + JSON, ready to recreate as HTML/CSS or an app).
- **Multiple sources (up to 12 in the tray):** **CREATE** gathers briefs from each attachment (image descriptions, video transcripts/stills, PDF/text extracts) and writes a cited, illustrated **Report** document that you can export as PDF, PNG, MD, or TXT.
- **Folder Collections (up to 100 files via Android SAF folder picker):** Large folders attach as a single **Collection** source for batch jobs — e.g., OCR every scan, apply filters across photos, skip ads and reconstruct a magazine PDF, build a flipbook, or create a contact sheet.
- **Source `⋯` menu:** Explicitly insert a quoted filename at the cursor (**Add filename to prompt**), copy the filename, or remove the attachment.

### Enable Tools & Google Workspace
Check **Enable Tools** in Creation Studio to switch into **Search** *(optional)* + **Tools** + **Tool Use** mode for text generations:
- **Workspace tools:** `search_gmail`, `search_drive`, `create_drive_file`, `read_google_doc`, `create_google_doc`, `edit_google_doc`, `list_calendar_events`, `create_calendar_event`, `edit_calendar_event`, `list_tasks`, `create_task`, `edit_task`
- **Web & app-workspace file tools:** `browse_web`, `read_text`, `write_text`, `read_json`, `write_json`

To connect Google Workspace on Android:
1. In [Google Cloud Console](https://console.cloud.google.com/), enable the Gmail, Drive, Docs, Calendar, and Tasks APIs and download your OAuth Client JSON (or an existing authorized `google_workspace_token.json`).
2. Open **Settings → Workspace** and tap **Import OAuth JSON…** to copy the credential into app-private storage.
3. If you imported an OAuth Client JSON, tap **Connect Google Workspace…** to complete sign-in in Chrome Custom Tabs.

---

## Getting Started on Android

### 1. Build or Download the APK
GitHub Actions ([.github/workflows/android.yml](.github/workflows/android.yml)) automatically builds `synthetic-text-extruder-android.apk` on pushes to `main` and publishes release APKs on `v*` tags.

To install or update over USB with `adb` **without wiping your saved settings, OAuth tokens, or Archives**, always use `install -r` (never uninstall first):

```bash
adb install -r synthetic-text-extruder-android.apk
```

### 2. Configure Gemini Models
1. Unfold your device so the app opens in its full inner-screen layout.
2. Open **Settings → Models**.
3. Paste your [Gemini API key](https://aistudio.google.com/apikey) and tap **Save**.
4. Tap **Recommend…** (Economical, Balanced, or Maximum quality) or **Refresh…** to pull down the full live model catalog for your key, pick your **Text**, **Image**, **Video**, and **Audio** models, and tap **Save**.

---

## Local Development & Tests

The shared Python backend and UI validation suite can be run locally with Python 3.11+:

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

python -m pip install -r requirements.txt
python -m pytest -q
```

To build the Android APK locally (requires JDK 17, Android SDK, and Python 3.12 for Chaquopy):

```bash
cd android
gradle :app:assembleRelease --no-daemon
```

---

## Data & Privacy

All app data on Android is stored locally inside the app's private data directory (`/data/user/0/com.synthetictextextruder.app/files`):
- `config.yaml` — saved model selections, generation preferences, and Gemini API key
- `.synthetic-text-extruder/` — imported Google Workspace OAuth client/token JSON
- `archives.json` & `media/` — generated and imported documents, images, videos, audio, and PDFs

Nothing leaves your device except the prompts, sources, and tool requests you send to Google Gemini / Google Workspace APIs.

---

## License

MIT — see [LICENSE](LICENSE). UI fonts are loaded from Google Fonts / Bunny Fonts under open-source licenses (OFL / Apache 2.0).
