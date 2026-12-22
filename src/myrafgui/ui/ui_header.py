# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'header.ui'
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
from PySide6.QtWidgets import (QApplication, QRadioButton, QSizePolicy, QVBoxLayout,
    QWidget)

class Ui_Header(object):
    def setupUi(self, Header):
        if not Header.objectName():
            Header.setObjectName(u"Header")
        self.headerLayout = QVBoxLayout(Header)
        self.headerLayout.setObjectName(u"headerLayout")
        self.headerLayout.setContentsMargins(0, 0, 0, 0)
        self.header = QRadioButton(Header)
        self.header.setObjectName(u"header")
        self.header.setChecked(True)

        self.headerLayout.addWidget(self.header)

        self.myrafHistory = QRadioButton(Header)
        self.myrafHistory.setObjectName(u"myrafHistory")

        self.headerLayout.addWidget(self.myrafHistory)

        self.allHistory = QRadioButton(Header)
        self.allHistory.setObjectName(u"allHistory")

        self.headerLayout.addWidget(self.allHistory)

        self.cards = QRadioButton(Header)
        self.cards.setObjectName(u"cards")

        self.headerLayout.addWidget(self.cards)


        self.retranslateUi(Header)

        QMetaObject.connectSlotsByName(Header)
    # setupUi

    def retranslateUi(self, Header):
        self.header.setText(QCoreApplication.translate("Header", u"Header: keywords, values and comments", None))
#if QT_CONFIG(tooltip)
        self.header.setToolTip(QCoreApplication.translate("Header", u"One row per keyword; COMMENT and HISTORY are left out", None))
#endif // QT_CONFIG(tooltip)
        self.myrafHistory.setText(QCoreApplication.translate("Header", u"MYRaf\u2019s history: what MYRaf did to the files", None))
#if QT_CONFIG(tooltip)
        self.myrafHistory.setToolTip(QCoreApplication.translate("Header", u"The operations MYRaf recorded, oldest first", None))
#endif // QT_CONFIG(tooltip)
        self.allHistory.setText(QCoreApplication.translate("Header", u"All history", None))
#if QT_CONFIG(tooltip)
        self.allHistory.setToolTip(QCoreApplication.translate("Header", u"Every HISTORY card, of other programs too", None))
#endif // QT_CONFIG(tooltip)
        self.cards.setText(QCoreApplication.translate("Header", u"Cards: every card as text", None))
#if QT_CONFIG(tooltip)
        self.cards.setToolTip(QCoreApplication.translate("Header", u"COMMENT and HISTORY too; not those describing the pixel array (BITPIX, NAXIS\u2026)", None))
#endif // QT_CONFIG(tooltip)
        pass
    # retranslateUi

