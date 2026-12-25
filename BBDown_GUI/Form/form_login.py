import os
import subprocess

from PyQt5.QtWidgets import QMainWindow
from PyQt5.QtGui import QPixmap, QIcon
from PyQt5.QtCore import QThread, pyqtSignal

from BBDown_GUI.UI.ui_qrcode import Ui_Form_QRcode
from BBDown_GUI.tool import get_workdir, get_bbdowndir, resource_path

workdir = get_workdir()


class workthread(QThread):
    signal = pyqtSignal(str)

    def __init__(self, arg, data_dir=None):
        super(workthread, self).__init__()
        self.arg = arg
        self.data_dir = data_dir or workdir
        self._stop = False

    def stop(self):
        self._stop = True
        self.requestInterruption()

    def run(self):
        target_name = "BBDown.data" if self.arg == "login" else "BBDownTV.data"
        data_path = os.path.join(self.data_dir, target_name)
        qr_path = os.path.join(self.data_dir, "qrcode.png")

        for _ in range(181):
            for _ in range(10):
                if self._stop or self.isInterruptionRequested():
                    return
                self.msleep(100)

            if os.path.exists(data_path):
                self.signal.emit("登录成功")
                for _ in range(10):
                    if self._stop or self.isInterruptionRequested():
                        return
                    self.msleep(100)
                self.signal.emit("关闭窗口")
                return
            elif os.path.exists(qr_path):
                self.signal.emit("请扫描二维码")
            else:
                self.signal.emit("未获取到信息")
        self.signal.emit("登录超时，请重新打开登录窗口")


class FormLogin(QMainWindow, Ui_Form_QRcode):
    def __init__(self, arg, bbdown_path=None):
        super(FormLogin, self).__init__()
        self.arg = arg
        self.bbdown = bbdown_path or get_bbdowndir()
        self.setupUi(self)
        icon = QIcon()
        icon.addPixmap(QPixmap(resource_path("./UI/favicon.ico")), QIcon.Normal, QIcon.Off)
        self.setWindowIcon(icon)
        self.label_QR.setScaledContents(True)

        self._login_succeeded = False
        self._qr_mtime = None
        self._proc = None

        target_name = "BBDown.data" if self.arg == "login" else "BBDownTV.data"
        self._data_path = os.path.join(workdir, target_name)
        self._backup_path = os.path.join(workdir, target_name + ".bak")
        self._qr_path = os.path.join(workdir, "qrcode.png")

        # 备份已有登录数据，避免扫码取消或失败后丢失原登录状态
        if os.path.exists(self._data_path):
            try:
                if os.path.exists(self._backup_path):
                    os.remove(self._backup_path)
                os.replace(self._data_path, self._backup_path)
            except OSError:
                pass

        # 清理旧二维码，避免显示上一次登录的残留图片
        if os.path.exists(self._qr_path):
            try:
                os.remove(self._qr_path)
            except OSError:
                pass

        kwargs = {
            "cwd": workdir,
            "stdin": subprocess.DEVNULL,
            "stdout": subprocess.DEVNULL,
            "stderr": subprocess.DEVNULL,
        }
        if os.name == "nt":
            kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)

        try:
            self._proc = subprocess.Popen([self.bbdown, self.arg], shell=False, **kwargs)
        except OSError as e:
            self.label.setText(f"启动失败: {e}")
            self._restore_backup()
            return

        self.execute()

    def execute(self):
        self.work = workthread(self.arg, workdir)
        self.work.signal.connect(self.display)
        self.work.start()

    def display(self, s):
        if s == "请扫描二维码" and os.path.exists(self._qr_path):
            try:
                mtime = os.path.getmtime(self._qr_path)
                if mtime != self._qr_mtime:
                    pix = QPixmap(self._qr_path)
                    if not pix.isNull():
                        self.label_QR.setPixmap(pix)
                        self._qr_mtime = mtime
            except OSError:
                pass
        elif s == "登录超时，请重新打开登录窗口":
            self._stop_process()
            self._restore_backup()
        elif s == "登录成功":
            self._login_succeeded = True
            self._cleanup_backup()

        self.label.setText(s)
        if s == "关闭窗口":
            self.close()

    def _cleanup_backup(self):
        if os.path.exists(self._backup_path):
            try:
                os.remove(self._backup_path)
            except OSError:
                pass

    def _restore_backup(self):
        if not self._login_succeeded and not os.path.exists(self._data_path) and os.path.exists(self._backup_path):
            try:
                os.replace(self._backup_path, self._data_path)
            except OSError:
                pass

    def _stop_process(self):
        proc = self._proc
        if proc is not None and proc.poll() is None:
            if os.name == "nt":
                kwargs = {
                    "stdin": subprocess.DEVNULL,
                    "stdout": subprocess.DEVNULL,
                    "stderr": subprocess.DEVNULL,
                    "creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000),
                }
                try:
                    result = subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], timeout=5, **kwargs)
                    if result.returncode == 0 or proc.poll() is not None:
                        return
                except Exception:
                    pass
            try:
                proc.terminate()
                proc.wait(timeout=2)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass

    def closeEvent(self, event):
        if getattr(self, "work", None) is not None and self.work.isRunning():
            self.work.stop()
            if not self.work.wait(2000):
                if not getattr(self, "_close_pending", False):
                    self._close_pending = True
                    self.work.finished.connect(self.close)
                    if not self.work.isRunning():
                        self.close()
                event.ignore()
                return
        self._stop_process()
        if os.path.exists(self._data_path):
            self._login_succeeded = True
            self._cleanup_backup()
        else:
            self._restore_backup()
        super(FormLogin, self).closeEvent(event)
