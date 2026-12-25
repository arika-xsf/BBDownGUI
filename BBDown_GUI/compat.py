# -*- coding: utf-8 -*-
"""BBDown 版本 / 能力探测，供 GUI 按 BBDown.exe 的实际能力拼装参数。

本 GUI 不再捆绑 BBDown.exe，用户放在同目录（或自行浏览选择）的 BBDown.exe 可能是：

  * 社区维护版（aliveranme/BBDown）1.6.4 ~ 1.7.x：Spectre.Console.Cli；
  * 原版（nilaoda/BBDown，已归档）1.6.3 及更早：System.CommandLine。

两者的长选项大体一致（--use-tv-api / --only-show-info / --download-danmaku ...），
但原版 1.6.3 没有 -a / -I / -i 这类短名，也没有 1.7 才新增的
--no-decrypt-drm、--comments、--tv-host 等选项。

这里在运行时执行一次 `BBDown.exe --help`，解析出：
  * 版本号（1.6.3 的 --version 不可用，但 --help 首行同样有版本横幅）；
  * 默认下载命令实际支持的长选项集合；
  * 根命令下可用的子命令集合（login / logintv / serve / live / article / watchlater / sub）。

结果按 (路径, 修改时间, 大小) 缓存，同一进程内只探测一次。探测失败时
options / subcommands 为 None，表示“未知，假定全部支持”，退回原有行为。
"""

import os
import re
import subprocess

_VERSION_RE = re.compile(r"BBDown\s+version\s+(\d+(?:\.\d+)+)", re.I)

# 1.7.13 (Spectre)： "    -t, --use-tv-api        使用TV端解析模式"
#                       "        --use-intl-api      使用国际版..."
# 1.6.3 (System.CommandLine)： "  -tv, --use-tv-api                              使用TV端解析模式"
#                              "  -e, --encoding-priority <encoding-priority>    视频编码..."
# 说明文字折行后的续行有约 48 列缩进，不会匹配；短名可以是多字符（-tv/-info）。
_OPT_LINE_RE = re.compile(r"^ {0,12}(?:-[A-Za-z0-9]+,\s*)?(--[a-z][a-z0-9-]*)\b")
_SECTION_END_RE = re.compile(
    r"^\s*(ARGUMENTS|Arguments|COMMANDS|Commands|USAGE|Usage|DESCRIPTION|Description|"
    r"EXAMPLES|Examples)\s*:\s*$")
_SECTION_OPTIONS_RE = re.compile(r"^\s*(OPTIONS|Options)\s*:\s*$")
_SECTION_COMMANDS_RE = re.compile(r"^\s*(COMMANDS|Commands)\s*:\s*$")
_COMMAND_LINE_RE = re.compile(r"^\s+([a-z][a-z0-9-]*)(?:\s|$)")


class Profile:
    """某个 BBDown.exe 的 CLI 能力快照。"""

    def __init__(self, version=None, options=None, subcommands=None, probed=False):
        self.version = version                  # 如 "1.7.13"；未知为 None
        self.version_tuple = self._parse_tuple(version)
        self.options = options                  # frozenset[str] | None（None=未知）
        self.subcommands = subcommands          # frozenset[str] | None（None=未知）
        self.probed = probed                    # 是否真的读到了 --help

    @staticmethod
    def _parse_tuple(version):
        if not version:
            return None
        try:
            return tuple(int(x) for x in version.split("."))
        except ValueError:
            return None

    @property
    def legacy(self):
        """原版 nilaoda 1.6.3 及更早（System.CommandLine 时代）。社区版从 1.6.4 起。"""
        vt = self.version_tuple
        return vt is not None and vt < (1, 6, 4)

    def supports(self, long_name):
        """默认下载命令是否支持某个长选项。未知时保守地假定支持。"""
        return self.options is None or long_name in self.options

    def supports_subcommand(self, name):
        """根命令下是否有某个子命令。未知时假定支持（交给 BBDown 自己报错）。"""
        return self.subcommands is None or name in self.subcommands

    def __repr__(self):
        return (f"Profile(version={self.version!r}, legacy={self.legacy}, "
                f"options={None if self.options is None else len(self.options)}, "
                f"subcommands={None if self.subcommands is None else sorted(self.subcommands)})")


def parse_version(text):
    """从 --help / 启动横幅里取出 BBDown 版本号字符串。"""
    m = _VERSION_RE.search(text or "")
    return m.group(1) if m else None


def parse_options(text):
    """解析 OPTIONS 段，返回默认下载命令支持的长选项名集合。"""
    opts = set()
    in_options = False
    for line in (text or "").splitlines():
        if _SECTION_OPTIONS_RE.match(line):
            in_options = True
            continue
        if not in_options:
            continue
        if _SECTION_END_RE.match(line):
            in_options = False
            continue
        m = _OPT_LINE_RE.match(line)
        if m:
            opts.add(m.group(1))
    return frozenset(opts)


def parse_commands(text):
    """解析 COMMANDS/Commands 段，返回子命令名集合。"""
    cmds = set()
    in_cmds = False
    for line in (text or "").splitlines():
        if _SECTION_COMMANDS_RE.match(line):
            in_cmds = True
            continue
        if not in_cmds:
            continue
        if not line.strip():
            if cmds:
                break
            continue
        m = _COMMAND_LINE_RE.match(line)
        if m:
            cmds.add(m.group(1))
    return frozenset(cmds)


def profile_from_help(text):
    """由 --help 文本构造 Profile。文本无效时返回未知 Profile。"""
    if not text or not text.strip():
        return Profile()
    text = re.sub(r"\x1b\[[0-9;]*m", "", text)
    ver = parse_version(text)
    opts = parse_options(text)
    cmds = parse_commands(text)
    if ver is None and not opts:
        return Profile()
    return Profile(ver, opts or None, cmds or None, probed=True)


def _run_help(exe_path, timeout=10):
    """执行 `exe --help` 并返回解码后的文本；任何失败返回空串。"""
    kwargs = {}
    if os.name == "nt":
        # GUI 是窗口程序，避免探测时闪出黑色控制台窗口
        kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
    try:
        r = subprocess.run(
            [exe_path, "--help"],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=timeout,
            **kwargs,
        )
        data = r.stdout or b""
    except Exception:
        return ""
    for enc in ("utf-8", "gbk", "mbcs"):
        try:
            return data.decode(enc)
        except (UnicodeDecodeError, LookupError):
            continue
    return data.decode("utf-8", errors="replace")


_CACHE = {}


def probe(exe_path):
    """探测 exe_path 指向的 BBDown.exe；结果带缓存。"""
    path = (exe_path or "").strip().strip('"')
    if not path:
        return Profile()
    try:
        path = os.path.abspath(path)
        st = os.stat(path)
    except OSError:
        return Profile()
    if not os.path.isfile(path):
        return Profile()
    key = (os.path.normcase(path), st.st_mtime_ns, st.st_size)
    prof = _CACHE.get(key)
    if prof is not None:
        return prof
    text = _run_help(path)
    prof = profile_from_help(text)
    if len(_CACHE) >= 16:
        _CACHE.clear()
    _CACHE[key] = prof
    return prof
