import unittest
from BBDown_GUI import compat


class TestHelpFormatting(unittest.TestCase):
    def test_ansi_colored_help(self):
        text = "\x1b[32mBBDown version 1.7.13\x1b[0m\nOPTIONS:\n    \x1b[33m--use-tv-api\x1b[0m  TV\nCOMMANDS:\n    live  Live\n"
        profile = compat.profile_from_help(text)
        self.assertEqual(profile.version, "1.7.13")
        self.assertTrue(profile.supports("--use-tv-api"))
        self.assertTrue(profile.supports_subcommand("live"))


if __name__ == "__main__":
    unittest.main()
