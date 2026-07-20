---
name: linkedin-carousel
description: "Build deck-quality LinkedIn carousels (document posts) in Kyle's brand, optimized for the 2026 algorithm. Use when Kyle wants to turn an insight, a set of learnings, a framework, or a blog post into a swipeable carousel. This is not a minimal-template generator. It produces information-rich, individually composed slides with big stat treatments, real charts, and semantic color, at deck craft level, then renders and QAs them and exports a PDF ready to post as a LinkedIn document. Trigger on 'carousel', 'swipe post', 'slide post', 'document post', or when Kyle wants a visual multi-slide piece for LinkedIn."
---

# LinkedIn Carousel Builder (deck-quality, 2026)

This skill builds LinkedIn carousels at the craft level of a designed presentation deck, in Kyle's brand, engineered to perform under the 2026 LinkedIn algorithm. The output is a self-contained HTML file that prints to a 1080x1350 PDF, uploaded to LinkedIn as a document post.

The bar is high on purpose. A carousel of nine text cards with one small diagram each is not what this makes. Every slide is *composed* differently and carries real visual weight: big stat treatments, actual charts, comparison cards, semantic color. Layout variety across slides is the point. If two slides feel like the same layout twice, rework one.

The reference standard is the set of internal decks Kyle and Claude built (the Spectra "Email on Acid" and "D365 Lead Scoring" HTML decks): rich component systems, big bold numbers, real diagrams, semantic color, consistent chrome. This skill ports that craft into Kyle's brand and into carousel format.

---

## Dependencies and what to load first

This skill does not work alone. Load these at the start:

1. **linkedin-optimization** — the 2026 algorithm rules that drive every structural decision here (hook primacy, links cost reach, hashtags are dead, comments ~15x, saves counted, completion rate, format ranking). Read it first. The carousel structure below is a direct expression of those rules.
2. **kyle-voice** — every word of slide copy, the caption, and the first comment runs through this. Carousels live or die on the hook and the copy.
3. **humanizer** — final pass on all copy to strip AI tells.

