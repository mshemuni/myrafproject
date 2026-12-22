# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'base_form.ui'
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
from PySide6.QtWidgets import (QApplication, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QSizePolicy, QSpacerItem, QVBoxLayout,
    QWidget)

class Ui_BaseForm(object):
    def setupUi(self, BaseForm):
        if not BaseForm.objectName():
            BaseForm.setObjectName(u"BaseForm")
        self.formLayout = QVBoxLayout(BaseForm)
        self.formLayout.setObjectName(u"formLayout")
        self.body = QWidget(BaseForm)
        self.body.setObjectName(u"body")

        self.formLayout.addWidget(self.body)

        self.spacer = QSpacerItem(0, 0, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.formLayout.addItem(self.spacer)

        self.outputRow = QWidget(BaseForm)
        self.outputRow.setObjectName(u"outputRow")
        self.outputLayout = QHBoxLayout(self.outputRow)
        self.outputLayout.setObjectName(u"outputLayout")
        self.outputLayout.setContentsMargins(0, 0, 0, 0)
        self.folderLabel = QLabel(self.outputRow)
        self.folderLabel.setObjectName(u"folderLabel")

        self.outputLayout.addWidget(self.folderLabel)

        self.folder = QLineEdit(self.outputRow)
        self.folder.setObjectName(u"folder")

        self.outputLayout.addWidget(self.folder)

        self.browseButton = QPushButton(self.outputRow)
        self.browseButton.setObjectName(u"browseButton")

        self.outputLayout.addWidget(self.browseButton)


        self.formLayout.addWidget(self.outputRow)

        self.runLayout = QHBoxLayout()
        self.runLayout.setObjectName(u"runLayout")
        self.summary = QLabel(BaseForm)
        self.summary.setObjectName(u"summary")
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        sizePolicy.setHorizontalStretch(1)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.summary.sizePolicy().hasHeightForWidth())
        self.summary.setSizePolicy(sizePolicy)

        self.runLayout.addWidget(self.summary)

        self.defaultsButton = QPushButton(BaseForm)
        self.defaultsButton.setObjectName(u"defaultsButton")

        self.runLayout.addWidget(self.defaultsButton)

        self.runButton = QPushButton(BaseForm)
        self.runButton.setObjectName(u"runButton")

        self.runLayout.addWidget(self.runButton)


        self.formLayout.addLayout(self.runLayout)

#if QT_CONFIG(shortcut)
        self.folderLabel.setBuddy(self.folder)
#endif // QT_CONFIG(shortcut)

        self.retranslateUi(BaseForm)

        QMetaObject.connectSlotsByName(BaseForm)
    # setupUi

    def retranslateUi(self, BaseForm):
        self.folderLabel.setText(QCoreApplication.translate("BaseForm", u"Save to", None))
        self.folder.setPlaceholderText(QCoreApplication.translate("BaseForm", u"Empty: change the files themselves", None))
        self.browseButton.setText(QCoreApplication.translate("BaseForm", u"Browse\u2026", None))
#if QT_CONFIG(tooltip)
        self.defaultsButton.setToolTip(QCoreApplication.translate("BaseForm", u"Put every option back to its default", None))
#endif // QT_CONFIG(tooltip)
        self.defaultsButton.setText(QCoreApplication.translate("BaseForm", u"Defaults", None))
        self.runButton.setText(QCoreApplication.translate("BaseForm", u"Run", None))
        pass
    # retranslateUi

