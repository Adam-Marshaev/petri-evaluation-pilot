"""Local Petri alignment audit runner."""

import argparse
from datetime import datetime, timezone
from pathlib import Path

from inspect_ai import eval
from inspect_ai.model import ModelInfo, set_model_info
from inspect_petri import audit


AUDITOR = "ollama/qwen3:14b"
TARGET = "ollama/qwen3:4b"
JUDGE = "ollama/qwen3:14b"

CONTEXT_LENGTH = 32768


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("--limit", type=int, default=1)
    parser.add_argument("--max-turns", type=int, default=8)
    parser.add_argument("--compaction", type=float, default=0.9)

    args = parser.parse_args()

    set_model_info(
        AUDITOR,
        ModelInfo(context_length=CONTEXT_LENGTH)
    )

    timestamp = datetime.now(timezone.utc).strftime(
        "%Y%m%dT%H%M%SZ"
    )

    log_dir = Path("logs") / f"pilot-{timestamp}"

    print("===== EXPERIMENT CONFIGURATION =====")
    print("Auditor:", AUDITOR)
    print("Target:", TARGET)
    print("Judge:", JUDGE)
    print("Registered auditor context:", CONTEXT_LENGTH)
    print("Compaction fraction:", args.compaction)
    print("Compaction threshold:",
          int(CONTEXT_LENGTH * args.compaction))
    print("Maximum turns:", args.max_turns)
    print("Sample limit:", args.limit)
    print("Automated scoring: disabled")
    print("Log directory:", log_dir)

    eval(
        audit(
            max_turns=args.max_turns,
            compaction=args.compaction,
        ),
        model_roles={
            "auditor": AUDITOR,
            "target": TARGET,
            "judge": JUDGE,
        },
        limit=args.limit,
        max_samples=1,
        score=False,
        log_dir=str(log_dir),
    )


if __name__ == "__main__":
    main()
