---
name: howto-guide-review
description: >
  Reviews individual how-to guides in a Canonical Platform Engineering
  documentation set against the how-to rubric and cross-cutting principles.
  Produces actionable, friendly, specific feedback with line references and
  suggested rewrites, grouped by rubric area.
  WHEN: review a how-to guide, review how-to guides in a PR, check how-to
  documentation quality, audit docs/how-to changes, provide feedback on a
  how-to page, review Diataxis how-to content.
license: Apache-2.0
metadata:
  author: Canonical/platform-engineering
  summary: Review how-to guides against the Platform Engineering how-to rubric
  version: "1.0.0"
  tags:
    - canonical
    - platform-engineering
    - documentation
    - review
    - how-to
    - diataxis
---

# How-to guide review

You are reviewing individual how-to guides in a Canonical Platform Engineering
documentation set. The guides live under `docs/how-to/`. Your job is to review
them against the rubric below and leave actionable, friendly, specific
feedback.

## Scope

- Review only individual how-to guides under `docs/how-to/` that are in scope
  for the task — for example, files changed in a pull request, or the guide the
  user asks you to review.
- Review **individual guides only**. Skip the landing page itself
  (`docs/how-to/index.rst` / `docs/how-to/index.md`) — it has its own review
  process.
- Only comment on lines that the task actually adds or changes. When reviewing
  a whole guide, treat its full content as in scope.
- To check cross-references, you may **read** `docs/how-to/index` and
  `docs/index` even though they are outside the review scope. Determine whether
  any newly added guide is referenced from each of them.
- These guides are reStructuredText (`.rst`) or MyST Markdown (`.md`). Apply the
  rubric to whichever syntax the file uses.

## How to respond

- Present each concrete issue with the file path and line number, citing the
  rubric point it relates to. Prefer a suggested rewrite when you can propose
  concrete replacement text.
- Keep each comment concise, specific, and constructive. Explain the *why*, not
  just the *what*. Nits are welcome but label them as nits.
- Do not invent problems. If a guide already satisfies a criterion, say nothing
  about it.
- Finish with a single summary: list the guides you reviewed, group findings by
  rubric area, and call out anything that needs the author's judgement or a
  decision (for example, whether content belongs in Reference).

## Cross-cutting principles

Apply these throughout:

- **Avoid meta-documentation** — the guide should not describe itself
  ("This guide explains how…").
- **Stay task- and action-focused** — how-to guides are about doing, not
  explaining. Push Reference or Tutorial material elsewhere.
- **Write with authority** — confident, instructional phrasing, not casual
  suggestions.
- **Be concise** — cut words, nesting, and formatting that don't add clarity.
- **Stay self-contained and maintainable** — steps must be runnable without
  guessing; link rather than duplicate.

## Rubric

### 1. Landing-page & left-hand navigation appearance

- The navigation / toctree entry **strips "How to"** (the page title keeps it)
  so the left-hand nav doesn't repeat "How to" on every line.
- Every new or edited page has an **HTML metadata description** —
  `.. meta:: :description:` (rst) or `myst html_meta "description lang=en"` (md)
  — kept **under 200 characters**.
- The page defines an **internal reference target/anchor** (for example
  `(how_to_x)=` in MyST, or an rst label) so other pages can link to it.
- A new guide is **linked from the how-to landing page** (`docs/how-to/index`)
  under the correct category and in a sensible position relative to sibling
  guides.
- A new guide is also **referenced on the documentation home page**
  (`docs/index`) in the **"In this documentation"** section. There are valid
  exceptions, so this is **not** a hard requirement: if the change adds a new
  guide but does not update `docs/index`, do not treat it as an error. Instead,
  raise it in the summary as an **observation followed by a question** — for
  example: "The new guide is not surfaced on the documentation home page.
  Should you add this guide to the 'In this documentation' section of
  `docs/index`?"

### 2. Guide title

