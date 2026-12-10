# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'hedit.ui'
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
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QCheckBox, QComboBox,
    QFormLayout, QHBoxLayout, QHeaderView, QLabel,
    QLineEdit, QPushButton, QSizePolicy, QSpacerItem,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

class Ui_Hedit(object):
    def setupUi(self, Hedit):
        if not Hedit.objectName():
            Hedit.setObjectName(u"Hedit")
        Hedit.resize(600, 560)
        Hedit.setMinimumSize(QSize(480, 400))
        self.layout = QVBoxLayout(Hedit)
        self.layout.setObjectName(u"layout")
        self.table = QTableWidget(Hedit)
        if (self.table.columnCount() < 3):
            self.table.setColumnCount(3)
        __qtablewidgetitem = QTableWidgetItem()
        self.table.setHorizontalHeaderItem(0, __qtablewidgetitem)
        __qtablewidgetitem1 = QTableWidgetItem()
        self.table.setHorizontalHeaderItem(1, __qtablewidgetitem1)
        __qtablewidgetitem2 = QTableWidgetItem()
        self.table.setHorizontalHeaderItem(2, __qtablewidgetitem2)
        self.table.setObjectName(u"table")
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setColumnCount(3)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.verticalHeader().setVisible(False)

        self.layout.addWidget(self.table)

        self.form = QFormLayout()
        self.form.setObjectName(u"form")
        self.keyLabel = QLabel(Hedit)
        self.keyLabel.setObjectName(u"keyLabel")

        self.form.setWidget(0, QFormLayout.ItemRole.LabelRole, self.keyLabel)

        self.key = QLineEdit(Hedit)
        self.key.setObjectName(u"key")
        self.key.setMaxLength(8)

        self.form.setWidget(0, QFormLayout.ItemRole.FieldRole, self.key)

        self.valueLabel = QLabel(Hedit)
        self.valueLabel.setObjectName(u"valueLabel")

        self.form.setWidget(1, QFormLayout.ItemRole.LabelRole, self.valueLabel)

        self.valueLayout = QHBoxLayout()
        self.valueLayout.setObjectName(u"valueLayout")
        self.value = QLineEdit(Hedit)
        self.value.setObjectName(u"value")
        self.value.setMaxLength(68)

        self.valueLayout.addWidget(self.value)

        self.source = QComboBox(Hedit)
        self.source.setObjectName(u"source")
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        sizePolicy.setHorizontalStretch(1)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.source.sizePolicy().hasHeightForWidth())
        self.source.setSizePolicy(sizePolicy)

        self.valueLayout.addWidget(self.source)

        self.fromKey = QCheckBox(Hedit)
        self.fromKey.setObjectName(u"fromKey")

        self.valueLayout.addWidget(self.fromKey)


        self.form.setLayout(1, QFormLayout.ItemRole.FieldRole, self.valueLayout)

        self.commentLabel = QLabel(Hedit)
        self.commentLabel.setObjectName(u"commentLabel")

        self.form.setWidget(2, QFormLayout.ItemRole.LabelRole, self.commentLabel)

        self.comment = QLineEdit(Hedit)
        self.comment.setObjectName(u"comment")
        self.comment.setMaxLength(68)

        self.form.setWidget(2, QFormLayout.ItemRole.FieldRole, self.comment)


        self.layout.addLayout(self.form)

        self.saveLayout = QHBoxLayout()
        self.saveLayout.setObjectName(u"saveLayout")
        self.summary = QLabel(Hedit)
        self.summary.setObjectName(u"summary")
        self.summary.setWordWrap(True)

        self.saveLayout.addWidget(self.summary)

        self.saveSpacer = QSpacerItem(0, 0, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.saveLayout.addItem(self.saveSpacer)

        self.deleteButton = QPushButton(Hedit)
        self.deleteButton.setObjectName(u"deleteButton")

        self.saveLayout.addWidget(self.deleteButton)

        self.saveButton = QPushButton(Hedit)
        self.saveButton.setObjectName(u"saveButton")

        self.saveLayout.addWidget(self.saveButton)


        self.layout.addLayout(self.saveLayout)

#if QT_CONFIG(shortcut)
        self.keyLabel.setBuddy(self.key)
        self.valueLabel.setBuddy(self.value)
        self.commentLabel.setBuddy(self.comment)
#endif // QT_CONFIG(shortcut)
        QWidget.setTabOrder(self.table, self.key)
        QWidget.setTabOrder(self.key, self.value)
        QWidget.setTabOrder(self.value, self.source)
        QWidget.setTabOrder(self.source, self.fromKey)
        QWidget.setTabOrder(self.fromKey, self.comment)
        QWidget.setTabOrder(self.comment, self.saveButton)
        QWidget.setTabOrder(self.saveButton, self.deleteButton)

        self.retranslateUi(Hedit)

        QMetaObject.connectSlotsByName(Hedit)
    # setupUi

    def retranslateUi(self, Hedit):
        Hedit.setWindowTitle(QCoreApplication.translate("Hedit", u"Hedit", None))
        ___qtablewidgetitem = self.table.horizontalHeaderItem(0)
        ___qtablewidgetitem.setText(QCoreApplication.translate("Hedit", u"Key", None))
        ___qtablewidgetitem1 = self.table.horizontalHeaderItem(1)
        ___qtablewidgetitem1.setText(QCoreApplication.translate("Hedit", u"Value", None))
        ___qtablewidgetitem2 = self.table.horizontalHeaderItem(2)
        ___qtablewidgetitem2.setText(QCoreApplication.translate("Hedit", u"Comment", None))
        self.keyLabel.setText(QCoreApplication.translate("Hedit", u"Key", None))
#if QT_CONFIG(tooltip)
        self.key.setToolTip(QCoreApplication.translate("Hedit", u"Up to 8 characters; click a row to edit that key", None))
#endif // QT_CONFIG(tooltip)
        self.valueLabel.setText(QCoreApplication.translate("Hedit", u"Value", None))
#if QT_CONFIG(tooltip)
        self.value.setToolTip(QCoreApplication.translate("Hedit", u"Numbers and true/false are stored as such; anything else as text", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.source.setToolTip(QCoreApplication.translate("Hedit", u"Each file gets this key's value from its own header", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.fromKey.setToolTip(QCoreApplication.translate("Hedit", u"Take the value from another key (IRAF's (keyword))", None))
#endif // QT_CONFIG(tooltip)
        self.fromKey.setText(QCoreApplication.translate("Hedit", u"Value from key", None))
        self.commentLabel.setText(QCoreApplication.translate("Hedit", u"Comment", None))
#if QT_CONFIG(tooltip)
        self.deleteButton.setToolTip(QCoreApplication.translate("Hedit", u"Remove the selected keys from every file (Delete)", None))
#endif // QT_CONFIG(tooltip)
        self.deleteButton.setText(QCoreApplication.translate("Hedit", u"Delete", None))
#if QT_CONFIG(tooltip)
        self.saveButton.setToolTip(QCoreApplication.translate("Hedit", u"Add the key to every file, or update it (Enter)", None))
#endif // QT_CONFIG(tooltip)
        self.saveButton.setText(QCoreApplication.translate("Hedit", u"Add/Update", None))
    # retranslateUi

