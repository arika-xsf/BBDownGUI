import os
import subprocess

from PyQt5.QtWidgets import QMainWindow
from PyQt5.QtGui import QPixmap, QIcon
from PyQt5.QtCore import QThread, pyqtSignal

from BBDown_GUI.UI.ui_output import Ui_Form_output
from BBDown_GUI.tool import get_bbdowndir, get_workdir, resource_path, log, decode_bytes


class DownloadThread(QThread):
    output_signal = pyqtSignal(str)
    finished_signal = pyqtSignal(int)

    def __init__(self, args, bbdown_path=None) -> None:
        super().__init__()
        self.bbdown = bbdown_path or get_bbdowndir()
        self.args = args
        self.p = None
        self._stop_requested = False

    def _build_env(self):
        # 把 BBDown.exe 所在目录与 GUI 自身目录加入 PATH：
        # 让 live 子命令能直接找到同目录的 ffmpeg.exe，自定义 BBDown 路径时也能找到 GUI 目录里的组件
        env = os.environ.copy()
        path_items = [os.path.dirname(self.bbdown)]
        gui_dir = get_workdir()
        if os.path.normcase(os.path.abspath(gui_dir)) != os.path.normcase(os.path.abspath(path_items[0])):
            path_items.append(gui_dir)
        env["PATH"] = os.pathsep.join(path_items) + os.pathsep + env.get("PATH", "")
        return env

    def run(self):
        kwargs = {
            "stdin": subprocess.DEVNULL,
            "stdout": subprocess.PIPE,
            "stderr": subprocess.STDOUT,
            "env": self._build_env(),
        }
        if os.name == "nt":
            kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)

        try:
            if isinstance(self.args, (list, tuple)):
                cmd = [self.bbdown, *self.args]
                self.p = subprocess.Popen(cmd, shell=False, **kwargs)
            else:
                self.p = subprocess.Popen(f'"{self.bbdown}" {self.args}', shell=True, **kwargs)
        except OSError as e:
            self.output_signal.emit(log(f"[BBDown_GUI] 启动进程失败: {e}"))
            self.finished_signal.emit(-1)
            return

        if self._stop_requested:
            self.stop_process()

        try:
            while not self._stop_requested:
                raw = self.p.stdout.readline()
                if not raw:
                    if self.p.poll() is not None:
                        break
                    continue
                text = decode_bytes(raw)
                if text:
                    self.output_signal.emit(text)
            rc = self.p.wait()
        except Exception as e:
            self.output_signal.emit(log(f"[BBDown_GUI] 读取输出异常: {e}"))
            rc = -1
        finally:
            if self.p and self.p.stdout:
                try:
                    self.p.stdout.close()
                except OSError:
                    pass
        self.finished_signal.emit(rc)

    def stop_process(self):
        self._stop_requested = True
        p = self.p
        if p is None or p.poll() is not None:
            return
        if os.name == "nt":
            kwargs = {
                "stdin": subprocess.DEVNULL,
                "stdout": subprocess.DEVNULL,
                "stderr": subprocess.DEVNULL,
                "creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000),
            }
            try:
                result = subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], timeout=5, **kwargs)
                if result.returncode == 0 or p.poll() is not None:
                    return
            except Exception:
                pass
        try:
            p.terminate()
            p.wait(timeout=2)
        except Exception:
            try:
                p.kill()
            except Exception:
                pass


class FormOutput(QMainWindow, Ui_Form_output):
    MAX_LOG_LINES = 5000

    def __init__(self, args, bbdown_path=None):
        super(FormOutput, self).__init__()
        self.setupUi(self)
        self.args = args
        self.bbdown_path = bbdown_path or get_bbdowndir()
        icon = QIcon()
        icon.addPixmap(QPixmap(resource_path("./UI/favicon.ico")), QIcon.Normal, QIcon.Off)
        self.setWindowIcon(icon)

        cmd_text = subprocess.list2cmdline(args) if isinstance(args, (list, tuple)) else str(args)
        self.lineEdit_cmd.setText(cmd_text)
        self.lineEdit_cmd.setCursorPosition(0)
        self.textEdit_output.document().setMaximumBlockCount(self.MAX_LOG_LINES)

        self.pushButton_stop.clicked.connect(self.stop)
        self.flag_stop = False
        self._closing = False
        self.execute()

    def execute(self):
        self.work = DownloadThread(self.args, self.bbdown_path)
        self.work.output_signal.connect(self.display)
        self.work.finished_signal.connect(self.on_finished)
        self.work.finished.connect(self._thread_finished)
        self.work.start()

    def display(self, message):
        self.textEdit_output.append(message.rstrip("\r\n"))
        self.textEdit_output.verticalScrollBar().setValue(self.textEdit_output.verticalScrollBar().maximum())

    def on_finished(self, returncode):
        if self.flag_stop:
            return
        self.flag_stop = True
        self.display("")
        if returncode == 0:
            self.display(log("[BBDown_GUI] 下载完成（退出码: 0）"))
        else:
            self.display(log(f"[BBDown_GUI] 进程已结束（退出码: {returncode}）"))

    def stop(self):
        if self.flag_stop:
            return
        self.flag_stop = True
        self.work.stop_process()
        self.display("")
        self.display(log("[BBDown_GUI] 下载已停止"))

    def _thread_finished(self):
        if self._closing:
            self.close()

    def closeEvent(self, event):
        self.flag_stop = True
        if getattr(self, "work", None) is not None and self.work.isRunning():
            self._closing = True
            self.work.stop_process()
            event.ignore()
            return
        super(FormOutput, self).closeEvent(event)
