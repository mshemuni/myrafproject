# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'cosmic_clean.ui'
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
    QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QSizePolicy, QSpacerItem, QSpinBox, QVBoxLayout,
    QWidget)

class Ui_CosmicClean(object):
    def setupUi(self, CosmicClean):
        if not CosmicClean.objectName():
            CosmicClean.setObjectName(u"CosmicClean")
        self.cosmicLayout = QVBoxLayout(CosmicClean)
        self.cosmicLayout.setObjectName(u"cosmicLayout")
        self.cosmicLayout.setContentsMargins(0, 0, 0, 0)
        self.columnsLayout = QHBoxLayout()
        self.columnsLayout.setObjectName(u"columnsLayout")
        self.detectionLayout = QFormLayout()
        self.detectionLayout.setObjectName(u"detectionLayout")
        self.sigclipLabel = QLabel(CosmicClean)
        self.sigclipLabel.setObjectName(u"sigclipLabel")

        self.detectionLayout.setWidget(0, QFormLayout.ItemRole.LabelRole, self.sigclipLabel)

        self.sigclip = QLineEdit(CosmicClean)
        self.sigclip.setObjectName(u"sigclip")

        self.detectionLayout.setWidget(0, QFormLayout.ItemRole.FieldRole, self.sigclip)

        self.sigfracLabel = QLabel(CosmicClean)
        self.sigfracLabel.setObjectName(u"sigfracLabel")

        self.detectionLayout.setWidget(1, QFormLayout.ItemRole.LabelRole, self.sigfracLabel)

        self.sigfrac = QLineEdit(CosmicClean)
        self.sigfrac.setObjectName(u"sigfrac")

        self.detectionLayout.setWidget(1, QFormLayout.ItemRole.FieldRole, self.sigfrac)

        self.objlimLabel = QLabel(CosmicClean)
        self.objlimLabel.setObjectName(u"objlimLabel")

        self.detectionLayout.setWidget(2, QFormLayout.ItemRole.LabelRole, self.objlimLabel)

        self.objlim = QLineEdit(CosmicClean)
        self.objlim.setObjectName(u"objlim")

        self.detectionLayout.setWidget(2, QFormLayout.ItemRole.FieldRole, self.objlim)

        self.niterLabel = QLabel(CosmicClean)
        self.niterLabel.setObjectName(u"niterLabel")

        self.detectionLayout.setWidget(3, QFormLayout.ItemRole.LabelRole, self.niterLabel)

        self.niter = QSpinBox(CosmicClean)
        self.niter.setObjectName(u"niter")
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.niter.sizePolicy().hasHeightForWidth())
        self.niter.setSizePolicy(sizePolicy)
        self.niter.setKeyboardTracking(False)
        self.niter.setMinimum(1)
        self.niter.setMaximum(99)
        self.niter.setValue(4)

        self.detectionLayout.setWidget(3, QFormLayout.ItemRole.FieldRole, self.niter)

        self.gainLabel = QLabel(CosmicClean)
        self.gainLabel.setObjectName(u"gainLabel")

        self.detectionLayout.setWidget(4, QFormLayout.ItemRole.LabelRole, self.gainLabel)

        self.gain = QLineEdit(CosmicClean)
        self.gain.setObjectName(u"gain")

        self.detectionLayout.setWidget(4, QFormLayout.ItemRole.FieldRole, self.gain)

        self.readnoiseLabel = QLabel(CosmicClean)
        self.readnoiseLabel.setObjectName(u"readnoiseLabel")

        self.detectionLayout.setWidget(5, QFormLayout.ItemRole.LabelRole, self.readnoiseLabel)

        self.readnoise = QLineEdit(CosmicClean)
        self.readnoise.setObjectName(u"readnoise")

        self.detectionLayout.setWidget(5, QFormLayout.ItemRole.FieldRole, self.readnoise)

        self.satlevelLabel = QLabel(CosmicClean)
        self.satlevelLabel.setObjectName(u"satlevelLabel")

        self.detectionLayout.setWidget(6, QFormLayout.ItemRole.LabelRole, self.satlevelLabel)

        self.satlevel = QLineEdit(CosmicClean)
        self.satlevel.setObjectName(u"satlevel")

        self.detectionLayout.setWidget(6, QFormLayout.ItemRole.FieldRole, self.satlevel)


        self.columnsLayout.addLayout(self.detectionLayout)

        self.columnGap = QSpacerItem(8, 1, QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Minimum)

        self.columnsLayout.addItem(self.columnGap)

        self.cleaningLayout = QFormLayout()
        self.cleaningLayout.setObjectName(u"cleaningLayout")
        self.cleantypeLabel = QLabel(CosmicClean)
        self.cleantypeLabel.setObjectName(u"cleantypeLabel")

        self.cleaningLayout.setWidget(0, QFormLayout.ItemRole.LabelRole, self.cleantypeLabel)

        self.cleantype = QComboBox(CosmicClean)
        self.cleantype.addItem("")
        self.cleantype.addItem("")
        self.cleantype.addItem("")
        self.cleantype.addItem("")
        self.cleantype.setObjectName(u"cleantype")
        sizePolicy.setHeightForWidth(self.cleantype.sizePolicy().hasHeightForWidth())
        self.cleantype.setSizePolicy(sizePolicy)

        self.cleaningLayout.setWidget(0, QFormLayout.ItemRole.FieldRole, self.cleantype)

        self.fsmodeLabel = QLabel(CosmicClean)
        self.fsmodeLabel.setObjectName(u"fsmodeLabel")

        self.cleaningLayout.setWidget(1, QFormLayout.ItemRole.LabelRole, self.fsmodeLabel)

        self.fsmode = QComboBox(CosmicClean)
        self.fsmode.addItem("")
        self.fsmode.addItem("")
        self.fsmode.setObjectName(u"fsmode")
        sizePolicy.setHeightForWidth(self.fsmode.sizePolicy().hasHeightForWidth())
        self.fsmode.setSizePolicy(sizePolicy)

        self.cleaningLayout.setWidget(1, QFormLayout.ItemRole.FieldRole, self.fsmode)

        self.psfmodelLabel = QLabel(CosmicClean)
        self.psfmodelLabel.setObjectName(u"psfmodelLabel")

        self.cleaningLayout.setWidget(2, QFormLayout.ItemRole.LabelRole, self.psfmodelLabel)

        self.psfmodel = QComboBox(CosmicClean)
        self.psfmodel.addItem("")
        self.psfmodel.addItem("")
        self.psfmodel.addItem("")
        self.psfmodel.addItem("")
        self.psfmodel.setObjectName(u"psfmodel")
        sizePolicy.setHeightForWidth(self.psfmodel.sizePolicy().hasHeightForWidth())
        self.psfmodel.setSizePolicy(sizePolicy)

        self.cleaningLayout.setWidget(2, QFormLayout.ItemRole.FieldRole, self.psfmodel)

        self.psffwhmLabel = QLabel(CosmicClean)
        self.psffwhmLabel.setObjectName(u"psffwhmLabel")

        self.cleaningLayout.setWidget(3, QFormLayout.ItemRole.LabelRole, self.psffwhmLabel)

        self.psffwhm = QLineEdit(CosmicClean)
        self.psffwhm.setObjectName(u"psffwhm")

        self.cleaningLayout.setWidget(3, QFormLayout.ItemRole.FieldRole, self.psffwhm)

        self.psfsizeLabel = QLabel(CosmicClean)
        self.psfsizeLabel.setObjectName(u"psfsizeLabel")

        self.cleaningLayout.setWidget(4, QFormLayout.ItemRole.LabelRole, self.psfsizeLabel)

        self.psfsize = QSpinBox(CosmicClean)
        self.psfsize.setObjectName(u"psfsize")
        sizePolicy.setHeightForWidth(self.psfsize.sizePolicy().hasHeightForWidth())
        self.psfsize.setSizePolicy(sizePolicy)
        self.psfsize.setKeyboardTracking(False)
        self.psfsize.setMinimum(3)
        self.psfsize.setMaximum(999)
        self.psfsize.setSingleStep(2)
        self.psfsize.setValue(7)

        self.cleaningLayout.setWidget(4, QFormLayout.ItemRole.FieldRole, self.psfsize)

        self.psfbetaLabel = QLabel(CosmicClean)
        self.psfbetaLabel.setObjectName(u"psfbetaLabel")

        self.cleaningLayout.setWidget(5, QFormLayout.ItemRole.LabelRole, self.psfbetaLabel)

        self.psfbeta = QLineEdit(CosmicClean)
        self.psfbeta.setObjectName(u"psfbeta")

        self.cleaningLayout.setWidget(5, QFormLayout.ItemRole.FieldRole, self.psfbeta)

        self.kernelLabel = QLabel(CosmicClean)
        self.kernelLabel.setObjectName(u"kernelLabel")

        self.cleaningLayout.setWidget(6, QFormLayout.ItemRole.LabelRole, self.kernelLabel)

        self.kernelLayout = QHBoxLayout()
        self.kernelLayout.setObjectName(u"kernelLayout")
        self.kernel = QLineEdit(CosmicClean)
        self.kernel.setObjectName(u"kernel")

        self.kernelLayout.addWidget(self.kernel)

        self.kernelButton = QPushButton(CosmicClean)
        self.kernelButton.setObjectName(u"kernelButton")

        self.kernelLayout.addWidget(self.kernelButton)


        self.cleaningLayout.setLayout(6, QFormLayout.ItemRole.FieldRole, self.kernelLayout)


        self.columnsLayout.addLayout(self.cleaningLayout)


        self.cosmicLayout.addLayout(self.columnsLayout)

        self.sepmed = QCheckBox(CosmicClean)
        self.sepmed.setObjectName(u"sepmed")

        self.cosmicLayout.addWidget(self.sepmed)

        self.gainApply = QCheckBox(CosmicClean)
        self.gainApply.setObjectName(u"gainApply")

        self.cosmicLayout.addWidget(self.gainApply)

        self.stars = QCheckBox(CosmicClean)
        self.stars.setObjectName(u"stars")

        self.cosmicLayout.addWidget(self.stars)

