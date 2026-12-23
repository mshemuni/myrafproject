# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'detection.ui'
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
    QSpinBox, QStackedWidget, QVBoxLayout, QWidget)

class Ui_Detection(object):
    def setupUi(self, Detection):
        if not Detection.objectName():
            Detection.setObjectName(u"Detection")
        self.detectionLayout = QVBoxLayout(Detection)
        self.detectionLayout.setObjectName(u"detectionLayout")
        self.detectionLayout.setContentsMargins(0, 0, 0, 0)
        self.findLayout = QFormLayout()
        self.findLayout.setObjectName(u"findLayout")
        self.findLayout.setContentsMargins(0, 0, 0, 0)
        self.findLabel = QLabel(Detection)
        self.findLabel.setObjectName(u"findLabel")

        self.findLayout.setWidget(0, QFormLayout.ItemRole.LabelRole, self.findLabel)

        self.find = QComboBox(Detection)
        self.find.addItem("")
        self.find.addItem("")
        self.find.addItem("")
        self.find.setObjectName(u"find")
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.find.sizePolicy().hasHeightForWidth())
        self.find.setSizePolicy(sizePolicy)

        self.findLayout.setWidget(0, QFormLayout.ItemRole.FieldRole, self.find)

        self.meshLabel = QLabel(Detection)
        self.meshLabel.setObjectName(u"meshLabel")

        self.findLayout.setWidget(1, QFormLayout.ItemRole.LabelRole, self.meshLabel)

        self.meshRow = QHBoxLayout()
        self.meshRow.setObjectName(u"meshRow")
        self.boxSize = QSpinBox(Detection)
        self.boxSize.setObjectName(u"boxSize")
        sizePolicy.setHeightForWidth(self.boxSize.sizePolicy().hasHeightForWidth())
        self.boxSize.setSizePolicy(sizePolicy)
        self.boxSize.setKeyboardTracking(False)
        self.boxSize.setMinimum(4)
        self.boxSize.setMaximum(99999)
        self.boxSize.setValue(64)

        self.meshRow.addWidget(self.boxSize)

        self.filterSize = QSpinBox(Detection)
        self.filterSize.setObjectName(u"filterSize")
        sizePolicy.setHeightForWidth(self.filterSize.sizePolicy().hasHeightForWidth())
        self.filterSize.setSizePolicy(sizePolicy)
        self.filterSize.setKeyboardTracking(False)
        self.filterSize.setMinimum(1)
        self.filterSize.setMaximum(99)
        self.filterSize.setSingleStep(2)
        self.filterSize.setValue(3)

        self.meshRow.addWidget(self.filterSize)


        self.findLayout.setLayout(1, QFormLayout.ItemRole.FieldRole, self.meshRow)


        self.detectionLayout.addLayout(self.findLayout)

        self.pages = QStackedWidget(Detection)
        self.pages.setObjectName(u"pages")
        self.extractPage = QWidget()
        self.extractPage.setObjectName(u"extractPage")
        self.extractLayout = QFormLayout(self.extractPage)
        self.extractLayout.setObjectName(u"extractLayout")
        self.extractLayout.setContentsMargins(0, 0, 0, 0)
        self.extractThresholdLabel = QLabel(self.extractPage)
        self.extractThresholdLabel.setObjectName(u"extractThresholdLabel")

        self.extractLayout.setWidget(0, QFormLayout.ItemRole.LabelRole, self.extractThresholdLabel)

        self.extractThreshold = QLineEdit(self.extractPage)
        self.extractThreshold.setObjectName(u"extractThreshold")

        self.extractLayout.setWidget(0, QFormLayout.ItemRole.FieldRole, self.extractThreshold)

        self.areaLabel = QLabel(self.extractPage)
        self.areaLabel.setObjectName(u"areaLabel")

        self.extractLayout.setWidget(1, QFormLayout.ItemRole.LabelRole, self.areaLabel)

        self.area = QSpinBox(self.extractPage)
        self.area.setObjectName(u"area")
        sizePolicy.setHeightForWidth(self.area.sizePolicy().hasHeightForWidth())
        self.area.setSizePolicy(sizePolicy)
        self.area.setKeyboardTracking(False)
        self.area.setMinimum(1)
        self.area.setMaximum(99999)
        self.area.setValue(5)

        self.extractLayout.setWidget(1, QFormLayout.ItemRole.FieldRole, self.area)

        self.deblend = QCheckBox(self.extractPage)
        self.deblend.setObjectName(u"deblend")

        self.extractLayout.setWidget(2, QFormLayout.ItemRole.FieldRole, self.deblend)

        self.levelsLabel = QLabel(self.extractPage)
        self.levelsLabel.setObjectName(u"levelsLabel")

        self.extractLayout.setWidget(3, QFormLayout.ItemRole.LabelRole, self.levelsLabel)

        self.levels = QSpinBox(self.extractPage)
        self.levels.setObjectName(u"levels")
        sizePolicy.setHeightForWidth(self.levels.sizePolicy().hasHeightForWidth())
        self.levels.setSizePolicy(sizePolicy)
        self.levels.setKeyboardTracking(False)
        self.levels.setMinimum(1)
        self.levels.setMaximum(999)
        self.levels.setValue(32)

        self.extractLayout.setWidget(3, QFormLayout.ItemRole.FieldRole, self.levels)

        self.contrastLabel = QLabel(self.extractPage)
        self.contrastLabel.setObjectName(u"contrastLabel")

        self.extractLayout.setWidget(4, QFormLayout.ItemRole.LabelRole, self.contrastLabel)

        self.contrast = QLineEdit(self.extractPage)
        self.contrast.setObjectName(u"contrast")

        self.extractLayout.setWidget(4, QFormLayout.ItemRole.FieldRole, self.contrast)

        self.pages.addWidget(self.extractPage)
        self.daofindPage = QWidget()
        self.daofindPage.setObjectName(u"daofindPage")
        self.daofindLayout = QFormLayout(self.daofindPage)
        self.daofindLayout.setObjectName(u"daofindLayout")
        self.daofindLayout.setContentsMargins(0, 0, 0, 0)
        self.fwhmLabel = QLabel(self.daofindPage)
        self.fwhmLabel.setObjectName(u"fwhmLabel")

        self.daofindLayout.setWidget(0, QFormLayout.ItemRole.LabelRole, self.fwhmLabel)

        self.fwhm = QLineEdit(self.daofindPage)
        self.fwhm.setObjectName(u"fwhm")

        self.daofindLayout.setWidget(0, QFormLayout.ItemRole.FieldRole, self.fwhm)

        self.daofindThresholdLabel = QLabel(self.daofindPage)
        self.daofindThresholdLabel.setObjectName(u"daofindThresholdLabel")

        self.daofindLayout.setWidget(1, QFormLayout.ItemRole.LabelRole, self.daofindThresholdLabel)

        self.daofindThreshold = QLineEdit(self.daofindPage)
        self.daofindThreshold.setObjectName(u"daofindThreshold")

        self.daofindLayout.setWidget(1, QFormLayout.ItemRole.FieldRole, self.daofindThreshold)

        self.noiseLabel = QLabel(self.daofindPage)
        self.noiseLabel.setObjectName(u"noiseLabel")

        self.daofindLayout.setWidget(2, QFormLayout.ItemRole.LabelRole, self.noiseLabel)

        self.noise = QLineEdit(self.daofindPage)
        self.noise.setObjectName(u"noise")

        self.daofindLayout.setWidget(2, QFormLayout.ItemRole.FieldRole, self.noise)

        self.ratioLabel = QLabel(self.daofindPage)
        self.ratioLabel.setObjectName(u"ratioLabel")

        self.daofindLayout.setWidget(3, QFormLayout.ItemRole.LabelRole, self.ratioLabel)

        self.ratioLayout = QHBoxLayout()
        self.ratioLayout.setObjectName(u"ratioLayout")
        self.ratio = QLineEdit(self.daofindPage)
        self.ratio.setObjectName(u"ratio")

        self.ratioLayout.addWidget(self.ratio)

        self.theta = QLineEdit(self.daofindPage)
        self.theta.setObjectName(u"theta")

        self.ratioLayout.addWidget(self.theta)


        self.daofindLayout.setLayout(3, QFormLayout.ItemRole.FieldRole, self.ratioLayout)

        self.radiusLabel = QLabel(self.daofindPage)
        self.radiusLabel.setObjectName(u"radiusLabel")

        self.daofindLayout.setWidget(4, QFormLayout.ItemRole.LabelRole, self.radiusLabel)

        self.radius = QLineEdit(self.daofindPage)
        self.radius.setObjectName(u"radius")

        self.daofindLayout.setWidget(4, QFormLayout.ItemRole.FieldRole, self.radius)

        self.sharpnessLabel = QLabel(self.daofindPage)
        self.sharpnessLabel.setObjectName(u"sharpnessLabel")

        self.daofindLayout.setWidget(5, QFormLayout.ItemRole.LabelRole, self.sharpnessLabel)

        self.sharpnessLayout = QHBoxLayout()
        self.sharpnessLayout.setObjectName(u"sharpnessLayout")
        self.sharpnessLow = QLineEdit(self.daofindPage)
        self.sharpnessLow.setObjectName(u"sharpnessLow")

        self.sharpnessLayout.addWidget(self.sharpnessLow)

        self.sharpnessHigh = QLineEdit(self.daofindPage)
        self.sharpnessHigh.setObjectName(u"sharpnessHigh")

        self.sharpnessLayout.addWidget(self.sharpnessHigh)


        self.daofindLayout.setLayout(5, QFormLayout.ItemRole.FieldRole, self.sharpnessLayout)

        self.roundnessLabel = QLabel(self.daofindPage)
        self.roundnessLabel.setObjectName(u"roundnessLabel")

        self.daofindLayout.setWidget(6, QFormLayout.ItemRole.LabelRole, self.roundnessLabel)

        self.roundnessLayout = QHBoxLayout()
        self.roundnessLayout.setObjectName(u"roundnessLayout")
        self.roundnessLow = QLineEdit(self.daofindPage)
        self.roundnessLow.setObjectName(u"roundnessLow")

        self.roundnessLayout.addWidget(self.roundnessLow)

        self.roundnessHigh = QLineEdit(self.daofindPage)
        self.roundnessHigh.setObjectName(u"roundnessHigh")

        self.roundnessLayout.addWidget(self.roundnessHigh)


        self.daofindLayout.setLayout(6, QFormLayout.ItemRole.FieldRole, self.roundnessLayout)

        self.excludeBorder = QCheckBox(self.daofindPage)
        self.excludeBorder.setObjectName(u"excludeBorder")

        self.daofindLayout.setWidget(7, QFormLayout.ItemRole.FieldRole, self.excludeBorder)

        self.pages.addWidget(self.daofindPage)
        self.backgroundPage = QWidget()
        self.backgroundPage.setObjectName(u"backgroundPage")
        self.backgroundLayout = QFormLayout(self.backgroundPage)
        self.backgroundLayout.setObjectName(u"backgroundLayout")
        self.backgroundLayout.setContentsMargins(0, 0, 0, 0)
        self.mapLabel = QLabel(self.backgroundPage)
        self.mapLabel.setObjectName(u"mapLabel")

        self.backgroundLayout.setWidget(0, QFormLayout.ItemRole.LabelRole, self.mapLabel)

        self.map = QComboBox(self.backgroundPage)
        self.map.addItem("")
        self.map.addItem("")
        self.map.setObjectName(u"map")
        sizePolicy.setHeightForWidth(self.map.sizePolicy().hasHeightForWidth())
        self.map.setSizePolicy(sizePolicy)

        self.backgroundLayout.setWidget(0, QFormLayout.ItemRole.FieldRole, self.map)

        self.pages.addWidget(self.backgroundPage)

        self.detectionLayout.addWidget(self.pages)