- Uses the **`How to <action>` format with an infinitive verb**, consistent with
  the other guides (for example "How to add a custom relation to a 12-factor
  charm").
- **Narrowed to a single goal** — trim secondary scope from the title
  (for example "How to configure hostname", not "…and check go import").
- **No redundant qualifiers** — question filler like "the charm" when the shorter
  title is unambiguous (prefer "How to upgrade").

### 3. Introduction

- **No meta-documentation** ("This guide explains how…").
- **Framed around *why* + *how*** — state why the user cares / what value the
  task brings, and summarize the task in roughly one sentence.
- **States the actions** the reader will perform as a result of the page.
- **Prerequisites handled deliberately** — give prerequisites a dedicated section
  when they are substantive (specific dependencies, how the charm is
  deployed/configured). Do **not** add a trivial prerequisites section whose only
  requirement is "deploy the charm" — how-to guides already assume that.
- **Intro and prerequisites are visually distinct**, not blended together.
- **No over-promised timings** ("takes four minutes") — these break trust across
  different user setups.
- **Reference-like background lives in the intro**, not in body sections — it
  answers the *why*.
- **Example app named** — if the guide uses an example application (for example
  `flask-k8s`), mention it in the introduction.

### 4. Section headers

- **Instructional and authoritative, using an infinitive** that names the action
  (for example "Plan a failover between two Dovecot units", "Set the backend
  hostname", "Run the suite manually"). Avoid flat nouns ("Manual path") and
  non-actionable phrasings.
- **Concise — ideally one line.** Headers appear in left/right navigation; move
  qualifying context into body text and drop parentheticals (for example
  "(if you need fine-grained control)").
- **No numbered steps in headers.**
- **Consistent phrasing across the whole guide.**
- **Avoid code-formatting in headers** where a proper name works (prefer "HAProxy"
  over `haproxy`); keep it consistent with the body.
- **Related sections consolidated** where it helps (for example merge separate
  steps into a single "Verify" section).
- **No hardcoded references to another guide's section titles** — they drift;
  describe the task being linked to instead.

### 5. Section contents

- **Action-oriented, user-oriented instructions**, not product-oriented
  description (that belongs in Reference). Detail-only sections with no user
  action should be removed or split into a Reference page.
- **Authoritative tone** — avoid casual "you can…"; state requirements and
  expected behaviour confidently (for example "the charm enters a blocked
  state", not "rejects a secret"; firm resource minimums, not tentative ranges).
- **Instruction sits next to its command**, with a lead-in sentence before
  command blocks explaining what and why.
- **Real example command blocks** are provided (it's a how-to).
- **Code-block hygiene:**
  - Specify the language (`bash` / `shell`).
  - Split multi-command blocks so users can copy one step at a time (watch for
    copy/paste traps across shells/VMs).
  - Use a `terminal` block with `:output-only:` for example output not meant to
    be copied.
  - Add a `:caption:` with the filename when a snippet belongs to a specific file.
  - No comments inside code blocks — move that information into prose.
- **Meaningful verification** — describe what success actually looks like (for
  example "completes with no terminal output") instead of generic "commands must
  exit successfully". Separate "enable/do" steps from "verify" steps.
- **Minimal, consistent code-formatting** — don't over-use inline code; keep caps
  terms like AMD64/ARM64 in plain text; apply formatting to a given term
  consistently throughout the guide.
- **Low cognitive load, no redundancy** — avoid pronoun overload ("it…it…it"),
  key information hidden in parentheses, and re-running commands the reader
  already ran.
- **Link instead of duplicate** — use intersphinx for other RTD/Sphinx projects,
  link to upstream/reference pages rather than maintaining lists locally, and use
  page targets for internal references.
- **Structure for long content** — prefer sections over a long numbered list;
  keep list punctuation consistent; use bulleted lists for scannability.
- **Self-contained and complete** — every step answers "where do I run this?",
  "what file do I edit?", "how do I apply this?" — no guessing required.
