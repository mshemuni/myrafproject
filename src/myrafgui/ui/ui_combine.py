# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'combine.ui'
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
from PySide6.QtWidgets import (QApplication, QComboBox, QFormLayout, QHBoxLayout,
    QLabel, QLineEdit, QSizePolicy, QSpinBox,
    QWidget)

class Ui_Combine(object):
    def setupUi(self, Combine):
        if not Combine.objectName():
            Combine.setObjectName(u"Combine")
        self.combineLayout = QFormLayout(Combine)
        self.combineLayout.setObjectName(u"combineLayout")
        self.combineLayout.setContentsMargins(0, 0, 0, 0)
        self.kindLabel = QLabel(Combine)
        self.kindLabel.setObjectName(u"kindLabel")

        self.combineLayout.setWidget(0, QFormLayout.ItemRole.LabelRole, self.kindLabel)

        self.kind = QComboBox(Combine)
        self.kind.addItem("")
        self.kind.addItem("")
        self.kind.addItem("")
        self.kind.addItem("")
        self.kind.setObjectName(u"kind")
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.kind.sizePolicy().hasHeightForWidth())
        self.kind.setSizePolicy(sizePolicy)

        self.combineLayout.setWidget(0, QFormLayout.ItemRole.FieldRole, self.kind)

        self.methodLabel = QLabel(Combine)
        self.methodLabel.setObjectName(u"methodLabel")

        self.combineLayout.setWidget(1, QFormLayout.ItemRole.LabelRole, self.methodLabel)

        self.method = QComboBox(Combine)
        self.method.addItem("")
        self.method.addItem("")
        self.method.addItem("")
        self.method.setObjectName(u"method")
        sizePolicy.setHeightForWidth(self.method.sizePolicy().hasHeightForWidth())
        self.method.setSizePolicy(sizePolicy)

        self.combineLayout.setWidget(1, QFormLayout.ItemRole.FieldRole, self.method)

        self.rejectLabel = QLabel(Combine)
        self.rejectLabel.setObjectName(u"rejectLabel")

        self.combineLayout.setWidget(2, QFormLayout.ItemRole.LabelRole, self.rejectLabel)

        self.reject = QComboBox(Combine)
        self.reject.addItem("")
        self.reject.addItem("")
        self.reject.addItem("")
        self.reject.addItem("")
        self.reject.setObjectName(u"reject")
        sizePolicy.setHeightForWidth(self.reject.sizePolicy().hasHeightForWidth())
        self.reject.setSizePolicy(sizePolicy)

        self.combineLayout.setWidget(2, QFormLayout.ItemRole.FieldRole, self.reject)

        self.limitsLabel = QLabel(Combine)
        self.limitsLabel.setObjectName(u"limitsLabel")

        self.combineLayout.setWidget(3, QFormLayout.ItemRole.LabelRole, self.limitsLabel)

        self.limitsLayout = QHBoxLayout()
        self.limitsLayout.setObjectName(u"limitsLayout")
        self.nlow = QSpinBox(Combine)
        self.nlow.setObjectName(u"nlow")
        sizePolicy.setHeightForWidth(self.nlow.sizePolicy().hasHeightForWidth())
        self.nlow.setSizePolicy(sizePolicy)
        self.nlow.setKeyboardTracking(False)
        self.nlow.setMinimum(0)
        self.nlow.setMaximum(9999)
        self.nlow.setValue(1)

        self.limitsLayout.addWidget(self.nlow)

        self.nhigh = QSpinBox(Combine)
        self.nhigh.setObjectName(u"nhigh")
        sizePolicy.setHeightForWidth(self.nhigh.sizePolicy().hasHeightForWidth())
        self.nhigh.setSizePolicy(sizePolicy)
        self.nhigh.setKeyboardTracking(False)
        self.nhigh.setMinimum(0)
        self.nhigh.setMaximum(9999)
        self.nhigh.setValue(1)

        self.limitsLayout.addWidget(self.nhigh)


        self.combineLayout.setLayout(3, QFormLayout.ItemRole.FieldRole, self.limitsLayout)

        self.sigmaLabel = QLabel(Combine)
        self.sigmaLabel.setObjectName(u"sigmaLabel")

        self.combineLayout.setWidget(4, QFormLayout.ItemRole.LabelRole, self.sigmaLabel)

        self.sigmaLayout = QHBoxLayout()
        self.sigmaLayout.setObjectName(u"sigmaLayout")
        self.lsigma = QLineEdit(Combine)
        self.lsigma.setObjectName(u"lsigma")

        self.sigmaLayout.addWidget(self.lsigma)

        self.hsigma = QLineEdit(Combine)
        self.hsigma.setObjectName(u"hsigma")

        self.sigmaLayout.addWidget(self.hsigma)


        self.combineLayout.setLayout(4, QFormLayout.ItemRole.FieldRole, self.sigmaLayout)

        self.nkeepLabel = QLabel(Combine)
        self.nkeepLabel.setObjectName(u"nkeepLabel")

        self.combineLayout.setWidget(5, QFormLayout.ItemRole.LabelRole, self.nkeepLabel)

        self.nkeep = QSpinBox(Combine)
        self.nkeep.setObjectName(u"nkeep")
        sizePolicy.setHeightForWidth(self.nkeep.sizePolicy().hasHeightForWidth())
        self.nkeep.setSizePolicy(sizePolicy)
        self.nkeep.setKeyboardTracking(False)
        self.nkeep.setMinimum(-9999)
        self.nkeep.setMaximum(9999)
        self.nkeep.setValue(1)

        self.combineLayout.setWidget(5, QFormLayout.ItemRole.FieldRole, self.nkeep)

        self.scaleLabel = QLabel(Combine)
        self.scaleLabel.setObjectName(u"scaleLabel")

        self.combineLayout.setWidget(6, QFormLayout.ItemRole.LabelRole, self.scaleLabel)

        self.scaleLayout = QHBoxLayout()
        self.scaleLayout.setObjectName(u"scaleLayout")
        self.scale = QComboBox(Combine)
        self.scale.addItem("")
        self.scale.addItem("")
        self.scale.addItem("")
        self.scale.addItem("")
        self.scale.addItem("")
        self.scale.setObjectName(u"scale")
        sizePolicy.setHeightForWidth(self.scale.sizePolicy().hasHeightForWidth())
        self.scale.setSizePolicy(sizePolicy)

        self.scaleLayout.addWidget(self.scale)

        self.exposure = QLineEdit(Combine)
        self.exposure.setObjectName(u"exposure")

        self.scaleLayout.addWidget(self.exposure)


        self.combineLayout.setLayout(6, QFormLayout.ItemRole.FieldRole, self.scaleLayout)

        self.zeroLabel = QLabel(Combine)
        self.zeroLabel.setObjectName(u"zeroLabel")

        self.combineLayout.setWidget(7, QFormLayout.ItemRole.LabelRole, self.zeroLabel)

        self.zero = QComboBox(Combine)
        self.zero.addItem("")
        self.zero.addItem("")
        self.zero.addItem("")
        self.zero.addItem("")
        self.zero.setObjectName(u"zero")
        sizePolicy.setHeightForWidth(self.zero.sizePolicy().hasHeightForWidth())
        self.zero.setSizePolicy(sizePolicy)

        self.combineLayout.setWidget(7, QFormLayout.ItemRole.FieldRole, self.zero)

        self.blankLabel = QLabel(Combine)
        self.blankLabel.setObjectName(u"blankLabel")

        self.combineLayout.setWidget(8, QFormLayout.ItemRole.LabelRole, self.blankLabel)

        self.blank = QLineEdit(Combine)
        self.blank.setObjectName(u"blank")

        self.combineLayout.setWidget(8, QFormLayout.ItemRole.FieldRole, self.blank)

        self.minreplaceLabel = QLabel(Combine)
        self.minreplaceLabel.setObjectName(u"minreplaceLabel")

        self.combineLayout.setWidget(9, QFormLayout.ItemRole.LabelRole, self.minreplaceLabel)

        self.minreplace = QLineEdit(Combine)
        self.minreplace.setObjectName(u"minreplace")

        self.combineLayout.setWidget(9, QFormLayout.ItemRole.FieldRole, self.minreplace)

        self.note = QLabel(Combine)
        self.note.setObjectName(u"note")

        self.combineLayout.setWidget(10, QFormLayout.ItemRole.FieldRole, self.note)

