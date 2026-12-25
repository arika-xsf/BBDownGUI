import os
from PyQt5.QtCore import QTimer

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QMainWindow, QFileDialog, QMessageBox
from PyQt5.QtGui import QPixmap, QIcon

from BBDown_GUI.UI.ui_cmd import Ui_Form_cmd
from BBDown_GUI.Form.form_output import FormOutput
from BBDown_GUI.tool import resource_path, get_workdir, get_bbdowndir
from BBDown_GUI.async_probe import request_probe

workdir = get_workdir()


class FormCmd(QMainWindow, Ui_Form_cmd):
    """子命令面板：live / article / watchlater / sub"""

    def __init__(self, parent=None):
        super(FormCmd, self).__init__(parent)
        self.setupUi(self)
        icon = QIcon()
        icon.addPixmap(QPixmap(resource_path("./UI/favicon.ico")), QIcon.Normal, QIcon.Off)
        self.setWindowIcon(icon)

        default_dir = os.path.join(workdir, "Download")
        for le in (self.lineEdit_live_dir, self.lineEdit_art_dir,
                   self.lineEdit_wl_dir, self.lineEdit_sub_dir):
            le.setText(default_dir)

        # 行首控件（标签/复选框）统一宽度：取实际字体下最大需求，既对齐又不截断
        leading = [self.label_live_room, self.checkBox_live_output, self.label_live_dir,
                   self.checkBox_live_cookie, self.checkBox_live_token,
                   self.label_art_cv, self.checkBox_art_output, self.label_art_dir,
                   self.checkBox_wl_limit, self.label_wl_encoding, self.label_wl_dfn,
                   self.label_wl_source, self.checkBox_wl_cookie, self.checkBox_wl_token,
                   self.label_wl_dir,
                   self.label_sub_action, self.label_sub_target, self.checkBox_sub_name,
                   self.checkBox_sub_per_dir, self.checkBox_sub_delay,
                   self.checkBox_sub_cookie, self.label_sub_dir]
        w_max = max(x.sizeHint().width() for x in leading)
        for x in leading:
            x.setFixedWidth(w_max)

        self.pushButton_live_browse.clicked.connect(lambda: self.pick_dir(self.lineEdit_live_dir))
        self.pushButton_art_browse.clicked.connect(lambda: self.pick_dir(self.lineEdit_art_dir))
        self.pushButton_wl_browse.clicked.connect(lambda: self.pick_dir(self.lineEdit_wl_dir))
        self.pushButton_sub_browse.clicked.connect(lambda: self.pick_dir(self.lineEdit_sub_dir))

        self.pushButton_live_run.clicked.connect(self.run_live)
        self.pushButton_art_run.clicked.connect(self.run_article)
        self.pushButton_wl_run.clicked.connect(self.run_watchlater)
        self.pushButton_sub_run.clicked.connect(self.run_sub)

        self.comboBox_sub_action.currentIndexChanged.connect(self.sync_sub)
        self.sync_sub()

        self._output_windows = []

    # ---------- 小工具 ----------
    def pick_dir(self, line_edit):
        path = QFileDialog.getExistingDirectory(self, "选择目录", line_edit.text() or workdir)
        if path:
            line_edit.setText(path.replace("/", "\\"))

    def warn(self, msg):
        QMessageBox.warning(self, "还差一点", msg)

    @staticmethod
    def _append_dir_arg(args, line_edit):
        v = line_edit.text().strip()
        if v:
            args.extend(['--work-dir', v])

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

    def exec_cmd(self, args):
        exe = get_bbdowndir()
        if not os.path.isfile(exe):
            QMessageBox.warning(
                self, "未找到 BBDown.exe",
                "未找到 BBDown.exe：\n" + exe + "\n\n"
                "本程序只包含图形界面，不附带 BBDown 本体。\n"
                "请把 BBDown.exe 放到本程序所在目录（或在主界面点击“浏览”选择）后再使用子命令。")
            return
        request_probe(exe, self, lambda prof: self._exec_ready(args, exe, prof))

    def _exec_ready(self, args, exe, prof):
        if isinstance(args, (list, tuple)):
            sub = args[0] if args else ''
        else:
            sub = args.split()[0] if args.strip() else ''
        if not prof.supports_subcommand(sub):
            QMessageBox.warning(
                self, "当前 BBDown 不支持该子命令",
                f"检测到当前 BBDown 版本为 {prof.version or '未知'}，不支持 “{sub}” 子命令。\n\n"
                "live / article / watchlater / sub 需要社区维护版 BBDown 1.6.4 及以上（推荐 1.7.x）；\n"
                "原版 1.6.3 只有 login / logintv / serve，请下载较新的 BBDown.exe 后再使用本页签。")
            return
        self._prune_output_windows()
        win = FormOutput(args, exe)
        win.setAttribute(Qt.WA_DeleteOnClose, True)
        self._output_windows.append(win)
        win.show()

    # ---------- live ----------
    def run_live(self):
        room = self.lineEdit_live_room.text().strip()
        if not room:
            self.warn("请填写直播间 ID 或直播间链接。")
            return
        args = ['live', room]
        out = self.lineEdit_live_output.text().strip()
        if self.checkBox_live_output.isChecked() and out:
            args.extend(['--output', out])
        self._append_dir_arg(args, self.lineEdit_live_dir)
        ck = self.lineEdit_live_cookie.text().strip()
        if self.checkBox_live_cookie.isChecked() and ck:
            args.extend(['--cookie', ck])
        tk = self.lineEdit_live_token.text().strip()
        if self.checkBox_live_token.isChecked() and tk:
            args.extend(['--access-token', tk])
        self.exec_cmd(args)

    # ---------- article ----------
    def run_article(self):
        cv = self.lineEdit_art_cv.text().strip()
        if not cv:
            self.warn("请填写专栏 ID 或专栏链接。")
            return
        args = ['article', cv]
        out = self.lineEdit_art_output.text().strip()
        if self.checkBox_art_output.isChecked() and out:
            args.extend(['--output', out])
        self._append_dir_arg(args, self.lineEdit_art_dir)
        self.exec_cmd(args)

    # ---------- watchlater ----------
    def run_watchlater(self):
        args = ['watchlater']
        limit = self.lineEdit_wl_limit.text().strip()
        if self.checkBox_wl_limit.isChecked() and limit:
            args.extend(['--limit', limit])
        enc = ['', 'AVC', 'AV1', 'HEVC'][self.comboBox_wl_encoding.currentIndex()]
        if enc:
            args.extend(['--encoding-priority', enc])
        dfn = ['', '8K 超高清', '4K 超清', '1080P 高清', '720P 高清', '480P 清晰'][
            self.comboBox_wl_dfn.currentIndex()]
        if dfn:
            args.extend(['--dfn-priority', dfn])
        source = ['', '--use-tv-api', '--use-app-api', '--use-intl-api'][self.comboBox_wl_source.currentIndex()]
        if source:
            args.append(source)
        ck = self.lineEdit_wl_cookie.text().strip()
        if self.checkBox_wl_cookie.isChecked() and ck:
            args.extend(['--cookie', ck])
        tk = self.lineEdit_wl_token.text().strip()
        if self.checkBox_wl_token.isChecked() and tk:
            args.extend(['--access-token', tk])
        self._append_dir_arg(args, self.lineEdit_wl_dir)
        self.exec_cmd(args)

    # ---------- sub ----------
    def sync_sub(self):
        action = self.comboBox_sub_action.currentIndex()
        need_target = action in (0, 2)
        self.lineEdit_sub_target.setEnabled(need_target)
        self.checkBox_sub_name.setEnabled(action == 0)
        self.lineEdit_sub_name.setEnabled(action == 0 and self.checkBox_sub_name.isChecked())
        is_check = action == 3
        for w in (self.checkBox_sub_per_dir, self.checkBox_sub_full_scan,
                  self.checkBox_sub_delay, self.lineEdit_sub_delay):
            w.setEnabled(is_check)

    def run_sub(self):
        action = ['add', 'list', 'remove', 'check'][self.comboBox_sub_action.currentIndex()]
        args = ['sub', action]
        target = self.lineEdit_sub_target.text().strip()
        if action in ('add', 'remove'):
            if not target:
                self.warn("add / remove 必须填写订阅目标。")
                return
            args.append(target)
        if action == 'add':
            name = self.lineEdit_sub_name.text().strip()
            if self.checkBox_sub_name.isChecked() and name:
                args.extend(['--name', name])
        if action == 'check':
            if self.checkBox_sub_per_dir.isChecked():
                args.append('--per-sub-dir')
            if self.checkBox_sub_full_scan.isChecked():
                args.append('--full-scan')
            delay = self.lineEdit_sub_delay.text().strip()
            if self.checkBox_sub_delay.isChecked() and delay:
                args.extend(['--delay-per-item', delay])
            ck = self.lineEdit_sub_cookie.text().strip()
            if self.checkBox_sub_cookie.isChecked() and ck:
                args.extend(['--cookie', ck])
            self._append_dir_arg(args, self.lineEdit_sub_dir)
        self.exec_cmd(args)

    def closeEvent(self, event):
        self._prune_output_windows()
        for w in list(self._output_windows):
            try:
                w.close()
            except RuntimeError:
                pass
        if any(w.isVisible() for w in self._output_windows):
            event.ignore()
            QTimer.singleShot(100, self.close)
            return
        super(FormCmd, self).closeEvent(event)
