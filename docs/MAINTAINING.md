# Maintaining

For the person who merges to `main`. Merging publishes the site.

## Update the data

`pipeline/schedule.toml` records when each series is released and which period the site holds.

```sh
.venv/bin/python -m pipeline.schedule            # what is overdue
.venv/bin/python -m pipeline.update --due        # update every overdue automatic release
.venv/bin/python -m pipeline.update mospi-cpi    # update one release, by its id
```

GitHub runs the update [every Monday and Thursday](../.github/workflows/update-data.yml) and opens a pull request with the old and new values. Before merging it:

1. Look for a jump, a missing year or a changed unit, and open one or two figures on the publisher's page.
2. Read the text beside the figures that changed. The files in `frontend/src/content/`, `todayModel.js` and `sinceModel.js` describe some patterns in words, and a refresh does not change those.
3. Wait for the checks and look at the Vercel preview.

If the job fails, its summary says why:

| Reason | What to do |
| --- | --- |
| A finding would change | Compare the results. If you agree, run the update with `--accept-findings` and review that finding's text. Never change a rule to keep a result |
| Figures would be lost | Check whether the publisher withdrew them or changed its format |
| The download failed | Try again later, then check whether the address changed |

GitHub stops the job after 60 days without activity in the repository. Turn it on again under **Actions → Update data**.

**Reserve Bank of India tables** cannot be downloaded by script. Put the Excel files in `data/raw/rbi_subscription/` with the names RBI gave them, and update the release by its id, such as `rbi-reserves`.

**Manual releases** need a person to find the publication. Update the adapter or its table, then `holds` and the next date in `schedule.toml`.

## Publish and undo

1. Review the pull request, approve it, and merge when both checks pass. Vercel builds `main` in about a minute.
2. Open [indiaovertime.com](https://indiaovertime.com) and check the pages that changed.
3. If something is wrong, choose an earlier deployment in Vercel and select **Instant Rollback**. Then revert the pull request, so that `main` matches the site. Vercel publishes nothing new until you promote a deployment.

GitHub does not let you approve your own pull request. As the repository's owner you can merge it by bypassing the rules, which also skips the checks, so wait for them to pass first.

Larger work can be collected on `dev`, which has the same protection and its own Vercel preview, and merged to `main` in one pull request.
