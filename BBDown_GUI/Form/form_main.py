import os
import json
import shlex
import subprocess
import tempfile

from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtWidgets import (QMainWindow, QFileDialog, QScrollArea, QWidget,
                             QApplication, QMessageBox)
from PyQt5.QtGui import QPixmap, QIcon

from BBDown_GUI.UI.ui_main import Ui_Form_main

from BBDown_GUI.Form.form_login import FormLogin
from BBDown_GUI.Form.form_output import FormOutput
from BBDown_GUI.Form.form_about import FormAbout
from BBDown_GUI.Form.form_cmd import FormCmd

from BBDown_GUI.tool import resource_path, get_workdir, get_bbdowndir, set_bbdowndir
from BBDown_GUI.async_probe import request_probe

workdir = get_workdir()
bbdowndir = get_bbdowndir()

MISSING_BBDOWN_TIP = (
    "本程序只包含图形界面，不附带 BBDown 本体。\n"
    "请下载 BBDown（推荐社区维护版 1.7.x；原版 1.6.3 也可使用），\n"
    "把 BBDown.exe 放到本程序所在目录，或点击“浏览”选择已有的 BBDown.exe。"
)


def _split_custom_args(text):
    """把自定义附加参数拆分为参数列表，兼容 Windows 引号与反斜杠。"""
    text = (text or "").strip()
    if not text:
        return []
    try:
        tokens = shlex.split(text, posix=False)
    except ValueError:
        tokens = text.split()
    cleaned = []
    for tok in tokens:
        if len(tok) >= 2 and ((tok[0] == '"' and tok[-1] == '"') or (tok[0] == "'" and tok[-1] == "'")):
            tok = tok[1:-1]
        cleaned.append(tok)
    return cleaned


