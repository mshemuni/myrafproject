# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'statistics.ui'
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
from PySide6.QtWidgets import (QApplication, QPlainTextEdit, QRadioButton, QSizePolicy,
    QVBoxLayout, QWidget)

class Ui_Statistics(object):
    def setupUi(self, Statistics):
        if not Statistics.objectName():
            Statistics.setObjectName(u"Statistics")
        self.statisticsLayout = QVBoxLayout(Statistics)
        self.statisticsLayout.setObjectName(u"statisticsLayout")
        self.statisticsLayout.setContentsMargins(0, 0, 0, 0)
        self.statistics = QRadioButton(Statistics)
        self.statistics.setObjectName(u"statistics")
        self.statistics.setChecked(True)

        self.statisticsLayout.addWidget(self.statistics)

        self.values = QRadioButton(Statistics)
        self.values.setObjectName(u"values")

        self.statisticsLayout.addWidget(self.values)

        self.pixels = QPlainTextEdit(Statistics)
        self.pixels.setObjectName(u"pixels")

        self.statisticsLayout.addWidget(self.pixels)


        self.retranslateUi(Statistics)

        QMetaObject.connectSlotsByName(Statistics)
    # setupUi

    def retranslateUi(self, Statistics):
        self.statistics.setText(QCoreApplication.translate("Statistics", u"Image statistics: npix, mean, stddev, min, max", None))
        self.values.setText(QCoreApplication.translate("Statistics", u"Pixel values at these positions:", None))
        self.pixels.setPlaceholderText(QCoreApplication.translate("Statistics", u"One pixel per line: x y, counted from 0", None))
        pass
    # retranslateUi

