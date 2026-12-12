import os
import subprocess

import pytest

from .release_metadata import check_message, generate


@pytest.mark.parametrize(
    "message",
    [
        "feat(export): add snapshots (#42)\n\nChangelog: Download snapshots.",
        "ci: update the runner\n\nChangelog: skip",
        "feat(api)!: split exports (#42)\n\nRefs #42\r\n\r\n"
        "BREAKING-CHANGE: Clients must migrate to\r\nthe new endpoint.\r\n"
        "Changelog: Download separate files for\r\neach site.\r\n"
        "Co-authored-by: Example <test@example.invalid>\r\n",
        "fix(api)!: change status codes\n\n"
        "BREAKING-CHANGE: Accept the new status code.\n"
        "Changelog: The status code changed.\nChangelog: See the API guide.",
    ],
)
def test_accepts_conventional_title_and_trailers(message):
    check_message(message)


@pytest.mark.parametrize(
    ("message", "error"),
    [
        ("Add snapshots\n\nChangelog: note", "Conventional Commit title"),
        ("feat: add snapshots\n\n- Changelog: note", "nonempty Changelog"),
        ("feat: add snapshots\n\nChangelog:", "nonempty Changelog"),
        ("feat: add snapshots\n\nChangelog:\nempty", "nonempty Changelog"),
        (
            "feat: add snapshots\n\nChangelog: note\n\nBody",
            "nonempty Changelog",
        ),
        ("feat: add snapshots\n\nBody\nChangelog: note", "nonempty Changelog"),
        (
            "feat: add snapshots\n\nChangelog: skip\nChangelog: note",
            "combined",
        ),
        ("fix!: change status codes\n\nChangelog: note", "BREAKING-CHANGE"),
    ],
)
def test_rejects_invalid_messages(message, error):
    with pytest.raises(ValueError, match=error):
        check_message(message)


def test_calver_and_day_grouped_first_parent_changelog(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    def git(*args, when=None):
        env = os.environ.copy()
        if when:
            env.update(GIT_AUTHOR_DATE=when, GIT_COMMITTER_DATE=when)
        # Commands only operate on the temporary test repository.
        return subprocess.run(  # noqa: S603
            [  # noqa: S607
                "git",
                "-c",
                "user.name=Synthos Test",
                "-c",
                "user.email=test@example.invalid",
                "-c",
                "commit.gpgsign=false",
                "-c",
                "core.hooksPath=/dev/null",
                *args,
            ],
            env=env,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()

    git("init", "-b", "main")
    git(
        "commit",
        "--allow-empty",
        "-m",
        "legacy snapshot",
        when="2026-01-01T12:00:00Z",
    )
    git("switch", "-c", "feature")
    git(
        "commit",
        "--allow-empty",
        "-m",
        "draft feature commit",
        when="2026-01-02T08:00:00Z",
    )
    git("switch", "main")
    git(
        "merge",
        "--no-ff",
        "feature",
        "-m",
        "feat(export): add snapshots\n\n"
        "Changelog: Ignore this earlier example.\n\n"
        "Changelog: Download a snapshot\nfor each site.\n"
        "Changelog: Show <approved>\nstatus.\n"
        "Co-authored-by: Example <test@example.invalid>",
        when="2026-01-01T20:00:00-05:00",
    )
    git(
        "commit",
        "--allow-empty",
        "-m",
        "fix: use a stable URL\n\nChangelog: Keep URLs stable.",
        when="2026-01-02T10:00:00Z",
    )
    git(
        "commit",
        "--allow-empty",
        "-m",
        "ci: update the runner\n\nChangelog: skip",
        when="2026-01-02T11:00:00Z",
    )

    output = tmp_path / "release"
    assert generate("HEAD", output) == "2026.01.02.4"
    assert generate("HEAD~1", tmp_path / "earlier") == "2026.01.02.3"
    assert (output / "version.txt").read_text() == "2026.01.02.4\n"
    header, *rows = (output / "versions.tsv").read_text().splitlines()
    assert header == "short_sha\tsha\tversion"
    assert len(rows) == 4
    head = git("rev-parse", "HEAD")
    feature = git("rev-parse", "feature")
    assert rows[0] == f"{head[:12]}\t{head}\t2026.01.02.4"
    assert rows[1].endswith("\t2026.01.02.3")
    assert rows[-1].endswith("\t2026.01.01.1")
    assert all(feature not in row for row in rows)
    changelog = (output / "changelog.md").read_text()
    assert changelog.count("## 2026-01-02") == 1
    assert "## 2026-01-01" in changelog
    assert changelog.index("Keep URLs stable") < changelog.index(
        "Download a snapshot"
    )
    assert changelog.index("Download a snapshot") < changelog.index(
        "legacy snapshot"
    )
    assert "Download a snapshot for each site." in changelog
    assert r"Show \<approved\> status." in changelog
    assert "Co-authored-by" not in changelog
    assert "Ignore this earlier example" not in changelog
    assert "draft feature commit" not in changelog
    assert "update the runner" not in changelog
