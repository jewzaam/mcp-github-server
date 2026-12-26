import unittest
from unittest.mock import MagicMock, patch

import gh_pulls_summary as g


def _pr(number=1, user=None, title="t"):
    return {"number": number, "title": title, "user": user, "html_url": "u",
            "draft": False, "created_at": "2025-01-01T00:00:00Z"}


class TestUrlRegexGroups(unittest.TestCase):
    @patch("gh_pulls_summary.fetch_pr_diff", return_value="+see https://e.com/a/b1 now\n")
    @patch("gh_pulls_summary.fetch_reviews", return_value=[])
    @patch("gh_pulls_summary.fetch_user_details", return_value=None)
    @patch("gh_pulls_summary.fetch_issue_events", return_value=[])
    @patch("gh_pulls_summary.fetch_pull_requests")
    def test_capture_groups_do_not_crash(self, prs, *_):
        prs.return_value = [_pr(user={"login": "x"})]
        import re
        for pattern in (r"(https://e\.com/\S+/(\w+))", r"https://(e)\.com/\S+"):
            out = g.fetch_and_process_pull_requests("o", "r", url_from_pr_content=pattern)
            self.assertEqual(out[0]["pr_body_urls_dict"], {"b1": "https://e.com/a/b1"})


class TestNullUsers(unittest.TestCase):
    @patch("gh_pulls_summary.fetch_pr_diff", return_value=None)
    @patch("gh_pulls_summary.fetch_reviews")
    @patch("gh_pulls_summary.fetch_user_details", return_value=None)
    @patch("gh_pulls_summary.fetch_issue_events", return_value=[])
    @patch("gh_pulls_summary.fetch_pull_requests")
    def test_deleted_user_pr_and_review(self, prs, _ev, _ud, reviews, _d):
        prs.return_value = [_pr(user=None)]
        reviews.return_value = [
            {"user": None, "state": "APPROVED", "submitted_at": "2025-01-02T00:00:00Z"},
            {"user": {"login": "a"}, "state": "APPROVED", "submitted_at": "2025-01-02T00:00:00Z"},
        ]
        out = g.fetch_and_process_pull_requests("o", "r")
        self.assertEqual(out[0]["author_name"], "ghost")
        self.assertEqual(out[0]["approvals"], 1)

    @patch("gh_pulls_summary.fetch_pr_diff", return_value=None)
    @patch("gh_pulls_summary.fetch_reviews", return_value=[])
    @patch("gh_pulls_summary.fetch_user_details", return_value=None)
    @patch("gh_pulls_summary.fetch_issue_events", return_value=[])
    @patch("gh_pulls_summary.fetch_pull_requests")
    def test_author_looked_up_once(self, prs, _ev, ud, *_):
        prs.return_value = [_pr(1, {"login": "a"}), _pr(2, {"login": "a"})]
        g.fetch_and_process_pull_requests("o", "r")
        self.assertEqual(ud.call_count, 1)


class TestMarkdownEscaping(unittest.TestCase):
    def test_row_escapes_pipes_and_newlines(self):
        pr = {"date": "d", "title": "a | b\nc", "number": 1, "url": "https://x/1",
              "author_name": "n|m", "author_url": "https://x/u", "changes": 0,
              "approvals": 0, "reviews": 0,
              "pr_body_urls_dict": {"k|1": "https://e.com/a(b)|c"}}
        row = g.create_markdown_table_row(pr, True)
        self.assertEqual(row.count("|") - row.count("\|"), 7)
        self.assertNotIn("\n", row)
        self.assertIn("(https://e.com/a%28b%29%7Cc)", row)


class TestCellBackslash(unittest.TestCase):
    def test_backslash_before_pipe_cannot_cancel_escape(self):
        self.assertEqual(g._cell(r"a\|b"), r"a\\\|b")
        self.assertEqual(g._cell(r"a\\|b"), r"a\\\\\|b")
        self.assertEqual(g._cell("a|b"), r"a\|b")
        self.assertEqual(g._cell(r"a\b"), r"a\b")


class TestSortAuthor(unittest.TestCase):
    @patch("gh_pulls_summary.fetch_and_process_pull_requests")
    def test_sort_by_author(self, fp):
        fp.return_value = [
            {"date": "1", "title": "t", "number": 1, "url": "u", "author_name": "Zed",
             "author_url": "z", "changes": 0, "approvals": 0, "reviews": 0},
            {"date": "2", "title": "t", "number": 2, "url": "u", "author_name": "Amy",
             "author_url": "a", "changes": 0, "approvals": 0, "reviews": 0},
        ]
        args = MagicMock(file_include=None, file_exclude=None, url_from_pr_content=None,
                         sort_column="author", column_title=None)
        lines = g.generate_markdown_output(args).splitlines()
        self.assertIn("Amy", lines[2])

    @patch("gh_pulls_summary.fetch_and_process_pull_requests")
    def test_bad_sort_column_fails_before_fetch(self, fp):
        args = MagicMock(file_include=None, file_exclude=None, sort_column="nope")
        with self.assertRaises(g.ValidationError):
            g.generate_markdown_output(args)
        fp.assert_not_called()


class TestAuthUserWarning(unittest.TestCase):
    @patch("gh_pulls_summary.requests.get")
    def test_logs_warning_on_non_200(self, get):
        get.return_value = MagicMock(status_code=401)
        with self.assertLogs(level="WARNING") as cm:
            self.assertEqual(g.get_authenticated_user_info(), (None, None))
        self.assertIn("401", cm.output[0])


class TestCli(unittest.TestCase):
    @patch("gh_pulls_summary.main", side_effect=KeyboardInterrupt)
    def test_cli_keyboard_interrupt_exit_130(self, _m):
        with self.assertRaises(SystemExit) as cm:
            g.cli()
        self.assertEqual(cm.exception.code, 130)


class TestPathQuoting(unittest.TestCase):
    @patch("gh_pulls_summary.github_api_request")
    def test_owner_repo_quoted(self, api):
        g.fetch_pull_requests("o/../x", "r y")
        self.assertEqual(api.call_args[0][0], "/repos/o%2F..%2Fx/r%20y/pulls")
        g.fetch_pull_requests("own-er", "re.po_1")
        self.assertEqual(api.call_args[0][0], "/repos/own-er/re.po_1/pulls")


if __name__ == "__main__":
    unittest.main()
