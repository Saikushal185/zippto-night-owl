# Zippto Night Owl · Release review

The repository and PDFs are public. Hosted dashboard validation and competition submission remain pending.

| Check | Evidence and scope |
|---|---|
| Figures | [Independent calculations](08-validation.md) matched all fields of Q1–Q12 under the documented rules. The organizer’s answer key was unavailable. |
| Accounting | The independent bridge charges scheduled store costs in bulk. Network and city results agree with order-level allocation. The waiver remains negative before store costs under all three refund assumptions. |
| Experiment | All 336,000 customer-weeks reconcile. A leave-one-customer-out check agrees on all eight interval conclusions. The [main analysis](04-experiment.md) measures night outcomes. The [combined estimate](10-daytime.md) includes daytime effects. |
| Dashboard | The complete aggregate was cross-checked. A fresh local browser session showed 29,343 default deliveries, 287 for Hyderabad in the last control week and 173,726 across all hours. Daily drill-down, definitions, an empty selection and reset worked. |
| Documents | The [full report](../output/pdf/Zippto-Night-Owl.pdf) now includes the Phase 6 appendix and has six pages and 27 links to tracked targets, including 12 individual query files. The [CFO memo](../output/pdf/CFO-memo.pdf) is a separate single page. Both were rendered for visual inspection. |
| Data handling | The repository history was screened for raw archive and export filenames, common credential patterns and customer or order identifiers in text. No matches requiring removal were found. This is a limited pattern check. The dashboard uses aggregate records only. |
| AI judgment | The [counting correction](07-ai-judgment.md) is reproducible. The assistant performed these checks. Participant verification has not been recorded. |

## Final review

- Under **Overview → Report, CFO memo and SQL**, both downloaded PDFs matched the repository files byte for byte. With Day selected, the dashboard test matched the code for Q1–Q12 against the twelve SQL files. A local browser also checked Q12 from the Hyderabad control slice, reset, chat and the mobile forecast.
- The [release script](../review_release.py) checks relative Markdown links and section anchors in the current commit in addition to the PDF destinations, Git history and aggregate checks. See [review dependencies](14-privacy.md#repeat-from-a-clean-clone).

- The [evaluator review](12-evaluator-review.md) checks all 12 answer cells directly against the ZIP. The [sixth page](../output/pdf/Zippto-Night-Owl.pdf#page=6) connects the fee decision to the combined daytime result and policy-sensitive outlook.
- The [viewer rehearsal](13-hosting.md) passed without the source archive. The deployed URL and signed-out behavior still require testing after authorization.
- The [privacy review](14-privacy.md) verified the order of announcement and repository creation. Review disclosure of small daily counts before publication, including older versions of the extract.
- The [timed walkthrough](07-walkthrough.md) includes the dashboard, chat, forecast and follow-up challenges. The participant's own explanation remains separate from the automated checks.

## Repeat the local checks

Follow the [setup instructions](../README.md#reproduce-the-results), point the environment at the v1.1 ZIP, and run these commands in an activated environment from a fresh clone.

```powershell
python -m pip check
python -m unittest -v
python build.py
python verify_denominator.py
python verify_answers.py
git diff --exit-code
git status --short
```

The build stops on discrepancies. Check the source and assumptions before updating any references. The dashboard tests use the included aggregate. Rebuilding the full analysis requires the private archive.

## Public access checks

Anonymous HTTPS requests succeeded for the repository, the two PDF pages, the answer table, the Streamlit entrypoint and the twelve individual queries. The 16 corresponding raw downloads matched the Git blobs at commit `cb6e2a0`. The v1.1 question wording and sequence matched the 12 entries in the answer document. A clean rebuild and a separate CSV reconstruction agreed on the answers under the stated refund assumption. The organizer's scoring key was unavailable.

## Remaining steps

1. Review the [AI log](07-ai-judgment.md) and rehearse the [walkthrough](07-walkthrough.md). Add only actions actually taken by the participant.
2. Deploy the aggregate viewer using the [Streamlit settings](13-hosting.md). Keep the raw ZIP and all customer records outside the repository.
3. Add the hosted URL to the README and verify anonymous access from the deployed app to the report and query links.
4. In a signed-out browser repeat the three dashboard checks above. Confirm empty selections show a recoverable message. Verify filters, reset, drill-down and definitions.
5. Submit only after explicit authorization.
