# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'storage.ui'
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
from PySide6.QtWidgets import (QApplication, QCheckBox, QHBoxLayout, QHeaderView,
    QPushButton, QSizePolicy, QSpacerItem, QTreeWidget,
    QTreeWidgetItem, QVBoxLayout, QWidget)

class Ui_Storage(object):
    def setupUi(self, Storage):
        if not Storage.objectName():
            Storage.setObjectName(u"Storage")
        self.storageLayout = QVBoxLayout(Storage)
        self.storageLayout.setObjectName(u"storageLayout")
        self.storageLayout.setContentsMargins(0, 0, 0, 0)
        self.sessions = QTreeWidget(Storage)
        self.sessions.setObjectName(u"sessions")
        self.sessions.setContextMenuPolicy(Qt.ContextMenuPolicy.ActionsContextMenu)
        self.sessions.setRootIsDecorated(True)
        self.sessions.setUniformRowHeights(True)

        self.storageLayout.addWidget(self.sessions)

        self.autoClean = QCheckBox(Storage)
        self.autoClean.setObjectName(u"autoClean")

        self.storageLayout.addWidget(self.autoClean)

        self.buttonLayout = QHBoxLayout()
        self.buttonLayout.setObjectName(u"buttonLayout")
        self.refreshButton = QPushButton(Storage)
        self.refreshButton.setObjectName(u"refreshButton")

        self.buttonLayout.addWidget(self.refreshButton)

        self.spacer = QSpacerItem(0, 0, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.buttonLayout.addItem(self.spacer)

        self.deleteButton = QPushButton(Storage)
        self.deleteButton.setObjectName(u"deleteButton")

        self.buttonLayout.addWidget(self.deleteButton)

        self.deleteAllButton = QPushButton(Storage)
        self.deleteAllButton.setObjectName(u"deleteAllButton")

        self.buttonLayout.addWidget(self.deleteAllButton)


        self.storageLayout.addLayout(self.buttonLayout)


        self.retranslateUi(Storage)

        QMetaObject.connectSlotsByName(Storage)
    # setupUi

    def retranslateUi(self, Storage):
        ___qtreewidgetitem = self.sessions.headerItem()
        ___qtreewidgetitem.setText(4, QCoreApplication.translate("Storage", u"Status", None))
        ___qtreewidgetitem.setText(3, QCoreApplication.translate("Storage", u"Finished frames", None))
        ___qtreewidgetitem.setText(2, QCoreApplication.translate("Storage", u"Size", None))
        ___qtreewidgetitem.setText(1, QCoreApplication.translate("Storage", u"Date", None))
        ___qtreewidgetitem.setText(0, QCoreApplication.translate("Storage", u"Session", None))
        self.autoClean.setText(QCoreApplication.translate("Storage", u"Delete leftovers when MYRaf starts", None))
#if QT_CONFIG(tooltip)
        self.autoClean.setToolTip(QCoreApplication.translate("Storage", u"What a crashed or killed MYRaf left is deleted at the next start; untick to keep it for Restore", None))
#endif // QT_CONFIG(tooltip)
        self.refreshButton.setText(QCoreApplication.translate("Storage", u"Refresh", None))
#if QT_CONFIG(tooltip)
        self.refreshButton.setToolTip(QCoreApplication.translate("Storage", u"Look at the folder again (F5)", None))
#endif // QT_CONFIG(tooltip)
        self.deleteButton.setText(QCoreApplication.translate("Storage", u"Delete", None))
#if QT_CONFIG(tooltip)
        self.deleteButton.setToolTip(QCoreApplication.translate("Storage", u"Delete the selected session's temporary files (Del)", None))
#endif // QT_CONFIG(tooltip)
        self.deleteAllButton.setText(QCoreApplication.translate("Storage", u"Delete all", None))
#if QT_CONFIG(tooltip)
        self.deleteAllButton.setToolTip(QCoreApplication.translate("Storage", u"Delete every leftover; sessions of a running MYRaf and of other computers are kept", None))
#endif // QT_CONFIG(tooltip)
        pass
    # retranslateUi

