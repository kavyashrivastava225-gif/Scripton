# Scripton

Scripton turns public YouTube videos and Instagram Reels into timestamped transcripts. Paste a link, extract the transcript, copy it or download a text file, then start another transcription. Visitors do not need an account and there is no payment flow.

## Features

- YouTube caption extraction for available manual and auto-generated captions
- Optional local Instagram Reel transcription with a faster-whisper speech model
- Timestamped, selectable transcript text
- Copy transcript, copy without timestamps, and download as TXT
- Responsive interface based on the supplied Scripton design
- Temporary media cleanup after Instagram processing
- No application database, accounts, or transcript history

## How it works

The browser sends the video URL to the FastAPI app server. For YouTube, the server retrieves available captions. For an accessible public Instagram Reel on a locally hosted app with the optional speech model installed, it downloads the media to a temporary directory and transcribes the audio locally with faster-whisper. The server returns the transcript to the browser. Temporary Reel media is deleted when processing ends. The application does not save transcripts to a database or retain a history.

The hosting provider may still process basic connection and service logs. Public video platforms can block automated access, so a link that is public in a browser is not guaranteed to be downloadable by the server.

## Supported links and limits

YouTube videos, Shorts, and `youtu.be` links are supported when captions are available. This version does not run speech recognition for YouTube videos without captions.

Instagram speech transcription is disabled on the Vercel hosted MVP because the model exceeds Vercel function size limits. To run Instagram transcription locally, install FFmpeg and run `pip install -r requirements-local.txt` after installing `requirements.txt`. Public Reels only are supported; private, restricted, or inaccessible Reels return an error. Reel processing is limited to 20 minutes and 100 MB, and the server handles one Instagram transcription at a time. The first Instagram request downloads the faster-whisper `base` model, about 150 MB, and runs it on the CPU.

## Run locally on Windows

Requires Python 3.10 or newer and internet access.

```powershell
cd "D:\personal projects\Scripton"
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m uvicorn main:app --reload
```

Open http://127.0.0.1:8000. YouTube captions are retrieved when a request is made. For local Instagram Reel transcription, also install FFmpeg and run `pip install -r requirements-local.txt`. The speech model downloads on the first Instagram request. The hosted Vercel MVP supports YouTube captions; Instagram speech transcription needs a larger host and is disabled there. Vercel deployments use Python 3.12. The page and static assets are served by FastAPI and the Vercel CDN.

## Deploy to Vercel

Import the public Scripton repository with its root directory set to the repository root. Vercel detects the FastAPI app in `main.py`, installs the lightweight `requirements.txt`, and uses Python 3.12 from `.python-version`. Instagram speech model dependencies are intentionally kept out of Vercel because they exceed its function size limit. No environment variables or build command are required. Static browser files live under `public/assets` and are mounted at `/assets`.

## Other Python hosts

This is a small, single-process FastAPI application. A Python web host can install dependencies with `pip install -r requirements.txt` and start the service with:

```text
uvicorn main:app --host 0.0.0.0 --port $PORT
```

The host needs outbound internet access, enough memory and disk for the local speech model, and permission to retrieve public video media. Free hosts may sleep when idle, have limited CPU and bandwidth, or restrict media downloads. Test both platform paths on the chosen host before sharing it widely.

## Project files

- `index.html` contains the page structure
- `public/assets/styles.css` and `public/assets/reference.css` contain the responsive visual design
- `public/assets/app.js` handles platform selection, extraction requests, transcript display, copy, and download
- `backend.py` serves the page and handles transcript extraction. It exposes only browser assets under `/assets`.
- `requirements.txt` lists the Python dependencies
- `public/assets/background.jpg` is the supplied gradient background
- `.env.example` documents that no API keys are needed

## License

No license has been added yet. Ask the project owner before reusing or redistributing this code.

