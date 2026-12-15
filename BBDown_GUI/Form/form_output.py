import os
import subprocess

from PyQt5.QtWidgets import QMainWindow
from PyQt5.QtGui import QPixmap, QIcon
from PyQt5.QtCore import QThread, pyqtSignal

from BBDown_GUI.UI.ui_output import Ui_Form_output
from BBDown_GUI.tool import get_bbdowndir, get_workdir, resource_path, log

class DownloadThread(QThread):
    output_signal = pyqtSignal(str)
    def __init__(self, args, bbdown_path=None) -> None:
        super().__init__()
        self.bbdown = bbdown_path or get_bbdowndir()
        # 把 BBDown.exe 所在目录与 GUI 自身目录加入 PATH：
        # 让 live 子命令能直接找到同目录的 ffmpeg.exe，自定义 BBDown 路径时也能找到 GUI 目录里的组件
        env = os.environ.copy()
        path_items = [os.path.dirname(self.bbdown)]
        gui_dir = get_workdir()
        if os.path.normcase(os.path.abspath(gui_dir)) != os.path.normcase(os.path.abspath(path_items[0])):
            path_items.append(gui_dir)
        env["PATH"] = os.pathsep.join(path_items) + os.pathsep + env.get("PATH", "")
        # Run the command and capture its output
        self.p = subprocess.Popen(f'"{self.bbdown}" {args}', shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env)
    def run(self):
        # Read the output line by line and display it in real-time
        while True:
            out = self.p.stdout.readline().decode("gbk")
            if out == '' and self.p.poll() is not None:
                break
            if out:
                self.output_signal.emit(out)
                
class FormOutput(QMainWindow, Ui_Form_output):
    def __init__(self, args, bbdown_path=None):
        super(FormOutput, self).__init__()
        self.setupUi(self)
        self.args = args
        self.bbdown_path = bbdown_path or get_bbdowndir()
        icon = QIcon()
        icon.addPixmap(QPixmap(resource_path("./UI/favicon.ico")), QIcon.Normal, QIcon.Off)
        self.setWindowIcon(icon)
        self.lineEdit_cmd.setText(self.args)
        self.lineEdit_cmd.setCursorPosition(0) # Set the cursor to the beginning
        self.pushButton_stop.clicked.connect(self.stop)
        self.flag_stop = False
        self.execute()
    def execute(self):
        self.work = DownloadThread(self.args, self.bbdown_path)
        self.work.start()
        self.work.output_signal.connect(self.display)
    def display(self, message):
        self.textEdit_output.setText(self.textEdit_output.toPlainText() + message.strip() + '\n')
        self.textEdit_output.verticalScrollBar().setValue(self.textEdit_output.verticalScrollBar().maximum())
    def stop(self):
        if self.flag_stop == True:
            return
        else:
            subprocess.Popen(['taskkill', '/F', '/T', '/PID',  str(self.work.p.pid)], shell=True)
            self.display("")
            self.display("")
            self.display(log("[BBDown_GUI] 下载已停止"))
            self.flag_stop = True
