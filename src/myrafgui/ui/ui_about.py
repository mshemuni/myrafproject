# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'about.ui'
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
from PySide6.QtWidgets import (QApplication, QHBoxLayout, QLabel, QPlainTextEdit,
    QPushButton, QSizePolicy, QSpacerItem, QVBoxLayout,
    QWidget)

class Ui_About(object):
    def setupUi(self, About):
        if not About.objectName():
            About.setObjectName(u"About")
        self.aboutLayout = QVBoxLayout(About)
        self.aboutLayout.setObjectName(u"aboutLayout")
        self.topLayout = QHBoxLayout()
        self.topLayout.setSpacing(16)
        self.topLayout.setObjectName(u"topLayout")
        self.logo = QLabel(About)
        self.logo.setObjectName(u"logo")

        self.topLayout.addWidget(self.logo, 0, Qt.AlignmentFlag.AlignTop)

        self.wordsLayout = QVBoxLayout()
        self.wordsLayout.setObjectName(u"wordsLayout")
        self.title = QLabel(About)
        self.title.setObjectName(u"title")
        self.title.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

        self.wordsLayout.addWidget(self.title)

        self.authors = QLabel(About)
        self.authors.setObjectName(u"authors")
        self.authors.setWordWrap(True)
        self.authors.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

        self.wordsLayout.addWidget(self.authors)

        self.licence = QLabel(About)
        self.licence.setObjectName(u"licence")
        self.licence.setWordWrap(True)
        self.licence.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

        self.wordsLayout.addWidget(self.licence)

        self.links = QLabel(About)
        self.links.setObjectName(u"links")
        self.links.setWordWrap(True)
        self.links.setOpenExternalLinks(True)
        self.links.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)

        self.wordsLayout.addWidget(self.links)


        self.topLayout.addLayout(self.wordsLayout)

        self.topLayout.setStretch(1, 1)

        self.aboutLayout.addLayout(self.topLayout)

        self.versionsLabel = QLabel(About)
        self.versionsLabel.setObjectName(u"versionsLabel")

        self.aboutLayout.addWidget(self.versionsLabel)

        self.versions = QPlainTextEdit(About)
        self.versions.setObjectName(u"versions")
        self.versions.setReadOnly(True)

        self.aboutLayout.addWidget(self.versions)

        self.buttonLayout = QHBoxLayout()
        self.buttonLayout.setObjectName(u"buttonLayout")
        self.copyButton = QPushButton(About)
        self.copyButton.setObjectName(u"copyButton")

        self.buttonLayout.addWidget(self.copyButton)

        self.buttonSpacer = QSpacerItem(0, 0, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.buttonLayout.addItem(self.buttonSpacer)

        self.closeButton = QPushButton(About)
        self.closeButton.setObjectName(u"closeButton")

        self.buttonLayout.addWidget(self.closeButton)


        self.aboutLayout.addLayout(self.buttonLayout)


        self.retranslateUi(About)

        QMetaObject.connectSlotsByName(About)
    # setupUi

    def retranslateUi(self, About):
        self.versionsLabel.setText(QCoreApplication.translate("About", u"Built on these projects, with thanks. Please add their versions to a problem report:", None))
        self.copyButton.setText(QCoreApplication.translate("About", u"Copy", None))
#if QT_CONFIG(tooltip)
        self.copyButton.setToolTip(QCoreApplication.translate("About", u"Copy these lines, for a problem report", None))
#endif // QT_CONFIG(tooltip)
        self.closeButton.setText(QCoreApplication.translate("About", u"Close", None))
#if QT_CONFIG(tooltip)
        self.closeButton.setToolTip(QCoreApplication.translate("About", u"Close this window", None))
#endif // QT_CONFIG(tooltip)
        pass
    # retranslateUi

