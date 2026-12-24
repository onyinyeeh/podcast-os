---
description: Turn whatever is in the inbox into finished content. No questions asked.
---
Look in `inbox/`.

**If it contains a transcript** (a .txt, with or without videos and guest.md):
1. Create `episodes/<yyyy-mm>-<guest-first>-<guest-last>/` using the guest's name from guest.md or the transcript.
2. Move everything from `inbox/` into it. Rename the transcript to `transcript.txt`. Rename videos by best guess: the edited episode → `final.mp4`, the guest's own track → `guest-raw.mp4`, Onyi's track → `host-raw.mp4` (log your guesses in the run report).
3. Run the full pipeline in CLAUDE.md on that folder, every step, including learning.

**If it contains only videos:** move them into the most recent episode in `episodes/`, rename as above, then run pipeline steps 7 to 13 (photos, clips, designs, checks, report, learning). Keep the existing copy unless a check finds a problem.

**If it's empty:** say "The inbox is empty. Drop the transcript in the inbox folder, then type /go." and stop.

Never ask questions. Finish with the 5-line summary.
