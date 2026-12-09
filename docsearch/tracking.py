from docsearch.report import OPTIONAL_KEYS

METRIC_KEYS = ("faithfulness", "citation_accuracy", "refusal_rate")


def log_runs(rows, answers, tracker) -> None:
    for r in rows:
        tracker.log_run(r.name, {"variant": r.name}, {"recall_at_5": r.recall_at_5, "mrr": r.mrr})
    if answers is not None:
        metrics = {k: answers[k] for k in METRIC_KEYS}
        metrics["cost_usd_per_question"] = answers["cost_usd_per_question"]
        metrics["seconds_per_question"] = answers["seconds_per_question"]
        metrics.update({key: answers[key] for key, *_ in OPTIONAL_KEYS if key in answers})
        tracker.log_run("Answers", {"questions": answers["questions"]}, metrics)


def mlflow_tracker(experiment: str):
    try:
        import mlflow
    except ImportError as e:
        raise ValueError("install mlflow: uv pip install mlflow") from e
    mlflow.set_experiment(experiment)

    class MlflowTracker:
        def log_run(self, name, params, metrics):
            with mlflow.start_run(run_name=name):
                mlflow.log_params(params)
                mlflow.log_metrics(metrics)

    return MlflowTracker()
