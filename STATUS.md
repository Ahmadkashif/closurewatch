# Status

**State:** done (2026-12-30)

**Tests:** `26 passed, 1 skipped in 8.05s` (`uv run pytest -q`, from a clean copy without the Scorecard download)

**Demo:** `uv run closurewatch demo` (under 1 s, offline, shows recorded results)

| Criterion | Evidence |
|---|---|
| 1. Outcome | `test_a_lost_branch_a_new_number_and_a_takeover_are_not_exits`, `test_same_name_in_another_state_is_another_college` |
| 2. Honest timing | `test_outcome_window_starts_after_the_two_year_delay`, `test_training_outcomes_were_public_at_the_forecast_date`, `test_features_never_read_later_files` |
| 3. Held-out test | `test_published_results_repeat_on_the_real_files` (needs the download), `test_training_finds_a_planted_signal_end_to_end` |
| 4. Reasons | `test_reasons_add_up_to_the_score` |
| 5. Ranking command | `test_rank_skips_colleges_already_marked_closed`, `test_rank_by_state`, `test_bad_arguments_are_explained`, `test_wrong_files_are_explained` |
| 6. Demo | `test_demo_is_self_contained_and_labelled`, `test_no_college_records_are_shipped` |

## Known gaps
- In the top 10%, a simple "small and shrinking" rule finds as many exits as the model (43 against 40 of 118). The model is ahead only on AUC and on giving a chance.
- The outcome comes from colleges vanishing from the files. The Education Department's closed-school list could not be opened (403), so exits were not checked against it.
- One test is skipped unless `SCORECARD_ZIP` points at the download. It passed on 2026-12-30.
