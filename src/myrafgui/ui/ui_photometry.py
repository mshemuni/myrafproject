# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'photometry.ui'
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
    QSpacerItem, QStackedWidget, QToolButton, QVBoxLayout,
    QWidget)

class Ui_Photometry(object):
    def setupUi(self, Photometry):
        if not Photometry.objectName():
            Photometry.setObjectName(u"Photometry")
        self.photometryLayout = QVBoxLayout(Photometry)
        self.photometryLayout.setObjectName(u"photometryLayout")
        self.photometryLayout.setContentsMargins(0, 0, 0, 0)
        self.tabsLayout = QHBoxLayout()
        self.tabsLayout.setObjectName(u"tabsLayout")
        self.starsTab = QToolButton(Photometry)
        self.starsTab.setObjectName(u"starsTab")
        self.starsTab.setCheckable(True)
        self.starsTab.setAutoExclusive(True)
        self.starsTab.setChecked(True)

        self.tabsLayout.addWidget(self.starsTab)

        self.optionsTab = QToolButton(Photometry)
        self.optionsTab.setObjectName(u"optionsTab")
        self.optionsTab.setCheckable(True)
        self.optionsTab.setAutoExclusive(True)

        self.tabsLayout.addWidget(self.optionsTab)

        self.headersTab = QToolButton(Photometry)
        self.headersTab.setObjectName(u"headersTab")
        self.headersTab.setCheckable(True)
        self.headersTab.setAutoExclusive(True)

        self.tabsLayout.addWidget(self.headersTab)

        self.tabsSpacer = QSpacerItem(10, 10, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.tabsLayout.addItem(self.tabsSpacer)


        self.photometryLayout.addLayout(self.tabsLayout)

        self.pages = QStackedWidget(Photometry)
        self.pages.setObjectName(u"pages")
        self.starsPage = QWidget()
        self.starsPage.setObjectName(u"starsPage")
        self.starsLayout = QVBoxLayout(self.starsPage)
        self.starsLayout.setObjectName(u"starsLayout")
        self.starsLayout.setContentsMargins(0, 0, 0, 0)
        self.track = QCheckBox(self.starsPage)
        self.track.setObjectName(u"track")

        self.starsLayout.addWidget(self.track)

        self.trackLayout = QFormLayout()
        self.trackLayout.setObjectName(u"trackLayout")
        self.trackLayout.setContentsMargins(0, 0, 0, 0)
        self.referenceLabel = QLabel(self.starsPage)
        self.referenceLabel.setObjectName(u"referenceLabel")

        self.trackLayout.setWidget(0, QFormLayout.ItemRole.LabelRole, self.referenceLabel)

        self.referenceLayout = QVBoxLayout()
        self.referenceLayout.setObjectName(u"referenceLayout")

        self.trackLayout.setLayout(0, QFormLayout.ItemRole.FieldRole, self.referenceLayout)


        self.starsLayout.addLayout(self.trackLayout)

        self.note = QLabel(self.starsPage)
        self.note.setObjectName(u"note")

        self.starsLayout.addWidget(self.note)

        self.positionsLayout = QVBoxLayout()
        self.positionsLayout.setObjectName(u"positionsLayout")

        self.starsLayout.addLayout(self.positionsLayout)

        self.pages.addWidget(self.starsPage)
        self.optionsPage = QWidget()
        self.optionsPage.setObjectName(u"optionsPage")
        self.optionsLayout = QFormLayout(self.optionsPage)
        self.optionsLayout.setObjectName(u"optionsLayout")
        self.optionsLayout.setContentsMargins(0, 0, 0, 0)
        self.aperturesLabel = QLabel(self.optionsPage)
        self.aperturesLabel.setObjectName(u"aperturesLabel")

        self.optionsLayout.setWidget(0, QFormLayout.ItemRole.LabelRole, self.aperturesLabel)

        self.apertures = QLineEdit(self.optionsPage)
        self.apertures.setObjectName(u"apertures")

        self.optionsLayout.setWidget(0, QFormLayout.ItemRole.FieldRole, self.apertures)

        self.annulusLabel = QLabel(self.optionsPage)
        self.annulusLabel.setObjectName(u"annulusLabel")

        self.optionsLayout.setWidget(1, QFormLayout.ItemRole.LabelRole, self.annulusLabel)

        self.annulusLayout = QHBoxLayout()
        self.annulusLayout.setObjectName(u"annulusLayout")
        self.annulus = QLineEdit(self.optionsPage)
        self.annulus.setObjectName(u"annulus")

        self.annulusLayout.addWidget(self.annulus)

        self.dannulus = QLineEdit(self.optionsPage)
        self.dannulus.setObjectName(u"dannulus")

        self.annulusLayout.addWidget(self.dannulus)


        self.optionsLayout.setLayout(1, QFormLayout.ItemRole.FieldRole, self.annulusLayout)

        self.salgorithmLabel = QLabel(self.optionsPage)
        self.salgorithmLabel.setObjectName(u"salgorithmLabel")

        self.optionsLayout.setWidget(2, QFormLayout.ItemRole.LabelRole, self.salgorithmLabel)

        self.salgorithm = QComboBox(self.optionsPage)
        self.salgorithm.addItem("")
        self.salgorithm.addItem("")
        self.salgorithm.addItem("")
        self.salgorithm.addItem("")
        self.salgorithm.setObjectName(u"salgorithm")
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.salgorithm.sizePolicy().hasHeightForWidth())
        self.salgorithm.setSizePolicy(sizePolicy)

        self.optionsLayout.setWidget(2, QFormLayout.ItemRole.FieldRole, self.salgorithm)

        self.calgorithmLabel = QLabel(self.optionsPage)
        self.calgorithmLabel.setObjectName(u"calgorithmLabel")

        self.optionsLayout.setWidget(3, QFormLayout.ItemRole.LabelRole, self.calgorithmLabel)

        self.centringLayout = QHBoxLayout()
        self.centringLayout.setObjectName(u"centringLayout")
        self.calgorithm = QComboBox(self.optionsPage)
        self.calgorithm.addItem("")
        self.calgorithm.addItem("")
        self.calgorithm.addItem("")
        self.calgorithm.setObjectName(u"calgorithm")
        sizePolicy.setHeightForWidth(self.calgorithm.sizePolicy().hasHeightForWidth())
        self.calgorithm.setSizePolicy(sizePolicy)

        self.centringLayout.addWidget(self.calgorithm)

        self.cbox = QLineEdit(self.optionsPage)
        self.cbox.setObjectName(u"cbox")

        self.centringLayout.addWidget(self.cbox)


        self.optionsLayout.setLayout(3, QFormLayout.ItemRole.FieldRole, self.centringLayout)

        self.zmagLabel = QLabel(self.optionsPage)
        self.zmagLabel.setObjectName(u"zmagLabel")

        self.optionsLayout.setWidget(4, QFormLayout.ItemRole.LabelRole, self.zmagLabel)

        self.zmag = QLineEdit(self.optionsPage)
        self.zmag.setObjectName(u"zmag")

        self.optionsLayout.setWidget(4, QFormLayout.ItemRole.FieldRole, self.zmag)

        self.itimeLabel = QLabel(self.optionsPage)
        self.itimeLabel.setObjectName(u"itimeLabel")

        self.optionsLayout.setWidget(5, QFormLayout.ItemRole.LabelRole, self.itimeLabel)

        self.itime = QComboBox(self.optionsPage)
        self.itime.setObjectName(u"itime")
        sizePolicy.setHeightForWidth(self.itime.sizePolicy().hasHeightForWidth())
        self.itime.setSizePolicy(sizePolicy)
        self.itime.setEditable(True)

        self.optionsLayout.setWidget(5, QFormLayout.ItemRole.FieldRole, self.itime)

        self.epaduLabel = QLabel(self.optionsPage)
        self.epaduLabel.setObjectName(u"epaduLabel")

        self.optionsLayout.setWidget(6, QFormLayout.ItemRole.LabelRole, self.epaduLabel)

        self.epadu = QComboBox(self.optionsPage)
        self.epadu.setObjectName(u"epadu")
        sizePolicy.setHeightForWidth(self.epadu.sizePolicy().hasHeightForWidth())
        self.epadu.setSizePolicy(sizePolicy)
        self.epadu.setEditable(True)

        self.optionsLayout.setWidget(6, QFormLayout.ItemRole.FieldRole, self.epadu)

        self.readnoiseLabel = QLabel(self.optionsPage)
        self.readnoiseLabel.setObjectName(u"readnoiseLabel")

        self.optionsLayout.setWidget(7, QFormLayout.ItemRole.LabelRole, self.readnoiseLabel)

        self.readnoise = QLineEdit(self.optionsPage)
        self.readnoise.setObjectName(u"readnoise")

        self.optionsLayout.setWidget(7, QFormLayout.ItemRole.FieldRole, self.readnoise)

        self.fwhmGauss = QCheckBox(self.optionsPage)
        self.fwhmGauss.setObjectName(u"fwhmGauss")

        self.optionsLayout.setWidget(8, QFormLayout.ItemRole.FieldRole, self.fwhmGauss)

        self.wide = QCheckBox(self.optionsPage)
        self.wide.setObjectName(u"wide")

        self.optionsLayout.setWidget(9, QFormLayout.ItemRole.FieldRole, self.wide)

        self.pages.addWidget(self.optionsPage)
        self.headersPage = QWidget()
        self.headersPage.setObjectName(u"headersPage")
        self.headersLayout = QVBoxLayout(self.headersPage)
        self.headersLayout.setObjectName(u"headersLayout")
        self.headersLayout.setContentsMargins(0, 0, 0, 0)
        self.pages.addWidget(self.headersPage)

        self.photometryLayout.addWidget(self.pages)

