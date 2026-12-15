import os
import json

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (QMainWindow, QFileDialog, QScrollArea, QWidget,
                             QApplication, QMessageBox)
from PyQt5.QtGui import QPixmap, QIcon

from BBDown_GUI.UI.ui_main import Ui_Form_main

from BBDown_GUI.Form.form_login import FormLogin
from BBDown_GUI.Form.form_output import FormOutput
from BBDown_GUI.Form.form_about import FormAbout
from BBDown_GUI.Form.form_cmd import FormCmd

from BBDown_GUI.tool import resource_path, get_workdir, get_bbdowndir, set_bbdowndir
from BBDown_GUI.compat import probe

workdir = get_workdir()
bbdowndir = get_bbdowndir()

MISSING_BBDOWN_TIP = (
    "本程序只包含图形界面，不附带 BBDown 本体。\n"
    "请下载 BBDown（推荐社区维护版 1.7.x；原版 1.6.3 也可使用），\n"
    "把 BBDown.exe 放到本程序所在目录，或点击“浏览”选择已有的 BBDown.exe。"
)


class FormMain(QMainWindow, Ui_Form_main):
    def __init__(self):
        def Load(self):
            f = open(os.path.join(workdir, "config.json"), "r")
            config = json.loads(f.read())
            f.close()
            for item in config:
                if item == "advanced":
                    self.advanced = config[item]
                    if self.advanced:
                        self.pushButton_advanced.setText("简易选项<")
                        self._apply_mode(True)
                        self.advanced = True
                    else:
                        self.pushButton_advanced.setText("高级选项>")
                        self._apply_mode(False)
                        self.advanced = False
                elif type(config[item]) == type(True):
                    if hasattr(self, item):
                        getattr(self, item).setChecked(config[item])
                elif type(config[item]) == type(''):
                    if hasattr(self, item):
                        getattr(self, item).setText(config[item])
                elif type(config[item]) == type(0):
                    if hasattr(self, item):
                        getattr(self, item).setCurrentIndex(config[item])
        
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
        self.advanced = False
        self.pushButton_about.clicked.connect(self.about)
        self.pushButton_cmd.clicked.connect(self.open_cmd)
        self._arg_dropped = []
        try:
            Load(self)
        except:
            # 当之前没有保存过任何参数时，界面为默认
            self._apply_mode(False)
        # 旧 config 里可能记着另一个目录的 BBDown.exe；它已不存在时回退到同目录默认路径
        saved_exe = self.lineEdit_bbdown.text().strip()
        if not os.path.isfile(saved_exe) and os.path.isfile(bbdowndir):
            self.lineEdit_bbdown.setText(bbdowndir)
        set_bbdowndir(self.lineEdit_bbdown.text())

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
        filepath = filepath.replace("/","\\")
        self.lineEdit_ffmpeg.setText(filepath)

    # 设置下载目录
    def opendownpath(self):
        if not os.path.exists(self.lineEdit_dir.text()):
            os.makedirs(self.lineEdit_dir.text())
        os.startfile(self.lineEdit_dir.text())

    # 设置BBDown位置
    def bbdownpath(self):
        filepath, _ = QFileDialog.getOpenFileName(self, "选择文件", os.getcwd(), "BBDown (BBDown.exe);;All Files (*.*)")
        filepath = filepath.replace("/","\\")
        if not filepath:
            return
        self.lineEdit_bbdown.setText(filepath)
        global bbdowndir
        bbdowndir = self.lineEdit_bbdown.text()
        set_bbdowndir(bbdowndir)

    # 获取下载参数（有返回值）
    # 参数一律优先使用各版本通用的长选项：
    #   * 社区版 1.6.4~1.7.x（Spectre）都支持这些长名；
    #   * 原版 1.6.3（System.CommandLine）也支持长名，但它的短名是 -tv/-app/-intl/
    #     -info/-ia/-dd，旧 GUI 的 -a/-I/-i 在 1.6.3 上会直接报 Unrecognized。
    # 1.7 才新增的选项（DRM、调优、弹幕过滤等）按 BBDown.exe --help 探测到的实际
    # 能力决定去留；当前版本不支持的记入 self._arg_dropped 并在开始下载前提示。
    def arg(self):
        prof = probe(self.lineEdit_bbdown.text())
        parts = []
        self._arg_dropped = []

        def opt(long_name, text=None):
            """追加参数；当前 BBDown 不支持时记录并跳过。"""
            if prof.supports(long_name):
                parts.append(text if text is not None else long_name)
            elif long_name not in self._arg_dropped:
                self._arg_dropped.append(long_name)

        # 下载地址
        parts.append(f'"{self.lineEdit_url.text()}"')

        # 画质选择
        if self.radioButton_dfn_priority.isChecked():
            pass
        elif self.radioButton_dfn_1080P.isChecked():
            opt('--dfn-priority', '--dfn-priority "1080P 高清"')
        elif self.radioButton_dfn_720P.isChecked():
            opt('--dfn-priority', '--dfn-priority "720P 高清"')
        elif self.radioButton_dfn_480P.isChecked():
            opt('--dfn-priority', '--dfn-priority "480P 清晰"')
        elif self.radioButton_dfn_360P.isChecked():
            opt('--dfn-priority', '--dfn-priority "360P 流畅"')
        elif self.radioButton_dfn_more.isChecked():
            if self.comboBox_dfn_more.currentIndex()!=0:
                dfn = self.comboBox_dfn_more.itemText(self.comboBox_dfn_more.currentIndex())
                opt('--dfn-priority', f'--dfn-priority "{dfn}"')
        
        # 下载源选择（旧 GUI 的 -intl 在 1.7.13 上不会启用国际版，必须用长参数）
        if self.comboBox_source.currentIndex()!=0:
            choice = ['', '--use-tv-api', '--use-app-api', '--use-intl-api']
            src = choice[self.comboBox_source.currentIndex()]
            opt(src)
        
        # 下载视频编码选择
        if self.comboBox_encoding.currentIndex()!=0:
            choice = ['', 'AVC', 'AV1', 'HEVC']
            opt('--encoding-priority', '--encoding-priority ' + choice[self.comboBox_encoding.currentIndex()])

        # 指定FFmpeg路径
        if self.checkBox_ffmpeg.isChecked():
            opt('--ffmpeg-path', f'--ffmpeg-path "{self.lineEdit_ffmpeg.text()}"')

        # 下载分P选项（ALL / NEW 在 1.6.3 与 1.7.x 都支持）
        if self.radioButton_p_current.isChecked():
            pass
        elif self.radioButton_p_all.isChecked():
            opt('--select-page', '--select-page ALL')
        elif self.radioButton_p_new.isChecked():
            opt('--select-page', '--select-page NEW')

        # 高级选项
        if self.advanced:
            # 下载选项
            if self.checkBox_audio_only.isChecked():
                opt('--audio-only')
            if self.checkBox_video_only.isChecked():
                opt('--video-only')
            if self.checkBox_sub_only.isChecked():
                opt('--sub-only')
            if self.checkBox_danmaku.isChecked():
                opt('--download-danmaku')     # 1.6.3 的短名是 -dd，1.7.x 是 -d；长名通用

            # 交互选项
            if self.checkBox_ia.isChecked():
                opt('--interactive')          # 1.6.3 无 -i 短名
            if self.checkBox_info.isChecked():
                opt('--only-show-info')       # 1.6.3 无 -I 短名
            if self.checkBox_hs.isChecked():
                opt('--hide-streams')
            if self.checkBox_debug.isChecked():
                opt('--debug')

            # Cookies
            if self.checkBox_token.isChecked():
                opt('--access-token', f'--access-token "{self.lineEdit_token.text()}"')
            if self.checkBox_c.isChecked():
                opt('--cookie', f'--cookie "{self.lineEdit_c.text()}"')

            # 跳过选项
            if self.checkBox_skip_subtitle.isChecked():
                opt('--skip-subtitle')
            if self.checkBox_skip_cover.isChecked():
                opt('--skip-cover')
            if self.checkBox_skip_mux.isChecked():
                opt('--skip-mux')
            opt('--skip-ai', '--skip-ai true' if self.checkBox_skip_ai.isChecked() else '--skip-ai false')

            # MP4box
            if self.checkBox_mp4box.isChecked():
                opt('--use-mp4box')
            if self.checkBox_mp4box_path.isChecked():
                opt('--mp4box-path', f'--mp4box-path "{self.lineEdit_mp4box_path.text()}"')

            # 其他
            opt('--multi-thread', '--multi-thread true' if self.checkBox_mt.isChecked() else '--multi-thread false')
            # --force-http：社区版 1.7.x 默认 HTTPS（等同 false），勾选才传 true；
            # 原版 1.6.3 默认 true（明文 HTTP），界面不勾选时必须显式传 false 才能走 HTTPS。
            if self.checkBox_force_http.isChecked():
                opt('--force-http', '--force-http true')
            elif prof.legacy:
                opt('--force-http', '--force-http false')
            if self.checkBox_language.isChecked():
                opt('--language', f'--language {self.lineEdit_language.text()}')

            # 分P
            if self.checkBox_p_show_all.isChecked():
                opt('--show-all')
            if self.checkBox_p.isChecked():
                opt('--select-page', f'--select-page {self.lineEdit_p.text()}')
            if self.checkBox_p_delay.isChecked():
                opt('--delay-per-page', f'--delay-per-page {self.lineEdit_p_delay.text()}')

            # aria2c（--aria2c-proxy 已弃用，代理并入 --aria2c-args 的 --all-proxy；1.6.3 同样识别 --aria2c-args）
            aria2c_extra = []
            if self.checkBox_aria2c_proxy.isChecked():
                aria2c_extra.append(f'--all-proxy={self.lineEdit_aria2c_proxy.text()}')
            if self.checkBox_aria2c_args.isChecked():
                aria2c_extra.append(self.lineEdit_aria2c_args.text().strip())
            if self.checkBox_use_aria2c.isChecked():
                opt('--use-aria2c')
            if self.checkBox_aria2c_path.isChecked():
                opt('--aria2c-path', f'--aria2c-path "{self.lineEdit_aria2c_path.text()}"')
            if aria2c_extra:
                opt('--aria2c-args', f'--aria2c-args "{" ".join(aria2c_extra)}"')

            # 文件名选项
            if self.checkBox_F.isChecked():
                opt('--file-pattern', f'--file-pattern "{self.lineEdit_F.text()}"')
            if self.checkBox_M.isChecked():
                opt('--multi-file-pattern', f'--multi-file-pattern "{self.lineEdit_M.text()}"')
            
            # 代理
            if self.checkBox_enable_proxy.isChecked():
                if self.checkBox_host.isChecked():
                    opt('--host', f'--host {self.lineEdit_host.text()}')
                if self.checkBox_ep_host.isChecked():
                    opt('--ep-host', f'--ep-host {self.lineEdit_ep_host.text()}')
                if self.checkBox_area.isChecked():
                    opt('--area', f'--area {self.lineEdit_area.text()}')

            # ===== 1.6.4+ / 1.7.x 新增功能（1.6.3 原版没有，按能力自动跳过） =====
            # DRM 解密（1.7.1 起默认自动检测并解密；仅"关闭"勾选时才传 --no-decrypt-drm）
            if self.checkBox_no_decrypt_drm.isChecked():
                opt('--no-decrypt-drm')
            if self.checkBox_wvd_path.isChecked() and self.lineEdit_wvd_path.text().strip():
                opt('--wvd-path', f'--wvd-path "{self.lineEdit_wvd_path.text().strip()}"')
            if self.checkBox_mp4decrypt_path.isChecked() and self.lineEdit_mp4decrypt_path.text().strip():
                opt('--mp4decrypt-path', f'--mp4decrypt-path "{self.lineEdit_mp4decrypt_path.text().strip()}"')
            if self.checkBox_key.isChecked() and self.lineEdit_key.text().strip():
                opt('--key', f'--key "{self.lineEdit_key.text().strip()}"')
                if self.lineEdit_kid.text().strip():
                    opt('--kid', f'--kid "{self.lineEdit_kid.text().strip()}"')

            # 下载调优
            if self.checkBox_retry_count.isChecked() and self.lineEdit_retry_count.text().strip():
                opt('--retry-count', f'--retry-count {self.lineEdit_retry_count.text().strip()}')
            if self.checkBox_retry_delay.isChecked() and self.lineEdit_retry_delay.text().strip():
                opt('--retry-delay', f'--retry-delay {self.lineEdit_retry_delay.text().strip()}')
            if self.checkBox_thread_segment_size.isChecked() and self.lineEdit_thread_segment_size.text().strip():
                opt('--thread-segment-size', f'--thread-segment-size {self.lineEdit_thread_segment_size.text().strip()}')
            if self.checkBox_muxer_timeout.isChecked() and self.lineEdit_muxer_timeout.text().strip():
                opt('--muxer-timeout', f'--muxer-timeout {self.lineEdit_muxer_timeout.text().strip()}')
            if self.checkBox_simply_mux.isChecked():
                opt('--simply-mux')
            if self.checkBox_insecure.isChecked():
                opt('--insecure')

            # 弹幕 / 评论 / 充电试看
            if self.checkBox_allow_preview.isChecked():
                opt('--allow-preview')
            if self.checkBox_comments.isChecked():
                opt('--comments')
            if self.checkBox_danmaku_filter.isChecked() and self.lineEdit_danmaku_filter.text().strip():
                opt('--danmaku-filter', f'--danmaku-filter "{self.lineEdit_danmaku_filter.text().strip()}"')
            if self.checkBox_danmaku_filter_user.isChecked() and self.lineEdit_danmaku_filter_user.text().strip():
                opt('--danmaku-filter-user', f'--danmaku-filter-user "{self.lineEdit_danmaku_filter_user.text().strip()}"')
            if self.checkBox_danmaku_formats.isChecked() and self.lineEdit_danmaku_formats.text().strip():
                opt('--download-danmaku-formats', f'--download-danmaku-formats "{self.lineEdit_danmaku_formats.text().strip()}"')

            # 网络扩展
            if self.checkBox_tv_host.isChecked() and self.lineEdit_tv_host.text().strip():
                opt('--tv-host', f'--tv-host {self.lineEdit_tv_host.text().strip()}')
            if self.checkBox_upos_host.isChecked() and self.lineEdit_upos_host.text().strip():
                opt('--upos-host', f'--upos-host {self.lineEdit_upos_host.text().strip()}')
            if self.checkBox_webhook.isChecked() and self.lineEdit_webhook.text().strip():
                opt('--notify-webhook', f'--notify-webhook "{self.lineEdit_webhook.text().strip()}"')
            if self.checkBox_config_file.isChecked() and self.lineEdit_config_file.text().strip():
                opt('--config-file', f'--config-file "{self.lineEdit_config_file.text().strip()}"')

            # 自定义附加参数（原样追加，由用户自行保证与当前 BBDown 版本匹配）
            if self.lineEdit_custom.text().strip():
                parts.append(self.lineEdit_custom.text().strip())

        # 下载路径
        opt('--work-dir', f'--work-dir "{self.lineEdit_dir.text()}"')

        return ' ' + ' '.join(parts) + ' '

    def param(self):
        args = self.arg()
        self.lineEdit_param.setText(args)

    # 开始下载
    def download(self):
        def Save():
            config = {}
            for i in dir(self):
                if i[:9]=="checkBox_":
                    exec(f"config[i] = self.{i}.isChecked()")
                elif i[:12]=="radioButton_":
                    exec(f"config[i] = self.{i}.isChecked()")
                elif i[:9]=="lineEdit_":
                    exec(f"config[i] = self.{i}.text()")
                elif i[:9]=="comboBox_":
                    exec(f"config[i] = self.{i}.currentIndex()")
            config["advanced"] = self.advanced
            f = open(os.path.join(workdir, "config.json"), "w")
            f.write(json.dumps(config, indent=4))
            f.close()

        Save()
        exe = self._checked_bbdown()
        if not exe:
            return
        args = self.arg()
        dropped = list(self._arg_dropped)
        if dropped:
            prof = probe(exe)
            QMessageBox.information(
                self, "部分选项不适用于当前 BBDown",
                f"检测到当前 BBDown 版本为 {prof.version or '未知'}，不支持以下选项，本次已自动忽略：\n\n  "
                + "\n  ".join(dropped)
                + "\n\n其余参数会正常执行。")
        self.win_output = FormOutput(args, exe)
        self.win_output.show()


    # 高级选项
    def advanced(self):
        if not self.advanced:
            self.pushButton_advanced.setText("简易选项<")
            self._apply_mode(True)
            self.advanced = True
        else:
            self.pushButton_advanced.setText("高级选项>")
            self._apply_mode(False)
            self.advanced = False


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
        # 关于、子命令面板是独立的顶层窗口，不随主窗口自动关闭；
        # 主窗口退出时一并关掉，这样最后一个窗口关闭后进程才会正常结束。
        for name in ("win_about", "win_cmd"):
            w = self._alive_window(name)
            if w is not None:
                w.close()
        super(FormMain, self).closeEvent(event)