#if QT_CONFIG(shortcut)
        self.kindLabel.setBuddy(self.kind)
        self.methodLabel.setBuddy(self.method)
        self.rejectLabel.setBuddy(self.reject)
        self.limitsLabel.setBuddy(self.nlow)
        self.sigmaLabel.setBuddy(self.lsigma)
        self.nkeepLabel.setBuddy(self.nkeep)
        self.scaleLabel.setBuddy(self.scale)
        self.zeroLabel.setBuddy(self.zero)
        self.blankLabel.setBuddy(self.blank)
        self.minreplaceLabel.setBuddy(self.minreplace)
#endif // QT_CONFIG(shortcut)

        self.retranslateUi(Combine)

        QMetaObject.connectSlotsByName(Combine)
    # setupUi

    def retranslateUi(self, Combine):
        self.kindLabel.setText(QCoreApplication.translate("Combine", u"Kind", None))
        self.kind.setItemText(0, QCoreApplication.translate("Combine", u"plain", None))
        self.kind.setItemText(1, QCoreApplication.translate("Combine", u"zero (bias)", None))
        self.kind.setItemText(2, QCoreApplication.translate("Combine", u"dark", None))
        self.kind.setItemText(3, QCoreApplication.translate("Combine", u"flat", None))

#if QT_CONFIG(tooltip)
        self.kind.setToolTip(QCoreApplication.translate("Combine", u"Each kind has its own options; the line below them says what is not as in IRAF", None))
#endif // QT_CONFIG(tooltip)
        self.methodLabel.setText(QCoreApplication.translate("Combine", u"Method", None))
        self.method.setItemText(0, QCoreApplication.translate("Combine", u"average", None))
        self.method.setItemText(1, QCoreApplication.translate("Combine", u"median", None))
        self.method.setItemText(2, QCoreApplication.translate("Combine", u"sum", None))

