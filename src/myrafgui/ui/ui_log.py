# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'log.ui'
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
from PySide6.QtWidgets import (QApplication, QComboBox, QHBoxLayout, QLabel,
    QLineEdit, QPlainTextEdit, QPushButton, QSizePolicy,
    QSpacerItem, QVBoxLayout, QWidget)

class Ui_Log(object):
    def setupUi(self, Log):
        if not Log.objectName():
            Log.setObjectName(u"Log")
        self.logLayout = QVBoxLayout(Log)
        self.logLayout.setObjectName(u"logLayout")
        self.filterLayout = QHBoxLayout()
        self.filterLayout.setObjectName(u"filterLayout")
        self.level = QComboBox(Log)
        self.level.addItem("")
        self.level.addItem("")
        self.level.addItem("")
        self.level.setObjectName(u"level")

        self.filterLayout.addWidget(self.level)

        self.filter = QLineEdit(Log)
        self.filter.setObjectName(u"filter")

        self.filterLayout.addWidget(self.filter)


        self.logLayout.addLayout(self.filterLayout)

        self.text = QPlainTextEdit(Log)
        self.text.setObjectName(u"text")
        self.text.setReadOnly(True)
        self.text.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)

        self.logLayout.addWidget(self.text)

        self.buttonLayout = QHBoxLayout()
        self.buttonLayout.setObjectName(u"buttonLayout")
        self.summary = QLabel(Log)
        self.summary.setObjectName(u"summary")

        self.buttonLayout.addWidget(self.summary)

        self.buttonSpacer = QSpacerItem(0, 0, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.buttonLayout.addItem(self.buttonSpacer)

        self.copyButton = QPushButton(Log)
        self.copyButton.setObjectName(u"copyButton")

        self.buttonLayout.addWidget(self.copyButton)

        self.saveButton = QPushButton(Log)
        self.saveButton.setObjectName(u"saveButton")

        self.buttonLayout.addWidget(self.saveButton)

        self.folderButton = QPushButton(Log)
        self.folderButton.setObjectName(u"folderButton")

        self.buttonLayout.addWidget(self.folderButton)

        self.clearButton = QPushButton(Log)
        self.clearButton.setObjectName(u"clearButton")

        self.buttonLayout.addWidget(self.clearButton)


        self.logLayout.addLayout(self.buttonLayout)


        self.retranslateUi(Log)

        QMetaObject.connectSlotsByName(Log)
    # setupUi

    def retranslateUi(self, Log):
        self.level.setItemText(0, QCoreApplication.translate("Log", u"Everything", None))
        self.level.setItemText(1, QCoreApplication.translate("Log", u"Warnings and errors", None))
        self.level.setItemText(2, QCoreApplication.translate("Log", u"Errors", None))

#if QT_CONFIG(tooltip)
        self.level.setToolTip(QCoreApplication.translate("Log", u"Show only the serious ones; how much is written at all is a setting (Tools \u2192 Settings)", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.filter.setToolTip(QCoreApplication.translate("Log", u"Show only the entries with these words", None))
#endif // QT_CONFIG(tooltip)
        self.filter.setPlaceholderText(QCoreApplication.translate("Log", u"Filter: words", None))
        self.text.setPlaceholderText(QCoreApplication.translate("Log", u"Nothing to show", None))
        self.copyButton.setText(QCoreApplication.translate("Log", u"Copy", None))
#if QT_CONFIG(tooltip)
        self.copyButton.setToolTip(QCoreApplication.translate("Log", u"Copy the selected text, or all that is shown", None))
#endif // QT_CONFIG(tooltip)
        self.saveButton.setText(QCoreApplication.translate("Log", u"Save\u2026", None))
#if QT_CONFIG(tooltip)
        self.saveButton.setToolTip(QCoreApplication.translate("Log", u"Write what is shown to a text file", None))
#endif // QT_CONFIG(tooltip)
        self.folderButton.setText(QCoreApplication.translate("Log", u"Open folder", None))
#if QT_CONFIG(tooltip)
        self.folderButton.setToolTip(QCoreApplication.translate("Log", u"Open the folder the log is kept in", None))
#endif // QT_CONFIG(tooltip)
        self.clearButton.setText(QCoreApplication.translate("Log", u"Clear", None))
#if QT_CONFIG(tooltip)
        self.clearButton.setToolTip(QCoreApplication.translate("Log", u"Empty the log", None))
#endif // QT_CONFIG(tooltip)
        pass
    # retranslateUi

