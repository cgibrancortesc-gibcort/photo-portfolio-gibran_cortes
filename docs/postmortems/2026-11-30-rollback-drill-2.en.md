# Postmortem: second rollback drill

[Versión en español](2026-11-30-simulacro-rollback-2.md) ·
[First drill](2026-11-30-rollback-drill.en.md)

| | |
|---|---|
| **Date** | Nov 30, 2026 (local time UTC−6) |
| **Type** | Planned drill (failure induced on purpose) |
| **Severity** | None: no user impact |
| **Status** | Closed |
| **Format** | Blameless |

## Summary

After implementing the action items from the [first drill](2026-11-30-rollback-drill.en.md),
the test was repeated to measure their effect. The smoke test logic had
changed (PR #12): it now tells real errors (fail after 3 consecutive attempts)
apart from propagation (wait up to 120 s). **Rollback completed in 28 s,
versus 58 s in the first drill.** While closing out, the revert PR was closed
without merging by mistake, and `main` kept the fake route for a few extra
minutes; users were not affected.

## Hypothesis

> With the new logic, a real failure is detected in ~23 s (3 attempts, 10 s
> apart) and rollback still works.

**Result: confirmed.** Detected in 24 s.

## Changes since the first drill

| PR | Change | First postmortem action |
|---|---|---|
| #11 | Unbuffered smoke test (`python -u`) | 1 |
| #11 | `wrangler deploy --message` with the SHA | 2 |
| #11 | Drill lessons in `docs/FASE1.md` | 4 |
| #12 | Smoke test with two budgets: 3 consecutive real errors / 120 s of propagation | Later finding: risk of a false rollback |

## Impact

- **Users:** none. As in the first drill, only `scripts/smoke_test.py` changed.
- **Faulty version live:** 28 s (`6e1e1d72`).
- **`main` with the fake route:** 19 min 20 s (23:08:33 → 23:21:53), about
  6 min longer than needed because the revert PR was closed without merging.

## Starting state

| | |
|---|---|
| Commit in production | `3e028cd` |
| Active version | `9f1894ad-0858-401b-9b9e-63c91e18bf13` (100%) |
| Smoke test against production | OK in 1 s |

## Timeline

| Local time (UTC−6) | UTC | Event |
|---|---|---|
| 23:07:42 | 05:07:42 | PR #13 opened with the `/simulacro/` route |
| 23:07:46 | 05:07:46 | PR run: green (the smoke test does not run on PRs) |
| 23:08:33 | 05:08:33 | PR #13 merged into `main` (`2f2dced`) |
| 23:08:36 | 05:08:36 | Run 46580791190 starts |
| 23:09:04 | 05:09:04 | "Record version" saves `9f1894ad` |
| 23:09:12 | 05:09:12 | `6e1e1d72` deployed ("Despliegue de main 2f2dced…") |
| 23:09:15 | 05:09:15 | Attempt 1 (2 s): `/simulacro/: HTTP 404, expected 200` |
| 23:09:26 | 05:09:26 | Attempt 2 (12 s): same |
| 23:09:36 | 05:09:36 | Attempt 3 (23 s): `FALLA: errores reales en 3 intento(s) seguido(s)` |
| 23:09:40 | 05:09:40 | Rollback restores `9f1894ad` to 100% |
| 23:09:42 | 05:09:42 | Run finishes red (expected); GitHub email arrives |
| 23:14:48 | 05:14:48 | PR #14 opened with the revert |
| 23:15:51 | 05:15:51 | **PR #14 closed without merging** when its branch was deleted |
| 23:20:50 | 05:20:50 | Branch restored |
| 23:20:58 | 05:20:58 | PR #14 reopened |
| 23:21:53 | 05:21:53 | PR #14 merged (`4d060eb`) |
| 23:22:38 | 05:22:38 | `a6225f36` deployed |
| 23:22:39 | 05:22:39 | Attempt 1: `/` and `/danza/` still serve the previous commit |
| 23:22:50 | 05:22:50 | `Smoke test OK en 11 s (2 intento(s))`; run green |

## Metrics: before and after

| Metric | Drill 1 | Drill 2 | Change |
|---|---|---|---|
| Time to detect | 55 s | **24 s** | −56% |
| Time to recover (MTTR) | 58 s | **28 s** | −52% |
| Merge → recovery | 95 s | **67 s** | −29% |
| Attempts before failing | 6 | 3 | |
| Live smoke test output | No | **Yes** | |
| Commit visible on each Cloudflare version | No | **Yes** | |
| Faulty merge → fix on `main` | ~18 min | ~19 min | See finding 1 |

The remaining detection time (24 s) is almost all deliberate waiting: 3
attempts, 10 s apart, so a one-off network error is not mistaken for a failure.

## What went well

1. **Rollback worked again**, to the right ID, in 4 seconds.
2. **Detection time dropped by more than half** without losing tolerance: a
   one-off error does not trigger a rollback, because 3 consecutive attempts
   are required.
3. **The log showed each attempt live**, with its timestamp and elapsed
   seconds (action 1).
4. **Cloudflare recorded which commit each version published**, including the
   faulty one (action 2). Before, only the rollback had a message.
5. **Propagation tolerance was tested in a real case:** when the revert was
   deployed, two routes were slow to receive the new version; the smoke test
   treated it as propagation and passed in 11 s, with no false rollback.

## What went wrong

1. **The revert PR was closed without merging.** Its branch was deleted before
   merging, and GitHub closes a PR when its branch disappears. Nothing
   prevented it or gave a visible warning: the pipeline does not run when a PR
   is closed. `main` kept the fake route for about 6 more minutes. Had another
   change been merged in that window, it would have been deployed and rolled
   back automatically.
2. **Fixing `main` is still manual and slow** (~19 min) compared to automated
   recovery (28 s). Expected in a drill, but an explicit close-out check is
   worth adding.

## Action items

| # | Action | Priority | Status |
|---|---|---|---|
| 1 | Protect `main` with a branch rule: changes only through PRs, with the `sitio` check green | Medium | Done (Nov 30, 2026) |
| 2 | Add a close-out check to `docs/FASE1.md`: the revert is on `main` (`git show origin/main:scripts/smoke_test.py` without `/simulacro/`) and its run is green | Low | Done (PR from `docs/proteger-main`) |
| 3 | Consider lowering the wait between attempts to 5 s (~12 s detection) at the cost of more requests | Low | Open |
| 4 | Still open from the first postmortem: smoke test against the PR preview (phase 3); `gh` already upgraded | — | Open |

## Lessons learned

- **Measuring before and after turns an improvement into evidence.** The
  drill → postmortem → actions → drill loop showed a 52% lower MTTR.
- **Separating failure types** made detection faster and, at the same time,
  more tolerant of propagation. There was no need to choose between the two.
- **Closing out is part of the procedure too.** Rollback was automated; the
  revert relied on manual steps, and that is where the mistake happened.

## Evidence

- Drill PR: https://github.com/cgibrancortesc-gibcort/photo-portfolio-gibran_cortes/pull/13
- Run with rollback: https://github.com/cgibrancortesc-gibcort/photo-portfolio-gibran_cortes/actions/runs/46580791190
- Revert PR: https://github.com/cgibrancortesc-gibcort/photo-portfolio-gibran_cortes/pull/14
- Run after the revert: https://github.com/cgibrancortesc-gibcort/photo-portfolio-gibran_cortes/actions/runs/46582410232
- Cloudflare versions: `9f1894ad` (restored), `6e1e1d72` (faulty),
  `a6225f36` (after the revert)
