# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'header_calculator.ui'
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
    QHBoxLayout, QLabel, QLineEdit, QRadioButton,
    QSizePolicy, QStackedWidget, QVBoxLayout, QWidget)

class Ui_HeaderCalculator(object):
    def setupUi(self, HeaderCalculator):
        if not HeaderCalculator.objectName():
            HeaderCalculator.setObjectName(u"HeaderCalculator")
        self.calculatorLayout = QVBoxLayout(HeaderCalculator)
        self.calculatorLayout.setObjectName(u"calculatorLayout")
        self.calculatorLayout.setContentsMargins(0, 0, 0, 0)
        self.timing = QRadioButton(HeaderCalculator)
        self.timing.setObjectName(u"timing")
        self.timing.setChecked(True)

        self.calculatorLayout.addWidget(self.timing)

        self.shift = QRadioButton(HeaderCalculator)
        self.shift.setObjectName(u"shift")

        self.calculatorLayout.addWidget(self.shift)

        self.pages = QStackedWidget(HeaderCalculator)
        self.pages.setObjectName(u"pages")
        self.timingPage = QWidget()
        self.timingPage.setObjectName(u"timingPage")
        self.timingLayout = QFormLayout(self.timingPage)
        self.timingLayout.setObjectName(u"timingLayout")
        self.timingLayout.setContentsMargins(0, 0, 0, 0)
        self.targetLabel = QLabel(self.timingPage)
        self.targetLabel.setObjectName(u"targetLabel")

        self.timingLayout.setWidget(0, QFormLayout.ItemRole.LabelRole, self.targetLabel)

        self.target = QComboBox(self.timingPage)
        self.target.setObjectName(u"target")
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.target.sizePolicy().hasHeightForWidth())
        self.target.setSizePolicy(sizePolicy)
        self.target.setEditable(True)
        self.target.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.target.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)

        self.timingLayout.setWidget(0, QFormLayout.ItemRole.FieldRole, self.target)

        self.locationLabel = QLabel(self.timingPage)
        self.locationLabel.setObjectName(u"locationLabel")

        self.timingLayout.setWidget(1, QFormLayout.ItemRole.LabelRole, self.locationLabel)

        self.location = QComboBox(self.timingPage)
        self.location.setObjectName(u"location")
        sizePolicy.setHeightForWidth(self.location.sizePolicy().hasHeightForWidth())
        self.location.setSizePolicy(sizePolicy)
        self.location.setEditable(True)
        self.location.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.location.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)

        self.timingLayout.setWidget(1, QFormLayout.ItemRole.FieldRole, self.location)

        self.westLongitude = QCheckBox(self.timingPage)
        self.westLongitude.setObjectName(u"westLongitude")

        self.timingLayout.setWidget(2, QFormLayout.ItemRole.FieldRole, self.westLongitude)

        self.timeLabel = QLabel(self.timingPage)
        self.timeLabel.setObjectName(u"timeLabel")

        self.timingLayout.setWidget(3, QFormLayout.ItemRole.LabelRole, self.timeLabel)

        self.time = QComboBox(self.timingPage)
        self.time.setObjectName(u"time")
        sizePolicy.setHeightForWidth(self.time.sizePolicy().hasHeightForWidth())
        self.time.setSizePolicy(sizePolicy)
        self.time.setEditable(True)
        self.time.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.time.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)

        self.timingLayout.setWidget(3, QFormLayout.ItemRole.FieldRole, self.time)

        self.exposureLabel = QLabel(self.timingPage)
        self.exposureLabel.setObjectName(u"exposureLabel")

        self.timingLayout.setWidget(4, QFormLayout.ItemRole.LabelRole, self.exposureLabel)

        self.exposure = QComboBox(self.timingPage)
        self.exposure.setObjectName(u"exposure")
        sizePolicy.setHeightForWidth(self.exposure.sizePolicy().hasHeightForWidth())
        self.exposure.setSizePolicy(sizePolicy)
        self.exposure.setEditable(True)
        self.exposure.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.exposure.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)

        self.timingLayout.setWidget(4, QFormLayout.ItemRole.FieldRole, self.exposure)

        self.note = QLabel(self.timingPage)
        self.note.setObjectName(u"note")

        self.timingLayout.setWidget(5, QFormLayout.ItemRole.FieldRole, self.note)

        self.airmassLabel = QLabel(self.timingPage)
        self.airmassLabel.setObjectName(u"airmassLabel")

        self.timingLayout.setWidget(6, QFormLayout.ItemRole.LabelRole, self.airmassLabel)

        self.airmass = QComboBox(self.timingPage)
        self.airmass.addItem("")
        self.airmass.addItem("")
        self.airmass.addItem("")
        self.airmass.addItem("")
        self.airmass.setObjectName(u"airmass")

        self.timingLayout.setWidget(6, QFormLayout.ItemRole.FieldRole, self.airmass)

        self.formulaLabel = QLabel(self.timingPage)
        self.formulaLabel.setObjectName(u"formulaLabel")

        self.timingLayout.setWidget(7, QFormLayout.ItemRole.LabelRole, self.formulaLabel)

        self.formulaLayout = QHBoxLayout()
        self.formulaLayout.setObjectName(u"formulaLayout")
        self.formula = QComboBox(self.timingPage)
        self.formula.addItem("")
        self.formula.addItem("")
        self.formula.setObjectName(u"formula")

        self.formulaLayout.addWidget(self.formula)

        self.scale = QLineEdit(self.timingPage)
        self.scale.setObjectName(u"scale")

        self.formulaLayout.addWidget(self.scale)


        self.timingLayout.setLayout(7, QFormLayout.ItemRole.FieldRole, self.formulaLayout)

        self.write = QCheckBox(self.timingPage)
        self.write.setObjectName(u"write")
        self.write.setChecked(True)

        self.timingLayout.setWidget(8, QFormLayout.ItemRole.FieldRole, self.write)

        self.irafKeys = QCheckBox(self.timingPage)
        self.irafKeys.setObjectName(u"irafKeys")

        self.timingLayout.setWidget(9, QFormLayout.ItemRole.FieldRole, self.irafKeys)

        self.pages.addWidget(self.timingPage)
        self.shiftPage = QWidget()
        self.shiftPage.setObjectName(u"shiftPage")
        self.shiftLayout = QFormLayout(self.shiftPage)
        self.shiftLayout.setObjectName(u"shiftLayout")
        self.shiftLayout.setContentsMargins(0, 0, 0, 0)
        self.shiftKeyLabel = QLabel(self.shiftPage)
        self.shiftKeyLabel.setObjectName(u"shiftKeyLabel")

        self.shiftLayout.setWidget(0, QFormLayout.ItemRole.LabelRole, self.shiftKeyLabel)

        self.shiftKey = QComboBox(self.shiftPage)
        self.shiftKey.setObjectName(u"shiftKey")
        sizePolicy.setHeightForWidth(self.shiftKey.sizePolicy().hasHeightForWidth())
        self.shiftKey.setSizePolicy(sizePolicy)
        self.shiftKey.setEditable(True)
        self.shiftKey.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.shiftKey.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)

        self.shiftLayout.setWidget(0, QFormLayout.ItemRole.FieldRole, self.shiftKey)

        self.amountLabel = QLabel(self.shiftPage)
        self.amountLabel.setObjectName(u"amountLabel")

        self.shiftLayout.setWidget(1, QFormLayout.ItemRole.LabelRole, self.amountLabel)

        self.amountLayout = QHBoxLayout()
        self.amountLayout.setObjectName(u"amountLayout")
        self.amount = QLineEdit(self.shiftPage)
        self.amount.setObjectName(u"amount")

        self.amountLayout.addWidget(self.amount)

        self.unit = QComboBox(self.shiftPage)
        self.unit.addItem("")
        self.unit.addItem("")
        self.unit.addItem("")
        self.unit.addItem("")
        self.unit.addItem("")
        self.unit.addItem("")
        self.unit.setObjectName(u"unit")

        self.amountLayout.addWidget(self.unit)


        self.shiftLayout.setLayout(1, QFormLayout.ItemRole.FieldRole, self.amountLayout)

        self.outputKeyLabel = QLabel(self.shiftPage)
        self.outputKeyLabel.setObjectName(u"outputKeyLabel")

        self.shiftLayout.setWidget(2, QFormLayout.ItemRole.LabelRole, self.outputKeyLabel)

        self.outputKey = QLineEdit(self.shiftPage)
        self.outputKey.setObjectName(u"outputKey")

        self.shiftLayout.setWidget(2, QFormLayout.ItemRole.FieldRole, self.outputKey)

        self.pages.addWidget(self.shiftPage)

        self.calculatorLayout.addWidget(self.pages)