#if QT_CONFIG(shortcut)
        self.sigclipLabel.setBuddy(self.sigclip)
        self.sigfracLabel.setBuddy(self.sigfrac)
        self.objlimLabel.setBuddy(self.objlim)
        self.niterLabel.setBuddy(self.niter)
        self.gainLabel.setBuddy(self.gain)
        self.readnoiseLabel.setBuddy(self.readnoise)
        self.satlevelLabel.setBuddy(self.satlevel)
        self.cleantypeLabel.setBuddy(self.cleantype)
        self.fsmodeLabel.setBuddy(self.fsmode)
        self.psfmodelLabel.setBuddy(self.psfmodel)
        self.psffwhmLabel.setBuddy(self.psffwhm)
        self.psfsizeLabel.setBuddy(self.psfsize)
        self.psfbetaLabel.setBuddy(self.psfbeta)
        self.kernelLabel.setBuddy(self.kernel)
#endif // QT_CONFIG(shortcut)

        self.retranslateUi(CosmicClean)

        QMetaObject.connectSlotsByName(CosmicClean)
    # setupUi

    def retranslateUi(self, CosmicClean):
        self.sigclipLabel.setText(QCoreApplication.translate("CosmicClean", u"Sigma limit", None))
#if QT_CONFIG(tooltip)
        self.sigclip.setToolTip(QCoreApplication.translate("CosmicClean", u"How many sigma above its surroundings a cosmic ray is (sigclip)", None))
