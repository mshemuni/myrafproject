# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'reduce.ui'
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
    QLabel, QLineEdit, QPushButton, QSizePolicy,
    QVBoxLayout, QWidget)

class Ui_Reduce(object):
    def setupUi(self, Reduce):
        if not Reduce.objectName():
            Reduce.setObjectName(u"Reduce")
        self.reduceLayout = QFormLayout(Reduce)
        self.reduceLayout.setObjectName(u"reduceLayout")
        self.reduceLayout.setContentsMargins(0, 0, 0, 0)
        self.note = QLabel(Reduce)
        self.note.setObjectName(u"note")
        self.note.setWordWrap(True)

        self.reduceLayout.setWidget(0, QFormLayout.ItemRole.SpanningRole, self.note)

        self.zeroLabel = QLabel(Reduce)
        self.zeroLabel.setObjectName(u"zeroLabel")

        self.reduceLayout.setWidget(1, QFormLayout.ItemRole.LabelRole, self.zeroLabel)

        self.zeroLayout = QVBoxLayout()
        self.zeroLayout.setObjectName(u"zeroLayout")

        self.reduceLayout.setLayout(1, QFormLayout.ItemRole.FieldRole, self.zeroLayout)

        self.darkLabel = QLabel(Reduce)
        self.darkLabel.setObjectName(u"darkLabel")

        self.reduceLayout.setWidget(2, QFormLayout.ItemRole.LabelRole, self.darkLabel)

        self.darkLayout = QVBoxLayout()
        self.darkLayout.setObjectName(u"darkLayout")

        self.reduceLayout.setLayout(2, QFormLayout.ItemRole.FieldRole, self.darkLayout)

        self.flatLabel = QLabel(Reduce)
        self.flatLabel.setObjectName(u"flatLabel")

        self.reduceLayout.setWidget(3, QFormLayout.ItemRole.LabelRole, self.flatLabel)

        self.flatLayout = QVBoxLayout()
        self.flatLayout.setObjectName(u"flatLayout")

        self.reduceLayout.setLayout(3, QFormLayout.ItemRole.FieldRole, self.flatLayout)

        self.rejectLabel = QLabel(Reduce)
        self.rejectLabel.setObjectName(u"rejectLabel")

        self.reduceLayout.setWidget(4, QFormLayout.ItemRole.LabelRole, self.rejectLabel)

        self.reject = QComboBox(Reduce)
        self.reject.addItem("")
        self.reject.addItem("")
        self.reject.addItem("")
        self.reject.addItem("")
        self.reject.addItem("")
        self.reject.setObjectName(u"reject")
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.reject.sizePolicy().hasHeightForWidth())
        self.reject.setSizePolicy(sizePolicy)

        self.reduceLayout.setWidget(4, QFormLayout.ItemRole.FieldRole, self.reject)

        self.mastersLabel = QLabel(Reduce)
        self.mastersLabel.setObjectName(u"mastersLabel")

        self.reduceLayout.setWidget(5, QFormLayout.ItemRole.LabelRole, self.mastersLabel)

        self.mastersLayout = QHBoxLayout()
        self.mastersLayout.setObjectName(u"mastersLayout")
        self.masters = QLineEdit(Reduce)
        self.masters.setObjectName(u"masters")

        self.mastersLayout.addWidget(self.masters)

        self.mastersButton = QPushButton(Reduce)
        self.mastersButton.setObjectName(u"mastersButton")

        self.mastersLayout.addWidget(self.mastersButton)


        self.reduceLayout.setLayout(5, QFormLayout.ItemRole.FieldRole, self.mastersLayout)

#if QT_CONFIG(shortcut)
        self.rejectLabel.setBuddy(self.reject)
        self.mastersLabel.setBuddy(self.masters)
#endif // QT_CONFIG(shortcut)

        self.retranslateUi(Reduce)

        QMetaObject.connectSlotsByName(Reduce)
    # setupUi

    def retranslateUi(self, Reduce):
        self.note.setText(QCoreApplication.translate("Reduce", u"Select all images of a night: IMAGETYP in their headers says what each one is. With auto the masters are made from them. Each object gets those that fit its size, filter and exposure.", None))
        self.zeroLabel.setText(QCoreApplication.translate("Reduce", u"Zero", None))
        self.darkLabel.setText(QCoreApplication.translate("Reduce", u"Dark", None))
        self.flatLabel.setText(QCoreApplication.translate("Reduce", u"Flat", None))
        self.rejectLabel.setText(QCoreApplication.translate("Reduce", u"Reject", None))
        self.reject.setItemText(0, QCoreApplication.translate("Reduce", u"auto", None))
        self.reject.setItemText(1, QCoreApplication.translate("Reduce", u"none", None))
        self.reject.setItemText(2, QCoreApplication.translate("Reduce", u"minmax", None))
        self.reject.setItemText(3, QCoreApplication.translate("Reduce", u"avsigclip", None))
        self.reject.setItemText(4, QCoreApplication.translate("Reduce", u"sigclip", None))

#if QT_CONFIG(tooltip)
        self.reject.setToolTip(QCoreApplication.translate("Reduce", u"Which values are left out when the masters are made; auto: as in Combine at first, minmax for zeros and darks, avsigclip for flats", None))
#endif // QT_CONFIG(tooltip)
        self.mastersLabel.setText(QCoreApplication.translate("Reduce", u"Masters to", None))
#if QT_CONFIG(tooltip)
        self.masters.setToolTip(QCoreApplication.translate("Reduce", u"The folder for the masters that are made", None))
#endif // QT_CONFIG(tooltip)
        self.masters.setPlaceholderText(QCoreApplication.translate("Reduce", u"masters, in the folder of Save to", None))
        self.mastersButton.setText(QCoreApplication.translate("Reduce", u"Browse\u2026", None))
#if QT_CONFIG(tooltip)
        self.mastersButton.setToolTip(QCoreApplication.translate("Reduce", u"Choose the folder", None))
#endif // QT_CONFIG(tooltip)
        pass
    # retranslateUi