#if QT_CONFIG(shortcut)
        self.targetLabel.setBuddy(self.target)
        self.locationLabel.setBuddy(self.location)
        self.timeLabel.setBuddy(self.time)
        self.exposureLabel.setBuddy(self.exposure)
        self.airmassLabel.setBuddy(self.airmass)
        self.formulaLabel.setBuddy(self.formula)
        self.shiftKeyLabel.setBuddy(self.shiftKey)
        self.amountLabel.setBuddy(self.amount)
        self.outputKeyLabel.setBuddy(self.outputKey)
#endif // QT_CONFIG(shortcut)

        self.retranslateUi(HeaderCalculator)

        QMetaObject.connectSlotsByName(HeaderCalculator)
    # setupUi

    def retranslateUi(self, HeaderCalculator):
        self.timing.setText(QCoreApplication.translate("HeaderCalculator", u"JD, HJD, BJD, airmass and altitude", None))
        self.shift.setText(QCoreApplication.translate("HeaderCalculator", u"Move a time", None))
        self.targetLabel.setText(QCoreApplication.translate("HeaderCalculator", u"Target", None))
#if QT_CONFIG(tooltip)
        self.target.setToolTip(QCoreApplication.translate("HeaderCalculator", u"A header keyword, a position such as 05:41:00 -02:27:00, or an object name, looked up online", None))