#if QT_CONFIG(shortcut)
        self.aperturesLabel.setBuddy(self.apertures)
        self.annulusLabel.setBuddy(self.annulus)
        self.salgorithmLabel.setBuddy(self.salgorithm)
        self.calgorithmLabel.setBuddy(self.calgorithm)
        self.zmagLabel.setBuddy(self.zmag)
        self.itimeLabel.setBuddy(self.itime)
        self.epaduLabel.setBuddy(self.epadu)
        self.readnoiseLabel.setBuddy(self.readnoise)
#endif // QT_CONFIG(shortcut)

        self.retranslateUi(Photometry)

        self.pages.setCurrentIndex(0)


        QMetaObject.connectSlotsByName(Photometry)
    # setupUi

    def retranslateUi(self, Photometry):
        self.starsTab.setText(QCoreApplication.translate("Photometry", u"Stars", None))
#if QT_CONFIG(tooltip)
        self.starsTab.setToolTip(QCoreApplication.translate("Photometry", u"The stars to measure", None))
#endif // QT_CONFIG(tooltip)
        self.optionsTab.setText(QCoreApplication.translate("Photometry", u"Measurement", None))
#if QT_CONFIG(tooltip)
        self.optionsTab.setToolTip(QCoreApplication.translate("Photometry", u"Apertures, sky, centring and magnitudes", None))
