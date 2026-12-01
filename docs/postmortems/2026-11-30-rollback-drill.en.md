# Postmortem: automated rollback drill

[Versión en español](2026-11-30-simulacro-rollback.md) ·
[Second drill](2026-11-30-rollback-drill-2.en.md)

| | |
|---|---|
| **Date** | Nov 30, 2026 (local time UTC−6) |
| **Type** | Planned drill (failure induced on purpose) |
| **Severity** | None: no user impact |
| **Status** | Closed |
| **Format** | Blameless: we analyze the system, not people |

## Summary

To verify that the pipeline's automated rollback works, a non-existent route
(`/simulacro/`, expecting HTTP 200) was added to the smoke test. When the change
was merged into `main`, the pipeline deployed the new version, the smoke test
failed, and the rollback step restored the version recorded before the deploy.
**Production was back on the previous version 58 seconds after the deploy, with
no human intervention.** The change was then reverted on `main` through a PR,
and the pipeline went green.

## Hypothesis

> If a deploy to `main` fails the smoke test, the pipeline restores the version
> that was active before the deploy on its own.

Until this drill, the rollback step had never run: it was always skipped because
the smoke test passed. An untested recovery mechanism provides no guarantees.

**Result: hypothesis confirmed.**

## Impact

- **Users:** none. The change only touched `scripts/smoke_test.py`, which is not
  part of the site; the "faulty" version served the same content.
- **Faulty version live:** 58 s (`c592991a`).
- **`main` containing the drill change:** ~18 min, between merging PR #8 and
  PR #9. During that window, any other merge would have been deployed and rolled
  back automatically. No other merges happened.

## Context

- Static Astro site served by Cloudflare Workers (static assets).
- GitHub Actions pipeline. On push to `main`:
  1. **Record production version:** saves the ID of the active version.
  2. **Deploy** with `wrangler deploy`.
  3. **Smoke test** (`scripts/smoke_test.py`): checks routes and that the
     `version` meta tag matches the commit; up to 6 attempts, 10 s apart.
  4. **Rollback** to the recorded version, only if the smoke test fails.
- Rollback targets a specific ID rather than "the previous version", because
  the previous one could be a PR preview.

## Starting state

| | |
|---|---|
| Commit in production | `c0fdd5b` |
| Active version | `58a4f63f-0cea-4d48-96a8-d7523e38d79c` (100%) |
| Last `main` run | Green |
| Smoke test against production | OK |

## Timeline

| Local time (UTC−6) | UTC | Event |
|---|---|---|
| 21:33:11 | 03:33:11 | PR #8 opened with the `/simulacro/` route |
| 21:33:15 | 03:33:15 | PR run: **green** (the smoke test does not run on PRs) |
| 21:34:11 | 03:34:11 | PR #8 merged into `main` (`95651b2`) |
| 21:34:14 | 03:34:14 | Run 46569486868 starts on `main` |
| 21:34:43 | 03:34:43 | "Record version" saves `58a4f63f` |
| 21:34:48 | 03:34:48 | `c592991a` deployed to 100% |
| 21:34:49 | 03:34:49 | Smoke test starts |
| 21:35:43 | 03:35:43 | Smoke test fails after 6 attempts: `/simulacro/: HTTP 404, expected 200` |
| 21:35:46 | 03:35:46 | Rollback restores `58a4f63f` to 100%, with the message "Smoke test fallido en 95651b2…" |
| 21:35:49 | 03:35:49 | Run finishes **red** (expected) |
| ~21:36 | ~03:36 | GitHub email "Run failed: CI/CD - main" arrives |
| 21:52:21 | 03:52:21 | PR #9 merged, reverting PR #8 (`98f11b0`) |
| 21:52:59 | 03:52:59 | `24edcacc` deployed to 100% |
| 21:53:01 | 03:53:01 | Smoke test OK on first attempt; rollback skipped; run **green** |

## Metrics

| Metric | Value | Measured as |
|---|---|---|
| Time to detect | **55 s** | Deploy (21:34:48) → smoke test failure (21:35:43) |
| Time to recover (MTTR) | **58 s** | Deploy (21:34:48) → rollback complete (21:35:46) |
| Merge → recovery | 1 min 35 s | 21:34:11 → 21:35:46 |
| Recovery → notification | ~15 s | GitHub email |
| Faulty merge → fix on `main` | ~18 min | 21:34:11 → 21:52:21 |