#endif // QT_CONFIG(tooltip)
        self.sigfracLabel.setText(QCoreApplication.translate("CosmicClean", u"Neighbours", None))
#if QT_CONFIG(tooltip)
        self.sigfrac.setToolTip(QCoreApplication.translate("CosmicClean", u"The limit for pixels next to one, as a fraction of the sigma limit (sigfrac)", None))
#endif // QT_CONFIG(tooltip)
        self.objlimLabel.setText(QCoreApplication.translate("CosmicClean", u"Contrast", None))
#if QT_CONFIG(tooltip)
        self.objlim.setToolTip(QCoreApplication.translate("CosmicClean", u"The least contrast between a cosmic ray and a star; higher spares stars (objlim)", None))
#endif // QT_CONFIG(tooltip)
        self.niterLabel.setText(QCoreApplication.translate("CosmicClean", u"Iterations", None))
#if QT_CONFIG(tooltip)
        self.niter.setToolTip(QCoreApplication.translate("CosmicClean", u"How many times the image is searched (niter)", None))
#endif // QT_CONFIG(tooltip)
        self.gainLabel.setText(QCoreApplication.translate("CosmicClean", u"Gain", None))
#if QT_CONFIG(tooltip)
        self.gain.setToolTip(QCoreApplication.translate("CosmicClean", u"Electrons per ADU", None))
#endif // QT_CONFIG(tooltip)
        self.readnoiseLabel.setText(QCoreApplication.translate("CosmicClean", u"Read noise", None))
#if QT_CONFIG(tooltip)
        self.readnoise.setToolTip(QCoreApplication.translate("CosmicClean", u"In electrons", None))
#endif // QT_CONFIG(tooltip)
        self.satlevelLabel.setText(QCoreApplication.translate("CosmicClean", u"Saturation", None))
#if QT_CONFIG(tooltip)
        self.satlevel.setToolTip(QCoreApplication.translate("CosmicClean", u"Pixels at this level are left alone, in electrons (satlevel)", None))
