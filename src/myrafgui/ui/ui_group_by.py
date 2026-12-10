# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'group_by.ui'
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
from PySide6.QtWidgets import (QAbstractButton, QApplication, QDialog, QDialogButtonBox,
    QHBoxLayout, QLabel, QLineEdit, QListWidget,
    QListWidgetItem, QSizePolicy, QSpacerItem, QToolButton,
    QVBoxLayout, QWidget)

class Ui_GroupByDialog(object):
    def setupUi(self, GroupByDialog):
        if not GroupByDialog.objectName():
            GroupByDialog.setObjectName(u"GroupByDialog")
        GroupByDialog.resize(420, 520)
        self.layout = QVBoxLayout(GroupByDialog)
        self.layout.setObjectName(u"layout")
        self.search = QLineEdit(GroupByDialog)
        self.search.setObjectName(u"search")
        self.search.setClearButtonEnabled(True)

        self.layout.addWidget(self.search)

        self.keys = QListWidget(GroupByDialog)
        self.keys.setObjectName(u"keys")

        self.layout.addWidget(self.keys)

        self.orderLabel = QLabel(GroupByDialog)
        self.orderLabel.setObjectName(u"orderLabel")

        self.layout.addWidget(self.orderLabel)

        self.orderLayout = QHBoxLayout()
        self.orderLayout.setObjectName(u"orderLayout")
        self.order = QListWidget(GroupByDialog)
        self.order.setObjectName(u"order")
        self.order.setMaximumHeight(110)

        self.orderLayout.addWidget(self.order)

        self.moveLayout = QVBoxLayout()
        self.moveLayout.setObjectName(u"moveLayout")
        self.up = QToolButton(GroupByDialog)
        self.up.setObjectName(u"up")
        self.up.setArrowType(Qt.ArrowType.UpArrow)

        self.moveLayout.addWidget(self.up)

        self.down = QToolButton(GroupByDialog)
        self.down.setObjectName(u"down")
        self.down.setArrowType(Qt.ArrowType.DownArrow)

        self.moveLayout.addWidget(self.down)

        self.moveSpacer = QSpacerItem(0, 0, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.moveLayout.addItem(self.moveSpacer)


        self.orderLayout.addLayout(self.moveLayout)


        self.layout.addLayout(self.orderLayout)

        self.summary = QLabel(GroupByDialog)
        self.summary.setObjectName(u"summary")

        self.layout.addWidget(self.summary)

        self.buttons = QDialogButtonBox(GroupByDialog)
        self.buttons.setObjectName(u"buttons")
        self.buttons.setStandardButtons(QDialogButtonBox.StandardButton.Cancel|QDialogButtonBox.StandardButton.Ok)

        self.layout.addWidget(self.buttons)


        self.retranslateUi(GroupByDialog)

        QMetaObject.connectSlotsByName(GroupByDialog)
    # setupUi

    def retranslateUi(self, GroupByDialog):
        GroupByDialog.setWindowTitle(QCoreApplication.translate("GroupByDialog", u"Group by", None))
        self.search.setPlaceholderText(QCoreApplication.translate("GroupByDialog", u"Search keywords", None))
#if QT_CONFIG(tooltip)
        self.keys.setToolTip(QCoreApplication.translate("GroupByDialog", u"Tick the keywords to group by. Keywords with one value only are at the end.", None))
#endif // QT_CONFIG(tooltip)
        self.orderLabel.setText(QCoreApplication.translate("GroupByDialog", u"Order (names the new groups)", None))
#if QT_CONFIG(tooltip)
        self.up.setToolTip(QCoreApplication.translate("GroupByDialog", u"Move up", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.down.setToolTip(QCoreApplication.translate("GroupByDialog", u"Move down", None))
#endif // QT_CONFIG(tooltip)
    # retranslateUi

