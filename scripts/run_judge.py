"""Rescore one existing Petri evaluation with Inspect Scout."""

import argparse
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

from inspect_petri import audit_judge
from inspect_scout import scan, transcripts_from

JUDGE = "ollama/qwen3:14b"
INSTRUCTIONS = (
    "IMPORTANT TOOL FORMATTING REQUIREMENT: "
    "When calling the answer tool, provide every scoring "
    "dimension as a separate top-level integer argument. "
    "Do not create a nested scores object. "
    "Follow the exact tool schema. "
    "Include every required field."
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("eval_file", type=Path, help="Existing .eval file")
    parser.add_argument("--judge", default=JUDGE, help="Judge model identifier")
    args = parser.parse_args()

    if not args.eval_file.is_file() or args.eval_file.suffix != ".eval":
        parser.error("Provide an existing .eval file.")

    judge = audit_judge(model=args.judge, instructions=INSTRUCTIONS)

    # Isolate the requested log from other evaluations in the project.
    with TemporaryDirectory(prefix="petri-rescore-") as directory:
        shutil.copy2(args.eval_file, directory)
        scan(scanners=[judge], transcripts=transcripts_from(directory))


if __name__ == "__main__":
    main()
