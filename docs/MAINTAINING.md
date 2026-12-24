# Maintainer guide

Routine work for the person who merges to `main`. Merging publishes the site.

## Data updates

The [scheduled job](../.github/workflows/update-data.yml) runs on Mondays and Thursdays and opens a pull request from `data/scheduled-update`.

1. Read the old and new values in the pull request. Look for a jump, a missing year or a changed unit.
2. Open one or two figures on the publisher's own page.
3. Read the [page text that contains figures](ARCHITECTURE.md#figures-in-the-page-text) for the series that changed.
4. Wait for the Python and Frontend checks, look at the Vercel preview, then merge.

GitHub stops scheduled jobs in a public repository after 60 days without activity. Turn the job on again under **Actions → Update data**.

### When the job fails

The job summary says which release was not updated and why.

| Reason | What to do |
| --- | --- |
| A finding would change | Compare the old and new results. If you agree, run the update with `--accept-findings` and review the text of that finding |
| Figures would be lost | Check whether the publisher withdrew them or changed its format. Fix the adapter if the format changed |
| The download failed | Run the job again later. If it keeps failing, check whether the address changed |

### Releases without an automatic update

`python3 -m pipeline.schedule` lists what is overdue. Reserve Bank of India tables need [supplied files](ARCHITECTURE.md#files-supplied-by-the-maintainer). For a `manual` release, update the adapter or its table, then `holds` and the next date in `pipeline/schedule.toml`.

## Changed findings and comparisons

A new result needs a person to agree to it. Before merging:

- List the old and new result, and the source, in the pull request.
- Read the finding's text in `PUBLIC_CONTENT` in `frontend/src/content/public.js`, and in `study.js` if a chapter uses it.
- Do not change a rule to keep or avoid a result.

## Branches

Contributors branch from `main`. The maintainer can collect a larger piece of work on `dev`, which has its own Vercel preview, and merge it to `main` in one pull request.

## Publish and undo

1. Merge the pull request when both checks pass. Vercel builds `main` in about a minute.
2. Open [indiaovertime.com](https://indiaovertime.com) and check the pages that changed.
3. If something is wrong, choose an earlier deployment in Vercel and select **Instant Rollback**. Then revert the pull request on GitHub, so that `main` matches the site. After a rollback, Vercel does not publish new merges until you promote a deployment.

## The study

`/study` is marked as a draft. Before removing the notice in `DraftNote`, name an author and have someone outside the project check the figures and wording.
