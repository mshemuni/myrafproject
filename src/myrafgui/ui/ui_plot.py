# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'plot.ui'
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
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QHBoxLayout,
    QLabel, QSizePolicy, QSpacerItem, QVBoxLayout,
    QWidget)

class Ui_Plot(object):
    def setupUi(self, Plot):
        if not Plot.objectName():
            Plot.setObjectName(u"Plot")
        self.plotLayout = QVBoxLayout(Plot)
        self.plotLayout.setObjectName(u"plotLayout")
        self.controls = QHBoxLayout()
        self.controls.setObjectName(u"controls")
        self.xLabel = QLabel(Plot)
        self.xLabel.setObjectName(u"xLabel")

        self.controls.addWidget(self.xLabel)

        self.x = QComboBox(Plot)
        self.x.setObjectName(u"x")

        self.controls.addWidget(self.x)

        self.yLabel = QLabel(Plot)
        self.yLabel.setObjectName(u"yLabel")

        self.controls.addWidget(self.yLabel)

        self.y = QComboBox(Plot)
        self.y.setObjectName(u"y")

        self.controls.addWidget(self.y)

        self.kind = QComboBox(Plot)
        self.kind.addItem("")
        self.kind.addItem("")
        self.kind.addItem("")
        self.kind.setObjectName(u"kind")

        self.controls.addWidget(self.kind)

        self.invert = QCheckBox(Plot)
        self.invert.setObjectName(u"invert")

        self.controls.addWidget(self.invert)

        self.spacer = QSpacerItem(0, 0, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.controls.addItem(self.spacer)


        self.plotLayout.addLayout(self.controls)

        self.toolbarLayout = QVBoxLayout()
        self.toolbarLayout.setObjectName(u"toolbarLayout")

        self.plotLayout.addLayout(self.toolbarLayout)

        self.canvasLayout = QVBoxLayout()
        self.canvasLayout.setObjectName(u"canvasLayout")

        self.plotLayout.addLayout(self.canvasLayout)


        self.retranslateUi(Plot)

        QMetaObject.connectSlotsByName(Plot)
    # setupUi

    def retranslateUi(self, Plot):
        self.xLabel.setText(QCoreApplication.translate("Plot", u"X", None))
        self.yLabel.setText(QCoreApplication.translate("Plot", u"Y", None))
        self.kind.setItemText(0, QCoreApplication.translate("Plot", u"Points", None))
        self.kind.setItemText(1, QCoreApplication.translate("Plot", u"Line", None))
        self.kind.setItemText(2, QCoreApplication.translate("Plot", u"Histogram", None))

        self.invert.setText(QCoreApplication.translate("Plot", u"Invert Y", None))
        pass
    # retranslateUi

