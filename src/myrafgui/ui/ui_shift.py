# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'shift.ui'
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
from PySide6.QtWidgets import (QApplication, QFormLayout, QLabel, QLineEdit,
    QSizePolicy, QVBoxLayout, QWidget)

class Ui_Shift(object):
    def setupUi(self, Shift):
        if not Shift.objectName():
            Shift.setObjectName(u"Shift")
        self.outerLayout = QVBoxLayout(Shift)
        self.outerLayout.setObjectName(u"outerLayout")
        self.outerLayout.setContentsMargins(0, 0, 0, 0)
        self.shiftLayout = QFormLayout()
        self.shiftLayout.setObjectName(u"shiftLayout")
        self.shiftLayout.setContentsMargins(0, 0, 0, 0)
        self.xLabel = QLabel(Shift)
        self.xLabel.setObjectName(u"xLabel")

        self.shiftLayout.setWidget(0, QFormLayout.ItemRole.LabelRole, self.xLabel)

        self.xShift = QLineEdit(Shift)
        self.xShift.setObjectName(u"xShift")

        self.shiftLayout.setWidget(0, QFormLayout.ItemRole.FieldRole, self.xShift)

        self.yLabel = QLabel(Shift)
        self.yLabel.setObjectName(u"yLabel")

        self.shiftLayout.setWidget(1, QFormLayout.ItemRole.LabelRole, self.yLabel)

        self.yShift = QLineEdit(Shift)
        self.yShift.setObjectName(u"yShift")

        self.shiftLayout.setWidget(1, QFormLayout.ItemRole.FieldRole, self.yShift)


        self.outerLayout.addLayout(self.shiftLayout)

        self.boxLayout = QVBoxLayout()
        self.boxLayout.setObjectName(u"boxLayout")

        self.outerLayout.addLayout(self.boxLayout)

#if QT_CONFIG(shortcut)
        self.xLabel.setBuddy(self.xShift)
        self.yLabel.setBuddy(self.yShift)
#endif // QT_CONFIG(shortcut)

        self.retranslateUi(Shift)

        QMetaObject.connectSlotsByName(Shift)
    # setupUi

    def retranslateUi(self, Shift):
        self.xLabel.setText(QCoreApplication.translate("Shift", u"x shift", None))
#if QT_CONFIG(tooltip)
        self.xShift.setToolTip(QCoreApplication.translate("Shift", u"Pixels to the right; negative is left", None))
#endif // QT_CONFIG(tooltip)
        self.xShift.setPlaceholderText(QCoreApplication.translate("Shift", u"0", None))
        self.yLabel.setText(QCoreApplication.translate("Shift", u"y shift", None))
#if QT_CONFIG(tooltip)
        self.yShift.setToolTip(QCoreApplication.translate("Shift", u"Pixels up; negative is down", None))
#endif // QT_CONFIG(tooltip)
        self.yShift.setPlaceholderText(QCoreApplication.translate("Shift", u"0", None))
        pass
    # retranslateUi

