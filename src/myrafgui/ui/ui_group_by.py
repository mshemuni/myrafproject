# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'group_by.ui'
##
## Created by: Qt User Interface Compiler version 6.12.1
##
## WARNING! All changes made in this file will be lost when recompiling UI file!
################################################################################

from PySide6.QtCore import (QCoreApplication, QDate, QDateTime, QLocale,
    QMetaObject, QObject, QPoint, QRect,
    QSize, QTime, QUrl, Qt)
from PySide6.QtGui import (QBrush, QColor, QConicalGradient, QCursor,
    QFont, QFontDatabase, QGradient, QIcon,
    QImage, QKeySequence, QLinearGradient, QPainter,
    QPalette, QPixmap, QRadialGradient, QTransform)
from PySide6.QtWidgets import (QAbstractButton, QApplication, QDialog, QDialogButtonBox,
    QLabel, QSizePolicy, QVBoxLayout, QWidget)

class Ui_GroupByDialog(object):
    def setupUi(self, GroupByDialog):
        if not GroupByDialog.objectName():
            GroupByDialog.setObjectName(u"GroupByDialog")
        GroupByDialog.resize(420, 520)
        self.layout = QVBoxLayout(GroupByDialog)
        self.layout.setObjectName(u"layout")
        self.pickerLayout = QVBoxLayout()
        self.pickerLayout.setObjectName(u"pickerLayout")

        self.layout.addLayout(self.pickerLayout)

        self.summary = QLabel(GroupByDialog)
        self.summary.setObjectName(u"summary")

        self.layout.addWidget(self.summary)

        self.buttons = QDialogButtonBox(GroupByDialog)
        self.buttons.setObjectName(u"buttons")
        self.buttons.setStandardButtons(QDialogButtonBox.StandardButton.Cancel|QDialogButtonBox.StandardButton.Ok)

        self.layout.addWidget(self.buttons)


        self.retranslateUi(GroupByDialog)

        QMetaObject.connectSlotsByName(GroupByDialog)
    # setupUi

    def retranslateUi(self, GroupByDialog):
        GroupByDialog.setWindowTitle(QCoreApplication.translate("GroupByDialog", u"Group by", None))
    # retranslateUi