#endif // QT_CONFIG(tooltip)
        self.locationLabel.setText(QCoreApplication.translate("HeaderCalculator", u"Observatory", None))
#if QT_CONFIG(tooltip)
        self.location.setToolTip(QCoreApplication.translate("HeaderCalculator", u"An observatory, a header keyword holding its name, or latitude, east longitude (degrees) and height (metres)", None))
#endif // QT_CONFIG(tooltip)
        self.westLongitude.setText(QCoreApplication.translate("HeaderCalculator", u"SITELONG and LONG-OBS are positive to the west", None))
#if QT_CONFIG(tooltip)
        self.westLongitude.setToolTip(QCoreApplication.translate("HeaderCalculator", u"Only for an observatory read from the header; there is no standard sign (DSS and IRAF-style headers count west)", None))
#endif // QT_CONFIG(tooltip)
        self.timeLabel.setText(QCoreApplication.translate("HeaderCalculator", u"Time", None))
#if QT_CONFIG(tooltip)
        self.time.setToolTip(QCoreApplication.translate("HeaderCalculator", u"The header keyword holding the time; empty for the middle of the exposure", None))
#endif // QT_CONFIG(tooltip)
        self.exposureLabel.setText(QCoreApplication.translate("HeaderCalculator", u"Exposure", None))
#if QT_CONFIG(tooltip)
        self.exposure.setToolTip(QCoreApplication.translate("HeaderCalculator", u"Seconds, or the header keyword holding them", None))
#endif // QT_CONFIG(tooltip)
        self.note.setText("")
        self.airmassLabel.setText(QCoreApplication.translate("HeaderCalculator", u"Airmass", None))
        self.airmass.setItemText(0, QCoreApplication.translate("HeaderCalculator", u"effective, as IRAF", None))
        self.airmass.setItemText(1, QCoreApplication.translate("HeaderCalculator", u"at the beginning", None))
        self.airmass.setItemText(2, QCoreApplication.translate("HeaderCalculator", u"in the middle", None))
        self.airmass.setItemText(3, QCoreApplication.translate("HeaderCalculator", u"at the end", None))

