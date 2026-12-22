# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'arithmetic.ui'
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
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QFormLayout,
    QLabel, QLineEdit, QRadioButton, QSizePolicy,
    QVBoxLayout, QWidget)

class Ui_Arithmetic(object):
    def setupUi(self, Arithmetic):
        if not Arithmetic.objectName():
            Arithmetic.setObjectName(u"Arithmetic")
        self.arithmeticLayout = QFormLayout(Arithmetic)
        self.arithmeticLayout.setObjectName(u"arithmeticLayout")
        self.arithmeticLayout.setContentsMargins(0, 0, 0, 0)
        self.operatorLabel = QLabel(Arithmetic)
        self.operatorLabel.setObjectName(u"operatorLabel")

        self.arithmeticLayout.setWidget(0, QFormLayout.ItemRole.LabelRole, self.operatorLabel)

        self.operation = QComboBox(Arithmetic)
        self.operation.addItem("")
        self.operation.addItem("")
        self.operation.addItem("")
        self.operation.addItem("")
        self.operation.addItem("")
        self.operation.setObjectName(u"operation")
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.operation.sizePolicy().hasHeightForWidth())
        self.operation.setSizePolicy(sizePolicy)

        self.arithmeticLayout.setWidget(0, QFormLayout.ItemRole.FieldRole, self.operation)

        self.useNumber = QRadioButton(Arithmetic)
        self.useNumber.setObjectName(u"useNumber")
        sizePolicy1 = QSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Preferred)
        sizePolicy1.setHorizontalStretch(0)
        sizePolicy1.setVerticalStretch(0)
        sizePolicy1.setHeightForWidth(self.useNumber.sizePolicy().hasHeightForWidth())
        self.useNumber.setSizePolicy(sizePolicy1)
        self.useNumber.setChecked(True)

        self.arithmeticLayout.setWidget(1, QFormLayout.ItemRole.LabelRole, self.useNumber)

        self.number = QLineEdit(Arithmetic)
        self.number.setObjectName(u"number")

        self.arithmeticLayout.setWidget(1, QFormLayout.ItemRole.FieldRole, self.number)

        self.useImage = QRadioButton(Arithmetic)
        self.useImage.setObjectName(u"useImage")
        sizePolicy1.setHeightForWidth(self.useImage.sizePolicy().hasHeightForWidth())
        self.useImage.setSizePolicy(sizePolicy1)

        self.arithmeticLayout.setWidget(2, QFormLayout.ItemRole.LabelRole, self.useImage)

        self.imageLayout = QVBoxLayout()
        self.imageLayout.setObjectName(u"imageLayout")

        self.arithmeticLayout.setLayout(2, QFormLayout.ItemRole.FieldRole, self.imageLayout)

        self.useGroup = QRadioButton(Arithmetic)
        self.useGroup.setObjectName(u"useGroup")
        sizePolicy1.setHeightForWidth(self.useGroup.sizePolicy().hasHeightForWidth())
        self.useGroup.setSizePolicy(sizePolicy1)

        self.arithmeticLayout.setWidget(3, QFormLayout.ItemRole.LabelRole, self.useGroup)

        self.group = QComboBox(Arithmetic)
        self.group.setObjectName(u"group")
        sizePolicy.setHeightForWidth(self.group.sizePolicy().hasHeightForWidth())
        self.group.setSizePolicy(sizePolicy)

        self.arithmeticLayout.setWidget(3, QFormLayout.ItemRole.FieldRole, self.group)

        self.reverse = QCheckBox(Arithmetic)
        self.reverse.setObjectName(u"reverse")

        self.arithmeticLayout.setWidget(4, QFormLayout.ItemRole.FieldRole, self.reverse)

        self.formula = QLabel(Arithmetic)
        self.formula.setObjectName(u"formula")

        self.arithmeticLayout.setWidget(5, QFormLayout.ItemRole.FieldRole, self.formula)

#if QT_CONFIG(shortcut)
        self.operatorLabel.setBuddy(self.operation)
#endif // QT_CONFIG(shortcut)

        self.retranslateUi(Arithmetic)

        QMetaObject.connectSlotsByName(Arithmetic)
    # setupUi

    def retranslateUi(self, Arithmetic):
        self.operatorLabel.setText(QCoreApplication.translate("Arithmetic", u"Operator", None))
        self.operation.setItemText(0, QCoreApplication.translate("Arithmetic", u"+ add", None))
        self.operation.setItemText(1, QCoreApplication.translate("Arithmetic", u"\u2212 subtract", None))
        self.operation.setItemText(2, QCoreApplication.translate("Arithmetic", u"\u00d7 multiply", None))
        self.operation.setItemText(3, QCoreApplication.translate("Arithmetic", u"\u00f7 divide", None))
        self.operation.setItemText(4, QCoreApplication.translate("Arithmetic", u"** raise to a power", None))

#if QT_CONFIG(tooltip)
        self.operation.setToolTip(QCoreApplication.translate("Arithmetic", u"What is done to each image; only a number can be a power", None))
#endif // QT_CONFIG(tooltip)
        self.useNumber.setText(QCoreApplication.translate("Arithmetic", u"Number", None))
#if QT_CONFIG(tooltip)
        self.number.setToolTip(QCoreApplication.translate("Arithmetic", u"The number for every image", None))
#endif // QT_CONFIG(tooltip)
        self.number.setText(QCoreApplication.translate("Arithmetic", u"0", None))
        self.useImage.setText(QCoreApplication.translate("Arithmetic", u"Image", None))
        self.useGroup.setText(QCoreApplication.translate("Arithmetic", u"Group", None))
#if QT_CONFIG(tooltip)
        self.group.setToolTip(QCoreApplication.translate("Arithmetic", u"As many images as are chosen, taken one by one in order", None))
#endif // QT_CONFIG(tooltip)
        self.reverse.setText(QCoreApplication.translate("Arithmetic", u"The other way round", None))
#if QT_CONFIG(tooltip)
        self.reverse.setToolTip(QCoreApplication.translate("Arithmetic", u"Put the number or the other image first", None))
#endif // QT_CONFIG(tooltip)
        self.formula.setText("")
        pass
    # retranslateUi

