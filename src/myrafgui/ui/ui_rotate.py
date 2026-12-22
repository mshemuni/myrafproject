# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'rotate.ui'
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

class Ui_Rotate(object):
    def setupUi(self, Rotate):
        if not Rotate.objectName():
            Rotate.setObjectName(u"Rotate")
        self.outerLayout = QVBoxLayout(Rotate)
        self.outerLayout.setObjectName(u"outerLayout")
        self.outerLayout.setContentsMargins(0, 0, 0, 0)
        self.rotateLayout = QFormLayout()
        self.rotateLayout.setObjectName(u"rotateLayout")
        self.rotateLayout.setContentsMargins(0, 0, 0, 0)
        self.angleLabel = QLabel(Rotate)
        self.angleLabel.setObjectName(u"angleLabel")

        self.rotateLayout.setWidget(0, QFormLayout.ItemRole.LabelRole, self.angleLabel)

        self.angle = QLineEdit(Rotate)
        self.angle.setObjectName(u"angle")

        self.rotateLayout.setWidget(0, QFormLayout.ItemRole.FieldRole, self.angle)


        self.outerLayout.addLayout(self.rotateLayout)

        self.boxLayout = QVBoxLayout()
        self.boxLayout.setObjectName(u"boxLayout")

        self.outerLayout.addLayout(self.boxLayout)

#if QT_CONFIG(shortcut)
        self.angleLabel.setBuddy(self.angle)
#endif // QT_CONFIG(shortcut)

        self.retranslateUi(Rotate)

        QMetaObject.connectSlotsByName(Rotate)
    # setupUi

    def retranslateUi(self, Rotate):
        self.angleLabel.setText(QCoreApplication.translate("Rotate", u"Angle", None))
#if QT_CONFIG(tooltip)
        self.angle.setToolTip(QCoreApplication.translate("Rotate", u"Degrees counter-clockwise about the centre; the image keeps its size, so its corners are cut", None))
#endif // QT_CONFIG(tooltip)
        self.angle.setPlaceholderText(QCoreApplication.translate("Rotate", u"degrees, counter-clockwise", None))
        pass
    # retranslateUi