Assets that ship with this skill (in this skill's folder):

- **`carousel-template.html`** — the base template. START HERE for every carousel. It contains the full CSS design system and nine worked slide examples, each labeled with its pattern. Copy it, then swap content and recompose slides. Do not rebuild the CSS from scratch.
- **`render_qa.py`** — renders every slide to PNG and builds a contact sheet for visual QA. Run it after building. Requires a code-execution environment with Playwright + Chromium.

Canonical brand source: Kyle's design system (the "Kyle Baudour Design System" / branding guidelines). The tokens are baked into the template and repeated below, so you do not need to fetch the design system every time. If the brand ever changes, update the template and this skill.

---

## Workflow

1. **Draft the slide copy first, as words, not layout.** Get the hook, the payload for each slide, and the close right. Run it through **kyle-voice** then **humanizer**. Copy quality comes before design.
2. **Open `carousel-template.html`.** Keep the CSS. Keep the print-to-PDF block. Keep the chrome (eyebrow, footer counter).
3. **Compose each slide** using the component library below. Pick the pattern that fits the content. Vary layouts. Aim for 8-10 slides.
4. **Render and QA** with `render_qa.py`. Actually look at every slide. Check the hook reads at a glance, text fits with breathing room, diagrams are clean, the accent green stays as punctuation, labels are readable at mobile size.
5. **Fix and re-render** until every slide is right. This iteration is not optional. It is the difference between "fine" and the craft level Kyle wants.
6. **Export**: run `render_pdf.py` against the HTML to produce the carousel PDF. It drives the same `@media print` block scriptably (one slide per 1080x1350 page, no manual Chrome step). That PDF is the carousel.
7. **Write the caption and the first comment** (see Performance below). These are half the performance and always ship with the deck.

---

## The design system (baked in)

Kyle's brand is calm, structured, flat, low-chrome. Depth comes from tonal surfaces and hairlines, never shadows or gradients. Both are banned.

**Color tokens:**
```
--bg:      #181e18   Deep Forest, every slide background
--surface: #1f271f   raised card surface
--surface2:#232d23   deeper card / callout background
--border:  #2a362b   hairline
--border2: #3a4e3b   lighter hairline
--text:    #edf2ed   Soft Cream, primary text and big numbers
--text2:   #a4baa5   Muted Sage, secondary text
--muted:   #5a7a5c   faded green: de-emphasis and "dead/costs you"
--green:   #209D50   Accent Green, the single signal color
--green-d: #177A3E
```

**Semantic color logic (important).** The brand has no red or orange, so meaning is carried by the green-to-muted range: green = what wins or the positive signal; faded green (`--muted`) = what is dead, losing, or costing you; sage = neutral secondary. This is why the struck "link in first comment" and the muted "80,000" read as losing without a warning color the brand does not own. Use it deliberately.

**Accent discipline.** Accent green is punctuation, not surface. One highlighted element per slide as a rule (a single word, one number, one bar, the slide-number). Never a green fill behind text, never a green section. Roughly 5% of any slide, max.

**Fonts (Google Fonts):**
```
--font-display: 'Unbounded'  weights 500, 700, 900  → headlines and all big numbers
--font-body:    'Inter'      weights 400, 500, 600, 700 → body, labels, captions
--font-mono:    ui-monospace → footer counter and small technical ticks only
```
Unbounded carries the impact: headlines and stat numbers. Inter carries everything readable. A whisper of system mono on the footer counter gives the "deck" texture without leaving the brand.

**Depth without shadows.** Cards are `--surface` on `--bg` with a 1px `--border`. That tonal step reads as raised. That is the whole trick. Never add box-shadow.

**Canvas:** 1080 x 1350 (4:5 portrait), the recommended LinkedIn document ratio. Padding ~84px. Print block maps one slide to one PDF page.

---

## Slide architecture

Nine slides is the default target (eight to ten is the completion-safe range). The shape:

**Slide 1 — the hook, not a cover.** Its only job is to stop the scroll. One big tension line in Unbounded 900, a short setup line above it, a sharp stakes/payoff line below, and a prominent "Swipe through →" cue in the footer. **No byline.** LinkedIn already shows Kyle's name and photo above the post, and the close slide carries the wordmark, so a byline on slide 1 wastes the most valuable real estate on the deck. Keep the brandline tick if it earns its place; kill everything else that is not hook.

**Slide 2 — open a loop, do not list an agenda.** A neutral table of contents spoils the payoff and reads as a swipe-past. Instead, plant a self-audit tension the reader has to swipe through all the slides to resolve. The proven line: a stakes headline plus "you're running at least two of these the old way right now." A light preview (chips) is fine as a comprehensiveness and save signal, but the headline must lead with stakes, not topics.

**Slides 3 to N-1 — the payload, one idea per slide, each composed.** Every slide gets a hero visual element, not just text. Rotate patterns from the component library so no two are alike. Eyebrow numbers the shift ("REACH · 01", "HASHTAGS · 02"). Headline states the change. A hero element (stat, chart, comparison, diagram) proves it. A callout lands the takeaway.

**Final slide — close the loop and ask.** This is peak engagement intent; never waste it. Keep the emotional close line (Kyle's voice), then a callout that does two jobs: prompt the **save** (saves are now counted) and ask the **comment** question that closes the loop opened on slide 2 (comments are ~15x a like). The wordmark and URL sit in the footer. End the reader on the question.

**Chrome on every slide:** the eyebrow section-tag at top (green number, middot separator, sage label, hairline rule) and a footer (`kylebaudour.com` left, `NN / 09` counter right, in mono). The counter signals "more slides" and ties the set into one object.

---

## Component library

Build each slide from these. The template has a worked example of each.

- **Eyebrow / section-tag** — green number + middot (`·`, the same separator the footer uses) + uppercase sage label + hairline. Every slide. Never an em dash: it is a banned character and seeds it into every build.
- **Big stat** — Unbounded 900, huge (120–220px), with a smaller unit in an accent or cream tone. The single most important device for "designed" feel. Use for 15×, 60%, counts. Pair with a small uppercase label beneath.
- **Comparison cards** — two `.card`s side by side, one green-accented (the winner) and one plain or muted (the loser), each with a visual + number + label. Use for "this beats that" (8,000 vs 80,000).
- **Bar chart (SVG)** — horizontal ranked bars with labels and value tags, green for the winner, sage and muted for the rest, on a card with a small axis label. Use for rankings (format engagement).
- **Unit-ratio (SVG)** — one green block = a grid of N sage dots, with an equals sign. Use for "one X is worth N Y" (1 comment = 15 likes).
- **Concentric rings (SVG)** — a small green core with wide thin rings (amplified) vs a large muted core with a tiny ring (contained). Use for reach / scale / amplification.
- **Struck glyph (SVG)** — a large muted glyph with a single green strike. Use for "this is dead" (the hashtag).
- **Leader lines / pointer connectors (SVG)** — thin lines that tie an annotation to the exact text or element it labels (an anatomy breakdown, a callout pointer, a labeled diagram). This is the one component you cannot eyeball into place. Three rules:
  - *Measure, do not calculate.* Render the HTML with Playwright and read `getBoundingClientRect()` on the actual text spans and target elements, then hardcode the SVG line coordinates from that real data. CSS `ch`-unit math and grid-alignment assumptions break the moment text wraps unpredictably; a measurement pass does not.
  - *Prevent crossings structurally.* When connecting N sources to N targets, confirm `sorted(source_x)` matches `sorted(target_x)` in the same order before trusting the visual. If they do not match, reorder the source rows (for example, stagger the segments) so they do, which makes non-crossing guaranteed rather than hoped-for.
  - *Separate responsibilities.* Do not put both "control vertical flow" and "hug content width" on one element. Use an outer block element for the row and an inner span for a width-hugging underline. Overloading one element silently collapses a multi-row layout onto a single line.
- **Two-metric cards** — two green-accented cards, each a small glyph + label + one-line why. Use for paired concepts (Save / Send).
- **Chips / index** — pill row with mono numbers. Use sparingly, on the setup slide only, as a preview.
- **Callout** — `--surface2` block with a green left border, sage text, one cream emphasis phrase. The takeaway lander. Use on most payload slides and the close.
- **Cover / brandline** — mono brandline with a green tick. Slide 1 only, minimal.
- **Close / wordmark** — the "kb" wordmark + URL in the footer. Final slide.

Rule: one hero element per slide plus a callout. Do not stack three diagrams on one slide. White space is part of the composition.

---

## Performance rules (carousels, 2026)

These are non-negotiable because they are how carousels actually perform:

- **8–10 slides.** Completion rate is a ranking factor. Longer decks get abandoned. If the idea needs more, it is two carousels.
- **Hook primacy.** Slide 1 is a scroll-stopper, not a title card. No byline. Maximum contrast, minimum clutter.
- **The completion loop.** Open a self-audit question on the setup slide; close it on the final slide. This pulls people through all slides and seeds the comment.
- **Ask for the save and the comment on the last slide.** Saves are counted; comments are ~15x a like. The deck is reference material, so the save prompt is natural. The comment question should be easy and a little confessional.
- **No external link in the deck. No hashtag stack.** Links cost reach; hashtags do nothing.
- **Make it save-worthy.** Frameworks, breakdowns, "what changed" explainers. If a peer would not bookmark it, sharpen it.
- **Document/PDF format** is the top-reach format. That is what this produces.

**Caption** (ships with every carousel): hook-forward, the first line is the real in-feed hook shown before slide 1, in Kyle's voice, no hashtag stack, topic keywords woven in, ends on a swipe cue. Run through kyle-voice + humanizer.

**First comment** (Kyle posts it himself in the first hour): a genuine thought or a confession that models the answer to the deck's closing question, seeding comments. No external link (comment links are suppressed).

---

## Diagram conventions

All diagrams are flat SVG in the palette. One green signal element per diagram; everything else sage or muted. No gradients, no shadows, hairline axes. The visual vocabulary:

- ranked bars → comparison / ranking
- concentric rings or dot field → scale, reach, amplification
- unit grid → ratio ("one is worth N")
- single big number → one stat
- struck glyph → killed / dead / stop

Reuse these so every carousel speaks the same visual language. Labels in Inter uppercase tracked; numbers in Unbounded.

---

## Environment note

The render-and-QA step needs a code-execution environment with Playwright and Chromium:
```
pip install playwright && python -m playwright install chromium
```
Then run `render_qa.py` (PNG contact sheet for visual QA) and `render_pdf.py` (the print-ready PDF export) against the HTML. If the skill runs somewhere without code execution, produce the HTML and hand Kyle the render/export step to do himself, but flag that the visual QA loop was skipped.

---

## QA checklist

- [ ] Slide 1 stops the scroll: one big hook, no byline, prominent swipe cue
- [ ] Slide 2 opens a self-audit loop, not an agenda
- [ ] Every payload slide has a hero visual, not just text; no two layouts alike
- [ ] Accent green stays punctuation (one element per slide, ~5%)
- [ ] Semantic color correct: green = wins, muted = dead/costs
- [ ] Depth via surfaces + hairlines only; zero shadows, zero gradients
- [ ] Unbounded on headlines and numbers; Inter on body; mono only on the footer counter
- [ ] Final slide asks for the save AND the comment, closing the slide-2 loop
- [ ] Footer counter and eyebrow on every slide
- [ ] 8–10 slides
- [ ] No external link, no hashtag stack in the deck
- [ ] Rendered and eyeballed every slide; text fits with breathing room; labels readable at mobile size
- [ ] Copy ran through kyle-voice and humanizer; no em dashes, no Oxford commas
- [ ] Grepped the full rendered file for banned characters (em dash U+2014, en dash U+2013, curly quotes) on this render, across chrome, body, comments, and title, regardless of what was edited. Template-inherited text and separators are the blind spot precisely because they do not read as "copy." This is a standing gate on every render, not a one-time check.
- [ ] Caption written (in-feed hook first line) and first comment written (confessional, seeds comments)
- [ ] Exported as PDF with `render_pdf.py`, one slide per 1080x1350 page
- [ ] For scoped locked-copy edits, hashed the untouched output files before and after the edit and confirmed identical MD5s. This catches accidental bleed from a shared CSS rule change, which a source-text diff alone would miss. Standard practice whenever the instruction is "everything else stays byte-for-byte."
