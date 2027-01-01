# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'light_curve.ui'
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
    QHBoxLayout, QLabel, QLineEdit, QSizePolicy,
    QToolButton, QVBoxLayout, QWidget)

class Ui_LightCurve(object):
    def setupUi(self, LightCurve):
        if not LightCurve.objectName():
            LightCurve.setObjectName(u"LightCurve")
        self.lightCurveLayout = QVBoxLayout(LightCurve)
        self.lightCurveLayout.setObjectName(u"lightCurveLayout")
        self.roles = QWidget(LightCurve)
        self.roles.setObjectName(u"roles")
        self.rolesLayout = QHBoxLayout(self.roles)
        self.rolesLayout.setObjectName(u"rolesLayout")
        self.rolesLayout.setContentsMargins(0, 0, 0, 0)
        self.starLabel = QLabel(self.roles)
        self.starLabel.setObjectName(u"starLabel")

        self.rolesLayout.addWidget(self.starLabel)

        self.star = QLineEdit(self.roles)
        self.star.setObjectName(u"star")
        self.star.setMaximumSize(QSize(56, 16777215))

        self.rolesLayout.addWidget(self.star)

        self.comparisonLabel = QLabel(self.roles)
        self.comparisonLabel.setObjectName(u"comparisonLabel")

        self.rolesLayout.addWidget(self.comparisonLabel)

        self.comparison = QLineEdit(self.roles)
        self.comparison.setObjectName(u"comparison")

        self.rolesLayout.addWidget(self.comparison)

        self.checkLabel = QLabel(self.roles)
        self.checkLabel.setObjectName(u"checkLabel")

        self.rolesLayout.addWidget(self.checkLabel)

        self.check = QLineEdit(self.roles)
        self.check.setObjectName(u"check")
        self.check.setMaximumSize(QSize(56, 16777215))

        self.rolesLayout.addWidget(self.check)


        self.lightCurveLayout.addWidget(self.roles)

        self.timesTab = QToolButton(LightCurve)
        self.timesTab.setObjectName(u"timesTab")
        self.timesTab.setCheckable(True)
        self.timesTab.setAutoExclusive(True)

        self.lightCurveLayout.addWidget(self.timesTab)

        self.timesPage = QWidget(LightCurve)
        self.timesPage.setObjectName(u"timesPage")
        self.timesLayout = QFormLayout(self.timesPage)
        self.timesLayout.setObjectName(u"timesLayout")
        self.timesLayout.setContentsMargins(0, 0, 0, 0)
        self.locationLabel = QLabel(self.timesPage)
        self.locationLabel.setObjectName(u"locationLabel")

        self.timesLayout.setWidget(0, QFormLayout.ItemRole.LabelRole, self.locationLabel)

        self.location = QComboBox(self.timesPage)
        self.location.setObjectName(u"location")
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.location.sizePolicy().hasHeightForWidth())
        self.location.setSizePolicy(sizePolicy)
        self.location.setEditable(True)
        self.location.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.location.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)

        self.timesLayout.setWidget(0, QFormLayout.ItemRole.FieldRole, self.location)

        self.westLongitude = QCheckBox(self.timesPage)
        self.westLongitude.setObjectName(u"westLongitude")

        self.timesLayout.setWidget(1, QFormLayout.ItemRole.FieldRole, self.westLongitude)

        self.targetLabel = QLabel(self.timesPage)
        self.targetLabel.setObjectName(u"targetLabel")

        self.timesLayout.setWidget(2, QFormLayout.ItemRole.LabelRole, self.targetLabel)

        self.target = QComboBox(self.timesPage)
        self.target.setObjectName(u"target")
        sizePolicy.setHeightForWidth(self.target.sizePolicy().hasHeightForWidth())
        self.target.setSizePolicy(sizePolicy)
        self.target.setEditable(True)
        self.target.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.target.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)

        self.timesLayout.setWidget(2, QFormLayout.ItemRole.FieldRole, self.target)


        self.lightCurveLayout.addWidget(self.timesPage)

#if QT_CONFIG(shortcut)
        self.starLabel.setBuddy(self.star)
        self.comparisonLabel.setBuddy(self.comparison)
        self.checkLabel.setBuddy(self.check)
        self.locationLabel.setBuddy(self.location)
        self.targetLabel.setBuddy(self.target)
#endif // QT_CONFIG(shortcut)

        self.retranslateUi(LightCurve)

        QMetaObject.connectSlotsByName(LightCurve)
    # setupUi

    def retranslateUi(self, LightCurve):
        self.starLabel.setText(QCoreApplication.translate("LightCurve", u"Star", None))
#if QT_CONFIG(tooltip)
        self.star.setToolTip(QCoreApplication.translate("LightCurve", u"Which star is measured: its number in the list", None))
#endif // QT_CONFIG(tooltip)
        self.star.setPlaceholderText(QCoreApplication.translate("LightCurve", u"1", None))
        self.comparisonLabel.setText(QCoreApplication.translate("LightCurve", u"Comparison stars", None))
#if QT_CONFIG(tooltip)
        self.comparison.setToolTip(QCoreApplication.translate("LightCurve", u"The stars it is compared with: their numbers in the list, such as 2 3 5. Their light is added", None))
#endif // QT_CONFIG(tooltip)
        self.comparison.setPlaceholderText(QCoreApplication.translate("LightCurve", u"all others", None))
        self.checkLabel.setText(QCoreApplication.translate("LightCurve", u"Check star", None))
#if QT_CONFIG(tooltip)
        self.check.setToolTip(QCoreApplication.translate("LightCurve", u"The number of a star that is compared in the same way. If it is not constant, one of the comparison stars is not", None))
#endif // QT_CONFIG(tooltip)
        self.check.setPlaceholderText(QCoreApplication.translate("LightCurve", u"none", None))
        self.timesTab.setText(QCoreApplication.translate("LightCurve", u"Times", None))
#if QT_CONFIG(tooltip)
        self.timesTab.setToolTip(QCoreApplication.translate("LightCurve", u"Where the images were taken, for BJD and airmass", None))
#endif // QT_CONFIG(tooltip)
        self.locationLabel.setText(QCoreApplication.translate("LightCurve", u"Observatory", None))
#if QT_CONFIG(tooltip)
        self.location.setToolTip(QCoreApplication.translate("LightCurve", u"An observatory, a header keyword holding its name, or latitude, east longitude (degrees) and height (metres)", None))
#endif // QT_CONFIG(tooltip)
        self.westLongitude.setText(QCoreApplication.translate("LightCurve", u"SITELONG and LONG-OBS are positive to the west", None))
#if QT_CONFIG(tooltip)
        self.westLongitude.setToolTip(QCoreApplication.translate("LightCurve", u"Only for an observatory read from the header; there is no standard sign (DSS and IRAF-style headers count west)", None))
#endif // QT_CONFIG(tooltip)
        self.targetLabel.setText(QCoreApplication.translate("LightCurve", u"Target", None))
#if QT_CONFIG(tooltip)
        self.target.setToolTip(QCoreApplication.translate("LightCurve", u"Only needed when neither the WCS nor the header says where the star is: a position such as 05:41:00 -02:27:00, a header keyword, or an object name, looked up online", None))
#endif // QT_CONFIG(tooltip)
        pass
    # retranslateUi

