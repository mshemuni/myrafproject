# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'main_window.ui'
##
## Created by: Qt User Interface Compiler version 6.12.1
##
## WARNING! All changes made in this file will be lost when recompiling UI file!
################################################################################

from PySide6.QtCore import (QCoreApplication, QDate, QDateTime, QLocale,
    QMetaObject, QObject, QPoint, QRect,
    QSize, QTime, QUrl, Qt)
from PySide6.QtGui import (QAction, QBrush, QColor, QConicalGradient,
    QCursor, QFont, QFontDatabase, QGradient,
    QIcon, QImage, QKeySequence, QLinearGradient,
    QPainter, QPalette, QPixmap, QRadialGradient,
    QTransform)
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QDockWidget, QHeaderView,
    QMainWindow, QMdiArea, QMenu, QMenuBar,
    QSizePolicy, QTreeWidget, QTreeWidgetItem, QVBoxLayout,
    QWidget)

class Ui_MainWindow(object):
    def setupUi(self, MainWindow):
        if not MainWindow.objectName():
            MainWindow.setObjectName(u"MainWindow")
        MainWindow.resize(1280, 800)
        self.actionImport = QAction(MainWindow)
        self.actionImport.setObjectName(u"actionImport")
        self.mdi = QMdiArea(MainWindow)
        self.mdi.setObjectName(u"mdi")
        self.mdi.setActivationOrder(QMdiArea.WindowOrder.ActivationHistoryOrder)
        MainWindow.setCentralWidget(self.mdi)
        self.menubar = QMenuBar(MainWindow)
        self.menubar.setObjectName(u"menubar")
        self.menubar.setGeometry(QRect(0, 0, 1280, 24))
        self.menuFile = QMenu(self.menubar)
        self.menuFile.setObjectName(u"menuFile")
        MainWindow.setMenuBar(self.menubar)
        self.dockFiles = QDockWidget(MainWindow)
        self.dockFiles.setObjectName(u"dockFiles")
        self.dockFiles.setFeatures(QDockWidget.DockWidgetFeature.DockWidgetMovable)
        self.filesHost = QWidget()
        self.filesHost.setObjectName(u"filesHost")
        self.filesLayout = QVBoxLayout(self.filesHost)
        self.filesLayout.setObjectName(u"filesLayout")
        self.filesLayout.setContentsMargins(0, 0, 0, 0)
        self.fileTree = QTreeWidget(self.filesHost)
        self.fileTree.setObjectName(u"fileTree")
        self.fileTree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.fileTree.setEditTriggers(QAbstractItemView.EditTrigger.DoubleClicked|QAbstractItemView.EditTrigger.EditKeyPressed)
        self.fileTree.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.fileTree.setUniformRowHeights(True)

        self.filesLayout.addWidget(self.fileTree)

        self.dockFiles.setWidget(self.filesHost)
        MainWindow.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self.dockFiles)

        self.menubar.addAction(self.menuFile.menuAction())
        self.menuFile.addAction(self.actionImport)

        self.retranslateUi(MainWindow)

        QMetaObject.connectSlotsByName(MainWindow)
    # setupUi

    def retranslateUi(self, MainWindow):
        MainWindow.setWindowTitle(QCoreApplication.translate("MainWindow", u"MYRaf", None))
        self.actionImport.setText(QCoreApplication.translate("MainWindow", u"&Import files\u2026", None))
#if QT_CONFIG(shortcut)
        self.actionImport.setShortcut(QCoreApplication.translate("MainWindow", u"Ctrl+O", None))
#endif // QT_CONFIG(shortcut)
        self.menuFile.setTitle(QCoreApplication.translate("MainWindow", u"&File", None))
        self.dockFiles.setWindowTitle(QCoreApplication.translate("MainWindow", u"Files", None))
        ___qtreewidgetitem = self.fileTree.headerItem()
        ___qtreewidgetitem.setText(1, QCoreApplication.translate("MainWindow", u"Value", None))
        ___qtreewidgetitem.setText(0, QCoreApplication.translate("MainWindow", u"Name", None))
    # retranslateUi

