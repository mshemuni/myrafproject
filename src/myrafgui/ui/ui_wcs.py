# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'wcs.ui'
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
from PySide6.QtWidgets import (QApplication, QComboBox, QFormLayout, QLabel,
    QPlainTextEdit, QSizePolicy, QSpacerItem, QStackedWidget,
    QVBoxLayout, QWidget)

class Ui_Wcs(object):
    def setupUi(self, Wcs):
        if not Wcs.objectName():
            Wcs.setObjectName(u"Wcs")
        self.wcsLayout = QVBoxLayout(Wcs)
        self.wcsLayout.setObjectName(u"wcsLayout")
        self.wcsLayout.setContentsMargins(0, 0, 0, 0)
        self.convertLayout = QFormLayout()
        self.convertLayout.setObjectName(u"convertLayout")
        self.convertLayout.setContentsMargins(0, 0, 0, 0)
        self.convertLabel = QLabel(Wcs)
        self.convertLabel.setObjectName(u"convertLabel")

        self.convertLayout.setWidget(0, QFormLayout.ItemRole.LabelRole, self.convertLabel)

        self.convert = QComboBox(Wcs)
        self.convert.addItem("")
        self.convert.addItem("")
        self.convert.addItem("")
        self.convert.setObjectName(u"convert")
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.convert.sizePolicy().hasHeightForWidth())
        self.convert.setSizePolicy(sizePolicy)

        self.convertLayout.setWidget(0, QFormLayout.ItemRole.FieldRole, self.convert)


        self.wcsLayout.addLayout(self.convertLayout)

        self.pages = QStackedWidget(Wcs)
        self.pages.setObjectName(u"pages")
        self.pixelsPage = QWidget()
        self.pixelsPage.setObjectName(u"pixelsPage")
        self.positionsLayout = QVBoxLayout(self.pixelsPage)
        self.positionsLayout.setObjectName(u"positionsLayout")
        self.positionsLayout.setContentsMargins(0, 0, 0, 0)
        self.pages.addWidget(self.pixelsPage)
        self.skysPage = QWidget()
        self.skysPage.setObjectName(u"skysPage")
        self.skysLayout = QVBoxLayout(self.skysPage)
        self.skysLayout.setObjectName(u"skysLayout")
        self.skysLayout.setContentsMargins(0, 0, 0, 0)
        self.skysLabel = QLabel(self.skysPage)
        self.skysLabel.setObjectName(u"skysLabel")

        self.skysLayout.addWidget(self.skysLabel)

        self.skys = QPlainTextEdit(self.skysPage)
        self.skys.setObjectName(u"skys")

        self.skysLayout.addWidget(self.skys)

        self.pages.addWidget(self.skysPage)
        self.simbadPage = QWidget()
        self.simbadPage.setObjectName(u"simbadPage")
        self.simbadLayout = QVBoxLayout(self.simbadPage)
        self.simbadLayout.setObjectName(u"simbadLayout")
        self.simbadLayout.setContentsMargins(0, 0, 0, 0)
        self.simbadNote = QLabel(self.simbadPage)
        self.simbadNote.setObjectName(u"simbadNote")
        self.simbadNote.setWordWrap(True)

        self.simbadLayout.addWidget(self.simbadNote)

        self.serverLayout = QFormLayout()
        self.serverLayout.setObjectName(u"serverLayout")
        self.serverLabel = QLabel(self.simbadPage)
        self.serverLabel.setObjectName(u"serverLabel")

        self.serverLayout.setWidget(0, QFormLayout.ItemRole.LabelRole, self.serverLabel)

        self.server = QComboBox(self.simbadPage)
        self.server.setObjectName(u"server")
        sizePolicy.setHeightForWidth(self.server.sizePolicy().hasHeightForWidth())
        self.server.setSizePolicy(sizePolicy)

        self.serverLayout.setWidget(0, QFormLayout.ItemRole.FieldRole, self.server)


        self.simbadLayout.addLayout(self.serverLayout)

        self.simbadSpacer = QSpacerItem(10, 10, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.simbadLayout.addItem(self.simbadSpacer)

        self.pages.addWidget(self.simbadPage)

        self.wcsLayout.addWidget(self.pages)

#if QT_CONFIG(shortcut)
        self.convertLabel.setBuddy(self.convert)
        self.skysLabel.setBuddy(self.skys)
        self.serverLabel.setBuddy(self.server)
#endif // QT_CONFIG(shortcut)

        self.retranslateUi(Wcs)

        self.pages.setCurrentIndex(0)


        QMetaObject.connectSlotsByName(Wcs)
    # setupUi

    def retranslateUi(self, Wcs):
        self.convertLabel.setText(QCoreApplication.translate("Wcs", u"Find", None))
        self.convert.setItemText(0, QCoreApplication.translate("Wcs", u"RA and Dec of pixels", None))
        self.convert.setItemText(1, QCoreApplication.translate("Wcs", u"pixels of RA and Dec", None))
        self.convert.setItemText(2, QCoreApplication.translate("Wcs", u"objects in the images (Simbad)", None))

#if QT_CONFIG(tooltip)
        self.convert.setToolTip(QCoreApplication.translate("Wcs", u"What to work out with the images' WCS", None))
#endif // QT_CONFIG(tooltip)
        self.skysLabel.setText(QCoreApplication.translate("Wcs", u"RA and Dec, one position per line", None))
#if QT_CONFIG(tooltip)
        self.skys.setToolTip(QCoreApplication.translate("Wcs", u"In degrees, or RA in hours, minutes, seconds and Dec in degrees, minutes, seconds; one way for all lines", None))
#endif // QT_CONFIG(tooltip)
        self.skys.setPlaceholderText(QCoreApplication.translate("Wcs", u"05:41:00 -02:27:00, or 85.25 -2.45", None))
        self.simbadNote.setText(QCoreApplication.translate("Wcs", u"Lists the objects of the Simbad database that lie in each image, and marks them. Needs the network.", None))
        self.serverLabel.setText(QCoreApplication.translate("Wcs", u"Server", None))
#if QT_CONFIG(tooltip)
        self.server.setToolTip(QCoreApplication.translate("Wcs", u"The Simbad server to ask; choose another one when it does not answer", None))
#endif // QT_CONFIG(tooltip)
        pass
    # retranslateUi