Almost all of the detection time is deliberate waiting: 6 attempts with 10 s
between them, meant to tolerate propagation of the new version.

## Detection

The smoke test caught the failure as designed. The alert arrived through
GitHub's automatic email when the run finished red: nobody had to be watching
the pipeline.

## Response and recovery

- **Automated:** the rollback step ran
  `wrangler rollback 58a4f63f… --message "Smoke test fallido en 95651b2…"`.
  Wrangler asks two questions (message and confirmation), but in a
  non-interactive environment it used its defaults and continued
  ("Using default value in non-interactive context").
- **Manual:** the change was reverted on `main` with `git revert -m 1` in a
  separate PR (PR #9). Rollback stops the damage in production, but the faulty
  code stays on `main` until it is fixed.

## Post-incident verification

- `wrangler deployments status` showed `58a4f63f` at 100% with the rollback
  message.
- Production served `c0fdd5b` (`version` meta tag) and passed that version's
  smoke test.
- After PR #9: version `24edcacc` at 100%, production serving `98f11b0`, smoke
  test OK.

## What went well

1. **Rollback worked on the first try**, to the right ID, in 3 seconds.
2. **Recording the version beforehand worked:** the ID saved before the deploy
   was exactly the one restored.
3. **Wrangler did not hang waiting for confirmation in CI**, which was the main
   risk being tested.
4. **The alert arrived on its own** by email.
5. **The rollback message** leaves a trail in Cloudflare of why it happened and
   which commit caused it.

## What went wrong or was surprising

1. **The PR was green.** The preview does not run the smoke test, so this kind
   of failure is only caught after deploying to production.
2. **Smoke test output is not visible live.** All 6 attempts appear in the log
   with the same timestamp (21:35:43): Python buffers output when it is not
   writing to a terminal and prints it at exit. For almost a minute the log
   showed nothing.
3. **Deploys do not record which commit they published.**
   `wrangler deployments list` shows `Source: Unknown` and no message; only the
   rollback has one.
4. **`main` keeps the faulty code after the rollback.** This is expected, but it
   requires reverting quickly: until then, every merge gets deployed and rolled
   back automatically.
5. **`gh run watch` kept running** after the run finished (gh 2.46). Not part of
   the system, but confusing while following the drill.

## Action items

| # | Action | Priority | Status |
|---|---|---|---|
| 1 | Run the smoke test unbuffered (`python -u` in the workflow or `flush=True` in the script) to see each attempt live | High | Done (PR #11) |
| 2 | Add `--message` with the commit SHA to `wrangler deploy`, to know what each deploy published | Medium | Done (PR #11) |
| 3 | Run the smoke test against the PR preview, to catch failures before merging | Medium | Open (phase 3) |
| 4 | Document in `docs/FASE1.md` that the revert must happen right away and nothing should be merged between the drill and the revert | Low | Done (PR #11) |
| 5 | Repeat the drill after major pipeline changes (e.g., when splitting CI and deploy) | Low | Done ([drill 2](2026-11-30-rollback-drill-2.en.md)) |
| 6 | Upgrade `gh` to a recent version | Low | Done (Nov 30, 2026): gh 2.106.0 |

## Lessons learned

- **An untested rollback is not a rollback.** There is now evidence that it
  works, with measured times.
- **Rollback and fix are separate steps:** the first restores service in
  seconds; the second fixes the code and can wait minutes, but not days.
- **The times measured here** (55 s to detect, 58 s to recover) are the baseline
  for defining SLOs in phase 3.

## Evidence

- Drill PR: https://github.com/cgibrancortesc-gibcort/photo-portfolio-gibran_cortes/pull/8
- Run with rollback: https://github.com/cgibrancortesc-gibcort/photo-portfolio-gibran_cortes/actions/runs/46569486868
- Revert PR: https://github.com/cgibrancortesc-gibcort/photo-portfolio-gibran_cortes/pull/9
- Run after the revert: https://github.com/cgibrancortesc-gibcort/photo-portfolio-gibran_cortes/actions/runs/46571661662
- Cloudflare versions: `58a4f63f` (restored), `c592991a` (faulty),
  `24edcacc` (after the revert)
