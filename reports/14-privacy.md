# Private release audit

## Repository timing

GitHub reports creation on 21 December 2026 at 11:56:18 IST. The organizer's announcement that the brief was live was dated 11:24:38 IST that morning. Creation followed the announcement by 31 minutes and 40 seconds. This establishes ordering without claiming a precise portal unlock time. The underlying email stays private.

## Public release scope

The repository contains source code, tests, aggregate diagnostics, reports, the PDFs, an SVG and a dashboard extract. Git history includes earlier versions and commit attribution. The original review covered the pre-deployment history. A subsequent metadata check flagged one commit for review. The document and aggregate checks passed separately.

The [read-only check](../review_release.py) examines all commits reachable from local refs, filenames and distinct file versions. For PDFs it reads text, metadata and link targets. It checks page counts and SQL links on the current commit. The review includes common key formats, personal paths, email addresses and dataset ID patterns. The diagnostics report shows masked ID shapes with digits replaced by nines. These format summaries are excluded only on the corresponding lines.

The scan found no matching sensitive files or credentials requiring removal. It cannot establish the absence of every possible secret, identify every person from prose or assess information held by outsiders. It excludes unreachable Git objects, untracked files and third-party services.

## Aggregate disclosure review

The [extract](../dashboard/aggregate.json) contains 2,925 combinations of city, band, period and assigned group. Seven numeric fields describe orders, gross value, contribution, on-time deliveries, buyers, repeat buyers and allocated store cost. The minimum group size is 28 distinct buyers. No customer, store, rider or order ID goes into the app.

| Period | Exactly one repeat buyer | One to four repeat buyers | One to four late deliveries |
|---|---:|---:|---:|
| Daily | 136 | 491 | 16 |
| Weekly | 0 | 0 | 0 |
| Full window | 0 | 0 | 0 |

These are overlapping cells, not unique people. The first count is included in the second. A small numerator can reveal behavior if someone already knows who is in a slice and what the others did. Filtering the visible dashboard cannot protect data already in the repository. A minimum buyer count alone does not prevent inference.

**Before making the repository public**, review whether the daily detail is appropriate for this dataset. If daily detail needs restriction, revise the extract and review all historical copies before publishing. Removing a chart or deleting only the latest copy would leave earlier data available. No history was rewritten during this audit.

## Repeat from a clean clone

Fetch all intended refs first. Use a separate local review environment with `pypdf==7.2.0` installed. Run `python review_release.py` from the root. The history check covers committed content. The schema and small-count check reads the working copy of the extract. Confirm the working tree is clean and the branch matches GitHub. Keep the [local viewer checks](13-hosting.md) and the later signed-out hosted test separate.
