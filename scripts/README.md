# Scripts index

This directory contains repository validators, blind-test corpus tools, and archived experiment runners/replay validators.

> [!IMPORTANT]
> Scripts in the third section are referenced by exact path and SHA-256 digest in `evals/**/preregistration.json`. Do **not** move, rename, or edit them without invalidating preregistered experiment verification.

## 1. Repository and site validators

| Script | Purpose |
|---|---|
| [check_all.py](check_all.py) | Unified one-command runner for packaging, site, Python/Node tests, and frozen eval replays (`--fast` / `--only`) |
| [validate.py](validate.py) | Validates skill metadata, standalone link boundaries, MIT notices, and repository hygiene |
| [validate_site.py](validate_site.py) | Verifies the `blind-v6` corpus, generation records, HTML asset links, and `backend/catalog.js` parity |
| [verify_sol_guided_replay.py](verify_sol_guided_replay.py) | Replays the frozen quote-guided Sol check with order-independent cost totals on Python 3.10+ |

## 2. Blind-test corpus and reader-stats tools

| Script | Purpose |
|---|---|
| [build_blind_catalog.py](build_blind_catalog.py) | Builds the classic/combined dataset and updates `backend/catalog.js` |
| [build_modern_extension.py](build_modern_extension.py) | Assembles the `blind-v6` contemporary Doctorow batch on top of the frozen `v5` archive |
| [run_fresh_generations.py](run_fresh_generations.py) | Runs isolated tool-disabled generation stages for blind comparison batches |
| [publish_fresh_artifacts.py](publish_fresh_artifacts.py) | Publishes generation outputs, manifests, and hashes into `site/research/` |
| [report_blind_stats.py](report_blind_stats.py) | Compares offline `/stats` JSON aggregates by work against frozen model evaluations |

## 3. Frozen preregistered experiment runners and replay validators

| Script | Experiment / Role |
|---|---|
| [validate_budget_trial.py](validate_budget_trial.py) | Replays saved `budget-translation-20261030` metrics and gates |
| [verify_budget_trial.py](verify_budget_trial.py) | Verifies `budget-translation-20261030` artifact integrity and token accounting |
| [verify_budget_repeat.py](verify_budget_repeat.py) | Replays and verifies `budget-translation-20261030/replication-2` isolation and costs |
| [validate_targeted_trial.py](validate_targeted_trial.py) | Replays `targeted-review-20261030` gates and integration decisions |
| [run_budget_trial.py](run_budget_trial.py) | Preregistered runner for Terra/Luna budget translation pilot |
| [analyze_budget_trial.py](analyze_budget_trial.py) | Analyzes Terra/Luna quality metrics and route coverage |
| [route_budget_trial.py](route_budget_trial.py) | Routes low-cost pilot outputs to escalation stages |
| [resume_budget_routing.py](resume_budget_routing.py) | Resumes routing from saved audit receipts |
| [final_budget_blind_audit.py](final_budget_blind_audit.py) | Runs masked final prose audit for the budget pilot |
| [publish_budget_trial.py](publish_budget_trial.py) | Publishes `budget-translation-20261030` artifacts |
| [repeat_budget_trial.py](repeat_budget_trial.py) | Runner for the second independent Terra/Luna realization |
| [repeat_budget_coverage_adapter.py](repeat_budget_coverage_adapter.py) | Decodes grouped coverage notation in `replication-2` without resampling |
| [publish_budget_repeat.py](publish_budget_repeat.py) | Publishes `replication-2` artifacts |
| [report_budget_repeat.py](report_budget_repeat.py) | Generates side-by-side `replication-2` report |
| [budget_audit_format_adapter.py](budget_audit_format_adapter.py) | Normalizes audit schema variations in budget artifacts |
| [budget_coverage_adapter.py](budget_coverage_adapter.py) | Handles missing-output coverage checks in budget audit replay |
| [budget_economic_gate.py](budget_economic_gate.py) | Evaluates combined quality and full-route cost gates |
| [budget_metric_view.py](budget_metric_view.py) | Aggregates affected fragment counts across audit views |
| [budget_prose_coverage_recovery.py](budget_prose_coverage_recovery.py) | Recovers exact source-bound audit coverage without model retries |
| [budget_quality_veto.py](budget_quality_veto.py) | Vetoes cost savings when known errors persist |
| [translation_economics.py](translation_economics.py) | Computes Standard API-equivalent token and cache costs |
| [run_targeted_trial.py](run_targeted_trial.py) | Preregistered runner for `targeted-review-20261030` |
| [analyze_targeted_trial.py](analyze_targeted_trial.py) | Computes paired sign tests and Holm stepdown adjustments |
| [publish_targeted_trial.py](publish_targeted_trial.py) | Publishes `targeted-review-20261030` artifacts |
| [sol_micro_trial.py](sol_micro_trial.py) | Preregistered runner and replay check for `sol-micro-20261031` |
| [sol_micro_transport.py](sol_micro_transport.py) | Local transport binding helper for `sol-micro-20261031` |
| [sol_patch_trial.py](sol_patch_trial.py) | Preregistered runner and replay check for `sol-patch-20261031` |
| [sol_guided_patch.py](sol_guided_patch.py) | Quote-guided local repair follow-up runner and replay check |
