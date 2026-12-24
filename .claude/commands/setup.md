---
description: One-time setup: install what the Podcast OS needs and check it works
---
Set up this computer to run the Podcast OS. Explain each step to Onyi in one plain sentence as you go; don't ask her technical questions.

1. Check `python --version` (or `python3`/`py`). If Python 3.10+ is missing: on Windows run `winget install -e --id Python.Python.3.12`; on Mac run `brew install python`. Tell her to restart VS Code if the command isn't found after installing.
2. Check `ffmpeg -version`. If missing: Windows `winget install -e --id Gyan.FFmpeg`; Mac `brew install ffmpeg`.
3. `pip install -r requirements.txt`
4. `python -m playwright install chromium`
5. Test: `python tools/render.py episodes/_template-test` then view `episodes/_template-test/output/designs/t1-dark/4x5/01.png` to confirm it looks right.
6. Test the cut-out model (first run downloads about 176 MB, plus a second cleaner model of about 1 GB (BiRefNet) that gives clean hair and hand edges on the quote cards; this can take several minutes once; if it can't be downloaded, the tool falls back to the small model): create a short test video from `samples-test/reme-1.png` with ffmpeg in a temp folder, run `tools/frames.py` and `tools/cutout.py` on it, then delete the temp folder.
7. Finish with: "Setup done. Each episode: drop the transcript in the inbox folder, then type /go."
