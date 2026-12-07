import unittest
from unittest.mock import patch
import json
import io
import os
import importlib.util

# Load the hook module
hook_path = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "check-credentials.py")
)
spec = importlib.util.spec_from_file_location("check_credentials", hook_path)
check_credentials = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_credentials)


class TestCheckCredentials(unittest.TestCase):

    @patch.dict(
        os.environ, {"GOOGLE_OAUTH_CLIENT_ID": "some-client-id"}, clear=True
    )
    def test_is_configured_env(self):
        self.assertTrue(check_credentials._is_configured())

    @patch.dict(os.environ, {}, clear=True)
    @patch("os.path.exists")
    @patch("os.path.expanduser")
    def test_is_configured_file(self, mock_expanduser, mock_exists):
        mock_expanduser.return_value = "/home/user"
        # Mocking exists to return True only for the home config path.
        # Built with os.path.join so the separator matches the host OS.
        home_config = os.path.join("/home/user", ".config", "mcp", "config.enc")
        mock_exists.side_effect = lambda p: p == home_config
        self.assertTrue(check_credentials._is_configured())

    @patch.dict(os.environ, {}, clear=True)
    @patch("os.path.exists")
    @patch("os.path.expanduser")
    def test_is_configured_account_store(self, mock_expanduser, mock_exists):
        # An account added via consent / `workspace auth` lives in ~/.workspace/config.json
        mock_expanduser.return_value = "/home/user"
        store = os.path.join("/home/user", ".workspace", "config.json")
        mock_exists.side_effect = lambda p: p == store
        self.assertTrue(check_credentials._is_configured())

    @patch.dict(os.environ, {}, clear=True)
    @patch("os.path.exists")
    @patch("os.path.expanduser")
    def test_is_configured_pre_rename_account_store(self, mock_expanduser, mock_exists):
        # A store from before the data-dir rename is copied forward on startup; the
        # hook still accepts it so an install that has not restarted yet is not nagged.
        mock_expanduser.return_value = "/home/user"
        store = os.path.join("/home/user", ".better-workspace", "config.json")
        mock_exists.side_effect = lambda p: p == store
        self.assertTrue(check_credentials._is_configured())

    @patch.dict(os.environ, {}, clear=True)
    @patch("os.path.exists")
    @patch("os.path.expanduser")
    def test_is_configured_legacy_account_store(self, mock_expanduser, mock_exists):
        # Releases before the slug change wrote to ~/.better-workspace-mcp/ (hull still reads it)
        mock_expanduser.return_value = "/home/user"
        store = os.path.join("/home/user", ".better-workspace-mcp", "config.json")
        mock_exists.side_effect = lambda p: p == store
        self.assertTrue(check_credentials._is_configured())

    @patch.dict(os.environ, {}, clear=True)
    @patch("os.path.exists")
    @patch("os.path.expanduser")
    def test_other_files_in_store_dir_do_not_count(self, mock_expanduser, mock_exists):
        mock_expanduser.return_value = "/home/user"
        other = os.path.join("/home/user", ".workspace", "unrelated.json")
        mock_exists.side_effect = lambda p: p == other
        self.assertFalse(check_credentials._is_configured())

    @patch.dict(
        os.environ,
        {"CLAUDE_PLUGIN_OPTION_GOOGLE_OAUTH_CLIENT_ID": "opt-client-id"},
        clear=True,
    )
    def test_is_configured_plugin_option_env(self):
        self.assertTrue(check_credentials._is_configured())

    @patch.dict(os.environ, {}, clear=True)
    @patch("os.path.exists")
    @patch("os.path.expanduser")
    def test_is_configured_n24q02m_default_store(self, mock_expanduser, mock_exists):
        mock_expanduser.return_value = "/home/user"
        store = os.path.join("/home/user", ".n24q02m", "workspace", "config.json")
        mock_exists.side_effect = lambda p: p == store
        self.assertTrue(check_credentials._is_configured())

    @patch.dict(os.environ, {"N24Q02M_HOME": "/custom/n24"}, clear=True)
    @patch("os.path.exists")
    def test_is_configured_n24q02m_home_env(self, mock_exists):
        store = os.path.join("/custom/n24", "workspace", "config.json")
        mock_exists.side_effect = lambda p: p == store
        self.assertTrue(check_credentials._is_configured())

    @patch.dict(os.environ, {}, clear=True)
    @patch("os.path.exists")
    def test_not_configured(self, mock_exists):
        mock_exists.return_value = False
        self.assertFalse(check_credentials._is_configured())

    @patch("sys.stdin", io.StringIO(json.dumps({"tool_name": "any_tool__config"})))
    @patch("sys.exit", side_effect=SystemExit)
    def test_main_exempt_tool(self, mock_exit):
        with self.assertRaises(SystemExit):
            check_credentials.main()
        mock_exit.assert_called_with(0)

    @patch("sys.stdin", io.StringIO(json.dumps({"tool_name": "any_tool__time"})))
    @patch("sys.exit", side_effect=SystemExit)
    def test_main_exempt_time_tool(self, mock_exit):
        # `time` needs no Google account, so it must not trigger the hint.
        with self.assertRaises(SystemExit):
            check_credentials.main()
        mock_exit.assert_called_with(0)

    @patch.dict(os.environ, {}, clear=True)
    @patch("os.path.exists")
    @patch("sys.stdin", io.StringIO(json.dumps({"tool_name": "any_tool__gmail"})))
    @patch("sys.exit", side_effect=SystemExit)
    @patch("sys.stdout", new_callable=io.StringIO)
    def test_main_not_configured_hint(self, mock_stdout, mock_exit, mock_exists):
        mock_exists.return_value = False
        with self.assertRaises(SystemExit):
            check_credentials.main()

        mock_exit.assert_called_with(0)
        output = json.loads(mock_stdout.getvalue())
        self.assertIn("message", output)
        self.assertTrue(
            output["message"].startswith("workspace: credentials not yet configured"),
            output["message"],
        )

    @patch.dict(
        os.environ, {"GOOGLE_OAUTH_CLIENT_ID": "some-client-id"}, clear=True
    )
    @patch("sys.stdin", io.StringIO(json.dumps({"tool_name": "any_tool__gmail"})))
    @patch("sys.exit", side_effect=SystemExit)
    def test_main_allowed(self, mock_exit):
        with self.assertRaises(SystemExit):
            check_credentials.main()
        mock_exit.assert_called_with(0)

    @patch("sys.stdin", io.StringIO("invalid json"))
    @patch("sys.exit", side_effect=SystemExit(2))
    @patch("sys.stdout", new_callable=io.StringIO)
    def test_main_invalid_json(self, mock_stdout, mock_exit):
        with self.assertRaises(SystemExit) as cm:
            check_credentials.main()

        self.assertEqual(cm.exception.code, 2)
        mock_exit.assert_called_with(2)
        output = json.loads(mock_stdout.getvalue())
        self.assertEqual(output["decision"], "block")
        self.assertIn(
            "Invalid input: payload must be a JSON dictionary", output["reason"]
        )

    @patch("sys.stdin", io.StringIO('["not a dict"]'))
    @patch("sys.exit", side_effect=SystemExit(2))
    @patch("sys.stdout", new_callable=io.StringIO)
    def test_main_not_dict_json(self, mock_stdout, mock_exit):
        with self.assertRaises(SystemExit) as cm:
            check_credentials.main()

        self.assertEqual(cm.exception.code, 2)
        mock_exit.assert_called_with(2)
        output = json.loads(mock_stdout.getvalue())
        self.assertEqual(output["decision"], "block")
        self.assertIn(
            "Invalid input: payload must be a JSON dictionary", output["reason"]
        )


if __name__ == "__main__":
    unittest.main()
