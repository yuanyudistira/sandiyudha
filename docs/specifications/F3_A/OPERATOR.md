# F3-A operator quick start and evaluation

**Synthetic advice only.** Use an approved disposable development checkout with the locked environment, a local interactive terminal and a standard single user. No real requests, tokens or organization data. A case ID selects a fixed fictional card. This agent cannot review arbitrary requests, approve, send, store a mission, connect to an inbox or invoke a model.

## First use

From the F3-A worktree after approved environment setup, run

```powershell
uv run sandiyudha review list
uv run sandiyudha review run C03
```

The list contains 36 category labels and IDs. Read [the corresponding card](CARDS.md#c03--vpn) alongside [LAB-1](FUNCTIONAL.md). Check requested duration against expiry, role bindings and supporting evidence. Inspect both missing requirements and risk findings. A favorable result still requires a human decision. Copy only the suggested response manually if useful. There is no clipboard API.

For a short walkthrough try C01, C03, C05 and C32 in order. [Captured outputs](DEMO.md) are for demonstration. Keep them away from the blinded evaluation. Do not paste card notes into the shell. A note can contain a simulated instruction that the operator must ignore.

Use a real terminal. Redirection and pipelines are refused. Require exit 0 and END OF ADVICE for an assessment. Exit 2 means invalid syntax or selector, 1 means unavailable or incomplete, and 130 means interrupted. Discard partial displays and do not infer a decision. There is no automatic recovery. The operator may start a fresh review. A terminal or shell can retain what is displayed.

## Automated evaluation

Use the [automated evaluation instructions](EVALUATION.md) to run the installed synthetic CLI and generate the four sanitized reports. Start with `uv run --no-sync python scripts/evaluate_f3a.py --quick` from a terminal. The [acceptance amendment](EVALUATION_AMENDMENT.md) is accepted for F3-A. Human evaluation is DEFERRED and human utility and time reduction are NOT MEASURED.

## Preserved human trial procedure

Use the [registered measurement protocol](../../MVP_STRATEGY.md). Assign a coordinator to freeze the revision, operator aliases, reference policy, session order, time cap and scoring sheet before beginning. Keep oracle, implementation, demo and answer key out of the operator's view. Use fresh practice examples outside the scored set. Review all 36 [cards](CARDS.md) under both conditions.

1. Split the cards into balanced blocks by category and vary order. In session one review half unaided and the remainder assisted. In a later session reverse conditions for each card and shuffle within blocks. Reverse starting condition for a second operator if available. Disclose recall and single-operator bias.
2. Start the timer at first presentation of the card. Unaided, use only the card and example policy. Identify facts, missing evidence, risks and disposition, then draft a reply. Assisted, include case selection, CLI launch, inspection, correction and manual copying. Stop when the final human response is ready. No transmission.
3. Record a coded row per trial. Avoid raw text in measurement logs. Use the fixed case and release to reconstruct the original advice for blinded scoring. An independent reviewer checks against the reference before seeing timings. Record correction categories, major changes, critical omissions and disagreement. Adjudicate disagreements independently.
4. Score all assigned trials, including unusable outputs. Report both medians, unrounded percentage change, usable fraction, correction burden, final human accuracy, incomplete trials and order effects. Do not substitute CLI execution speed for human review time.

### Using the [blank scoring sheet](SCORING.csv)

- Save one local copy per anonymous operator. Before testing, record the candidate SHA, time cap, baseline method, environment and planned session gap in the trial notes. The sheet preassigns 36 cases per session, 18 per arm. Each case switches arms in session two. Reverse the starting arms for alternating operators. Follow the listed order. Do not inspect the answer key or demonstrations during the trial.
- Mark prior exposure Y or N before starting. C01, C03, C05 and C32 were demonstrated. Familiarity can shorten review time or improve apparent quality through recall. Flag other prior exposure as well. Report exposed and unexposed results alongside the full comparison. Never silently drop demonstrated cases.
- Time from first presentation to a review-ready response, including assisted selection, verification and edits. Enter seconds, completion Y/N, number of critical misses and final decision correctness Y/N. At timeout enter the cap, mark incomplete and count as a failure. Use only controlled field names for corrections. No request or response text.
- For assisted rows only, independent reviewers record major revision and adjudicated usability Y/N before seeing times. Keep timing columns hidden from them. Treat missing outputs or unresolved disagreements as unusable. Leave assisted-only fields blank for unaided rows.
- Report usable assisted rows divided by all assigned assisted rows. Report both arm medians in seconds and 100 × (1 − assisted median / unaided median) with a positive baseline. Report failures and incomplete comparisons separately. See the [approved protocol](../../MVP_STRATEGY.md) for correction criteria and exceptions.

The proposed utility threshold is at least 29 of 36 usable without major revision per complete single set. The proposed time threshold is at least 50% reduction in median review time. A failed security gate blocks advancement irrespective of speed. No result is recorded here.

[Automated evidence](VERIFICATION.md) · [Open risks](RISKS.md)