#if QT_CONFIG(tooltip)
        self.airmass.setToolTip(QCoreApplication.translate("HeaderCalculator", u"Which airmass over the exposure; effective weights start, middle and end 1:4:1", None))
#endif // QT_CONFIG(tooltip)
        self.formulaLabel.setText(QCoreApplication.translate("HeaderCalculator", u"Formula", None))
        self.formula.setItemText(0, QCoreApplication.translate("HeaderCalculator", u"IRAF, scale height", None))
        self.formula.setItemText(1, QCoreApplication.translate("HeaderCalculator", u"sec z", None))

#if QT_CONFIG(tooltip)
        self.formula.setToolTip(QCoreApplication.translate("HeaderCalculator", u"How the airmass follows from the altitude", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.scale.setToolTip(QCoreApplication.translate("HeaderCalculator", u"IRAF\u2019s atmospheric scale height", None))
#endif // QT_CONFIG(tooltip)
        self.scale.setText(QCoreApplication.translate("HeaderCalculator", u"750", None))
        self.write.setText(QCoreApplication.translate("HeaderCalculator", u"Write them to the headers: MY-JD, MY-HJD, MY-BJD, MY-ARMSS", None))
#if QT_CONFIG(tooltip)
        self.write.setToolTip(QCoreApplication.translate("HeaderCalculator", u"Otherwise the values are only shown", None))
#endif // QT_CONFIG(tooltip)
        self.irafKeys.setText(QCoreApplication.translate("HeaderCalculator", u"with IRAF\u2019s keywords: JD, HJD, AIRMASS", None))
#if QT_CONFIG(tooltip)
        self.irafKeys.setToolTip(QCoreApplication.translate("HeaderCalculator", u"Replaces the values already there", None))
#endif // QT_CONFIG(tooltip)
        self.shiftKeyLabel.setText(QCoreApplication.translate("HeaderCalculator", u"Time", None))
#if QT_CONFIG(tooltip)
        self.shiftKey.setToolTip(QCoreApplication.translate("HeaderCalculator", u"The header keyword holding the time to move", None))
#endif // QT_CONFIG(tooltip)
        self.amountLabel.setText(QCoreApplication.translate("HeaderCalculator", u"Move by", None))
#if QT_CONFIG(tooltip)
        self.amount.setToolTip(QCoreApplication.translate("HeaderCalculator", u"Negative for an earlier time", None))
#endif // QT_CONFIG(tooltip)
        self.amount.setPlaceholderText(QCoreApplication.translate("HeaderCalculator", u"-30", None))
        self.unit.setItemText(0, QCoreApplication.translate("HeaderCalculator", u"seconds", None))
        self.unit.setItemText(1, QCoreApplication.translate("HeaderCalculator", u"minutes", None))
        self.unit.setItemText(2, QCoreApplication.translate("HeaderCalculator", u"hours", None))
        self.unit.setItemText(3, QCoreApplication.translate("HeaderCalculator", u"days", None))
        self.unit.setItemText(4, QCoreApplication.translate("HeaderCalculator", u"months", None))
        self.unit.setItemText(5, QCoreApplication.translate("HeaderCalculator", u"years", None))

#if QT_CONFIG(tooltip)
        self.unit.setToolTip(QCoreApplication.translate("HeaderCalculator", u"Months and years are calendar steps, whole numbers only", None))
#endif // QT_CONFIG(tooltip)
        self.outputKeyLabel.setText(QCoreApplication.translate("HeaderCalculator", u"Write to", None))
#if QT_CONFIG(tooltip)
        self.outputKey.setToolTip(QCoreApplication.translate("HeaderCalculator", u"The keyword to write; the same as the time\u2019s replaces it", None))
#endif // QT_CONFIG(tooltip)
        self.outputKey.setPlaceholderText(QCoreApplication.translate("HeaderCalculator", u"MY-DATE", None))
        pass
    # retranslateUi

