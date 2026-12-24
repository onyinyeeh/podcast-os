# Design system

All designs come from `templates/slides.html`. Never edit copy there; copy lives in each episode's JSON. Brand: Bricolage Grotesque (headlines), Inter (body), marigold `#feab32` highlight, orange-red `#d34200` CTA keyword, creams `#fffef7` `#f1e3b9`, badge brown `#7a5218`, maroon pill `#651f00`, grey pill `#7a7a76`, gold bars `#794c00`→`#795300`, cracked CTA base `#f2b531`, text `#fffef7` (pure white only on quote-collection), black `#000`. Renders at 1080×1350 (Instagram, LinkedIn, Threads, X) and 1080×1920 (TikTok), plus a LinkedIn PDF.

Reference looks: `episodes/_template-test/output/designs/` (rebuilt from the published Reme and Gigii carousels) and the originals summarised below.

## Colour rule (never break)
**Colours always come from the published samples in `samples/`, never invented.** Every colour in `templates/slides.html` was measured from a sample PDF; to add or change one, open the sample, measure the pixel value and use that. There is no green brand colour: the old deep green fallback was invented and has been removed.
When a slide has no photo, the background is that template's own sample tone (the dark brown-grey the shaded photo gives the overlay and statement templates, the sample's bright photo tone for light-card, and so on), defined in the `FB` table in `templates/slides.html`. The shade layer is skipped in that case because those tones are already darkened. Text must stay readable on it: white text only on the dark tones, black on cream cards.

