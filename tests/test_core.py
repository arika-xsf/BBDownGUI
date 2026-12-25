import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from BBDown_GUI import compat, tool


HELP_163 = """BBDown version 1.6.3, Bilibili Downloader

Usage:
  BBDown [options] <url> [command]

Options:
  -tv, --use-tv-api                              使用TV端解析模式
  -app, --use-app-api                            使用APP端解析模式
  -intl, --use-intl-api                          使用国际版解析模式
  -info, --only-show-info                        仅解析而不进行下载
  -dd, --download-danmaku                        下载弹幕
  --force-http                                   使用HTTP协议替换默认HTTPS

Commands:
  login    使用网页账号登录
  logintv  使用TV账号登录
  serve    以服务器模式运行
"""

HELP_1713 = """BBDown version 1.7.13, Bilibili Downloader

USAGE:
    BBDown <url> [OPTIONS]
    BBDown [COMMAND]

OPTIONS:
    -t, --use-tv-api        使用TV端解析模式
    -a, --use-app-api       使用APP端解析模式
        --use-intl-api      使用国际版解析模式
    -I, --only-show-info    仅解析而不进行下载
    -d, --download-danmaku  下载弹幕
        --no-decrypt-drm    不解密DRM
        --comments          下载评论

COMMANDS:
    login       使用网页账号登录
    logintv     使用TV账号登录
    live        录制直播
    article     下载专栏
    watchlater  下载稍后再看
    sub         订阅管理
"""


class TestCompat(unittest.TestCase):
    def test_profile_163(self):
        prof = compat.profile_from_help(HELP_163)
        self.assertTrue(prof.probed)
        self.assertEqual(prof.version, "1.6.3")
        self.assertTrue(prof.legacy)
        self.assertTrue(prof.supports("--use-tv-api"))
        self.assertTrue(prof.supports("--force-http"))
        self.assertFalse(prof.supports("--no-decrypt-drm"))
        self.assertTrue(prof.supports_subcommand("login"))
        self.assertFalse(prof.supports_subcommand("live"))

    def test_profile_1713(self):
        prof = compat.profile_from_help(HELP_1713)
        self.assertTrue(prof.probed)
        self.assertEqual(prof.version, "1.7.13")
        self.assertFalse(prof.legacy)
        self.assertTrue(prof.supports("--no-decrypt-drm"))
        self.assertTrue(prof.supports("--comments"))
        self.assertTrue(prof.supports_subcommand("live"))
        self.assertTrue(prof.supports_subcommand("sub"))

    def test_profile_invalid_falls_back_to_unknown(self):
        prof = compat.profile_from_help("")
        self.assertFalse(prof.probed)
        self.assertIsNone(prof.options)
        self.assertTrue(prof.supports("--anything"))
        self.assertTrue(prof.supports_subcommand("live"))


class TestTool(unittest.TestCase):
    def test_decode_bytes_utf8_and_gbk_and_fallback(self):
        utf8_data = "测试标题 🎬".encode("utf-8")
        self.assertEqual(tool.decode_bytes(utf8_data), "测试标题 🎬")

        gbk_data = "中文GBK测试".encode("gbk")
        self.assertEqual(tool.decode_bytes(gbk_data), "中文GBK测试")

        bad_data = b"\xff\xfe\xfd"
        decoded = tool.decode_bytes(bad_data)
        self.assertIn("\ufffd", decoded)

    def test_log_zero_padded_ms(self):
        msg = tool.log("hello")
        ts_part = msg.split("] - ")[0].lstrip("[")
        ms_part = ts_part.split(".")[1]
        self.assertEqual(len(ms_part), 3)


if __name__ == "__main__":
    unittest.main()