#endif // QT_CONFIG(tooltip)
        self.headersTab.setText(QCoreApplication.translate("Photometry", u"Header columns", None))
#if QT_CONFIG(tooltip)
        self.headersTab.setToolTip(QCoreApplication.translate("Photometry", u"Header keywords to add to the table", None))
#endif // QT_CONFIG(tooltip)
        self.track.setText(QCoreApplication.translate("Photometry", u"Track the stars through the images", None))
#if QT_CONFIG(tooltip)
        self.track.setToolTip(QCoreApplication.translate("Photometry", u"The positions are given on one image, the reference; every other image is matched to it, so the images need not be aligned. Without positions, the reference's own stars are measured", None))
#endif // QT_CONFIG(tooltip)
        self.referenceLabel.setText(QCoreApplication.translate("Photometry", u"Reference", None))
        self.note.setText("")
        self.aperturesLabel.setText(QCoreApplication.translate("Photometry", u"Apertures", None))
#if QT_CONFIG(tooltip)
        self.apertures.setToolTip(QCoreApplication.translate("Photometry", u"Radii of the apertures, in pixels: one or more, such as 3 5 8", None))
#endif // QT_CONFIG(tooltip)
        self.annulusLabel.setText(QCoreApplication.translate("Photometry", u"Sky ring", None))