## Onyi's design decisions (2026-11-28, override anything above that disagrees)
- **Photos:** SUPERSEDED by 'Photo fill and text placement' at the end of this file (wide photos now fill the whole frame; no fade or blurred extension). Make sure photos are at least ~1600px wide.
- **No coloured band under the photo:** below the picture the bottom strip of the same photo is stretched, blurred and darkened, so the photo carries on. Never a flat colour block.
- **Quote card cut-out:** plain cut-out (no hole filling, soft edge), black and white, on the paper textures in `assets/props/quote-bg-*.png` (taken from Onyi's own designs).
- **Cover byline:** the guest's name and role sit beneath the cover headline in every template (no name label at the top). No eyebrow/kicker line above headlines.
- **Cover tag:** the old format tags (STEAL THE PLAN, STEAL THE FRAMEWORK, SINGLE INSIGHT) are retired. Use `"tag"`: LEARN MORE, KEEP READING, SWIPE TO LEARN, READ ON; vary them. Never print a format name on a slide.
- **Q&A, cover-less (`qa-captions`):** starts straight on Onyi's question over her full-page photo (`{"kind":"ask","caption":"…","photo":"host"}`), then the guest's answers over their full-page photo (`{"kind":"answer","caption":"…","photo":0}`). Add `"who":"Name, role"` to the first answer. Captions are verbatim (fillers removed), under ~170 characters. Look for these whenever Onyi asks a strong question: aim for 2 or 3 per episode.
- **Q&A with cover (`split-qa`):** the cover's arrow button never covers text. Slides where Onyi is silent use the guest as the only photo.
- **Quote cards (`quote-square`, 1200x1200):** two designs alternate. A: orange background, white text. B: cream background, orange-red text. Both have the black-and-white cut-out on an orange-red box (`#d34300`), a large white opening quote mark, the quote in capitals, then name, role and (italic) the book line from guest.md. Use 4-6 short quotes.

## Templates

| Template | Look | Slide kinds |
|---|---|---|
| `dark-overlay` | Full-bleed guest photo, darkened. Name label top left on cover, big white headline with yellow highlight, brown scalloped number badge, grey podcast pill, black arrow | `cover` (kicker, headline, tag), `step`/`lesson` (numbered: headline, body, closing), `note`/`point` (unnumbered) |
| `dark-statement` | Same base with gold bars, maroon pill, "Name said:" | `cover` (headline), `quote` (said, headline = verbatim quote, body), `point` |
| `light-card` | Bright photo, cream boxes, cream pill top right, orange chevron | `cover` (kicker, headline, tag), `point`/`step` (headline, body, closing), `stack` (title, items[{t,s}]) |
| `split-qa` | Two stacked frames with caption pills | `cover` (headline, tag, photo_top, photo), `qa` (top, bottom, photo_top, photo, caption_color) |
| `split-mono` | Guest in colour on top, other person black-and-white below, dark text band, logo | `cover`, `lesson` (numbered: headline, body; photo, photo_bottom) |
| `quote-collection` | Darkened photo, thin huge headline, italic number | `cover`, `quote` (headline, quote, name, role, episode) |
| `resources` | Billboard cover; photo + grey card with highlighted quote | `cover` (headline, kicker), `resource` (quote, attribution) |
| `quote-card` | Orange, tilted paper note with tape, guest cut-out bottom right | made from `quote-cards.json` |
| `cta-dotted` / `cta-cracked` | End slides, added automatically | never written by hand |

A slide can switch template with `"template": "<name>"` (e.g. a resources cover inside a collection).

## Format → template

| Format | Default | Alternate | CTA |
|---|---|---|---|
| Steal the Plan | dark-overlay | light-card | cta-dotted |
| Steal the Framework | light-card | split-qa (cover + Q&A) | cta-dotted |
| Lessons | dark-overlay | split-mono | cta-dotted / cta-cracked |
| Single Insight | dark-statement | dark-overlay | cta-dotted |
| Story-led | split-qa | split-mono | cta-cracked |
| Quote Collection | quote-collection | — | cta-dotted, keyword ALL |
| Resources | resources | — | cta-dotted, keyword ALL |

**Rotation:** within one episode, use at least 3 different templates, and don't give the same template to two carousels that sit next to each other in the posting order. Use the alternate when the default is taken.

## Copy limits (stay under these; the renderer shrinks text but blocks if it still doesn't fit)

| Where | Max characters |
|---|---|
| dark-overlay cover headline | 75 (kicker 45) |
| dark-overlay step headline / body | 45 / 230 |
| dark-statement quote headline | 130 |
| light-card cover headline / kicker | 70 / 45 |
| light-card point headline / body / closing | 40 / 170 / 60 |
| split-qa caption (each) | 130 |
| split-mono headline + body | 190 |
| quote-collection quote | 320 |
| resources quote | 300 |
| quote card | 140 |

Highlight 1–3 words per headline with `{curly braces}`: the words that carry the idea. Never highlight more than one phrase per headline.

## Carousel JSON (`output/carousels/<id>.json`)

```json
{
  "id": "c1-framework",
  "format": "steal-the-plan",
  "template": "dark-overlay",
  "cta_template": "cta-dotted",
  "cta_keyword": "EPISODE",
  "source": "30:07–53:48",
  "slides": [
    {"kind": "cover", "headline": "A narrative people actually {understand}", "tag": "LEARN MORE", "photo": 0},
    {"kind": "step", "headline": "Listen before you say {anything}", "body": "…", "photo": 0}
  ]
}
```

- `photo`: index into the carousel's `photos` list. Leave `photos` out and the renderer picks the best frame automatically. `"host"` = Onyi's photo.
- Optional: `"name_label": false` (no name box on cover), `"status": "rejected"` (skip), `"flag": "…"` (shown in run report), `"photo_pos": "50% 30%"`, `"shade": 0.6` (0.35–0.8, darker photos need less).
- The CTA slide and slide numbers are added automatically.

## Quote cards (`output/quote-cards.json`)

```json
{"cards": [{"id": "q1", "quote": "A cultural issue is a narrative issue.", "source": "56:39"}]}
```
Cut-out: `frames/cutout-01.png` is used automatically if it exists.

## When there's no video
Slides render on the template's own sample-tone background (see Colour rule). That's acceptable to ship but flag it in the run report so Onyi can drop the videos in the inbox and type `/go`.

## Photo fill and text placement (Onyi, 2026-11-30, override anything above that disagrees)
- **Wide photos fill the whole slide** (scaled to the slide height, sides trimmed, face kept in view). No blur, no colour band, no second photo. This is how Canva does it and it stays sharp. Never zoom further than this.
- **Text goes in the empty space above the head.** `frames.py` measures the top of the head (`ht`) for every photo; the renderer keeps all text at least 40px above it. The face detector's own "face top" starts at the forehead, so never use it for this.
- **Text-heavy carousels use only photos with room above the head** (`ht` >= 0.35). Q&A carousels use all photos; when the speaker's head is high in the frame (the host), the caption goes below the face instead.
- **If copy doesn't fit above the head, split it across two slides.** Never cut meaning and never shrink text below readable size (body 35px+ in cards, 39-43px as plain text). The renderer flags "runs down into the face".
- **Covers (white-box layout):** podcast name pill top-left, title box below it (headline 56px, guest name and role inside the box), arrow button bottom-right. No tag text. **Inside slides:** podcast name pill moves to the bottom-left next to the arrow.
- **Number badges** (01, 02...) only when the whole carousel is a list. They must start on slide 2. qc.py blocks otherwise.
