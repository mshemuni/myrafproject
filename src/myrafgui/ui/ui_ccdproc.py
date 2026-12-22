# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'ccdproc.ui'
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
    QLabel, QSizePolicy, QVBoxLayout, QWidget)

class Ui_CCDProc(object):
    def setupUi(self, CCDProc):
        if not CCDProc.objectName():
            CCDProc.setObjectName(u"CCDProc")
        self.ccdprocLayout = QFormLayout(CCDProc)
        self.ccdprocLayout.setObjectName(u"ccdprocLayout")
        self.ccdprocLayout.setContentsMargins(0, 0, 0, 0)
        self.zeroLabel = QLabel(CCDProc)
        self.zeroLabel.setObjectName(u"zeroLabel")

        self.ccdprocLayout.setWidget(0, QFormLayout.ItemRole.LabelRole, self.zeroLabel)

        self.zeroLayout = QVBoxLayout()
        self.zeroLayout.setObjectName(u"zeroLayout")

        self.ccdprocLayout.setLayout(0, QFormLayout.ItemRole.FieldRole, self.zeroLayout)

        self.darkLabel = QLabel(CCDProc)
        self.darkLabel.setObjectName(u"darkLabel")

        self.ccdprocLayout.setWidget(1, QFormLayout.ItemRole.LabelRole, self.darkLabel)

        self.darkLayout = QVBoxLayout()
        self.darkLayout.setObjectName(u"darkLayout")

        self.ccdprocLayout.setLayout(1, QFormLayout.ItemRole.FieldRole, self.darkLayout)

        self.exposureLabel = QLabel(CCDProc)
        self.exposureLabel.setObjectName(u"exposureLabel")

        self.ccdprocLayout.setWidget(2, QFormLayout.ItemRole.LabelRole, self.exposureLabel)

        self.exposure = QComboBox(CCDProc)
        self.exposure.addItem("")
        self.exposure.addItem("")
        self.exposure.addItem("")
        self.exposure.addItem("")
        self.exposure.setObjectName(u"exposure")
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.exposure.sizePolicy().hasHeightForWidth())
        self.exposure.setSizePolicy(sizePolicy)
        self.exposure.setEditable(True)
        self.exposure.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)

        self.ccdprocLayout.setWidget(2, QFormLayout.ItemRole.FieldRole, self.exposure)

        self.flatLabel = QLabel(CCDProc)
        self.flatLabel.setObjectName(u"flatLabel")

        self.ccdprocLayout.setWidget(3, QFormLayout.ItemRole.LabelRole, self.flatLabel)

        self.flatLayout = QVBoxLayout()
        self.flatLayout.setObjectName(u"flatLayout")

        self.ccdprocLayout.setLayout(3, QFormLayout.ItemRole.FieldRole, self.flatLayout)

        self.force = QCheckBox(CCDProc)
        self.force.setObjectName(u"force")

        self.ccdprocLayout.setWidget(4, QFormLayout.ItemRole.FieldRole, self.force)

#if QT_CONFIG(shortcut)
        self.exposureLabel.setBuddy(self.exposure)
#endif // QT_CONFIG(shortcut)

        self.retranslateUi(CCDProc)

        QMetaObject.connectSlotsByName(CCDProc)
    # setupUi

    def retranslateUi(self, CCDProc):
        self.zeroLabel.setText(QCoreApplication.translate("CCDProc", u"Zero", None))
        self.darkLabel.setText(QCoreApplication.translate("CCDProc", u"Dark", None))
        self.exposureLabel.setText(QCoreApplication.translate("CCDProc", u"Scale dark by", None))
        self.exposure.setItemText(0, QCoreApplication.translate("CCDProc", u"auto", None))
        self.exposure.setItemText(1, QCoreApplication.translate("CCDProc", u"None", None))
        self.exposure.setItemText(2, QCoreApplication.translate("CCDProc", u"DARKTIME", None))
        self.exposure.setItemText(3, QCoreApplication.translate("CCDProc", u"EXPTIME", None))

#if QT_CONFIG(tooltip)
        self.exposure.setToolTip(QCoreApplication.translate("CCDProc", u"auto: DARKTIME, or EXPTIME when an image has none; None: the dark as it is; or any keyword", None))
#endif // QT_CONFIG(tooltip)
        self.flatLabel.setText(QCoreApplication.translate("CCDProc", u"Flat", None))
        self.force.setText(QCoreApplication.translate("CCDProc", u"Correct again", None))
#if QT_CONFIG(tooltip)
        self.force.setToolTip(QCoreApplication.translate("CCDProc", u"Also correct files that already had a correction (ZEROCOR, DARKCOR, FLATCOR)", None))
#endif // QT_CONFIG(tooltip)
        pass
    # retranslateUi