#if QT_CONFIG(shortcut)
        self.findLabel.setBuddy(self.find)
        self.meshLabel.setBuddy(self.boxSize)
        self.extractThresholdLabel.setBuddy(self.extractThreshold)
        self.areaLabel.setBuddy(self.area)
        self.levelsLabel.setBuddy(self.levels)
        self.contrastLabel.setBuddy(self.contrast)
        self.fwhmLabel.setBuddy(self.fwhm)
        self.daofindThresholdLabel.setBuddy(self.daofindThreshold)
        self.noiseLabel.setBuddy(self.noise)
        self.ratioLabel.setBuddy(self.ratio)
        self.radiusLabel.setBuddy(self.radius)
        self.sharpnessLabel.setBuddy(self.sharpnessLow)
        self.roundnessLabel.setBuddy(self.roundnessLow)
        self.mapLabel.setBuddy(self.map)
#endif // QT_CONFIG(shortcut)

        self.retranslateUi(Detection)

        self.pages.setCurrentIndex(0)


        QMetaObject.connectSlotsByName(Detection)
    # setupUi

    def retranslateUi(self, Detection):
        self.findLabel.setText(QCoreApplication.translate("Detection", u"Find", None))
        self.find.setItemText(0, QCoreApplication.translate("Detection", u"sources (extract)", None))
        self.find.setItemText(1, QCoreApplication.translate("Detection", u"stars (daofind)", None))
        self.find.setItemText(2, QCoreApplication.translate("Detection", u"sky background", None))

