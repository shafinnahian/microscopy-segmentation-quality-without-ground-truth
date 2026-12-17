# Guideline: adding your use of Valency (Bond) to docs/VALENCY.md

`docs/VALENCY.md` answers the organisers' request:

> Please briefly describe how you used Bond and what it contributed to your
> project. Concrete examples are especially helpful.

Sections 1 to 6 are already written. Your job is to add **your own** use of
Valency to Section 7 so that the document covers the whole team.

## The one absolute rule

**Do not change anything that is already written.** Do not reword, shorten,
reorder or "improve" Sections 1 to 6, their tables, their numbers or their
links, and do not delete the comment line that opens Section 7. **Only add.**
Write your part below that comment, after any teammate who added theirs before
you.

If you think something in Sections 1 to 6 is wrong, do not fix it yourself.
Tell the team and leave the text as it is.

## What to write

Add one subsection per person, in this shape:

```markdown
### <Your name>: <your part of the project, e.g. "process steps and literature plan">

**How I used Valency.** <Which stage of the work: initial research, process
steps, preprocessing, model, validation, write-up. What you asked Valency, in
words rather than as a list of searches.>

**What it helped us accomplish.** <The papers it surfaced and what you took
from each. Link each paper with the link Valency gives, e.g.
[doi:10.1038/s41592-023-02151-z](https://doi.org/10.1038/s41592-023-02151-z).>

**Impact on the project.** <A decision that changed because of it, and where
that decision can be seen: a plan step, a file, a section of
docs/METHOD_AND_RESULTS.md, or a number.>

**Concrete example.** <One short story, 3 to 5 sentences: the question, what
Valency returned, what you did, what changed.>
```

Each subsection must answer the organisers' four questions:

1. How did you use Bond?
2. What did it help you accomplish?
3. What impact did it have on the project?
4. What is one concrete example?

Half a page per person is enough.

## How to write it

- **Value, not volume.** Do not count searches, calls or papers read. The
  organisers said value matters more than the number of calls.
- **Write as the team ("we"), or "I" for your own part.** Valency was connected
  to Claude following the organisers' guide; if you used it through Claude,
  say so, and treat Claude as the tool, not as an author.
- **Every claim must be checkable.** Each paper needs a working link (the
  `url` field Valency returns). Each impact must point to something a reader
  can find: a plan step, a file, a section or a number already in our documents.
- **Do not invent or round up.** No paper you did not open, no number you did
  not get, no decision that was not made. If you are unsure of a detail, leave
  it out.
- **Say what did not work, too.** A paper Valency could not find, a wrong or
  ambiguous match, or an idea from the literature that failed on our data is
  useful evidence. Section 6 shows the tone.
- **Do not repeat Sections 1 to 6.** If your work fed into something already
  described there (for example the placenta damage test in Section 4), name
  the section and add only what is new from your side.
- **Do not link the process-steps PDF.** Describe the plan in words.
- **Plain, short sentences.** Same style as the rest of the document.

## Before you commit

1. Run `git diff docs/VALENCY.md` and check that every changed line is an
   added line (`+`) inside Section 7. If any line in Sections 1 to 6 shows as
   removed or changed, undo it.
2. Open every link you added and check that it leads to the right paper.
3. Check every number you wrote against its source.
4. Do not touch `README.md`; it already points to `docs/VALENCY.md`.
