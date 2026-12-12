"""Generate deployment metadata from the first-parent Git history."""

import argparse
import json
import re
import subprocess
import sys
from collections import defaultdict
from datetime import UTC, date, datetime
from pathlib import Path


def _git(*args: str) -> str:
    # Run Git without a shell.
    return subprocess.run(  # noqa: S603
        ["git", *args],  # noqa: S607
        stdout=subprocess.PIPE,
        check=True,
        encoding="utf-8",
        errors="replace",
    ).stdout


def _trailers(message: str) -> dict[str, list[str]]:
    """Read the final paragraph, including GitHub's unindented wraps."""
    trailers: dict[str, list[str]] = defaultdict(list)
    paragraphs = re.split(
        r"\n[ \t]*\n", message.replace("\r\n", "\n").rstrip()
    )
    if len(paragraphs) < 2:
        return trailers

    key = None
    for line in paragraphs[-1].splitlines():
        match = re.fullmatch(r"([\w-]+):(?:[ \t]+(.*))?", line)
        if match:
            key = match[1].casefold()
            trailers[key].append((match[2] or "").strip())
        elif key is None:
            # A mention inside a paragraph is not a trailer block.
            break
        elif trailers[key][-1]:
            trailers[key][-1] += " " + line.strip()
    return trailers


def check_message(message: str) -> None:
    title = message.split("\n", 1)[0]
    match = re.fullmatch(
        r"(?:feat|fix|docs|refactor|perf|test|build|ci|chore|style|revert)"
        r"(?:\([a-z0-9][a-z0-9._/-]*\))?(?P<breaking>!)?: \S(?:.*\S)?",
        title,
    )
    if not match:
        raise ValueError(
            "Use a Conventional Commit title: type(scope): summary."
        )

    trailers = _trailers(message)
    fragments = trailers["changelog"]
    if not fragments or not all(fragments):
        raise ValueError(
            "Add a nonempty Changelog: trailer to the message footer."
        )
    if "skip" in fragments and fragments != ["skip"]:
        raise ValueError(
            "Changelog: skip cannot be combined with other entries."
        )
    if match["breaking"] and not any(trailers["breaking-change"]):
        raise ValueError(
            "Add a BREAKING-CHANGE: trailer explaining the impact."
        )


def generate(ref: str, output: Path) -> str:
    shallow = _git("rev-parse", "--is-shallow-repository").strip()
    if shallow == "true":
        raise ValueError(
            "Full Git history is required; run git fetch --unshallow."
        )

    sha = _git(
        "rev-parse", "--verify", "--end-of-options", f"{ref}^{{commit}}"
    )
    fields = (
        _git(
            "log",
            "--first-parent",
            "--no-notes",
            "--no-show-signature",
            "-z",
            "--format=%ct%x00%H%x00%s%x00%B",
            sha.strip(),
            "--",
        )
        .removesuffix("\0")
        .split("\0")
    )
    groups: dict[date, list[str]] = defaultdict(list)
    versions: list[tuple[str, str, str]] = []
    commits = zip(
        fields[::4], fields[1::4], fields[2::4], fields[3::4], strict=True
    )
    for offset, (timestamp, oid, subject, message) in enumerate(commits):
        day = datetime.fromtimestamp(int(timestamp), UTC).date()
        short = oid[:12]
        suffix = len(fields) // 4 - offset
        versions.append((short, oid, f"{day:%Y.%m.%d}.{suffix}"))
        fragments = [note for note in _trailers(message)["changelog"] if note]
        if fragments == ["skip"]:
            continue
        for text in fragments or [subject or "(no subject)"]:
            text = re.sub(r"([\\`*_{}\[\]<>~&])", r"\\\1", text)
            groups[day].append(f"- {text} (`{short}`)")

    version = versions[0][2]
    lines = ["# Changelog", ""]
    for day in sorted(groups, reverse=True):
        lines.extend([f"## {day.isoformat()}", "", *groups[day], ""])

    output.mkdir(parents=True, exist_ok=True)
    (output / "version.txt").write_text(f"{version}\n", encoding="utf-8")
    (output / "changelog.md").write_text("\n".join(lines), encoding="utf-8")
    (output / "versions.tsv").write_text(
        "short_sha\tsha\tversion\n"
        + "".join("\t".join(row) + "\n" for row in versions),
        encoding="utf-8",
    )
    return version


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ref", default="HEAD")
    parser.add_argument(
        "--output", type=Path, default=Path(".artifacts/release")
    )
    checks = parser.add_mutually_exclusive_group()
    checks.add_argument(
        "--check-pr",
        action="store_true",
        help="Read GitHub event JSON from stdin",
    )
    checks.add_argument(
        "--check-commit",
        action="store_true",
        help="Check the selected Git commit",
    )
    args = parser.parse_args()
    try:
        if args.check_pr:
            pr = json.load(sys.stdin)["pull_request"]
            check_message(f"{pr['title']}\n\n{pr['body'] or ''}")
        elif args.check_commit:
            message = _git(
                "log", "-1", "--no-notes", "--format=%B", args.ref, "--"
            )
            check_message(message)
        else:
            version = generate(args.ref, args.output)
            print(f"{version}: {args.output / 'changelog.md'}")
    except (subprocess.CalledProcessError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
