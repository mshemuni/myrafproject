# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'fix_sky.ui'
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
from PySide6.QtWidgets import (QApplication, QFormLayout, QLabel, QSizePolicy,
    QVBoxLayout, QWidget)

class Ui_FixSky(object):
    def setupUi(self, FixSky):
        if not FixSky.objectName():
            FixSky.setObjectName(u"FixSky")
        self.fixSkyLayout = QFormLayout(FixSky)
        self.fixSkyLayout.setObjectName(u"fixSkyLayout")
        self.fixSkyLayout.setContentsMargins(0, 0, 0, 0)
        self.zeroLabel = QLabel(FixSky)
        self.zeroLabel.setObjectName(u"zeroLabel")

        self.fixSkyLayout.setWidget(0, QFormLayout.ItemRole.LabelRole, self.zeroLabel)

        self.zeroLayout = QVBoxLayout()
        self.zeroLayout.setObjectName(u"zeroLayout")

        self.fixSkyLayout.setLayout(0, QFormLayout.ItemRole.FieldRole, self.zeroLayout)

        self.note = QLabel(FixSky)
        self.note.setObjectName(u"note")
        self.note.setWordWrap(True)

        self.fixSkyLayout.setWidget(1, QFormLayout.ItemRole.SpanningRole, self.note)


        self.retranslateUi(FixSky)

        QMetaObject.connectSlotsByName(FixSky)
    # setupUi

    def retranslateUi(self, FixSky):
        self.zeroLabel.setText(QCoreApplication.translate("FixSky", u"Sky level", None))
        self.note.setText(QCoreApplication.translate("FixSky", u"A constant is added to every image. With mean, median or mode all get the mean of what they have. A number with a point, such as 0.0, is the level itself. An image gives the level that it has.", None))
        pass
    # retranslateUi