#if QT_CONFIG(tooltip)
        self.find.setToolTip(QCoreApplication.translate("Detection", u"extract is SExtractor's way, for anything brighter than the sky; daofind is IRAF's, for stars", None))
#endif // QT_CONFIG(tooltip)
        self.meshLabel.setText(QCoreApplication.translate("Detection", u"Mesh, filter", None))
#if QT_CONFIG(tooltip)
        self.boxSize.setToolTip(QCoreApplication.translate("Detection", u"The sky background is measured in boxes of this many pixels", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.filterSize.setToolTip(QCoreApplication.translate("Detection", u"and smoothed over this many boxes, an odd number", None))
#endif // QT_CONFIG(tooltip)
        self.extractThresholdLabel.setText(QCoreApplication.translate("Detection", u"Threshold", None))
#if QT_CONFIG(tooltip)
        self.extractThreshold.setToolTip(QCoreApplication.translate("Detection", u"How far above the sky a source is, in background RMS", None))
#endif // QT_CONFIG(tooltip)
        self.areaLabel.setText(QCoreApplication.translate("Detection", u"Smallest area", None))
#if QT_CONFIG(tooltip)
        self.area.setToolTip(QCoreApplication.translate("Detection", u"The fewest connected pixels of a source", None))
#endif // QT_CONFIG(tooltip)
        self.deblend.setText(QCoreApplication.translate("Detection", u"Separate overlapping sources", None))
#if QT_CONFIG(tooltip)
        self.deblend.setToolTip(QCoreApplication.translate("Detection", u"Split a source with several peaks (deblend)", None))
#endif // QT_CONFIG(tooltip)
        self.levelsLabel.setText(QCoreApplication.translate("Detection", u"Levels", None))
#if QT_CONFIG(tooltip)
        self.levels.setToolTip(QCoreApplication.translate("Detection", u"How many brightness levels are looked at to separate sources", None))
#endif // QT_CONFIG(tooltip)
        self.contrastLabel.setText(QCoreApplication.translate("Detection", u"Contrast", None))
#if QT_CONFIG(tooltip)
        self.contrast.setToolTip(QCoreApplication.translate("Detection", u"The least part of the light a peak must have to be a source of its own, 0 to 1", None))
#endif // QT_CONFIG(tooltip)
        self.fwhmLabel.setText(QCoreApplication.translate("Detection", u"FWHM", None))
#if QT_CONFIG(tooltip)
        self.fwhm.setToolTip(QCoreApplication.translate("Detection", u"The stars' full width at half maximum, in pixels", None))
#endif // QT_CONFIG(tooltip)
        self.daofindThresholdLabel.setText(QCoreApplication.translate("Detection", u"Threshold", None))
#if QT_CONFIG(tooltip)
        self.daofindThreshold.setToolTip(QCoreApplication.translate("Detection", u"How far above the sky a star is, in units of the noise", None))
#endif // QT_CONFIG(tooltip)
        self.noiseLabel.setText(QCoreApplication.translate("Detection", u"Noise", None))
#if QT_CONFIG(tooltip)
        self.noise.setToolTip(QCoreApplication.translate("Detection", u"The noise of the sky, in the image's units (IRAF's sigma)", None))
#endif // QT_CONFIG(tooltip)
        self.noise.setPlaceholderText(QCoreApplication.translate("Detection", u"measured on each image", None))
        self.ratioLabel.setText(QCoreApplication.translate("Detection", u"Ratio, angle", None))
#if QT_CONFIG(tooltip)
        self.ratio.setToolTip(QCoreApplication.translate("Detection", u"The stars' minor over major axis, 1 for round ones", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.theta.setToolTip(QCoreApplication.translate("Detection", u"The angle of the major axis, in degrees", None))
#endif // QT_CONFIG(tooltip)
        self.radiusLabel.setText(QCoreApplication.translate("Detection", u"Kernel radius", None))
#if QT_CONFIG(tooltip)
        self.radius.setToolTip(QCoreApplication.translate("Detection", u"Where the star's model is cut off, in its sigma (sigma_radius)", None))
#endif // QT_CONFIG(tooltip)
        self.sharpnessLabel.setText(QCoreApplication.translate("Detection", u"Sharpness", None))
#if QT_CONFIG(tooltip)
        self.sharpnessLow.setToolTip(QCoreApplication.translate("Detection", u"The lowest sharpness accepted", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.sharpnessHigh.setToolTip(QCoreApplication.translate("Detection", u"The highest sharpness accepted", None))
#endif // QT_CONFIG(tooltip)
        self.roundnessLabel.setText(QCoreApplication.translate("Detection", u"Roundness", None))
#if QT_CONFIG(tooltip)
        self.roundnessLow.setToolTip(QCoreApplication.translate("Detection", u"The lowest roundness accepted", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.roundnessHigh.setToolTip(QCoreApplication.translate("Detection", u"The highest roundness accepted", None))
#endif // QT_CONFIG(tooltip)
        self.excludeBorder.setText(QCoreApplication.translate("Detection", u"Leave out stars at the edge", None))
#if QT_CONFIG(tooltip)
        self.excludeBorder.setToolTip(QCoreApplication.translate("Detection", u"Stars whose model does not fit on the image", None))
#endif // QT_CONFIG(tooltip)
        self.mapLabel.setText(QCoreApplication.translate("Detection", u"Map", None))
        self.map.setItemText(0, QCoreApplication.translate("Detection", u"background", None))
        self.map.setItemText(1, QCoreApplication.translate("Detection", u"RMS", None))

#if QT_CONFIG(tooltip)
        self.map.setToolTip(QCoreApplication.translate("Detection", u"What is saved, when a folder is given", None))
#endif // QT_CONFIG(tooltip)
        pass
    # retranslateUi

