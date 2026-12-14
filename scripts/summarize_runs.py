#!/usr/bin/env python3
import csv
import glob
import os
import statistics
import sys

COLUMNS = [
    "session",
    "runs",
    "success",
    "false_reports",
    "timeouts",
    "time_to_goal_s",
    "people_collisions_per_run",
    "object_collisions_per_run",
    "sii",
    "real_time_factor",
    "reset_s",
]


def mean_sd(values):
    if not values:
        return "-"
    if len(values) == 1:
        return f"{values[0]:.2f}"
    return f"{statistics.mean(values):.2f} ± {statistics.stdev(values):.2f}"


def read_csv(path):
    with open(path, newline="") as stream:
        return list(csv.DictReader(stream))


def pair_with_metrics(runs, metrics):
    pairs = []
    first = 0
    for run in runs:
        match = None
        for index in range(first, len(metrics)):
            if abs(float(metrics[index]["total_time"]) - float(run["sim_duration"])) < 0.5:
                match = index
                break
        if match is None:
            pairs.append((run, {}))
        else:
            pairs.append((run, metrics[match]))
            first = match + 1
    return pairs


def summarize(run_log, results_dir):
    tag = os.path.basename(run_log)[: -len("_runs.csv")]
    runs = read_csv(run_log)
    metric_files = glob.glob(os.path.join(results_dir, "*", tag + "_metrics.csv"))
    metrics = read_csv(metric_files[0]) if metric_files else []
    pairs = pair_with_metrics(runs, metrics)
    paired = sum(bool(metric) for _, metric in pairs)
    if paired != len(metrics):
        print(
            f"{tag}: {len(metrics) - paired} metrics rows of interrupted runs ignored",
            file=sys.stderr,
        )

    def metric(key):
        return [float(m[key]) for _, m in pairs if m.get(key) not in (None, "")]

    outcomes = [run["outcome"] for run in runs]
    successes = outcomes.count("success")
    sim = sum(float(run["sim_duration"]) for run in runs)
    wall = sum(float(run["wall_duration"]) for run in runs)
    row = {
        "session": tag,
        "runs": len(runs),
        "success": f"{100 * successes / len(runs):.0f}% ({successes}/{len(runs)})",
        "false_reports": outcomes.count("false_report"),
        "timeouts": outcomes.count("timeout"),
        "time_to_goal_s": mean_sd(
            [float(run["sim_duration"]) for run in runs if run["outcome"] == "success"]
        ),
        "people_collisions_per_run": mean_sd(metric("people_collision_counter")),
        "object_collisions_per_run": mean_sd(metric("object_collision_counter")),
        "sii": mean_sd(metric("average_sii")),
        "real_time_factor": f"{sim / wall:.2f}" if wall else "-",
        "reset_s": mean_sd(
            [float(run["wall_reset_overhead"]) for run in runs if run["wall_reset_overhead"]]
        ),
    }
    return row, len(runs), successes, outcomes.count("false_report"), sim, wall


def main():
    default = "~/social_nav_benchmark/results"
    results_dir = os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else default)
    run_logs = sorted(glob.glob(os.path.join(results_dir, "*_runs.csv")))
    summaries = [summarize(run_log, results_dir) for run_log in run_logs]
    summaries = [summary for summary in summaries if summary[1]]
    if not summaries:
        sys.exit(f"no run logs with runs in {results_dir}")
    print("| " + " | ".join(COLUMNS) + " |")
    print("|" + " --- |" * len(COLUMNS))
    for row, *_ in summaries:
        print("| " + " | ".join(str(row[column]) for column in COLUMNS) + " |")
    runs, successes, false_reports, sim, wall = (
        sum(summary[i] for summary in summaries) for i in range(1, 6)
    )
    print(
        f"\n{runs} runs, {successes} successes, {false_reports} false reports, "
        f"real-time factor {sim / wall:.2f}"
    )


if __name__ == "__main__":
    main()
