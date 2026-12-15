import sys
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QApplication
from BBDown_GUI.Form.form_main import FormMain


def _enable_high_dpi():
    """开启 Qt 高 DPI 支持。

    必须在 QApplication 创建之前调用。
    没有这一步时，Windows 在高缩放比（如 300%，288 DPI）下会把 9pt 字号
    直接算成 36px 行高，而界面行距只有 30px，于是文字互相重叠、窗口显得很小。
    开启后 Qt 使用"设备无关像素"（逻辑 DPI 96），字号与控件尺寸保持设计比例。
    """
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    try:
        # 300% 这类非整数缩放比，用 PassThrough 避免被四舍五入到别的档位
        QApplication.setHighDpiScaleFactorRoundingPolicy(
            Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    except AttributeError:
        # 老版本 Qt 没有该 API，忽略即可
        pass


def main():
    _enable_high_dpi()
    app = QApplication(sys.argv)
    win_main = FormMain()
    win_main.show()
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
