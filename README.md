# Synthetic Text Extruder

A cross-platform AI studio for **PC (tested on Windows)** and **Android** for creating and working with **text**, **images**, **video**, and **music** powered by Google Gemini — with built-in media editors, mixed-source research reports, Google Workspace tool integration, and a persistent local archive.

> **Platform support — PC (Windows) & Android:** Synthetic Text Extruder runs natively as a desktop application on **PCs (tested on Windows)** and as a mobile app on **Android** (foldables and phones). Both platforms share the same Python core and UI workflows, pairing a desktop `pywebview` + `ffmpeg` stack on Windows with an embedded Chaquopy Python 3.12 + Android `WebView` + Media3 stack on Android. *(On Android, the layout was originally tuned for unfolded foldables and includes compact rules for single-screen phones, with ongoing Android polish underway — see [Known Issues & Current Development Focus](#known-issues--current-development-focus) below.)*

> **Work in progress.** This project is under active development. Features, APIs, config, and storage formats may change without notice. **Use at your own risk** — there is no warranty of any kind. You are responsible for API costs and any data you generate or store.

---

## Highlights

- **Cross-platform hybrid architecture:**
  - **PC (tested on Windows):** Runs in a single-window `pywebview` desktop shell (Edge WebView2) with native file/folder dialogs, an `ffmpeg` video processing pipeline, built-in PDF viewing and Voice Reader support, and full local filesystem/shell tool options.
  - **Android:** Runs an embedded Python 3.12 engine (Chaquopy) paired with an adaptive Android `WebView` shell, Media3 video processing bridge, native Storage Access Framework (SAF) folder pickers, Android Share/Save sheet exports, and foreground-service keepalive for OAuth flows.
- **Single left-edge navigation rail (PC & Android)** — Quick access to the contextual `File` menu at the top, followed by `Studio`, `Archives`, `Viewer`, `Image`, `Video`, `Prompts`, and (pinned at the bottom) `Settings` without duplicate top navigation bars.
- **Decluttered Creation Studio + dedicated Help screen** — Creation Studio keeps the prompt front and center with **⚡ CREATE**, **New Creation** (clears prompt fields, tools, and attached sources in one tap), and a **Help** button at the bottom that opens the dedicated Help guide. Attaching or importing files never injects filenames or unrequested text into your prompt.
- **Streamlined Archives** — Fast, searchable **Archives** catalog with a per-item **`⋯` action menu**:
  - **Images & Videos:** `Use as Basis`, `Edit`, `Delete`
  - **Audio & Text:** `Use as Basis`, `Delete`
- **Explicit Settings persistence** — Settings sections (**Models**, **Generation**, **Workspace**, **Appearance**) use dedicated **Save** and **Revert** buttons backed by atomic writes (`config.yaml` in the project directory on PC, or inside app-private `filesDir` on Android), keeping API keys, OAuth tokens, and Archives intact across restarts and in-place APK upgrades.
- **Full live Gemini model catalog** — Refreshing models pulls down **all** models available to your Gemini API key (Gemini 3.x / 4, Gemini Omni Flash for text and video clips, Nano Banana image models, Lyria music models, Gemma, TTS, embeddings, and more), listing suggested models for each slot first followed by all other available models.
- **Mouse- & touch-ready Image & Video Editors** — Includes explicit **Crop**, **Apply Crop**, and **Clear Crop** controls with interactive corner/edge handles, rotation, color and filter sliders, background transparency, and video segment splitting/reordering.

---

## Screens

| Screen | What it does |
| --- | --- |
| **Creation Studio** | Enter a prompt and click/tap **⚡ CREATE**. Studio classifies intent (report, text, image, video, music, OCR/transcription/UI layout extraction, or batch folder collection) and routes to your selected Gemini model slot. Use **New Creation** to clear the prompt and all attached sources/tools, or **Help** for detailed usage notes. |
| **Archives** | Searchable, sortable catalog of everything you have generated or imported (`archives.json` + local `media/`). Select an item to open it in Viewer, or use **`⋯`** for `Use as Basis`, `Edit` (image/video), or `Delete`. |
| **Viewer** | Displays generated or opened documents, illustrated reports, images, videos, audio tracks, PDFs, extracted text/transcripts, flipbooks, and UI layout JSON. Send any item to Creation Studio via `Use as Basis`, or export files via native Save dialogs on PC or the Android Share / Save sheet. |
| **Image Editor** | Interactive **Crop** / **Apply Crop** / **Clear Crop**, `90°` and free rotation, brightness/contrast/saturation/hue/sepia/blur/exposure/gamma/vignette/RGB tint, grayscale, B/W threshold, sharpen, and background removal. Save back to Archives, Save As, or Save and Send to Creator. |
| **Video Editor** | Live filter, rotation, and crop adjustments plus a segment timeline to split at the playhead, delete, or reorder clips (`ffmpeg`-backed on PC; Media3-backed on Android). Save back to Archives, Save As, or Save and Send to Creator. |
| **Prompt Editor** | Create, edit, and delete named prompt snippets that can be inserted at the cursor from Creation Studio's **Saved prompt** selector. |
| **Settings** | Configure **Models** (Gemini API key, Recommend Models, Refresh, and Text / Image / Video / Audio model pickers), **Generation** (Google Search grounding, two-pass verify, Use Tools default, search image OCR, YouTube captions, temperature, extra instructions), **Workspace** (Google OAuth JSON import & connection), and **Appearance** (light/dark theme, font, font size, sound, plus storage folder selection on desktop). |
| **Help** | Reference guide for Creation Studio routing, mixed-source illustrated reports, folder collections, extraction prompts, and Gemini tools. |

---

## Creation Studio Workflows

### Sources, Folders & Collections
Use **File** (top of the left rail while on Creation Studio) or the **Sources** pane buttons (**Add files…**, **Add folder…**, **Load Folder Recursively…**, plus **Take Photo…** on Android) to attach inputs:
- **Single image or video basis:** Describe an edit, animate an image into a video, compose music from an image, prompt **summarize** / **describe** (or ask a question about the clip/image to watch both visual scenes and audio into a Report), or prompt **extract the text** (OCR), **transcribe** (audio-only speech transcript), or **extract the layout** (UI element bounds + JSON, ready to recreate as HTML/CSS or an app).
- **Multiple sources (up to 12 in the tray):** **CREATE** gathers multimodal briefs from each attachment (full video visual + audio descriptions, image descriptions, audio transcripts, PDF/text extracts) and writes a cited, illustrated **Report** document that you can export as PDF, PNG, MD, or TXT.
- **Folder Collections (up to 100 files via native desktop folder picker or Android SAF):** Large folders attach as a single **Collection** source for batch jobs — e.g., OCR every scan, apply filters across photos, skip ads and reconstruct a magazine PDF, build a flipbook, or create a contact sheet.
- **Source `⋯` menu:** Explicitly insert a quoted filename at the cursor (**Add filename to prompt**), copy the filename, or remove the attachment.

### Enable Tools & Google Workspace
Check **Enable Tools** in Creation Studio to switch into **Search** *(optional)* + **Tools** + **Tool Use** mode for text generations:
- **Workspace tools:** `search_gmail`, `search_drive`, `create_drive_file`, `read_google_doc`, `create_google_doc`, `edit_google_doc`, `list_calendar_events`, `create_calendar_event`, `edit_calendar_event`, `list_tasks`, `create_task`, `edit_task`
- **Web & local file tools:** `browse_web`, `read_text`, `write_text`, `read_json`, `write_json` (plus `execute_powershell` on Windows)

To connect Google Workspace (PC or Android):
1. In [Google Cloud Console](https://console.cloud.google.com/), enable the Gmail, Drive, Docs, Calendar, and Tasks APIs and download a **Desktop app** OAuth Client JSON (or reuse an existing authorized `google_workspace_token.json`).
2. Open **Settings → Workspace** and click/tap **Import OAuth JSON…** to copy the credential into local app storage.
3. If you imported an OAuth Client JSON, click/tap **Connect Google Workspace…** to complete sign-in in your system browser (PC) or Chrome Custom Tabs (Android).

---

## Getting Started

### Option A: Run on PC (Tested on Windows)
Requires **Python 3.11+** (and `ffmpeg` on your `PATH` for Video Editor exports/processing; Windows builds include Microsoft Edge WebView2 by default for `pywebview`):

```powershell
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt

# Launch the desktop app
python -m synthetic_text_extruder
```

*(You can also install the package in editable mode with `python -m pip install -e .` and run `synthetic-text-extruder`.)*

### Option B: Run on Android
GitHub Actions ([.github/workflows/android.yml](.github/workflows/android.yml)) automatically builds `synthetic-text-extruder-android.apk` on pushes to `main` and publishes release APKs on `v*` tags.

To install or update over USB with `adb` **without wiping your saved settings, OAuth tokens, or Archives**, always use `install -r` (never uninstall first):

```bash
adb install -r synthetic-text-extruder-android.apk
```

### Configure Gemini Models (PC & Android)
1. Open **Settings → Models** *(on foldable phones, unfold your device for the full inner-screen layout)*.
2. Paste your [Gemini API key](https://aistudio.google.com/apikey) and click/tap **Save**.
3. Click/tap **Recommend…** (Economical, Balanced, or Maximum quality) or **Refresh…** to pull down the full live model catalog for your key, pick your **Text**, **Image**, **Video**, and **Audio** models, and click/tap **Save**.

---

## Local Development & Tests

Run the shared Python backend and UI validation suite locally with Python 3.11+:

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

python -m pip install -r requirements.txt -r requirements-dev.txt
python -m pytest -q
```

To build the Android APK locally (requires JDK 17, Android SDK, and Python 3.12 for Chaquopy):

```bash
cd android
gradle :app:assembleRelease --no-daemon
```

---

## Data & Privacy

All app data is stored locally on your device:
- **On PC (Windows):** Stored in the project root (or your configured desktop storage directory) — `config.yaml`, `.synthetic-text-extruder/` (Google Workspace OAuth JSON), `prompts.json`, `archives.json`, and `media/`.
- **On Android:** Stored inside the app's private data directory (`/data/user/0/com.synthetictextextruder.app/files`) — `config.yaml`, `.synthetic-text-extruder/`, `prompts.json`, `archives.json`, and `media/`.

Nothing leaves your PC or phone except the prompts, sources, and tool requests you send to Google Gemini / Google Workspace APIs.

---

## Known Issues & Current Development Focus

While the core application works well on both **Windows PCs** (`pywebview` shell, `ffmpeg` pipeline, and full automated test suite passing) and **Android** (Chaquopy Python 3.12 server, Media3 video bridge, and adaptive mobile styles), **the developer is actively working through the following known issues and platform gaps — with a primary focus on Android**:

### 1. Confirmed Android Bugs
- **Sharing files *into* the app from Android's Share Sheet:** The app registers `ACTION_SEND` and `ACTION_SEND_MULTIPLE` intent filters and appears in the Android Share target list, but incoming shared files are not yet handled in `MainActivity`.
- **Blank inline PDF previews on Android:** Viewer and Studio Sources embed PDFs with `<iframe>`, which renders natively in Edge WebView2 on Windows but displays blank in Android System `WebView`.
- **Backgrounding during long generations:** Long-running Gemini jobs (such as multi-minute Veo videos, Lyria music tracks, or batch Collection jobs) can stall on Android 14/15 if you switch apps or lock the phone, because the foreground keepalive service and Android 13+ notification permission are currently only activated during Google Workspace OAuth.

### 2. Android Phone (Single-Screen) UX & Platform Differences
- **Compact phone layout squeeze in Image & Video Editors:** On narrow phone screens (`< 680dp`), the stacked editor controls reserve a fixed height while the left navigation rail stays pinned at `72px`, crowding the preview canvas on smaller displays or in landscape/portrait phone postures.
- **Android Back gesture behavior:** Swiping Back currently exits the app instead of returning to the previous screen or dismissing open modals/dialogs.
- **Large video import/export memory limits (~58 MB):** Android file picking and Video Editor `Save As…` currently transfer files as Base64 strings over the local RPC bridge (`80 MiB` payload limit), capping raw video transfers around ~58 MB and creating memory pressure on larger clips.
- **Feature parity differences vs. Windows:**
  - *Video Editor filters:* `Sharpen` and `Vignette` work via `ffmpeg` on Windows but are not yet applied in Android's Media3 video effects bridge.
  - *Voice Reader:* `File → Voice Reader` (`window.speechSynthesis`) works in Windows WebView2 but is unsupported in Android System `WebView`.
  - *Local file tools:* On Android, relative paths in `read_text`, `write_text`, `read_json`, and `write_json` map to app-private `files/workspace/` while `/sdcard/...` paths are blocked by Scoped Storage (tool descriptions still prompt for absolute paths). `execute_powershell` is Windows-only and hidden on Android.
  - *Backups & APK signing:* `android:allowBackup="false"` means uninstalling the app wipes local Archives and keys, and CI builds without a persistent release keystore generate per-build debug keys that prevent `adb install -r` updates across different builds.

### 3. Shared Issues (Windows & Android)
- **No automatic PC ↔ Android sync:** Each device maintains its own local storage, and `Archives → File → Export All…` currently exports `archives.json` metadata/text only without bundling binary `media/` files.
- **Seeking in large local videos/audio:** The local media HTTP server advertises `Accept-Ranges: bytes` without serving HTTP `206 Partial Content` byte ranges, so scrubbing into unbuffered parts of large media files can stall or restart playback on both platforms.
- **Cancelling Google Workspace OAuth mid-flow:** Closing the browser or Custom Tab during Google sign-in without completing consent leaves the app waiting on an uncancellable `"Opening Google sign-in…"` busy modal until restarted *(Tip for Android OAuth: use a **Desktop app** OAuth client JSON or import an existing `google_workspace_token.json` directly)*.

---

## License

MIT — see [LICENSE](LICENSE). UI fonts are loaded from Google Fonts / Bunny Fonts under open-source licenses (OFL / Apache 2.0).
