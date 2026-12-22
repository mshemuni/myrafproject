# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'align.ui'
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
    QSizePolicy, QVBoxLayout, QWidget)

class Ui_Align(object):
    def setupUi(self, Align):
        if not Align.objectName():
            Align.setObjectName(u"Align")
        self.outerLayout = QVBoxLayout(Align)
        self.outerLayout.setObjectName(u"outerLayout")
        self.outerLayout.setContentsMargins(0, 0, 0, 0)
        self.alignLayout = QFormLayout()
        self.alignLayout.setObjectName(u"alignLayout")
        self.alignLayout.setContentsMargins(0, 0, 0, 0)
        self.referenceLabel = QLabel(Align)
        self.referenceLabel.setObjectName(u"referenceLabel")

        self.alignLayout.setWidget(0, QFormLayout.ItemRole.LabelRole, self.referenceLabel)

        self.referenceLayout = QVBoxLayout()
        self.referenceLayout.setObjectName(u"referenceLayout")

        self.alignLayout.setLayout(0, QFormLayout.ItemRole.FieldRole, self.referenceLayout)

        self.methodLabel = QLabel(Align)
        self.methodLabel.setObjectName(u"methodLabel")

        self.alignLayout.setWidget(1, QFormLayout.ItemRole.LabelRole, self.methodLabel)

        self.method = QComboBox(Align)
        self.method.addItem("")
        self.method.addItem("")
        self.method.setObjectName(u"method")
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.method.sizePolicy().hasHeightForWidth())
        self.method.setSizePolicy(sizePolicy)

        self.alignLayout.setWidget(1, QFormLayout.ItemRole.FieldRole, self.method)


        self.outerLayout.addLayout(self.alignLayout)

        self.boxLayout = QVBoxLayout()
        self.boxLayout.setObjectName(u"boxLayout")

        self.outerLayout.addLayout(self.boxLayout)

#if QT_CONFIG(shortcut)
        self.methodLabel.setBuddy(self.method)
#endif // QT_CONFIG(shortcut)

        self.retranslateUi(Align)

        QMetaObject.connectSlotsByName(Align)
    # setupUi

    def retranslateUi(self, Align):
        self.referenceLabel.setText(QCoreApplication.translate("Align", u"Reference", None))
        self.methodLabel.setText(QCoreApplication.translate("Align", u"Match by", None))
        self.method.setItemText(0, QCoreApplication.translate("Align", u"stars", None))
        self.method.setItemText(1, QCoreApplication.translate("Align", u"WCS", None))

#if QT_CONFIG(tooltip)
        self.method.setToolTip(QCoreApplication.translate("Align", u"Star patterns need no plate solution; the WCS needs both images plate solved", None))
#endif // QT_CONFIG(tooltip)
        pass
    # retranslateUi

