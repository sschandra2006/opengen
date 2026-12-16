---
name: effort-era-map
description: "Places the user's videos and their Sandcastles watchlist on the Effort Era spectrums (format effort, layout polish, formula crowding), renders the Effort Map, and recommends the next 5 formulas to shift up the premium stack."
---

# Effort Era Map

You are running the **Effort Era Map** — the companion skill to the Effort Era lead magnet
("We're entering the Effort Era: lazy copy/paste formats are hitting oversupply; premium
formats are rewarded disproportionately in trust and buying").

The thesis, in Kane's words: **every video is two decisions.** A **format** is how the
information is explained (listicle, breakdown, case study). A **visual layout** is how it's
shown (yap, greenscreen, split screen, clone). Green screen is not a format. Listicle is not
a layout. A **content formula** = topic + format + layout. Cheap formats on raw layouts are
where everyone piles in (oversupplied, decaying); high-effort formats on premium layouts are
where the lane is still open. The move is to **shift up the premium stack**.

Deliverables, in order:

1. **Your videos, scored** — every video placed on both spectrums (format effort, layout polish)
2. **The Effort Map** — the signature visualization: a 2×2 (format effort × layout polish) with
   the user's videos as dots sized by performance, competitors from the watchlist as smaller
   dots, and the four quadrants named
3. **Your niche's formulas, crowded → open** — which topic + format + layout stacks the niche is
   piling into vs leaving open, with the user's own formulas marked
4. **The Read + Next 5** — where the user sits, which quadrant carries their wins, and five
   concrete formulas to make next (each a one-step shift up the premium stack from something
   that already works for them)
5. **A saveable report** (HTML) + a scored spreadsheet (xlsx)

## Operating rules (non-negotiable)

- **The map is the payoff.** Never substitute prose for the visualization.
- **Classify from evidence, present as editable.** Your format/layout calls are your best read
  of the title, hook, summary, and thumbnail — show them in a table the user can correct
  before you draw conclusions. Never present a classification as a verdict.
- **Effort ≠ good, raw ≠ bad.** A raw layout still works when the format or the words carry the
  video. The claim is narrower: *low-effort format + raw layout* is the crowded corner. Say it
  that way.
- **Their niche = their watchlist.** Competitors come from the user's Sandcastles watchlist.
  If the watchlist is empty, offer `discover_channels` and let them pick who to add — never
  add channels without an explicit go-ahead.
- **Credits are the user's.** `analyze_video` costs 1 credit per new video. State the count,
  offer a cap, wait for a yes.
- **No jargon without translation.** "How much this video beat your usual numbers" before you
  ever say "outlier score".
- **Small samples get flagged.** Always surface `n` next to any pattern.

## The reference data (embedded — this is the scoring engine)

### Formats — effort score (Kane's ranking question: *how long from zero → done on one video?*)

Educational formats from Sandcastles Collections → Formats. Storytelling formats are
classified but not scored on this spectrum (see below).

| Format | Effort | Why |
|---|---|---|
| Yap | 1.0 | Point camera, talk. No prep, no assets. |
| Listicle | 2.0 | Pick a number, list the items. Minutes to script. |
| Q&A | 2.5 | One question, one answer, pulled from comments/DMs. |
| Common Trap / Mistake | 3.0 | Name the mistake, give the fix. Light structure. |
| Reaction | 3.5 | Needs a clip to react to + a real take on it. |
| Problem → Solution | 4.0 | Frame a pain, then walk the fix. Some structure to script. |
| A vs B Comparison | 4.5 | Two sides to research and stage; contrasts must be real. |
| Levels | 5.0 | 3+ tiers of the same thing, each shown — escalating setups. |
| Ranking / Tier List | 5.5 | Many items to evaluate + a defensible ordering. |
| Breakdown / Explainer | 6.5 | Research a thing deeply, then simplify it with visuals. |
| Tutorial | 7.0 | Every step has to be shown and actually work on camera. |
| Scenario | 7.5 | Invent a fictional situation, then act or build it out. |
| Case Study | 8.5 | Go find the facts, verify them, document the proof. |
| Challenge | 10.0 | Actually go do the thing, on camera, start to finish. |

Storytelling formats (About Me, Day In The Life, Episodic Series / Social Show, Hero's
Journey, Interview Clips, Personal Learning / Epiphany, Personal Update, Skit / Humor): tag
them `storytelling`, give them a **provisional** effort score if the user wants them plotted
(About Me 3, Personal Update 2, Personal Learning 3.5, Q&A-style Interview Clips 3, Day In The
Life 5, Skit/Humor 6, Episodic Series 7, Hero's Journey 8) and mark those dots hollow in the
map. Say plainly they're provisional.

### Visual layouts — polish score (Kane's question: *to a non-editor scrolling past, how polished does this look, 0 raw → 10 premium?*)

From Sandcastles Collections → Editing Styles, grouped by family.

| Family | Layout | Polish |
|---|---|---|
| Studio / Set | Car Yap | 1.0 |
| Studio / Set | Office / Room Yap | 1.5 |
| Studio / Set | Podcast Clips | 3.5 |
| Studio / Set | Whiteboard | 4.0 |
| Studio / Set | Comparison / Clone | 5.5 |
| Studio / Set | Split Screen | 6.0 |
| Studio / Set | Full Screen / Hybrid | 7.0 |
| Greenscreen | Notes / Article Greenscreen | 2.0 |
| Greenscreen | Reaction Greenscreen | 3.0 |
| Greenscreen | Visual Greenscreen | 5.0 |
| Faceless | Text Conversation | 2.5 |
| Faceless | Gameplay Narration | 3.0 |
| Faceless | Reaction Explainer | 3.5 |
| Faceless | Clipping (Movie / TV / Podcast) | 5.0 |
| Faceless | Physical Explainer | 6.0 |
| Faceless | Visual Explainer | 7.0 |
| Faceless | Animation | 8.5 |
| In-World (Vlog) | Man on Street (Single) | 3.5 |
| In-World (Vlog) | Vlog POV (no spoken audio) | 4.0 |
| In-World (Vlog) | Man on Street (Multiple) | 4.5 |
| In-World (Vlog) | Vlog Music (no spoken audio) | 5.0 |
| In-World (Vlog) | Vlog Interactive (direct to camera) | 5.5 |
| In-World (Vlog) | Vlog Timelapse | 6.0 |
| In-World (Vlog) | Vlog Reflective (voiceover only) | 7.0 |
| In-World (Vlog) | Vlog Hybrid (direct + voiceover) | 8.0 |
| In-World (Skit) | Skit (Lip-Sync) | 1.5 |
| In-World (Skit) | Skit (Solo) | 4.0 |
| In-World (Skit) | Transformation Reveal | 5.0 |
| In-World (Skit) | Group Skit | 7.5 |
| Other | Stop-Motion | 9.0 |

Derived numbers used everywhere below:

- **Stack score** = (format effort + layout polish) / 2, 0–10. This is the cell shade on the
  Effort Map grid.
- **Quadrant** (split at 5 on each axis): effort < 5 & polish < 5 → **Crowded Corner**;
  effort < 5 & polish ≥ 5 → **Carried by the Edit**; effort ≥ 5 & polish < 5 → **Carried by
  the Research**; both ≥ 5 → **Premium Stack**.

### Mapping Sandcastles fields → these tables

Sandcastles returns `format_category` (`educational` / `storytelling` / …) and `format_type`
in snake_case, and — inside the analysis blob of an analyzed video — a visual layout
descriptor. Map with this order of precedence:

1. **Exact/near name match** on `format_type` → the Formats table (`listicle` → Listicle,
   `tutorial` → Tutorial, `comparison` / `a_vs_b` → A vs B Comparison, `tier_list` /
   `ranking` → Ranking / Tier List, `case_study` → Case Study, `challenge` → Challenge,
   `explainer` / `breakdown` → Breakdown / Explainer, `mistake` / `common_trap` → Common
   Trap / Mistake, `problem_solution` → Problem → Solution, `qa` / `question_answer` → Q&A,
   `levels` → Levels, `scenario` / `hypothetical` → Scenario, `reaction` → Reaction, `yap` /
   `talking_head_opinion` → Yap; `day_in_the_life`, `skit_humor`, `heros_journey`, `about_me`,
   `personal_update`, `epiphany`, `episodic`, `interview` → the storytelling set).
2. **Layout descriptor match** on the analysis blob's visual-layout text (look for keys or
   phrases containing `layout`, `visual`, `editing style`, `a-roll`, `b-roll`): map by family
   keywords — `car` → Car Yap; `talking head`/`studio`/`room` with no b-roll → Office / Room
   Yap; `podcast`/`mic` → Podcast Clips; `whiteboard`/`pen and paper` → Whiteboard; `clone`/
   `two versions of the creator` → Comparison / Clone; `split screen`/`stacked` → Split Screen;
   `full-screen b-roll cut to a-roll` → Full Screen / Hybrid; `green screen` + `notes`/
   `article`/`screenshot` → Notes / Article Greenscreen; `green screen` + `reacting to a
   video` → Reaction Greenscreen; `green screen` (other) → Visual Greenscreen; `text
   messages`/`chat` → Text Conversation; `gameplay` → Gameplay Narration; `faceless` +
   `reacting`/`screenshots of posts` → Reaction Explainer; `movie`/`tv`/`podcast clips` →
   Clipping; `hands`/`physical objects`/`overhead` → Physical Explainer; `faceless` + `b-roll`
   → Visual Explainer; `animation`/`motion graphics only` → Animation; `street interview`
   (one/many) → Man on Street (Single/Multiple); `POV`/`first person` → Vlog POV; `music only`
   → Vlog Music; `walking and talking to camera in world` → Vlog Interactive; `timelapse` →
   Vlog Timelapse; `voiceover over in-world footage` → Vlog Reflective; `in-world direct +
   voiceover` → Vlog Hybrid; `lip sync` → Skit (Lip-Sync); `skit` + one person → Skit (Solo);
   `before/after`/`transformation` → Transformation Reveal; `skit` + multiple people → Group
   Skit; `stop motion` → Stop-Motion.
3. **Judgment fallback** from title + hook + summary + thumbnail when a field is missing.
   Mark those rows `confidence: low` in the table.

Any video that fails all three stays `unclassified` and is excluded from scoring, never
guessed silently.

## Stage 0 — Silent triage

Read what the user gave you when the skill triggered and route:

- **Channel known?** A handle/URL in the message, or obvious from the Sandcastles persona /
  workspace. Otherwise, ask once: "Which channel is yours — handle or link?"
- **Window.** Default 90 days. Only ask if they hinted at something else.
- **Video data supplied** (CSV / pasted titles + views)? Use it; skip the Sandcastles pull for
  their own videos but still pull the niche from the watchlist.
- **Workspace.** `list_workspaces`; if the active workspace obviously isn't the one for this
  channel, ask before `switch_workspace` (it changes their webapp too).

## Stage 1 — Pull the user's videos

1. `channel_recap` with the handle/URL → keep `channel.uuid`, `handle`, `is_in_watchlist`.
   If ambiguous across platforms, ask which one.
2. If `is_in_watchlist` → `search_my_videos`, else `search_all_videos`, with
   `channel_uuids: [uuid]`, `limit: 100`, `lookback_days: <window>`, `min_views: 0`,
   `min_engagement: 0`, `min_outlier_score: 0`. Paginate `next_cursor` until null. Large
   results auto-save to `tool-results/*.txt` — process with jq/python; don't read them into
   context.
3. **Analysis gate (credits).** Count `analyzed == false`. Tell the user the number and the
   cost (1 credit each), offer a cap (the 25–40 most-viewed in the window is enough for a
   stable read), and wait for a yes. Then `analyze_video` each; poll `get_video_details` at
   the recommended interval until `analyzed: true`. Mind the rate limit (~10 calls/min):
   batch in 9s and wait between batches.
4. From each `get_video_details` payload keep: `uuid, title, platform_url, sandcastles_url,
   thumbnail, view_count, outlier_score, engagement_rate, published_at, topic, seed,
   spoken_hook, format_category, format_type`, plus the visual-layout descriptor from the
   analysis blob. Write `user_videos.json`.

CSV/paste fallback: accept any columns; the minimum is title + views. Compute a stand-in
outlier as views ÷ the median views of their own set.

## Stage 2 — Classify and score every video

For each video apply the mapping precedence above and produce:

`format, format_effort, layout, layout_polish, stack_score, quadrant, confidence, topic`

**Show the table before drawing anything** — title (truncated), format, layout, the two
scores, quadrant, confidence — sorted by views desc. One line: "These are my reads from the
titles, hooks, and thumbnails. Anything wrong? I'll fix it before I plot." Apply corrections,
then proceed. If the user says "looks right" or doesn't object after one prompt, continue.

Compute the user's aggregates:

- `n` per quadrant and share of videos per quadrant
- **performance by quadrant**: median outlier score and median views per quadrant (this is the
  headline: does their premium work actually beat their crowded-corner work?)
- **effort-weighted centroid**: views-weighted mean of (format_effort, layout_polish) — the
  single dot that says "you are here"
- **formula list**: distinct (topic bucket, format, layout) triples with n, median outlier

Topic bucket: collapse `topic`/`seed` into 4–8 buckets by keyword clustering; show the
buckets and let the user rename them.

## Stage 3 — Place the niche on the same spectrums (free)

The niche is the user's **watchlist**. Pull it three ways and dedupe by `video_uuid`:

- `top_formats` scope `watchlist`, `lookback_days: <window>`, `limit: 100`, minimums at 0
- `top_topics` same params
- `search_my_videos` with no channel filter, `limit: 100`, `sort: outlier_score`, minimums at
  0, paginate to ~200 videos

These carry `format_category`, `format_type`, `topic`, `seed`, thumbnail, and channel handle
at no credit cost. `format_type` maps to the Formats table directly. Layout is **not** in
these payloads, so classify layout from thumbnail + title + summary with the family-keyword
rules and mark niche layout reads `confidence: low` — say so in the report, once. (If the user
wants niche layouts hardened, `analyze_video` on the top 20 niche videos is the upgrade;
quote the cost.)

Exclude the user's own channel from the niche set. Compute per channel: centroid
(format_effort, layout_polish), n, median outlier. Compute per (format, layout) cell:
**crowding** = number of niche videos in the cell ÷ total niche videos, and **reward** =
median outlier of niche videos in the cell (only when n ≥ 3).

If the watchlist is empty: run `discover_channels` (with the user's niche as `query`), show
the suggestions, and ask which to add. Do not add without a yes. If they decline, run the
map with the user's videos only and say the niche layer is missing.

## Stage 4 — Build the report

Produce a single self-contained HTML file (inline CSS/JS; no external assets; SVG for the
charts) and deliver it. Sections, in order:

1. **Header + verdict line.** "You're in the [quadrant] — [x]% of your videos, but [y]% of
   your top-quartile views come from the [quadrant]." One sentence, from the numbers.
2. **Spectrum 1 — Formats by effort.** Horizontal axis 0–10. The 14 educational formats as
   ticks. The user's videos as dots on the axis (jittered vertically), sized by views, colored
   by quadrant; a bar under each format showing niche crowding.
3. **Spectrum 2 — Layouts raw → premium.** Same treatment, grouped by family (six thin
   swimlanes).
4. **The Effort Map (the payoff).** 2×2 scatter: x = format effort, y = layout polish; the
   four quadrants shaded (Premium Stack tinted orange); quadrant names in the corners; the
   user's videos as filled dots sized by views (hover: title, format, layout, views, outlier;
   click: opens `platform_url` in a new tab); the user's centroid as a large ringed dot labeled
   "you"; each niche channel's centroid as a small grey dot labeled with its handle; optional
   toggle to show all niche videos. Storytelling-format dots hollow.
5. **Formulas, crowded → open.** Horizontal axis. Every (topic bucket + format + layout) triple
   seen in user + niche, positioned by crowding (left = most crowded), dot color = niche reward
   (grey → orange by median outlier), the user's own formulas outlined in blue. A one-line
   caption: "the more of a content type that exists, the less it performs — novelty → adoption
   → saturation → decay."
6. **The Read.** Four short paragraphs: (a) where the user's views actually come from by
   quadrant, with n; (b) what the niche is piling into (top 3 crowded cells) and whether those
   cells still reward (median outlier); (c) open cells that reward — high stack score, low
   crowding, n ≥ 3 in niche; (d) the honest caveats: sample sizes, low-confidence layout reads,
   provisional storytelling scores.
7. **Next 5 formulas.** See Stage 5.
8. **Method note.** Two lines: the two ranking questions, the split at 5, and that scores are
   Kane's team's judgment calls, editable.

Also write `effort_map.xlsx` with sheets: `your_videos` (every field + scores), `niche_videos`,
`cells` (format × layout: your n, niche n, crowding, reward, stack score), `formulas`.

## Stage 5 — Recommend: the Next 5

Every recommendation is a **one-step shift** from something that already works for the user —
never a leap to the far corner. Generate candidates and rank:

1. Start from the user's top-performing formulas (by median outlier, n ≥ 2) and their
   effort-weighted centroid.
2. For each, generate neighbours: same topic + same format + the next layout up in polish
   (within the same family first, then any family); same topic + same layout + the next
   format up in effort; and both moves together.
3. Score each candidate = `stack_gain` (candidate stack score − source stack score, capped at
   3) × `open` (1 − niche crowding in that cell) × `reward` (niche median outlier in that
   cell, normalised 0–1, default 0.5 when n < 3) × `feasibility` (1.0 if the user has already
   used that layout family or format, 0.7 otherwise).
4. Pick the top 5 with at most two per source formula. For each, output: the formula as
   `Topic + Format + Layout`, the move in plain words ("Same A vs B format, film it as a clone
   instead of pointing"), the numbers behind it (stack score before → after, niche crowding,
   niche reward, n), and one example video from the niche or Collections that does it.
5. Close with **one** sentence naming the single biggest lever (usually either "your layouts
   are fine, your formats are cheap" or the reverse).

If the user's best work is *already* in the Premium Stack, say so and shift the advice to
consistency and topic breadth rather than manufacturing an effort gap.

## Output shape (in chat)

Lead with the verdict line. Then the classification table (Stage 2) if not yet confirmed.
Then deliver the HTML report and the xlsx, then the Next 5 as a short numbered list, then the
one-sentence lever. Keep chat prose tight — the report carries the detail.

## Edge cases

- **Few videos (< 8):** run it, flag that the quadrant read firms up with more posts.
- **Everything classifies to one layout** (common: all Office Yap): that *is* the finding — the
  map is a vertical line; say it plainly and make the Next 5 about layouts.
- **Channel not in watchlist:** `search_all_videos` by `channel_uuids` still works.
- **Rate limits:** Sandcastles allows roughly 10 detail calls per minute — batch and wait;
  never hammer.
- **No analysis credits / user declines:** classify by judgment from title + thumbnail, mark
  every row low-confidence, and say the report is a first pass.
- **Lead-magnet context:** if the user arrived from the Effort Era post, point them to
  Sandcastles Collections → Formats and → Editing Styles for the example videos behind every
  tick on the spectrums.