#if QT_CONFIG(tooltip)
        self.method.setToolTip(QCoreApplication.translate("Combine", u"How the values of a pixel become one", None))
#endif // QT_CONFIG(tooltip)
        self.rejectLabel.setText(QCoreApplication.translate("Combine", u"Reject", None))
        self.reject.setItemText(0, QCoreApplication.translate("Combine", u"none", None))
        self.reject.setItemText(1, QCoreApplication.translate("Combine", u"minmax", None))
        self.reject.setItemText(2, QCoreApplication.translate("Combine", u"avsigclip", None))
        self.reject.setItemText(3, QCoreApplication.translate("Combine", u"sigclip", None))

#if QT_CONFIG(tooltip)
        self.reject.setToolTip(QCoreApplication.translate("Combine", u"Which values are left out first; avsigclip is IRAF's, sigclip is ccdproc's", None))
#endif // QT_CONFIG(tooltip)
        self.limitsLabel.setText(QCoreApplication.translate("Combine", u"Lowest, highest", None))
#if QT_CONFIG(tooltip)
        self.nlow.setToolTip(QCoreApplication.translate("Combine", u"minmax: how many of the lowest values are left out", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.nhigh.setToolTip(QCoreApplication.translate("Combine", u"minmax: how many of the highest values are left out", None))
#endif // QT_CONFIG(tooltip)
        self.sigmaLabel.setText(QCoreApplication.translate("Combine", u"Sigma below, above", None))
#if QT_CONFIG(tooltip)
        self.lsigma.setToolTip(QCoreApplication.translate("Combine", u"Values this many sigma below are left out", None))
#endif // QT_CONFIG(tooltip)
        self.lsigma.setText(QCoreApplication.translate("Combine", u"3", None))
#if QT_CONFIG(tooltip)
        self.hsigma.setToolTip(QCoreApplication.translate("Combine", u"Values this many sigma above are left out", None))
#endif // QT_CONFIG(tooltip)
        self.hsigma.setText(QCoreApplication.translate("Combine", u"3", None))
        self.nkeepLabel.setText(QCoreApplication.translate("Combine", u"Keep at least", None))
#if QT_CONFIG(tooltip)
        self.nkeep.setToolTip(QCoreApplication.translate("Combine", u"avsigclip: the fewest values kept; below 0, the most left out", None))
#endif // QT_CONFIG(tooltip)
        self.scaleLabel.setText(QCoreApplication.translate("Combine", u"Scale by", None))
        self.scale.setItemText(0, QCoreApplication.translate("Combine", u"none", None))
        self.scale.setItemText(1, QCoreApplication.translate("Combine", u"mode", None))
        self.scale.setItemText(2, QCoreApplication.translate("Combine", u"median", None))
        self.scale.setItemText(3, QCoreApplication.translate("Combine", u"mean", None))
        self.scale.setItemText(4, QCoreApplication.translate("Combine", u"exposure", None))

#if QT_CONFIG(tooltip)
        self.scale.setToolTip(QCoreApplication.translate("Combine", u"What the images are brought to one level by first", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.exposure.setToolTip(QCoreApplication.translate("Combine", u"The keyword of the exposure time", None))
#endif // QT_CONFIG(tooltip)
        self.exposure.setText(QCoreApplication.translate("Combine", u"EXPTIME", None))
        self.zeroLabel.setText(QCoreApplication.translate("Combine", u"Same sky by", None))
        self.zero.setItemText(0, QCoreApplication.translate("Combine", u"none", None))
        self.zero.setItemText(1, QCoreApplication.translate("Combine", u"mode", None))
        self.zero.setItemText(2, QCoreApplication.translate("Combine", u"median", None))
        self.zero.setItemText(3, QCoreApplication.translate("Combine", u"mean", None))

#if QT_CONFIG(tooltip)
        self.zero.setToolTip(QCoreApplication.translate("Combine", u"For aligned images: a constant is added to each, so that their sky has one level (IRAF's zero)", None))
#endif // QT_CONFIG(tooltip)
        self.blankLabel.setText(QCoreApplication.translate("Combine", u"Blank", None))
#if QT_CONFIG(tooltip)
        self.blank.setToolTip(QCoreApplication.translate("Combine", u"The value of a pixel with nothing left", None))
#endif // QT_CONFIG(tooltip)
        self.blank.setText(QCoreApplication.translate("Combine", u"0", None))
        self.minreplaceLabel.setText(QCoreApplication.translate("Combine", u"Lowest value", None))
#if QT_CONFIG(tooltip)
        self.minreplace.setToolTip(QCoreApplication.translate("Combine", u"Flats: lower pixels are raised to this first, so that no image is divided by 0 (IRAF's minreplace). Flats with a median below 10 times this are left as they are", None))
#endif // QT_CONFIG(tooltip)
        self.minreplace.setText(QCoreApplication.translate("Combine", u"1", None))
        self.note.setText("")
        pass
    # retranslateUi

