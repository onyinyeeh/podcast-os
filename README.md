# Podcast OS

An automated content system for **The EarlyStage Marketer Podcast**. Drop in an episode transcript and photos, type `/go` in Claude Code, and it produces the finished assets: carousels as PNGs in the show's brand style, quote cards, snippet clips, captions and a speaker pack Word doc for the guest.

I built it to stop hand-building every carousel in Canva.

## What it makes
- **Carousels**, one PNG per slide, in folders named by topic, ready to upload
- **Quote cards**, with clean cut-outs of the guest
- **Snippet clips** cut from the episode video
- **Captions** and episode **titles**
- **Speaker pack** (`.docx`): a thank-you note plus posts in the guest's voice

## How it works
Claude Code does the thinking (reading the transcript, writing the copy, editing it like a reviewer). Python scripts do the mechanical work. Nothing ships if it fails QC.

1. Read the transcript once and write an analysis
2. Titles, then an opportunity bank of every distinct idea
3. Editor pass: score ideas against a rubric, drop repeats
4. Write carousels, quote cards, captions and the speaker pack
5. Media: extract frames, cut out the guest, cut clips
6. Render slides with Playwright from an HTML template
7. Automated QC, then a second editor pass
8. Run report and library update

## The rules it follows
- The transcript is the only source of truth: no invented quotes or stats
- Guest details come from `guest.md`, never the transcript
- Carousel copy is the speaker's own words, in first person, written as prose first and then split into slides
- Photos fill the whole slide and are never blurred. Text never covers the face
- Text is never cut to fit. It is split across two slides
- Q&A carousels are edited, not assembled: every answer slide answers the question before it
- Every piece of feedback becomes a permanent rule in `system/learned-rules.md`, and QC checks are added where a script can catch the problem

The full rules are in `CLAUDE.md` and `system/`.

## Layout
| Folder | What's in it |
|---|---|
| `system/` | Writing, design and rubric rules |
| `templates/` | The slide template (`slides.html`) |
| `tools/` | Pipeline scripts: frames, cut-outs, clips, render, QC, speaker pack |
| `library/` | Banks of past ideas, quotes and resources |
| `.claude/commands/` | `/go` and `/setup` |
| `episodes/` | One folder per episode (kept off GitHub: guest material) |

## Use it
1. Open the folder in VS Code with Claude Code and run `/setup` once
2. Put a transcript and photos in `inbox/`
3. Run `/go`

See `START-HERE.md` for the non-technical walkthrough. Dependencies are in `requirements.txt`. The cut-out model downloads about 1GB on first use.

## Note
Episodes, guest photos, videos and the sample designs are not in this repo.
