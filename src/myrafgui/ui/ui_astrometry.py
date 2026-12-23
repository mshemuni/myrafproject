# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'astrometry.ui'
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
from PySide6.QtWidgets import (QApplication, QCheckBox, QFormLayout, QHBoxLayout,
    QLabel, QLineEdit, QSizePolicy, QSpinBox,
    QToolButton, QVBoxLayout, QWidget)

class Ui_Astrometry(object):
    def setupUi(self, Astrometry):
        if not Astrometry.objectName():
            Astrometry.setObjectName(u"Astrometry")
        self.astrometryOuterLayout = QVBoxLayout(Astrometry)
        self.astrometryOuterLayout.setObjectName(u"astrometryOuterLayout")
        self.astrometryOuterLayout.setContentsMargins(0, 0, 0, 0)
        self.astrometryLayout = QFormLayout()
        self.astrometryLayout.setObjectName(u"astrometryLayout")
        self.astrometryLayout.setContentsMargins(0, 0, 0, 0)
        self.apiKeyLabel = QLabel(Astrometry)
        self.apiKeyLabel.setObjectName(u"apiKeyLabel")

        self.astrometryLayout.setWidget(0, QFormLayout.ItemRole.LabelRole, self.apiKeyLabel)

        self.apiKeyLayout = QHBoxLayout()
        self.apiKeyLayout.setObjectName(u"apiKeyLayout")
        self.apiKey = QLineEdit(Astrometry)
        self.apiKey.setObjectName(u"apiKey")
        self.apiKey.setEchoMode(QLineEdit.EchoMode.Password)

        self.apiKeyLayout.addWidget(self.apiKey)

        self.showKey = QToolButton(Astrometry)
        self.showKey.setObjectName(u"showKey")
        self.showKey.setCheckable(True)

        self.apiKeyLayout.addWidget(self.showKey)


        self.astrometryLayout.setLayout(0, QFormLayout.ItemRole.FieldRole, self.apiKeyLayout)

        self.rememberLayout = QHBoxLayout()
        self.rememberLayout.setObjectName(u"rememberLayout")
        self.remember = QCheckBox(Astrometry)
        self.remember.setObjectName(u"remember")

        self.rememberLayout.addWidget(self.remember)

        self.keyHelp = QLabel(Astrometry)
        self.keyHelp.setObjectName(u"keyHelp")

        self.rememberLayout.addWidget(self.keyHelp)


        self.astrometryLayout.setLayout(1, QFormLayout.ItemRole.FieldRole, self.rememberLayout)

        self.timeoutLabel = QLabel(Astrometry)
        self.timeoutLabel.setObjectName(u"timeoutLabel")

        self.astrometryLayout.setWidget(2, QFormLayout.ItemRole.LabelRole, self.timeoutLabel)

        self.timeout = QSpinBox(Astrometry)
        self.timeout.setObjectName(u"timeout")
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.timeout.sizePolicy().hasHeightForWidth())
        self.timeout.setSizePolicy(sizePolicy)
        self.timeout.setKeyboardTracking(False)
        self.timeout.setMinimum(10)
        self.timeout.setMaximum(3600)
        self.timeout.setValue(120)

        self.astrometryLayout.setWidget(2, QFormLayout.ItemRole.FieldRole, self.timeout)

        self.uploadImage = QCheckBox(Astrometry)
        self.uploadImage.setObjectName(u"uploadImage")

        self.astrometryLayout.setWidget(3, QFormLayout.ItemRole.FieldRole, self.uploadImage)


        self.astrometryOuterLayout.addLayout(self.astrometryLayout)

        self.note = QLabel(Astrometry)
        self.note.setObjectName(u"note")
        self.note.setWordWrap(True)

        self.astrometryOuterLayout.addWidget(self.note)

#if QT_CONFIG(shortcut)
        self.apiKeyLabel.setBuddy(self.apiKey)
        self.timeoutLabel.setBuddy(self.timeout)
#endif // QT_CONFIG(shortcut)

        self.retranslateUi(Astrometry)

        QMetaObject.connectSlotsByName(Astrometry)
    # setupUi

    def retranslateUi(self, Astrometry):
        self.apiKeyLabel.setText(QCoreApplication.translate("Astrometry", u"API key", None))
#if QT_CONFIG(tooltip)
        self.apiKey.setToolTip(QCoreApplication.translate("Astrometry", u"Your astrometry.net API key", None))
#endif // QT_CONFIG(tooltip)
        self.showKey.setText(QCoreApplication.translate("Astrometry", u"Show", None))
#if QT_CONFIG(tooltip)
        self.showKey.setToolTip(QCoreApplication.translate("Astrometry", u"Show the key while it is typed", None))
#endif // QT_CONFIG(tooltip)
        self.remember.setText(QCoreApplication.translate("Astrometry", u"Remember the key", None))
#if QT_CONFIG(tooltip)
        self.remember.setToolTip(QCoreApplication.translate("Astrometry", u"Keep it in MYRaf's settings file, as plain text; without this it is used until the form is closed", None))
#endif // QT_CONFIG(tooltip)
        self.keyHelp.setText("")
        self.timeoutLabel.setText(QCoreApplication.translate("Astrometry", u"Wait at most", None))
#if QT_CONFIG(tooltip)
        self.timeout.setToolTip(QCoreApplication.translate("Astrometry", u"Seconds to wait for astrometry.net, for each image", None))
#endif // QT_CONFIG(tooltip)
        self.timeout.setSuffix(QCoreApplication.translate("Astrometry", u" s", None))
        self.uploadImage.setText(QCoreApplication.translate("Astrometry", u"Send the image, not its stars", None))
#if QT_CONFIG(tooltip)
        self.uploadImage.setToolTip(QCoreApplication.translate("Astrometry", u"Slower. For images whose stars MYRaf does not find well", None))
#endif // QT_CONFIG(tooltip)
        self.note.setText("")
        pass
    # retranslateUi

