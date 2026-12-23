# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'observatories.ui'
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
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QFormLayout, QHBoxLayout,
    QHeaderView, QLabel, QLineEdit, QPushButton,
    QSizePolicy, QSpacerItem, QTreeWidget, QTreeWidgetItem,
    QVBoxLayout, QWidget)

class Ui_Observatories(object):
    def setupUi(self, Observatories):
        if not Observatories.objectName():
            Observatories.setObjectName(u"Observatories")
        self.observatoriesLayout = QHBoxLayout(Observatories)
        self.observatoriesLayout.setObjectName(u"observatoriesLayout")
        self.listLayout = QVBoxLayout()
        self.listLayout.setObjectName(u"listLayout")
        self.filter = QLineEdit(Observatories)
        self.filter.setObjectName(u"filter")

        self.listLayout.addWidget(self.filter)

        self.places = QTreeWidget(Observatories)
        self.places.setObjectName(u"places")
        self.places.setContextMenuPolicy(Qt.ContextMenuPolicy.ActionsContextMenu)
        self.places.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.places.setRootIsDecorated(False)
        self.places.setIndentation(12)
        self.places.setHeaderHidden(True)

        self.listLayout.addWidget(self.places)


        self.observatoriesLayout.addLayout(self.listLayout)

        self.placeLayout = QVBoxLayout()
        self.placeLayout.setObjectName(u"placeLayout")
        self.fieldsLayout = QFormLayout()
        self.fieldsLayout.setObjectName(u"fieldsLayout")
        self.fieldsLayout.setContentsMargins(0, 0, 0, 0)
        self.nameLabel = QLabel(Observatories)
        self.nameLabel.setObjectName(u"nameLabel")

        self.fieldsLayout.setWidget(0, QFormLayout.ItemRole.LabelRole, self.nameLabel)

        self.nameEdit = QLineEdit(Observatories)
        self.nameEdit.setObjectName(u"nameEdit")

        self.fieldsLayout.setWidget(0, QFormLayout.ItemRole.FieldRole, self.nameEdit)

        self.latitudeLabel = QLabel(Observatories)
        self.latitudeLabel.setObjectName(u"latitudeLabel")

        self.fieldsLayout.setWidget(1, QFormLayout.ItemRole.LabelRole, self.latitudeLabel)

        self.latitudeLayout = QHBoxLayout()
        self.latitudeLayout.setObjectName(u"latitudeLayout")
        self.latitude = QLineEdit(Observatories)
        self.latitude.setObjectName(u"latitude")

        self.latitudeLayout.addWidget(self.latitude)

        self.latitudeUnit = QLabel(Observatories)
        self.latitudeUnit.setObjectName(u"latitudeUnit")
        self.latitudeUnit.setMinimumSize(QSize(48, 0))

        self.latitudeLayout.addWidget(self.latitudeUnit)


        self.fieldsLayout.setLayout(1, QFormLayout.ItemRole.FieldRole, self.latitudeLayout)

        self.longitudeLabel = QLabel(Observatories)
        self.longitudeLabel.setObjectName(u"longitudeLabel")

        self.fieldsLayout.setWidget(2, QFormLayout.ItemRole.LabelRole, self.longitudeLabel)

        self.longitudeLayout = QHBoxLayout()
        self.longitudeLayout.setObjectName(u"longitudeLayout")
        self.longitude = QLineEdit(Observatories)
        self.longitude.setObjectName(u"longitude")

        self.longitudeLayout.addWidget(self.longitude)

        self.longitudeUnit = QLabel(Observatories)
        self.longitudeUnit.setObjectName(u"longitudeUnit")
        self.longitudeUnit.setMinimumSize(QSize(48, 0))

        self.longitudeLayout.addWidget(self.longitudeUnit)


        self.fieldsLayout.setLayout(2, QFormLayout.ItemRole.FieldRole, self.longitudeLayout)

        self.elevationLabel = QLabel(Observatories)
        self.elevationLabel.setObjectName(u"elevationLabel")

        self.fieldsLayout.setWidget(3, QFormLayout.ItemRole.LabelRole, self.elevationLabel)

        self.elevationLayout = QHBoxLayout()
        self.elevationLayout.setObjectName(u"elevationLayout")
        self.elevation = QLineEdit(Observatories)
        self.elevation.setObjectName(u"elevation")

        self.elevationLayout.addWidget(self.elevation)

        self.elevationUnit = QLabel(Observatories)
        self.elevationUnit.setObjectName(u"elevationUnit")
        self.elevationUnit.setMinimumSize(QSize(48, 0))

        self.elevationLayout.addWidget(self.elevationUnit)


        self.fieldsLayout.setLayout(3, QFormLayout.ItemRole.FieldRole, self.elevationLayout)


        self.placeLayout.addLayout(self.fieldsLayout)

        self.note = QLabel(Observatories)
        self.note.setObjectName(u"note")
        self.note.setWordWrap(True)

        self.placeLayout.addWidget(self.note)

        self.buttonLayout = QHBoxLayout()
        self.buttonLayout.setObjectName(u"buttonLayout")
        self.newButton = QPushButton(Observatories)
        self.newButton.setObjectName(u"newButton")

        self.buttonLayout.addWidget(self.newButton)

        self.removeButton = QPushButton(Observatories)
        self.removeButton.setObjectName(u"removeButton")

        self.buttonLayout.addWidget(self.removeButton)

        self.buttonSpacer = QSpacerItem(0, 0, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.buttonLayout.addItem(self.buttonSpacer)

        self.saveButton = QPushButton(Observatories)
        self.saveButton.setObjectName(u"saveButton")

        self.buttonLayout.addWidget(self.saveButton)


        self.placeLayout.addLayout(self.buttonLayout)

        self.placeSpacer = QSpacerItem(0, 0, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.placeLayout.addItem(self.placeSpacer)


        self.observatoriesLayout.addLayout(self.placeLayout)

        self.observatoriesLayout.setStretch(0, 1)
        self.observatoriesLayout.setStretch(1, 1)
#if QT_CONFIG(shortcut)
        self.nameLabel.setBuddy(self.nameEdit)
        self.latitudeLabel.setBuddy(self.latitude)
        self.longitudeLabel.setBuddy(self.longitude)
        self.elevationLabel.setBuddy(self.elevation)
#endif // QT_CONFIG(shortcut)

        self.retranslateUi(Observatories)

        QMetaObject.connectSlotsByName(Observatories)
    # setupUi

    def retranslateUi(self, Observatories):
#if QT_CONFIG(tooltip)
        self.filter.setToolTip(QCoreApplication.translate("Observatories", u"Show only the names with this text", None))
#endif // QT_CONFIG(tooltip)
        self.filter.setPlaceholderText(QCoreApplication.translate("Observatories", u"Filter: part of a name", None))
        ___qtreewidgetitem = self.places.headerItem()
        ___qtreewidgetitem.setText(0, QCoreApplication.translate("Observatories", u"Name", None))
        self.nameLabel.setText(QCoreApplication.translate("Observatories", u"Name", None))
#if QT_CONFIG(tooltip)
        self.nameEdit.setToolTip(QCoreApplication.translate("Observatories", u"What the header calculator and the myraf command call it", None))
#endif // QT_CONFIG(tooltip)
        self.latitudeLabel.setText(QCoreApplication.translate("Observatories", u"Latitude", None))
#if QT_CONFIG(tooltip)
        self.latitude.setToolTip(QCoreApplication.translate("Observatories", u"In degrees, such as 36.8244; negative south of the equator", None))
#endif // QT_CONFIG(tooltip)
        self.latitudeUnit.setText(QCoreApplication.translate("Observatories", u"\u00b0 north", None))
        self.longitudeLabel.setText(QCoreApplication.translate("Observatories", u"Longitude", None))
#if QT_CONFIG(tooltip)
        self.longitude.setToolTip(QCoreApplication.translate("Observatories", u"In degrees, such as 30.3356; negative west of Greenwich, or 0 to 360 to the east", None))
#endif // QT_CONFIG(tooltip)
        self.longitudeUnit.setText(QCoreApplication.translate("Observatories", u"\u00b0 east", None))
        self.elevationLabel.setText(QCoreApplication.translate("Observatories", u"Height", None))
#if QT_CONFIG(tooltip)
        self.elevation.setToolTip(QCoreApplication.translate("Observatories", u"In metres above sea level", None))
#endif // QT_CONFIG(tooltip)
        self.elevation.setPlaceholderText(QCoreApplication.translate("Observatories", u"0", None))
        self.elevationUnit.setText(QCoreApplication.translate("Observatories", u"m", None))
        self.newButton.setText(QCoreApplication.translate("Observatories", u"New", None))
#if QT_CONFIG(tooltip)
        self.newButton.setToolTip(QCoreApplication.translate("Observatories", u"Empty the fields for another observatory", None))
#endif // QT_CONFIG(tooltip)
        self.removeButton.setText(QCoreApplication.translate("Observatories", u"Remove", None))
#if QT_CONFIG(tooltip)
        self.removeButton.setToolTip(QCoreApplication.translate("Observatories", u"Remove this observatory from yours (Del in the list)", None))
#endif // QT_CONFIG(tooltip)
        self.saveButton.setText(QCoreApplication.translate("Observatories", u"Add", None))
#if QT_CONFIG(tooltip)
        self.saveButton.setToolTip(QCoreApplication.translate("Observatories", u"Keep this observatory as one of yours", None))
#endif // QT_CONFIG(tooltip)
        pass
    # retranslateUi

