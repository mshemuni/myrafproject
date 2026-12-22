# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'bin.ui'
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
from PySide6.QtWidgets import (QApplication, QComboBox, QFormLayout, QLabel,
    QSizePolicy, QSpinBox, QWidget)

class Ui_Bin(object):
    def setupUi(self, Bin):
        if not Bin.objectName():
            Bin.setObjectName(u"Bin")
        self.binLayout = QFormLayout(Bin)
        self.binLayout.setObjectName(u"binLayout")
        self.binLayout.setContentsMargins(0, 0, 0, 0)
        self.xLabel = QLabel(Bin)
        self.xLabel.setObjectName(u"xLabel")

        self.binLayout.setWidget(0, QFormLayout.ItemRole.LabelRole, self.xLabel)

        self.x = QSpinBox(Bin)
        self.x.setObjectName(u"x")
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.x.sizePolicy().hasHeightForWidth())
        self.x.setSizePolicy(sizePolicy)
        self.x.setKeyboardTracking(False)
        self.x.setMinimum(1)
        self.x.setMaximum(999999)
        self.x.setValue(2)

        self.binLayout.setWidget(0, QFormLayout.ItemRole.FieldRole, self.x)

        self.yLabel = QLabel(Bin)
        self.yLabel.setObjectName(u"yLabel")

        self.binLayout.setWidget(1, QFormLayout.ItemRole.LabelRole, self.yLabel)

        self.y = QSpinBox(Bin)
        self.y.setObjectName(u"y")
        sizePolicy.setHeightForWidth(self.y.sizePolicy().hasHeightForWidth())
        self.y.setSizePolicy(sizePolicy)
        self.y.setKeyboardTracking(False)
        self.y.setMinimum(1)
        self.y.setMaximum(999999)
        self.y.setValue(2)

        self.binLayout.setWidget(1, QFormLayout.ItemRole.FieldRole, self.y)

        self.methodLabel = QLabel(Bin)
        self.methodLabel.setObjectName(u"methodLabel")

        self.binLayout.setWidget(2, QFormLayout.ItemRole.LabelRole, self.methodLabel)

        self.method = QComboBox(Bin)
        self.method.setObjectName(u"method")
        sizePolicy.setHeightForWidth(self.method.sizePolicy().hasHeightForWidth())
        self.method.setSizePolicy(sizePolicy)

        self.binLayout.setWidget(2, QFormLayout.ItemRole.FieldRole, self.method)

#if QT_CONFIG(shortcut)
        self.xLabel.setBuddy(self.x)
        self.yLabel.setBuddy(self.y)
        self.methodLabel.setBuddy(self.method)
#endif // QT_CONFIG(shortcut)

        self.retranslateUi(Bin)

        QMetaObject.connectSlotsByName(Bin)
    # setupUi

    def retranslateUi(self, Bin):
        self.xLabel.setText(QCoreApplication.translate("Bin", u"Along x", None))
#if QT_CONFIG(tooltip)
        self.x.setToolTip(QCoreApplication.translate("Bin", u"Columns joined into one", None))
#endif // QT_CONFIG(tooltip)
        self.yLabel.setText(QCoreApplication.translate("Bin", u"Along y", None))
#if QT_CONFIG(tooltip)
        self.y.setToolTip(QCoreApplication.translate("Bin", u"Rows joined into one", None))
#endif // QT_CONFIG(tooltip)
        self.methodLabel.setText(QCoreApplication.translate("Bin", u"Method", None))
#if QT_CONFIG(tooltip)
        self.method.setToolTip(QCoreApplication.translate("Bin", u"What a new pixel gets: the average or the sum of the pixels joined", None))
#endif // QT_CONFIG(tooltip)
        pass
    # retranslateUi

