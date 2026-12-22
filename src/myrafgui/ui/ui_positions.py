# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'positions.ui'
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
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QHBoxLayout, QHeaderView,
    QLabel, QSizePolicy, QSpacerItem, QTableView,
    QToolButton, QVBoxLayout, QWidget)

class Ui_Positions(object):
    def setupUi(self, Positions):
        if not Positions.objectName():
            Positions.setObjectName(u"Positions")
        self.positionsBoxLayout = QVBoxLayout(Positions)
        self.positionsBoxLayout.setObjectName(u"positionsBoxLayout")
        self.positionsBoxLayout.setContentsMargins(0, 0, 0, 0)
        self.fillLayout = QHBoxLayout()
        self.fillLayout.setObjectName(u"fillLayout")
        self.pickButton = QToolButton(Positions)
        self.pickButton.setObjectName(u"pickButton")
        self.pickButton.setCheckable(True)

        self.fillLayout.addWidget(self.pickButton)

        self.snapButton = QToolButton(Positions)
        self.snapButton.setObjectName(u"snapButton")

        self.fillLayout.addWidget(self.snapButton)

        self.fillSpacer = QSpacerItem(0, 0, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.fillLayout.addItem(self.fillSpacer)

        self.detectButton = QToolButton(Positions)
        self.detectButton.setObjectName(u"detectButton")

        self.fillLayout.addWidget(self.detectButton)

        self.loadButton = QToolButton(Positions)
        self.loadButton.setObjectName(u"loadButton")

        self.fillLayout.addWidget(self.loadButton)

        self.saveButton = QToolButton(Positions)
        self.saveButton.setObjectName(u"saveButton")

        self.fillLayout.addWidget(self.saveButton)


        self.positionsBoxLayout.addLayout(self.fillLayout)

        self.table = QTableView(Positions)
        self.table.setObjectName(u"table")
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setWordWrap(False)

        self.positionsBoxLayout.addWidget(self.table)

        self.editLayout = QHBoxLayout()
        self.editLayout.setObjectName(u"editLayout")
        self.summary = QLabel(Positions)
        self.summary.setObjectName(u"summary")
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        sizePolicy.setHorizontalStretch(1)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.summary.sizePolicy().hasHeightForWidth())
        self.summary.setSizePolicy(sizePolicy)

        self.editLayout.addWidget(self.summary)

        self.undoButton = QToolButton(Positions)
        self.undoButton.setObjectName(u"undoButton")

        self.editLayout.addWidget(self.undoButton)

        self.removeButton = QToolButton(Positions)
        self.removeButton.setObjectName(u"removeButton")

        self.editLayout.addWidget(self.removeButton)

        self.removeAllButton = QToolButton(Positions)
        self.removeAllButton.setObjectName(u"removeAllButton")

        self.editLayout.addWidget(self.removeAllButton)


        self.positionsBoxLayout.addLayout(self.editLayout)


        self.retranslateUi(Positions)

        QMetaObject.connectSlotsByName(Positions)
    # setupUi

    def retranslateUi(self, Positions):
        self.pickButton.setText(QCoreApplication.translate("Positions", u"Pick on image", None))
#if QT_CONFIG(tooltip)
        self.pickButton.setToolTip(QCoreApplication.translate("Positions", u"Double-click on the image to add positions", None))
#endif // QT_CONFIG(tooltip)
        self.snapButton.setText(QCoreApplication.translate("Positions", u"Snap to star", None))
#if QT_CONFIG(tooltip)
        self.snapButton.setToolTip("")
#endif // QT_CONFIG(tooltip)
        self.detectButton.setText(QCoreApplication.translate("Positions", u"Detect", None))
#if QT_CONFIG(tooltip)
        self.detectButton.setToolTip(QCoreApplication.translate("Positions", u"Replace the list with the stars found on the image (daofind)", None))
#endif // QT_CONFIG(tooltip)
        self.loadButton.setText(QCoreApplication.translate("Positions", u"Load\u2026", None))
#if QT_CONFIG(tooltip)
        self.loadButton.setToolTip(QCoreApplication.translate("Positions", u"Replace the list with the positions in a table file", None))
#endif // QT_CONFIG(tooltip)
        self.saveButton.setText(QCoreApplication.translate("Positions", u"Save\u2026", None))
#if QT_CONFIG(tooltip)
        self.saveButton.setToolTip(QCoreApplication.translate("Positions", u"Write the list to a table file", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.table.setToolTip(QCoreApplication.translate("Positions", u"Type a new position in the last row, or paste one x y per line", None))
#endif // QT_CONFIG(tooltip)
        self.undoButton.setText(QCoreApplication.translate("Positions", u"Undo", None))
#if QT_CONFIG(tooltip)
        self.undoButton.setToolTip("")
#endif // QT_CONFIG(tooltip)
        self.removeButton.setText(QCoreApplication.translate("Positions", u"Remove", None))
#if QT_CONFIG(tooltip)
        self.removeButton.setToolTip("")
#endif // QT_CONFIG(tooltip)
        self.removeAllButton.setText(QCoreApplication.translate("Positions", u"Remove all", None))
#if QT_CONFIG(tooltip)
        self.removeAllButton.setToolTip("")
#endif // QT_CONFIG(tooltip)
        pass
    # retranslateUi