#if QT_CONFIG(tooltip)
        self.annulus.setToolTip(QCoreApplication.translate("Photometry", u"Inner radius of the ring the sky is measured in, in pixels (IRAF's annulus)", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.dannulus.setToolTip(QCoreApplication.translate("Photometry", u"Width of the ring, in pixels (IRAF's dannulus)", None))
#endif // QT_CONFIG(tooltip)
        self.salgorithmLabel.setText(QCoreApplication.translate("Photometry", u"Sky level", None))
        self.salgorithm.setItemText(0, QCoreApplication.translate("Photometry", u"mode", None))
        self.salgorithm.setItemText(1, QCoreApplication.translate("Photometry", u"median", None))
        self.salgorithm.setItemText(2, QCoreApplication.translate("Photometry", u"mean", None))
        self.salgorithm.setItemText(3, QCoreApplication.translate("Photometry", u"centroid", None))

#if QT_CONFIG(tooltip)
        self.salgorithm.setToolTip(QCoreApplication.translate("Photometry", u"How the sky level is taken from the ring's pixels (IRAF's salgorithm)", None))
#endif // QT_CONFIG(tooltip)
        self.calgorithmLabel.setText(QCoreApplication.translate("Photometry", u"Centring, box", None))
        self.calgorithm.setItemText(0, QCoreApplication.translate("Photometry", u"auto", None))
        self.calgorithm.setItemText(1, QCoreApplication.translate("Photometry", u"none", None))
        self.calgorithm.setItemText(2, QCoreApplication.translate("Photometry", u"centroid", None))

#if QT_CONFIG(tooltip)
        self.calgorithm.setToolTip(QCoreApplication.translate("Photometry", u"auto: centroid when tracking, else none, as in IRAF (calgorithm)", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.cbox.setToolTip(QCoreApplication.translate("Photometry", u"Width of the box a star is centred in, in pixels (IRAF's cbox)", None))
#endif // QT_CONFIG(tooltip)
        self.zmagLabel.setText(QCoreApplication.translate("Photometry", u"Zero point", None))
#if QT_CONFIG(tooltip)
        self.zmag.setToolTip(QCoreApplication.translate("Photometry", u"The magnitude of one count per second (IRAF's zmag)", None))
#endif // QT_CONFIG(tooltip)
        self.itimeLabel.setText(QCoreApplication.translate("Photometry", u"Exposure time", None))
#if QT_CONFIG(tooltip)
        self.itime.setToolTip(QCoreApplication.translate("Photometry", u"Seconds, or the header keyword that has them, such as EXPTIME (IRAF's itime). Empty: 1 second.", None))
#endif // QT_CONFIG(tooltip)
        self.epaduLabel.setText(QCoreApplication.translate("Photometry", u"Gain", None))
#if QT_CONFIG(tooltip)
        self.epadu.setToolTip(QCoreApplication.translate("Photometry", u"Electrons per count, or the header keyword that has it (IRAF's epadu)", None))
#endif // QT_CONFIG(tooltip)
        self.readnoiseLabel.setText(QCoreApplication.translate("Photometry", u"Read noise", None))
#if QT_CONFIG(tooltip)
        self.readnoise.setToolTip(QCoreApplication.translate("Photometry", u"Electrons. Only recorded with the table: as in IRAF's phot, it does not change the errors", None))
#endif // QT_CONFIG(tooltip)
        self.fwhmGauss.setText(QCoreApplication.translate("Photometry", u"Also fit a Gaussian to each star (slow)", None))
#if QT_CONFIG(tooltip)
        self.fwhmGauss.setToolTip(QCoreApplication.translate("Photometry", u"Adds the width of a fitted 2-D Gaussian, fwhm_gauss", None))
#endif // QT_CONFIG(tooltip)
        self.wide.setText(QCoreApplication.translate("Photometry", u"One row for each star", None))
#if QT_CONFIG(tooltip)
        self.wide.setToolTip(QCoreApplication.translate("Photometry", u"Puts the apertures beside each other, as mag_3 and mag_5. Without it each aperture has its own row", None))
#endif // QT_CONFIG(tooltip)
        pass
    # retranslateUi

