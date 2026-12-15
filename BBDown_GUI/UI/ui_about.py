# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file 'about.ui'
# and updated for the GUI-only release (v1.2.0).

from PyQt5 import QtCore, QtGui, QtWidgets


ABOUT_HTML = """<!DOCTYPE HTML PUBLIC "-//W3C//DTD HTML 4.0//EN" "http://www.w3.org/TR/REC-html40/strict.dtd">
<html><head><meta name="qrichtext" content="1" /><style type="text/css">
p, li { white-space: pre-wrap; }
</style></head><body style=" font-family:'Microsoft YaHei','SimSun'; font-size:9pt; font-weight:400; font-style:normal;">
<p style="margin:0;"><span style="font-size:16pt; font-weight:600;">BBDown - GUI</span></p>
<p style="margin:0;">&nbsp;</p>
<p style="margin:0;">当前版本：v1.2.0（适配 BBDown 1.7 系列，兼容 1.6.3）</p>
<p style="margin:0;">软件作者：ZhiyuShang</p>
<p style="margin:0;">本版改版：arika-xsf</p>
<p style="margin:0;">协议许可：MIT License</p>
<p style="margin:0;">原版仓库：<a href="https://github.com/1299172402/BBDown_GUI"><span style="color:#0000ff;">https://github.com/1299172402/BBDown_GUI</span></a></p>
<p style="margin:0;">本版仓库：<a href="https://github.com/arika-xsf/BBDown_GUI"><span style="color:#0000ff;">https://github.com/arika-xsf/BBDown_GUI</span></a></p>
<p style="margin:0;">软件下载：<a href="https://github.com/arika-xsf/BBDown_GUI/releases"><span style="color:#0000ff;">https://github.com/arika-xsf/BBDown_GUI/releases</span></a></p>
<p style="margin:0;">&nbsp;</p>
<p style="margin:0;"><span style="font-size:16pt; font-weight:600;">致谢 Credit</span></p>
<p style="margin:0;">&nbsp;</p>
<p style="margin:0;"><span style="font-size:14pt; font-weight:600;">BBDown - GUI（原版 GUI）</span></p>
<p style="margin:0;">原仓库：<a href="https://github.com/1299172402/BBDown_GUI"><span style="color:#0000ff;">https://github.com/1299172402/BBDown_GUI</span></a></p>
<p style="margin:0;">作者：ZhiyuShang</p>
<p style="margin:0;">许可协议：MIT License</p>
<p style="margin:0;">&nbsp;</p>
<p style="margin:0;"><span style="font-size:14pt; font-weight:600;">BBDown（原仓库）</span></p>
<p style="margin:0;">原仓库：<a href="https://github.com/nilaoda/BBDown"><span style="color:#0000ff;">https://github.com/nilaoda/BBDown</span></a>（已归档，最终版 1.6.3）</p>
<p style="margin:0;">许可协议：<a href="https://github.com/nilaoda/BBDown/blob/master/LICENSE"><span style="color:#0000ff;">MIT License</span></a></p>
<p style="margin:0;">软件版本：不随 GUI 分发，请自行准备（推荐 1.7.x，兼容 1.6.3）</p>
<p style="margin:0;">&nbsp;</p>
<p style="margin:0;"><span style="font-size:14pt; font-weight:600;">BBDown（社区维护）</span></p>
<p style="margin:0;">社区维护：<a href="https://github.com/aliveranme/BBDown"><span style="color:#0000ff;">https://github.com/aliveranme/BBDown</span></a>（1.7 系列）</p>
<p style="margin:0;">许可协议：MIT License</p>
</body></html>"""


class Ui_Form_about(object):
    def setupUi(self, Form_about):
        Form_about.setObjectName("Form_about")
        Form_about.resize(680, 470)
        self.textBrowser = QtWidgets.QTextBrowser(Form_about)
        self.textBrowser.setGeometry(QtCore.QRect(20, 61, 640, 390))
        self.textBrowser.setOpenExternalLinks(True)
        self.textBrowser.setObjectName("textBrowser")
        self.label = QtWidgets.QLabel(Form_about)
        self.label.setGeometry(QtCore.QRect(250, 20, 180, 31))
        font = QtGui.QFont()
        font.setPointSize(11)
        font.setBold(True)
        font.setWeight(75)
        self.label.setFont(font)
        self.label.setTextFormat(QtCore.Qt.AutoText)
        self.label.setObjectName("label")

        self.retranslateUi(Form_about)
        QtCore.QMetaObject.connectSlotsByName(Form_about)

    def retranslateUi(self, Form_about):
        _translate = QtCore.QCoreApplication.translate
        Form_about.setWindowTitle(_translate("Form_about", "关于 - BBDown - GUI"))
        self.label.setText(_translate("Form_about", "关于 BBDown - GUI"))
        self.textBrowser.setHtml(_translate("Form_about", ABOUT_HTML))
