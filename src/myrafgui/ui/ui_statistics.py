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
from PySide6.QtWidgets import (QApplication, QCheckBox, QHBoxLayout, QRadioButton,
    QSizePolicy, QVBoxLayout, QWidget)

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

        self.info = QRadioButton(Statistics)
        self.info.setObjectName(u"info")

        self.statisticsLayout.addWidget(self.info)

        self.starsLayout = QHBoxLayout()
        self.starsLayout.setObjectName(u"starsLayout")
        self.starsLayout.setContentsMargins(24, -1, -1, -1)
        self.stars = QCheckBox(Statistics)
        self.stars.setObjectName(u"stars")
        self.stars.setEnabled(False)

        self.starsLayout.addWidget(self.stars)


        self.statisticsLayout.addLayout(self.starsLayout)

        self.values = QRadioButton(Statistics)
        self.values.setObjectName(u"values")

        self.statisticsLayout.addWidget(self.values)

        self.positionsLayout = QVBoxLayout()
        self.positionsLayout.setObjectName(u"positionsLayout")

        self.statisticsLayout.addLayout(self.positionsLayout)


        self.retranslateUi(Statistics)

        QMetaObject.connectSlotsByName(Statistics)
    # setupUi

    def retranslateUi(self, Statistics):
        self.statistics.setText(QCoreApplication.translate("Statistics", u"Image statistics: npix, mean, stddev, min, max", None))
#if QT_CONFIG(tooltip)
        self.info.setToolTip(QCoreApplication.translate("Statistics", u"Their size, type, filter, exposure and date, where they are on the sky, and how they were corrected.", None))
#endif // QT_CONFIG(tooltip)
        self.info.setText(QCoreApplication.translate("Statistics", u"What the images are", None))
#if QT_CONFIG(tooltip)
        self.stars.setToolTip(QCoreApplication.translate("Statistics", u"Reads the pixels too: the level and noise of the sky, the width (FWHM) and number of the stars, and the saturated pixels.", None))
#endif // QT_CONFIG(tooltip)
        self.stars.setText(QCoreApplication.translate("Statistics", u"With the sky and the width of the stars", None))
        self.values.setText(QCoreApplication.translate("Statistics", u"Pixel values at these positions:", None))
        pass
    # retranslateUi

