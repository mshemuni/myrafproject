# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'crop.ui'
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
from PySide6.QtWidgets import (QApplication, QFormLayout, QLabel, QPushButton,
    QSizePolicy, QSpinBox, QWidget)

class Ui_Crop(object):
    def setupUi(self, Crop):
        if not Crop.objectName():
            Crop.setObjectName(u"Crop")
        self.cropLayout = QFormLayout(Crop)
        self.cropLayout.setObjectName(u"cropLayout")
        self.cropLayout.setContentsMargins(0, 0, 0, 0)
        self.pickButton = QPushButton(Crop)
        self.pickButton.setObjectName(u"pickButton")
        self.pickButton.setCheckable(True)

        self.cropLayout.setWidget(0, QFormLayout.ItemRole.FieldRole, self.pickButton)

        self.xLabel = QLabel(Crop)
        self.xLabel.setObjectName(u"xLabel")

        self.cropLayout.setWidget(1, QFormLayout.ItemRole.LabelRole, self.xLabel)

        self.x = QSpinBox(Crop)
        self.x.setObjectName(u"x")
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.x.sizePolicy().hasHeightForWidth())
        self.x.setSizePolicy(sizePolicy)
        self.x.setKeyboardTracking(False)
        self.x.setMinimum(0)
        self.x.setMaximum(999999)
        self.x.setValue(0)

        self.cropLayout.setWidget(1, QFormLayout.ItemRole.FieldRole, self.x)

        self.yLabel = QLabel(Crop)
        self.yLabel.setObjectName(u"yLabel")

        self.cropLayout.setWidget(2, QFormLayout.ItemRole.LabelRole, self.yLabel)

        self.y = QSpinBox(Crop)
        self.y.setObjectName(u"y")
        sizePolicy.setHeightForWidth(self.y.sizePolicy().hasHeightForWidth())
        self.y.setSizePolicy(sizePolicy)
        self.y.setKeyboardTracking(False)
        self.y.setMinimum(0)
        self.y.setMaximum(999999)
        self.y.setValue(0)

        self.cropLayout.setWidget(2, QFormLayout.ItemRole.FieldRole, self.y)

        self.widthLabel = QLabel(Crop)
        self.widthLabel.setObjectName(u"widthLabel")

        self.cropLayout.setWidget(3, QFormLayout.ItemRole.LabelRole, self.widthLabel)

        self.widthBox = QSpinBox(Crop)
        self.widthBox.setObjectName(u"widthBox")
        sizePolicy.setHeightForWidth(self.widthBox.sizePolicy().hasHeightForWidth())
        self.widthBox.setSizePolicy(sizePolicy)
        self.widthBox.setKeyboardTracking(False)
        self.widthBox.setMinimum(0)
        self.widthBox.setMaximum(999999)
        self.widthBox.setValue(0)

        self.cropLayout.setWidget(3, QFormLayout.ItemRole.FieldRole, self.widthBox)

        self.heightLabel = QLabel(Crop)
        self.heightLabel.setObjectName(u"heightLabel")

        self.cropLayout.setWidget(4, QFormLayout.ItemRole.LabelRole, self.heightLabel)

        self.heightBox = QSpinBox(Crop)
        self.heightBox.setObjectName(u"heightBox")
        sizePolicy.setHeightForWidth(self.heightBox.sizePolicy().hasHeightForWidth())
        self.heightBox.setSizePolicy(sizePolicy)
        self.heightBox.setKeyboardTracking(False)
        self.heightBox.setMinimum(0)
        self.heightBox.setMaximum(999999)
        self.heightBox.setValue(0)

        self.cropLayout.setWidget(4, QFormLayout.ItemRole.FieldRole, self.heightBox)

#if QT_CONFIG(shortcut)
        self.xLabel.setBuddy(self.x)
        self.yLabel.setBuddy(self.y)
        self.widthLabel.setBuddy(self.widthBox)
        self.heightLabel.setBuddy(self.heightBox)
#endif // QT_CONFIG(shortcut)

        self.retranslateUi(Crop)

        QMetaObject.connectSlotsByName(Crop)
    # setupUi

    def retranslateUi(self, Crop):
        self.pickButton.setText(QCoreApplication.translate("Crop", u"Draw on image", None))
#if QT_CONFIG(tooltip)
        self.pickButton.setToolTip(QCoreApplication.translate("Crop", u"Draw the part to keep on the image used last; without one, the chosen files are opened", None))
#endif // QT_CONFIG(tooltip)
        self.xLabel.setText(QCoreApplication.translate("Crop", u"First x", None))
#if QT_CONFIG(tooltip)
        self.x.setToolTip(QCoreApplication.translate("Crop", u"The first column kept, counted from 0", None))
#endif // QT_CONFIG(tooltip)
        self.yLabel.setText(QCoreApplication.translate("Crop", u"First y", None))
#if QT_CONFIG(tooltip)
        self.y.setToolTip(QCoreApplication.translate("Crop", u"The first row kept, counted from 0", None))
#endif // QT_CONFIG(tooltip)
        self.widthLabel.setText(QCoreApplication.translate("Crop", u"Width", None))
#if QT_CONFIG(tooltip)
        self.widthBox.setToolTip(QCoreApplication.translate("Crop", u"Columns kept", None))
#endif // QT_CONFIG(tooltip)
        self.widthBox.setSpecialValueText(QCoreApplication.translate("Crop", u"not set", None))
        self.heightLabel.setText(QCoreApplication.translate("Crop", u"Height", None))
#if QT_CONFIG(tooltip)
        self.heightBox.setToolTip(QCoreApplication.translate("Crop", u"Rows kept", None))
#endif // QT_CONFIG(tooltip)
        self.heightBox.setSpecialValueText(QCoreApplication.translate("Crop", u"not set", None))
        pass
    # retranslateUi

