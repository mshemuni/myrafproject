# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'results.ui'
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
    QLabel, QLineEdit, QPushButton, QSizePolicy,
    QTableView, QVBoxLayout, QWidget)

class Ui_Results(object):
    def setupUi(self, Results):
        if not Results.objectName():
            Results.setObjectName(u"Results")
        self.resultsLayout = QVBoxLayout(Results)
        self.resultsLayout.setObjectName(u"resultsLayout")
        self.filter = QLineEdit(Results)
        self.filter.setObjectName(u"filter")
        self.filter.setClearButtonEnabled(True)

        self.resultsLayout.addWidget(self.filter)

        self.table = QTableView(Results)
        self.table.setObjectName(u"table")
        self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.table.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.table.setWordWrap(False)
        self.table.verticalHeader().setVisible(False)

        self.resultsLayout.addWidget(self.table)

        self.buttonLayout = QHBoxLayout()
        self.buttonLayout.setObjectName(u"buttonLayout")
        self.summary = QLabel(Results)
        self.summary.setObjectName(u"summary")
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        sizePolicy.setHorizontalStretch(1)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.summary.sizePolicy().hasHeightForWidth())
        self.summary.setSizePolicy(sizePolicy)

        self.buttonLayout.addWidget(self.summary)

        self.marksButton = QPushButton(Results)
        self.marksButton.setObjectName(u"marksButton")
        self.marksButton.setCheckable(True)

        self.buttonLayout.addWidget(self.marksButton)

        self.showButton = QPushButton(Results)
        self.showButton.setObjectName(u"showButton")

        self.buttonLayout.addWidget(self.showButton)

        self.photometryButton = QPushButton(Results)
        self.photometryButton.setObjectName(u"photometryButton")

        self.buttonLayout.addWidget(self.photometryButton)

        self.copyButton = QPushButton(Results)
        self.copyButton.setObjectName(u"copyButton")

        self.buttonLayout.addWidget(self.copyButton)

        self.exportButton = QPushButton(Results)
        self.exportButton.setObjectName(u"exportButton")

        self.buttonLayout.addWidget(self.exportButton)

        self.plotButton = QPushButton(Results)
        self.plotButton.setObjectName(u"plotButton")

        self.buttonLayout.addWidget(self.plotButton)


        self.resultsLayout.addLayout(self.buttonLayout)


        self.retranslateUi(Results)

        QMetaObject.connectSlotsByName(Results)
    # setupUi

    def retranslateUi(self, Results):
        self.filter.setPlaceholderText(QCoreApplication.translate("Results", u"Filter: words, or a condition such as mean > 100", None))
        self.marksButton.setText(QCoreApplication.translate("Results", u"Marks", None))
        self.showButton.setText(QCoreApplication.translate("Results", u"Show", None))
        self.photometryButton.setText(QCoreApplication.translate("Results", u"Use in Photometry", None))
        self.copyButton.setText(QCoreApplication.translate("Results", u"Copy", None))
        self.exportButton.setText(QCoreApplication.translate("Results", u"Export\u2026", None))
        self.plotButton.setText(QCoreApplication.translate("Results", u"Plot\u2026", None))
        pass
    # retranslateUi

