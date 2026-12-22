# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'image_box.ui'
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
from PySide6.QtWidgets import (QApplication, QComboBox, QHBoxLayout, QPushButton,
    QSizePolicy, QWidget)

class Ui_ImageBox(object):
    def setupUi(self, ImageBox):
        if not ImageBox.objectName():
            ImageBox.setObjectName(u"ImageBox")
        self.imageBoxLayout = QHBoxLayout(ImageBox)
        self.imageBoxLayout.setObjectName(u"imageBoxLayout")
        self.imageBoxLayout.setContentsMargins(0, 0, 0, 0)
        self.image = QComboBox(ImageBox)
        self.image.setObjectName(u"image")
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.image.sizePolicy().hasHeightForWidth())
        self.image.setSizePolicy(sizePolicy)
        self.image.setEditable(True)
        self.image.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.image.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)

        self.imageBoxLayout.addWidget(self.image)

        self.browseButton = QPushButton(ImageBox)
        self.browseButton.setObjectName(u"browseButton")

        self.imageBoxLayout.addWidget(self.browseButton)


        self.retranslateUi(ImageBox)

        QMetaObject.connectSlotsByName(ImageBox)
    # setupUi

    def retranslateUi(self, ImageBox):
#if QT_CONFIG(tooltip)
        self.image.setToolTip(QCoreApplication.translate("ImageBox", u"A file of the tree, or the path of any other", None))
#endif // QT_CONFIG(tooltip)
        self.browseButton.setText(QCoreApplication.translate("ImageBox", u"Browse\u2026", None))
#if QT_CONFIG(tooltip)
        self.browseButton.setToolTip(QCoreApplication.translate("ImageBox", u"Choose a file that is not in the tree", None))
#endif // QT_CONFIG(tooltip)
        pass
    # retranslateUi