class FormMain(QMainWindow, Ui_Form_main):
    def __init__(self):
        super(FormMain, self).__init__()
        self.setupUi(self)
        icon = QIcon()
        icon.addPixmap(QPixmap(resource_path("./UI/favicon.ico")), QIcon.Normal, QIcon.Off)
        self.setWindowIcon(icon)

        # 同一分组内的行首控件统一宽度，避免输入框左边界参差（按实际字体计算，兼顾不截断）
        self._align_rows([self.checkBox_wvd_path, self.checkBox_mp4decrypt_path,
                          self.checkBox_key, self.label_kid])
        self._align_rows([self.checkBox_retry_count, self.checkBox_retry_delay,
                          self.checkBox_thread_segment_size, self.checkBox_muxer_timeout])
        self._align_rows([self.checkBox_danmaku_filter, self.checkBox_danmaku_filter_user,
                          self.checkBox_danmaku_formats])
        self._align_rows([self.checkBox_tv_host, self.checkBox_upos_host,
                          self.checkBox_webhook, self.checkBox_config_file])

        # 高缩放比（如 300%）下屏幕的逻辑尺寸可能小于界面设计尺寸，
        # 把内容装进滚动容器，避免控件被窗口裁掉
        self._setup_scroll()

        self._is_advanced = False
        self._output_windows = []

        self.pushButton_login.clicked.connect(self.login)
        self.pushButton_logintv.clicked.connect(self.logintv)
        self.lineEdit_ffmpeg.setText(os.path.join(workdir, "ffmpeg.exe"))
        self.lineEdit_aria2c_path.setText(os.path.join(workdir, "aria2c.exe"))
        self.lineEdit_dir.setText(os.path.join(workdir, "Download"))
        self.lineEdit_bbdown.setText(bbdowndir)
        self.pushButton_ffmpeg.clicked.connect(self.ffmpegpath)
        self.pushButton_dir.clicked.connect(self.opendownpath)
        self.pushButton_bbdown.clicked.connect(self.bbdownpath)
        self.pushButton_param.clicked.connect(self.param)
        self.pushButton_download.clicked.connect(self.download)
        self.pushButton_advanced.clicked.connect(self.advanced)
        self.pushButton_about.clicked.connect(self.about)
        self.pushButton_cmd.clicked.connect(self.open_cmd)
        self._arg_dropped = []

        self._load_config()

        # 旧 config 里可能记着另一个目录的 BBDown.exe；它已不存在时回退到同目录默认路径
        saved_exe = self.lineEdit_bbdown.text().strip()
        if not os.path.isfile(saved_exe) and os.path.isfile(bbdowndir):
            self.lineEdit_bbdown.setText(bbdowndir)
        set_bbdowndir(self.lineEdit_bbdown.text())

    def _config_path(self):
        return os.path.join(workdir, "config.json")

    def _load_config(self):
        path = self._config_path()
        try:
            with open(path, "r", encoding="utf-8") as f:
                config = json.load(f)
        except FileNotFoundError:
            self._apply_mode(False)
            return
        except (OSError, json.JSONDecodeError, ValueError):
            # 配置文件损坏或不可读时保持默认界面，避免半加载状态
            self._apply_mode(False)
            return

        if not isinstance(config, dict):
            self._apply_mode(False)
            return

        adv = bool(config.get("advanced", False))
        self._is_advanced = adv
        self.pushButton_advanced.setText("简易选项<" if adv else "高级选项>")
        self._apply_mode(adv)

        for item, val in config.items():
            if item == "advanced" or not hasattr(self, item):
                continue
            widget = getattr(self, item)
            if isinstance(val, bool) and hasattr(widget, "setChecked"):
                widget.setChecked(val)
            elif isinstance(val, str) and hasattr(widget, "setText"):
                widget.setText(val)
            elif isinstance(val, int) and not isinstance(val, bool) and hasattr(widget, "setCurrentIndex"):
                if 0 <= val < widget.count():
                    widget.setCurrentIndex(val)

    def _save_config(self, warn_on_error=True):
        config = {}
        for name in dir(self):
            if name.startswith(("checkBox_", "radioButton_")):
                config[name] = getattr(self, name).isChecked()
            elif name.startswith("lineEdit_"):
                config[name] = getattr(self, name).text()
            elif name.startswith("comboBox_"):
                config[name] = getattr(self, name).currentIndex()
        config["advanced"] = self._is_advanced

        path = self._config_path()
        tmp_path = None
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            fd, tmp_path = tempfile.mkstemp(prefix=".config_", suffix=".tmp", dir=os.path.dirname(path))
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(config, f, indent=4, ensure_ascii=False)
            os.replace(tmp_path, path)
            tmp_path = None
        except OSError as e:
            if warn_on_error:
                QMessageBox.warning(self, "保存配置失败", f"无法写入配置文件：\n{path}\n\n{e}")
        finally:
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass

    # 界面设计尺寸（逻辑像素）
    DESIGN_ADVANCED = (1560, 740)
    DESIGN_SIMPLE = (620, 400)

    def _setup_scroll(self):
        """把界面内容整体放入 QScrollArea。

        界面按 1560x740 的绝对坐标绘制，而高缩放比屏幕的"逻辑分辨率"可能更小
        （例如 4K + 300% 时逻辑只有 1280x680）。装进滚动容器后，窗口可以等比
        缩小到屏幕内，超出部分用滚动条查看，不会出现控件被裁掉或挤压重叠。
        """
        content = QWidget()
        content.setObjectName("Form_main_content")
        for child in self.findChildren(QWidget, options=Qt.FindDirectChildrenOnly):
            child.setParent(content)
        content.resize(*self.DESIGN_ADVANCED)

        scroll = QScrollArea()
        scroll.setObjectName("Form_main_scroll")
        scroll.setWidgetResizable(False)
        scroll.setFrameShape(QScrollArea.NoFrame)
        scroll.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        scroll.setWidget(content)
        self.setCentralWidget(scroll)

        self._content = content
        self._scroll = scroll

    def _apply_mode(self, advanced):
        """切换简易/高级模式：同步内容尺寸，并把窗口限制在屏幕可用区域内。"""
        design = self.DESIGN_ADVANCED if advanced else self.DESIGN_SIMPLE
        if getattr(self, "_content", None) is not None:
            self._content.resize(*design)
        avail = QApplication.primaryScreen().availableGeometry()
        width = min(design[0], max(320, avail.width() - 24))
        height = min(design[1], max(240, avail.height() - 56))
        self.resize(width, height)

    # 把一组行首控件（复选框/标签）统一成相同宽度，让后面的输入框左边界对齐
    @staticmethod
    def _align_rows(widgets):
        width = max(w.sizeHint().width() for w in widgets)
        for w in widgets:
            w.setFixedWidth(width)

    # 取当前 BBDown.exe 路径；不存在时弹窗提示并返回 None
    def _checked_bbdown(self):
        exe = self.lineEdit_bbdown.text().strip().strip('"')
        if not exe or not os.path.isfile(exe):
            QMessageBox.warning(self, "未找到 BBDown.exe",
                                "未找到 BBDown.exe：\n" + (exe or "（路径为空）") + "\n\n" +
                                MISSING_BBDOWN_TIP)
            return None
        return exe

    # 登录（网页端）
    def login(self):
        exe = self._checked_bbdown()
        if not exe:
            return
        self.win_login = FormLogin("login", exe)
        self.win_login.show()

    # 登录（tv端）
    def logintv(self):
        exe = self._checked_bbdown()
        if not exe:
            return
        self.win_login = FormLogin("logintv", exe)
        self.win_login.show()

    # 设置ffmpeg位置
    def ffmpegpath(self):
        filepath, _ = QFileDialog.getOpenFileName(self, "选择文件", os.getcwd(), "ffmpeg (ffmpeg.exe);;All Files (*.*)")
        if not filepath:
            return
        self.lineEdit_ffmpeg.setText(filepath.replace("/", "\\"))

    # 设置下载目录
    def opendownpath(self):
        down_dir = self.lineEdit_dir.text().strip()
        if not down_dir:
            QMessageBox.warning(self, "下载目录为空", "请先填写下载保存目录。")
            return
        try:
            if not os.path.exists(down_dir):
                os.makedirs(down_dir, exist_ok=True)
            os.startfile(down_dir)
        except OSError as e:
            QMessageBox.warning(self, "打开目录失败", f"无法打开下载目录：\n{down_dir}\n\n{e}")

    # 设置BBDown位置
    def bbdownpath(self):
        filepath, _ = QFileDialog.getOpenFileName(self, "选择文件", os.getcwd(), "BBDown (BBDown.exe);;All Files (*.*)")
        if not filepath:
            return
        filepath = filepath.replace("/", "\\")
        self.lineEdit_bbdown.setText(filepath)
        global bbdowndir
        bbdowndir = filepath
        set_bbdowndir(bbdowndir)

    # 获取下载参数列表（供 subprocess.Popen(..., shell=False) 直接使用）
    def arg_list(self, prof):
        parts = []
        self._arg_dropped = []

        def opt(long_name, *values):
            """追加参数；当前 BBDown 不支持时记录并跳过。"""
            if prof.supports(long_name):
                parts.append(long_name)
                parts.extend(values)
            elif long_name not in self._arg_dropped:
                self._arg_dropped.append(long_name)

        # 下载地址
        url = self.lineEdit_url.text().strip()
        if url:
            parts.append(url)

        # 画质选择
        if self.radioButton_dfn_priority.isChecked():
            pass
        elif self.radioButton_dfn_1080P.isChecked():
            opt('--dfn-priority', '1080P 高清')
        elif self.radioButton_dfn_720P.isChecked():
            opt('--dfn-priority', '720P 高清')
        elif self.radioButton_dfn_480P.isChecked():
            opt('--dfn-priority', '480P 清晰')
        elif self.radioButton_dfn_360P.isChecked():
            opt('--dfn-priority', '360P 流畅')
        elif self.radioButton_dfn_more.isChecked():
            if self.comboBox_dfn_more.currentIndex() != 0:
                dfn = self.comboBox_dfn_more.itemText(self.comboBox_dfn_more.currentIndex())
                opt('--dfn-priority', dfn)

        # 下载源选择
        if self.comboBox_source.currentIndex() != 0:
            choice = ['', '--use-tv-api', '--use-app-api', '--use-intl-api']
            opt(choice[self.comboBox_source.currentIndex()])

        # 下载视频编码选择
        if self.comboBox_encoding.currentIndex() != 0:
            choice = ['', 'AVC', 'AV1', 'HEVC']
            opt('--encoding-priority', choice[self.comboBox_encoding.currentIndex()])

        # 指定FFmpeg路径
        ffmpeg_val = self.lineEdit_ffmpeg.text().strip()
        if self.checkBox_ffmpeg.isChecked() and ffmpeg_val:
            opt('--ffmpeg-path', ffmpeg_val)

        # 下载分P选项（若高级选项中手动指定了分P，则以高级选项为准，避免重复传入）
        custom_page = self._is_advanced and self.checkBox_p.isChecked() and self.lineEdit_p.text().strip()
        if not custom_page:
            if self.radioButton_p_all.isChecked():
                opt('--select-page', 'ALL')
            elif self.radioButton_p_new.isChecked():
                opt('--select-page', 'NEW')

        # 高级选项
        if self._is_advanced:
            # 下载选项
            if self.checkBox_audio_only.isChecked():
                opt('--audio-only')
            if self.checkBox_video_only.isChecked():
                opt('--video-only')
            if self.checkBox_sub_only.isChecked():
                opt('--sub-only')
            if self.checkBox_danmaku.isChecked():
                opt('--download-danmaku')

            # 交互选项
            if self.checkBox_ia.isChecked():
                opt('--interactive')
            if self.checkBox_info.isChecked():
                opt('--only-show-info')
            if self.checkBox_hs.isChecked():
                opt('--hide-streams')
            if self.checkBox_debug.isChecked():
                opt('--debug')

            # Cookies
            token_val = self.lineEdit_token.text().strip()
            if self.checkBox_token.isChecked() and token_val:
                opt('--access-token', token_val)
            cookie_val = self.lineEdit_c.text().strip()
            if self.checkBox_c.isChecked() and cookie_val:
                opt('--cookie', cookie_val)

            # 跳过选项
            if self.checkBox_skip_subtitle.isChecked():
                opt('--skip-subtitle')
            if self.checkBox_skip_cover.isChecked():
                opt('--skip-cover')
            if self.checkBox_skip_mux.isChecked():
                opt('--skip-mux')
            opt('--skip-ai', 'true' if self.checkBox_skip_ai.isChecked() else 'false')

            # MP4box
            if self.checkBox_mp4box.isChecked():
                opt('--use-mp4box')
            mp4box_val = self.lineEdit_mp4box_path.text().strip()
            if self.checkBox_mp4box_path.isChecked() and mp4box_val:
                opt('--mp4box-path', mp4box_val)

            # 其他
            opt('--multi-thread', 'true' if self.checkBox_mt.isChecked() else 'false')
            if self.checkBox_force_http.isChecked():
                opt('--force-http', 'true')
            elif prof.legacy:
                opt('--force-http', 'false')
            lang_val = self.lineEdit_language.text().strip()
            if self.checkBox_language.isChecked() and lang_val:
                opt('--language', lang_val)

            # 分P
            if self.checkBox_p_show_all.isChecked():
                opt('--show-all')
            p_val = self.lineEdit_p.text().strip()
            if self.checkBox_p.isChecked() and p_val:
                opt('--select-page', p_val)
            p_delay = self.lineEdit_p_delay.text().strip()
            if self.checkBox_p_delay.isChecked() and p_delay:
                opt('--delay-per-page', p_delay)

            # aria2c
            aria2c_extra = []
            proxy_val = self.lineEdit_aria2c_proxy.text().strip()
            if self.checkBox_aria2c_proxy.isChecked() and proxy_val:
                aria2c_extra.append(f'--all-proxy={proxy_val}')
            extra_args = self.lineEdit_aria2c_args.text().strip()
            if self.checkBox_aria2c_args.isChecked() and extra_args:
                aria2c_extra.append(extra_args)
            if self.checkBox_use_aria2c.isChecked():
                opt('--use-aria2c')
            aria2c_path = self.lineEdit_aria2c_path.text().strip()
            if self.checkBox_aria2c_path.isChecked() and aria2c_path:
                opt('--aria2c-path', aria2c_path)
            if aria2c_extra:
                opt('--aria2c-args', ' '.join(aria2c_extra))

            # 文件名选项
            f_val = self.lineEdit_F.text().strip()
            if self.checkBox_F.isChecked() and f_val:
                opt('--file-pattern', f_val)
            m_val = self.lineEdit_M.text().strip()
            if self.checkBox_M.isChecked() and m_val:
                opt('--multi-file-pattern', m_val)

            # 代理
            if self.checkBox_enable_proxy.isChecked():
                host_val = self.lineEdit_host.text().strip()
                if self.checkBox_host.isChecked() and host_val:
                    opt('--host', host_val)
                ep_host_val = self.lineEdit_ep_host.text().strip()
                if self.checkBox_ep_host.isChecked() and ep_host_val:
                    opt('--ep-host', ep_host_val)
                area_val = self.lineEdit_area.text().strip()
                if self.checkBox_area.isChecked() and area_val:
                    opt('--area', area_val)

            # ===== 1.6.4+ / 1.7.x 新增功能（1.6.3 原版没有，按能力自动跳过） =====
            if self.checkBox_no_decrypt_drm.isChecked():
                opt('--no-decrypt-drm')
            wvd_val = self.lineEdit_wvd_path.text().strip()
            if self.checkBox_wvd_path.isChecked() and wvd_val:
                opt('--wvd-path', wvd_val)
            mp4dec_val = self.lineEdit_mp4decrypt_path.text().strip()
            if self.checkBox_mp4decrypt_path.isChecked() and mp4dec_val:
                opt('--mp4decrypt-path', mp4dec_val)
            key_val = self.lineEdit_key.text().strip()
            if self.checkBox_key.isChecked() and key_val:
                opt('--key', key_val)
                kid_val = self.lineEdit_kid.text().strip()
                if kid_val:
                    opt('--kid', kid_val)

            # 下载调优
            retry_count = self.lineEdit_retry_count.text().strip()
            if self.checkBox_retry_count.isChecked() and retry_count:
                opt('--retry-count', retry_count)
            retry_delay = self.lineEdit_retry_delay.text().strip()
            if self.checkBox_retry_delay.isChecked() and retry_delay:
                opt('--retry-delay', retry_delay)
            seg_size = self.lineEdit_thread_segment_size.text().strip()
            if self.checkBox_thread_segment_size.isChecked() and seg_size:
                opt('--thread-segment-size', seg_size)
            mux_timeout = self.lineEdit_muxer_timeout.text().strip()
            if self.checkBox_muxer_timeout.isChecked() and mux_timeout:
                opt('--muxer-timeout', mux_timeout)
            if self.checkBox_simply_mux.isChecked():
                opt('--simply-mux')
            if self.checkBox_insecure.isChecked():
                opt('--insecure')

            # 弹幕 / 评论 / 充电试看
            if self.checkBox_allow_preview.isChecked():
                opt('--allow-preview')
            if self.checkBox_comments.isChecked():
                opt('--comments')
            df_val = self.lineEdit_danmaku_filter.text().strip()
            if self.checkBox_danmaku_filter.isChecked() and df_val:
                opt('--danmaku-filter', df_val)
            dfu_val = self.lineEdit_danmaku_filter_user.text().strip()
            if self.checkBox_danmaku_filter_user.isChecked() and dfu_val:
                opt('--danmaku-filter-user', dfu_val)
            dfmt_val = self.lineEdit_danmaku_formats.text().strip()
            if self.checkBox_danmaku_formats.isChecked() and dfmt_val:
                opt('--download-danmaku-formats', dfmt_val)

            # 网络扩展
            tv_host = self.lineEdit_tv_host.text().strip()
            if self.checkBox_tv_host.isChecked() and tv_host:
                opt('--tv-host', tv_host)
            upos_host = self.lineEdit_upos_host.text().strip()
            if self.checkBox_upos_host.isChecked() and upos_host:
                opt('--upos-host', upos_host)
            webhook = self.lineEdit_webhook.text().strip()
            if self.checkBox_webhook.isChecked() and webhook:
                opt('--notify-webhook', webhook)
            cfg_file = self.lineEdit_config_file.text().strip()
            if self.checkBox_config_file.isChecked() and cfg_file:
                opt('--config-file', cfg_file)

            # 自定义附加参数
            parts.extend(_split_custom_args(self.lineEdit_custom.text()))

        # 下载路径
        work_dir = self.lineEdit_dir.text().strip()
        if work_dir:
            opt('--work-dir', work_dir)

        return parts

    # 获取下载参数预览字符串（保持与旧接口兼容）
    def arg(self, prof):
        return subprocess.list2cmdline(self.arg_list(prof))

    def param(self):
        request_probe(self.lineEdit_bbdown.text(), self,
                      lambda prof: self.lineEdit_param.setText(self.arg(prof)))

    def _prune_output_windows(self):
        alive = []
        for w in self._output_windows:
            try:
                w.objectName()
                if w.isVisible() or (getattr(w, "work", None) is not None and w.work.isRunning()):
                    alive.append(w)
            except RuntimeError:
                continue
        self._output_windows = alive

    # 开始下载
    def download(self):
        self._save_config(warn_on_error=True)
        if not self.lineEdit_url.text().strip():
            QMessageBox.warning(self, "缺少下载地址", "请先填写视频链接、BV/AV/EP 号等下载地址。")
            return
        exe = self._checked_bbdown()
        if not exe:
            return
        request_probe(exe, self, lambda prof: self._download_ready(exe, prof))

    def _download_ready(self, exe, prof):
        args_list = self.arg_list(prof)
        dropped = list(self._arg_dropped)
        if dropped:
            QMessageBox.information(
                self, "部分选项不适用于当前 BBDown",
                f"检测到当前 BBDown 版本为 {prof.version or '未知'}，不支持以下选项，本次已自动忽略：\n\n  "
                + "\n  ".join(dropped)
                + "\n\n其余参数会正常执行。")
        self._prune_output_windows()
        win = FormOutput(args_list, exe)
        win.setAttribute(Qt.WA_DeleteOnClose, True)
        self._output_windows.append(win)
        win.show()

    # 高级选项
    def advanced(self):
        if not self._is_advanced:
            self.pushButton_advanced.setText("简易选项<")
            self._apply_mode(True)
            self._is_advanced = True
        else:
            self.pushButton_advanced.setText("高级选项>")
            self._apply_mode(False)
            self._is_advanced = False

    # 关于
    def about(self):
        w = self._alive_window("win_about")
        if w is not None:
            w.showNormal()
            w.raise_()
            w.activateWindow()
            return
        self.win_about = FormAbout(self)
        self.win_about.setAttribute(Qt.WA_DeleteOnClose, True)
        self.win_about.show()

    # 子命令面板（直播 / 专栏 / 稍后再看 / 订阅）
    def open_cmd(self):
        w = self._alive_window("win_cmd")
        if w is not None:
            w.showNormal()
            w.raise_()
            w.activateWindow()
            return
        self.win_cmd = FormCmd(self)
        self.win_cmd.setAttribute(Qt.WA_DeleteOnClose, True)
        self.win_cmd.show()

    def _alive_window(self, name):
        """取仍然存活的子窗口；从未创建或已随关闭销毁时返回 None。"""
        w = getattr(self, name, None)
        if w is None:
            return None
        try:
            w.objectName()
        except RuntimeError:
            return None
        return w

    def closeEvent(self, event):
        self._save_config(warn_on_error=False)
        for name in ("win_about", "win_cmd", "win_login"):
            w = self._alive_window(name)
            if w is not None:
                w.close()
        self._prune_output_windows()
        for w in list(self._output_windows):
            try:
                w.close()
            except RuntimeError:
                pass
        self._prune_output_windows()
        cmd = self._alive_window("win_cmd")
        if any(w.isVisible() for w in self._output_windows) or (cmd is not None and cmd.isVisible()):
            event.ignore()
            QTimer.singleShot(100, self.close)
            return
        super(FormMain, self).closeEvent(event)
