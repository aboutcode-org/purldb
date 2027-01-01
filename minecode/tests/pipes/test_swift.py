#
# Copyright (c) nexB Inc. and others. All rights reserved.
# purldb is a trademark of nexB Inc.
# SPDX-License-Identifier: Apache-2.0
# See http://www.apache.org/licenses/LICENSE-2.0 for the license text.
# See https://github.com/aboutcode-org/purldb for support or download.
# See https://aboutcode.org for more information about nexB OSS projects.
#

from pathlib import Path
from unittest import TestCase
import saneyaml
from minecode.pipes.swift import (
    get_tags_and_commits_from_git_output,
    generate_package_urls,
)

DATA_DIR = Path(__file__).parent.parent / "data" / "swift"


def logger(msg):
    print(msg)


class SwiftPipelineTests(TestCase):
    def _run_package_test(self, package_repo_url, commits_tags_file, expected_file, regen=False):
        with open(commits_tags_file, encoding="utf-8") as f:
            git_ls_remote = f.read()

        tags_and_commits = get_tags_and_commits_from_git_output(git_ls_remote)
        base_purl, generated_purls, _ = generate_package_urls(
            package_repo_url=package_repo_url,
            tags_and_commits=tags_and_commits,
            logger=logger,
        )

        if regen:
            with open(expected_file, encoding="utf-8", mode="w") as f:
                results = {
                    "base_purl": str(base_purl),
                    "purls": sorted(generated_purls),
                }
                f.write(saneyaml.dump(results))

        with open(expected_file, encoding="utf-8") as f:
            expected = saneyaml.load(f)
        assert base_purl.to_string() == expected["base_purl"]
        assert sorted(generated_purls) == expected["purls"]

    def test_swift_safe_collection_access(self):
        self._run_package_test(
            package_repo_url="https://github.com/RougeWare/Swift-Safe-Collection-Access",
            commits_tags_file=DATA_DIR / "commits_tags1.txt",
            expected_file=DATA_DIR / "expected1.yaml",
        )

    def test_human_string(self):
        self._run_package_test(
            package_repo_url="https://github.com/zonble/HumanString.git",
            commits_tags_file=DATA_DIR / "commits_tags2.txt",
            expected_file=DATA_DIR / "expected2.yaml",
        )

    def test_swift_financial(self):
        self._run_package_test(
            package_repo_url="https://github.com/zrluety/SwiftFinancial.git",
            commits_tags_file=DATA_DIR / "commits_tags3.txt",
            expected_file=DATA_DIR / "expected3.yaml",
        )

    def test_swift_xcf_sodium(self):
        self._run_package_test(
            package_repo_url="https://github.com/0xacdc/XCFSodium",
            commits_tags_file=DATA_DIR / "commits_tags4.txt",
            expected_file=DATA_DIR / "expected4.yaml",
        )

    def test_get_tags_and_commits_preserves_embedded_tag_prefix(self):
        commit = "1" * 40
        output = f"{commit}\trefs/tags/release/refs/tags/v1\n"
        assert list(get_tags_and_commits_from_git_output(output)) == [
            ("release/refs/tags/v1", commit),
        ]

    def test_get_tags_and_commits_uses_the_commit_of_annotated_tags(self):
        # git ls-remote lists an annotated tag twice: first with the sha of the
        # tag object, then with a "^{}" suffix and the sha of the commit.
        git_ls_remote = (
            "1111111111111111111111111111111111111111\tHEAD\n"
            "2222222222222222222222222222222222222222\trefs/tags/1.0.0\n"
            "3333333333333333333333333333333333333333\trefs/tags/1.0.0^{}\n"
            "4444444444444444444444444444444444444444\trefs/tags/1.1.0\n"
        )
        tags_and_commits = get_tags_and_commits_from_git_output(git_ls_remote)
        assert tags_and_commits == [
            ("HEAD", "1111111111111111111111111111111111111111"),
            ("1.0.0", "3333333333333333333333333333333333333333"),
            ("1.1.0", "4444444444444444444444444444444444444444"),
        ]

        _base_purl, generated_purls, _ = generate_package_urls(
            package_repo_url="https://github.com/example/example.git",
            tags_and_commits=tags_and_commits,
            logger=logger,
        )
        assert generated_purls == [
            "pkg:swift/github.com/example/example@1.0.0",
            "pkg:swift/github.com/example/example@1.1.0",
        ]
