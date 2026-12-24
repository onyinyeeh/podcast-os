# Learned rules

Read before every run. These override defaults. They may only make standards stricter or more specific (CLAUDE.md hard rule 7).

## Active rules
- **Maths:** check every calculation. (Sample "6 lessons" carousel said 10% of 10,000 is 100.)
- **Numbering:** never type slide numbers; the renderer numbers them. Number badges only where the WHOLE carousel is a list, starting on slide 2 (Onyi, 2026-11-30: c4/c8 numbered from slide 6/4). qc.py blocks it. (Sample Reme deck had three slides numbered 06.)
- **Names:** guest name, role and company only from guest.md. (Samples had "Gigi"/"Gigii", "Ajai - Ikhile"/"Ajai-Ikhile"; Lydia's transcript said "CoCreate" for CoCreate Square.)
- **CTA:** EPISODE for single episodes, ALL for cross-episode. Never "link in bio".
- **Proofread:** no doubled words. (Sample cover: "that helps you helps you discover".)
- **Quotes are verbatim.** Don't swap a word to make a quote read better; cut with an ellipsis instead. (Lydia c5: "And I say" was changed to "And they say"; QC blocked it.)
- **Misspoken framework names:** if a guest names a model wrongly (Lydia said "PESO" while describing PEST), keep it out of assets and flag it.
- **Don't repeat across episodes:** "connect your work to business results" was covered by Reme; rejected for Lydia.
- **Client results** (revenue figures, named outcomes) are flagged for guest approval before posting.

- **Carousel writing:** follow `system/carousel-writing.md` exactly (Onyi, 2026-11-29). Q&A and quote captions are checked verbatim by qc.py.
- **Photos fill the frame, text sits above the head (Onyi, 2026-11-30):** no blurred extension, no colour band, no extra zoom. Text must stay 40px above the measured head top (`ht`); split copy across slides rather than cut it. Details: design-system.md 'Photo fill and text placement'.
- **Quote reported speech (Onyi, 2026-11-29 the guest):** words someone else says or thinks, or lines the speaker would say to someone, go in quotation marks ("I need to be on Facebook...", "hey, let's do this campaign"). No invented lead-in words. See `carousel-writing.md` section 12.
- **Never cut meaning to make text fit (Onyi, 2026-11-30):** split across two slides instead; keep body text at 35px+ (about 40px as plain text). 24px was rejected. Keep the white boxes for card carousels.
- **Cover layout (Onyi, 2026-11-30):** podcast name top-left, title box below it with guest name and role inside, arrow bottom-right; inside slides have the podcast name at the bottom beside the arrow. Text always ends above the head.
- **Q&A carousels (Onyi, 2026-11-30, second version):** work as an editor: draft, stranger read-through, list every break, fix from the transcript in order (missing piece, reorder, light edit, one-line host bridge, cut), never import anything; if unfixable flag it, don't ship. Questions may be several if each is answered right after it and builds on the last. Include what he concludes when he asks the audience something. Light clarity edits to his captions are allowed (grammar, vague word -> referent, one word per idea, trim filler) but never new ideas; edited slides carry `"original"` (must be verbatim in the transcript) and every carousel gets `edit_log`; `tools/qa_notes.py` writes `output/qa-edit-notes.md`. Full rules: `carousel-writing.md` section 13.
- **Quote cards (Onyi, 2026-11-30):** cut-out edges must look clean, not like a rough edit: `cutout.py` uses BiRefNet-portrait plus `crisp()` (steepened matte, main person only, 3px shave, edge recolour); never fall back silently without saying so. Quote-card quotes follow the same rule as carousels: one clean run of his words, no '...' joining fragments (drop filler like 'right?' instead).
- **Slide headlines (Onyi, 2026-11-29):** story and Q&A carousels have NO headlines (connectives carry the story); numbered carousels may have headlines, which must state the slide's point in the speaker's words, never label a topic, repeat a pattern, or tease. Full rules: `carousel-writing.md` section 11. qc.py flags repeated openings and label-style headlines.
- **Story flow (Onyi, 2026-11-28 the guest):** every carousel is one story. Each slide leads into the next with connectives; each slide ladders up to the topic; groundwork comes before examples; no slide without a link to the rest. See voice.md.
- **Cover byline under the headline, no eyebrow, no format tags (Onyi, 2026-11-28).** (The earlier 'never crop, show photos whole' rule is superseded by the photo-fill rule below: wide photos fill the frame, sides trimmed, but never zoomed into the face.)
- **Titles given by Onyi** override anything generated (the guest episode: "What Does It Take to Grow a Business and Stay Competitive?").

## Watch list
(Problems seen once. A second occurrence promotes them to Active rules.)
- 2026-11 the guest: speaker-pack thank-you note drafted with a claim about what Onyi did afterwards ("I've been telling people…") that isn't in the transcript. Don't write host actions.
- 2026-11 the guest: a guest remark addressed to the host ("makes no sense to you") was widened to "most people". Keep paraphrases no broader than what was said.
- 2026-11 the guest: host-supplied words ("referral") nearly got attributed to the guest. Check each slide's wording against the guest's own turns.

- 2026-11 the guest: wide webcam stills put the face ~58% down the frame, so text cards covered the mouth. frames.py now crops headroom (lift_face) and keeps an uncropped full-NN.jpg for cut-outs. Check the face is clear of text on every slide.

## Audience evidence
(Filled automatically when exports appear in library/performance/.)
- Watch: a render check that reads 0 problems is not proof. The face-clearance check silently did nothing because one measurement (`fh`) was never passed to the template; always look at slides, and test a check on a known-bad case.
