# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'keywords.ui'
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
from PySide6.QtWidgets import (QApplication, QHBoxLayout, QLabel, QLineEdit,
    QListWidget, QListWidgetItem, QSizePolicy, QSpacerItem,
    QToolButton, QVBoxLayout, QWidget)

class Ui_Keywords(object):
    def setupUi(self, Keywords):
        if not Keywords.objectName():
            Keywords.setObjectName(u"Keywords")
        self.keywordsLayout = QVBoxLayout(Keywords)
        self.keywordsLayout.setObjectName(u"keywordsLayout")
        self.keywordsLayout.setContentsMargins(0, 0, 0, 0)
        self.source = QLabel(Keywords)
        self.source.setObjectName(u"source")
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.source.sizePolicy().hasHeightForWidth())
        self.source.setSizePolicy(sizePolicy)

        self.keywordsLayout.addWidget(self.source)

        self.search = QLineEdit(Keywords)
        self.search.setObjectName(u"search")
        self.search.setClearButtonEnabled(True)

        self.keywordsLayout.addWidget(self.search)

        self.keys = QListWidget(Keywords)
        self.keys.setObjectName(u"keys")

        self.keywordsLayout.addWidget(self.keys)

        self.orderLabel = QLabel(Keywords)
        self.orderLabel.setObjectName(u"orderLabel")

        self.keywordsLayout.addWidget(self.orderLabel)

        self.orderLayout = QHBoxLayout()
        self.orderLayout.setObjectName(u"orderLayout")
        self.order = QListWidget(Keywords)
        self.order.setObjectName(u"order")
        self.order.setMaximumHeight(110)

        self.orderLayout.addWidget(self.order)

        self.moveLayout = QVBoxLayout()
        self.moveLayout.setObjectName(u"moveLayout")
        self.up = QToolButton(Keywords)
        self.up.setObjectName(u"up")
        self.up.setArrowType(Qt.ArrowType.UpArrow)

        self.moveLayout.addWidget(self.up)

        self.down = QToolButton(Keywords)
        self.down.setObjectName(u"down")
        self.down.setArrowType(Qt.ArrowType.DownArrow)

        self.moveLayout.addWidget(self.down)

        self.moveSpacer = QSpacerItem(0, 0, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.moveLayout.addItem(self.moveSpacer)


        self.orderLayout.addLayout(self.moveLayout)


        self.keywordsLayout.addLayout(self.orderLayout)


        self.retranslateUi(Keywords)

        QMetaObject.connectSlotsByName(Keywords)
    # setupUi

    def retranslateUi(self, Keywords):
        self.search.setPlaceholderText(QCoreApplication.translate("Keywords", u"Search keywords", None))
        self.orderLabel.setText(QCoreApplication.translate("Keywords", u"Order", None))
#if QT_CONFIG(tooltip)
        self.up.setToolTip(QCoreApplication.translate("Keywords", u"Move up", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.down.setToolTip(QCoreApplication.translate("Keywords", u"Move down", None))
#endif // QT_CONFIG(tooltip)
        pass
    # retranslateUi