#endif // QT_CONFIG(tooltip)
        self.cleantypeLabel.setText(QCoreApplication.translate("CosmicClean", u"Fill with", None))
        self.cleantype.setItemText(0, QCoreApplication.translate("CosmicClean", u"median", None))
        self.cleantype.setItemText(1, QCoreApplication.translate("CosmicClean", u"medmask", None))
        self.cleantype.setItemText(2, QCoreApplication.translate("CosmicClean", u"meanmask", None))
        self.cleantype.setItemText(3, QCoreApplication.translate("CosmicClean", u"idw", None))

#if QT_CONFIG(tooltip)
        self.cleantype.setToolTip(QCoreApplication.translate("CosmicClean", u"What replaces a cosmic ray (cleantype)", None))
#endif // QT_CONFIG(tooltip)
        self.fsmodeLabel.setText(QCoreApplication.translate("CosmicClean", u"Fine structure", None))
        self.fsmode.setItemText(0, QCoreApplication.translate("CosmicClean", u"median", None))
        self.fsmode.setItemText(1, QCoreApplication.translate("CosmicClean", u"convolve", None))

#if QT_CONFIG(tooltip)
        self.fsmode.setToolTip(QCoreApplication.translate("CosmicClean", u"How stars are told from cosmic rays: by a median filter, or by a PSF (fsmode)", None))
#endif // QT_CONFIG(tooltip)
        self.psfmodelLabel.setText(QCoreApplication.translate("CosmicClean", u"PSF model", None))
        self.psfmodel.setItemText(0, QCoreApplication.translate("CosmicClean", u"gauss", None))
        self.psfmodel.setItemText(1, QCoreApplication.translate("CosmicClean", u"moffat", None))
        self.psfmodel.setItemText(2, QCoreApplication.translate("CosmicClean", u"gaussx", None))
        self.psfmodel.setItemText(3, QCoreApplication.translate("CosmicClean", u"gaussy", None))

#if QT_CONFIG(tooltip)
        self.psfmodel.setToolTip(QCoreApplication.translate("CosmicClean", u"For the fine structure by convolve", None))
#endif // QT_CONFIG(tooltip)
        self.psffwhmLabel.setText(QCoreApplication.translate("CosmicClean", u"PSF FWHM", None))
#if QT_CONFIG(tooltip)
        self.psffwhm.setToolTip(QCoreApplication.translate("CosmicClean", u"In pixels", None))
#endif // QT_CONFIG(tooltip)
        self.psfsizeLabel.setText(QCoreApplication.translate("CosmicClean", u"PSF size", None))
#if QT_CONFIG(tooltip)
        self.psfsize.setToolTip(QCoreApplication.translate("CosmicClean", u"The side of the PSF in pixels, an odd number", None))
#endif // QT_CONFIG(tooltip)
        self.psfbetaLabel.setText(QCoreApplication.translate("CosmicClean", u"Moffat beta", None))
#if QT_CONFIG(tooltip)
        self.psfbeta.setToolTip(QCoreApplication.translate("CosmicClean", u"The beta of the Moffat model", None))
#endif // QT_CONFIG(tooltip)
        self.kernelLabel.setText(QCoreApplication.translate("CosmicClean", u"PSF file", None))
#if QT_CONFIG(tooltip)
        self.kernel.setToolTip(QCoreApplication.translate("CosmicClean", u"A PSF of your own, instead of the model: a .npy file, or a text file of numbers", None))
#endif // QT_CONFIG(tooltip)
        self.kernel.setPlaceholderText(QCoreApplication.translate("CosmicClean", u"none", None))
        self.kernelButton.setText(QCoreApplication.translate("CosmicClean", u"Browse\u2026", None))
#if QT_CONFIG(tooltip)
        self.kernelButton.setToolTip(QCoreApplication.translate("CosmicClean", u"Choose the PSF's file", None))
#endif // QT_CONFIG(tooltip)
        self.sepmed.setText(QCoreApplication.translate("CosmicClean", u"Separable median filter (faster)", None))
#if QT_CONFIG(tooltip)
        self.sepmed.setToolTip(QCoreApplication.translate("CosmicClean", u"sepmed", None))
#endif // QT_CONFIG(tooltip)
        self.gainApply.setText(QCoreApplication.translate("CosmicClean", u"Result in electrons: multiplied by the gain", None))
#if QT_CONFIG(tooltip)
        self.gainApply.setToolTip(QCoreApplication.translate("CosmicClean", u"gain_apply", None))
#endif // QT_CONFIG(tooltip)
        self.stars.setText(QCoreApplication.translate("CosmicClean", u"Fill stars from their own profiles", None))
#if QT_CONFIG(tooltip)
        self.stars.setToolTip(QCoreApplication.translate("CosmicClean", u"Stars that were hit keep their brightness; without it L.A.Cosmic alone (stars)", None))
#endif // QT_CONFIG(tooltip)
        pass
    # retranslateUi

