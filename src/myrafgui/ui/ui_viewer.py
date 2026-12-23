# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'viewer.ui'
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
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QFrame,
    QGridLayout, QHBoxLayout, QLabel, QLayout,
    QSizePolicy, QSlider, QSpacerItem, QSpinBox,
    QStackedWidget, QToolButton, QVBoxLayout, QWidget)

from myrafgui.widgets import ElidedLabel

class Ui_Viewer(object):
    def setupUi(self, Viewer):
        if not Viewer.objectName():
            Viewer.setObjectName(u"Viewer")
        Viewer.resize(820, 720)
        self.layout = QVBoxLayout(Viewer)
        self.layout.setObjectName(u"layout")
        self.layout.setSizeConstraint(QLayout.SizeConstraint.SetNoConstraint)
        self.infoHost = QWidget(Viewer)
        self.infoHost.setObjectName(u"infoHost")
        self.info = QGridLayout(self.infoHost)
        self.info.setObjectName(u"info")
        self.info.setVerticalSpacing(2)
        self.info.setContentsMargins(0, 0, 0, 0)
        self.fileValueLabel = QLabel(self.infoHost)
        self.fileValueLabel.setObjectName(u"fileValueLabel")

        self.info.addWidget(self.fileValueLabel, 0, 0, 1, 1)

        self.fileValue = ElidedLabel(self.infoHost)
        self.fileValue.setObjectName(u"fileValue")
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.fileValue.sizePolicy().hasHeightForWidth())
        self.fileValue.setSizePolicy(sizePolicy)
        self.fileValue.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

        self.info.addWidget(self.fileValue, 0, 1, 1, 3)

        self.objectValueLabel = QLabel(self.infoHost)
        self.objectValueLabel.setObjectName(u"objectValueLabel")

        self.info.addWidget(self.objectValueLabel, 1, 0, 1, 1)

        self.objectValue = ElidedLabel(self.infoHost)
        self.objectValue.setObjectName(u"objectValue")
        self.objectValue.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

        self.info.addWidget(self.objectValue, 1, 1, 1, 1)

        self.valueValueLabel = QLabel(self.infoHost)
        self.valueValueLabel.setObjectName(u"valueValueLabel")

        self.info.addWidget(self.valueValueLabel, 2, 0, 1, 1)

        self.valueValue = QLabel(self.infoHost)
        self.valueValue.setObjectName(u"valueValue")
        self.valueValue.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

        self.info.addWidget(self.valueValue, 2, 1, 1, 1)

        self.wcsValueLabel = QLabel(self.infoHost)
        self.wcsValueLabel.setObjectName(u"wcsValueLabel")

        self.info.addWidget(self.wcsValueLabel, 3, 0, 1, 1)

        self.wcsValue = QLabel(self.infoHost)
        self.wcsValue.setObjectName(u"wcsValue")
        self.wcsValue.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

        self.info.addWidget(self.wcsValue, 3, 1, 1, 1)

        self.imageValueLabel = QLabel(self.infoHost)
        self.imageValueLabel.setObjectName(u"imageValueLabel")

        self.info.addWidget(self.imageValueLabel, 4, 0, 1, 1)

        self.imageValue = QLabel(self.infoHost)
        self.imageValue.setObjectName(u"imageValue")
        self.imageValue.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

        self.info.addWidget(self.imageValue, 4, 1, 1, 1)

        self.viewValueLabel = QLabel(self.infoHost)
        self.viewValueLabel.setObjectName(u"viewValueLabel")

        self.info.addWidget(self.viewValueLabel, 5, 0, 1, 1)

        self.viewValue = QLabel(self.infoHost)
        self.viewValue.setObjectName(u"viewValue")
        self.viewValue.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

        self.info.addWidget(self.viewValue, 5, 1, 1, 1)

        self.frameValueLabel = QLabel(self.infoHost)
        self.frameValueLabel.setObjectName(u"frameValueLabel")

        self.info.addWidget(self.frameValueLabel, 6, 0, 1, 1)

        self.frameValue = QLabel(self.infoHost)
        self.frameValue.setObjectName(u"frameValue")
        self.frameValue.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

        self.info.addWidget(self.frameValue, 6, 1, 1, 1)

        self.pannerHost = QFrame(self.infoHost)
        self.pannerHost.setObjectName(u"pannerHost")
        self.pannerHost.setMinimumSize(QSize(146, 146))
        self.pannerHost.setMaximumSize(QSize(146, 146))
        self.pannerHost.setFrameShape(QFrame.Shape.StyledPanel)
        self.pannerHostLayout = QVBoxLayout(self.pannerHost)
        self.pannerHostLayout.setObjectName(u"pannerHostLayout")
        self.pannerHostLayout.setContentsMargins(0, 0, 0, 0)

        self.info.addWidget(self.pannerHost, 1, 2, 6, 1, Qt.AlignmentFlag.AlignTop)

        self.magnifierHost = QFrame(self.infoHost)
        self.magnifierHost.setObjectName(u"magnifierHost")
        self.magnifierHost.setMinimumSize(QSize(146, 146))
        self.magnifierHost.setMaximumSize(QSize(146, 146))
        self.magnifierHost.setFrameShape(QFrame.Shape.StyledPanel)
        self.magnifierHostLayout = QVBoxLayout(self.magnifierHost)
        self.magnifierHostLayout.setObjectName(u"magnifierHostLayout")
        self.magnifierHostLayout.setContentsMargins(0, 0, 0, 0)

        self.info.addWidget(self.magnifierHost, 1, 3, 6, 1, Qt.AlignmentFlag.AlignTop)

        self.info.setColumnStretch(1, 1)

        self.layout.addWidget(self.infoHost)

        self.buttonsHost = QWidget(Viewer)
        self.buttonsHost.setObjectName(u"buttonsHost")
        self.buttonsHostLayout = QVBoxLayout(self.buttonsHost)
        self.buttonsHostLayout.setObjectName(u"buttonsHostLayout")
        self.buttonsHostLayout.setContentsMargins(0, 0, 0, 0)
        self.groupLayout = QHBoxLayout()
        self.groupLayout.setObjectName(u"groupLayout")
        self.groupLayout.setContentsMargins(0, 0, 0, 0)
        self.groupCompare = QToolButton(self.buttonsHost)
        self.groupCompare.setObjectName(u"groupCompare")
        self.groupCompare.setCheckable(True)

        self.groupLayout.addWidget(self.groupCompare)

        self.groupFrame = QToolButton(self.buttonsHost)
        self.groupFrame.setObjectName(u"groupFrame")
        self.groupFrame.setCheckable(True)

        self.groupLayout.addWidget(self.groupFrame)

        self.groupZoom = QToolButton(self.buttonsHost)
        self.groupZoom.setObjectName(u"groupZoom")
        self.groupZoom.setCheckable(True)

        self.groupLayout.addWidget(self.groupZoom)

        self.groupScale = QToolButton(self.buttonsHost)
        self.groupScale.setObjectName(u"groupScale")
        self.groupScale.setCheckable(True)

        self.groupLayout.addWidget(self.groupScale)

        self.groupColor = QToolButton(self.buttonsHost)
        self.groupColor.setObjectName(u"groupColor")
        self.groupColor.setCheckable(True)

        self.groupLayout.addWidget(self.groupColor)

        self.groupRegion = QToolButton(self.buttonsHost)
        self.groupRegion.setObjectName(u"groupRegion")
        self.groupRegion.setCheckable(True)

        self.groupLayout.addWidget(self.groupRegion)

        self.groupAnalysis = QToolButton(self.buttonsHost)
        self.groupAnalysis.setObjectName(u"groupAnalysis")
        self.groupAnalysis.setCheckable(True)

        self.groupLayout.addWidget(self.groupAnalysis)

        self.groupSpacer = QSpacerItem(0, 0, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.groupLayout.addItem(self.groupSpacer)


        self.buttonsHostLayout.addLayout(self.groupLayout)

        self.buttons = QStackedWidget(self.buttonsHost)
        self.buttons.setObjectName(u"buttons")
        self.framePage = QWidget()
        self.framePage.setObjectName(u"framePage")
        self.framePageLayout = QVBoxLayout(self.framePage)
        self.framePageLayout.setObjectName(u"framePageLayout")
        self.framePageLayout.setContentsMargins(0, 0, 0, 0)
        self.frameRow = QHBoxLayout()
        self.frameRow.setObjectName(u"frameRow")
        self.frameNav = QHBoxLayout()
        self.frameNav.setObjectName(u"frameNav")
        self.frameNav.setContentsMargins(0, 0, 0, 0)
        self.first = QToolButton(self.framePage)
        self.first.setObjectName(u"first")

        self.frameNav.addWidget(self.first)

        self.previous = QToolButton(self.framePage)
        self.previous.setObjectName(u"previous")

        self.frameNav.addWidget(self.previous)

        self.next = QToolButton(self.framePage)
        self.next.setObjectName(u"next")

        self.frameNav.addWidget(self.next)

        self.last = QToolButton(self.framePage)
        self.last.setObjectName(u"last")

        self.frameNav.addWidget(self.last)


        self.frameRow.addLayout(self.frameNav)

        self.play = QToolButton(self.framePage)
        self.play.setObjectName(u"play")
        self.play.setCheckable(True)

        self.frameRow.addWidget(self.play)

        self.blink = QToolButton(self.framePage)
        self.blink.setObjectName(u"blink")
        self.blink.setCheckable(True)

        self.frameRow.addWidget(self.blink)

        self.frame = QSlider(self.framePage)
        self.frame.setObjectName(u"frame")
        self.frame.setOrientation(Qt.Orientation.Horizontal)

        self.frameRow.addWidget(self.frame)

        self.frameLabel = QLabel(self.framePage)
        self.frameLabel.setObjectName(u"frameLabel")

        self.frameRow.addWidget(self.frameLabel)

        self.fps = QSpinBox(self.framePage)
        self.fps.setObjectName(u"fps")
        self.fps.setMinimum(1)
        self.fps.setMaximum(60)

        self.frameRow.addWidget(self.fps)

        self.loop = QCheckBox(self.framePage)
        self.loop.setObjectName(u"loop")
        self.loop.setChecked(True)

        self.frameRow.addWidget(self.loop, 0, Qt.AlignmentFlag.AlignVCenter)

        self.frameSpacer = QSpacerItem(0, 0, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.frameRow.addItem(self.frameSpacer)

        self.frameRow.setStretch(3, 1)

        self.framePageLayout.addLayout(self.frameRow)

        self.sliderRow = QHBoxLayout()
        self.sliderRow.setObjectName(u"sliderRow")

        self.framePageLayout.addLayout(self.sliderRow)

        self.buttons.addWidget(self.framePage)
        self.zoomPage = QWidget()
        self.zoomPage.setObjectName(u"zoomPage")
        self.zoomPageLayout = QHBoxLayout(self.zoomPage)
        self.zoomPageLayout.setObjectName(u"zoomPageLayout")
        self.zoomPageLayout.setContentsMargins(0, 0, 0, 0)
        self.zoomNav = QHBoxLayout()
        self.zoomNav.setObjectName(u"zoomNav")
        self.zoomNav.setContentsMargins(0, 0, 0, 0)
        self.fit = QToolButton(self.zoomPage)
        self.fit.setObjectName(u"fit")

        self.zoomNav.addWidget(self.fit)

        self.oneToOne = QToolButton(self.zoomPage)
        self.oneToOne.setObjectName(u"oneToOne")

        self.zoomNav.addWidget(self.oneToOne)

        self.zoomIn = QToolButton(self.zoomPage)
        self.zoomIn.setObjectName(u"zoomIn")

        self.zoomNav.addWidget(self.zoomIn)

        self.zoomOut = QToolButton(self.zoomPage)
        self.zoomOut.setObjectName(u"zoomOut")

        self.zoomNav.addWidget(self.zoomOut)


        self.zoomPageLayout.addLayout(self.zoomNav)

        self.turnNav = QHBoxLayout()
        self.turnNav.setObjectName(u"turnNav")
        self.turnNav.setContentsMargins(0, 0, 0, 0)
        self.rotate90 = QToolButton(self.zoomPage)
        self.rotate90.setObjectName(u"rotate90")

        self.turnNav.addWidget(self.rotate90)

        self.flipX = QToolButton(self.zoomPage)
        self.flipX.setObjectName(u"flipX")
        self.flipX.setCheckable(True)

        self.turnNav.addWidget(self.flipX)

        self.flipY = QToolButton(self.zoomPage)
        self.flipY.setObjectName(u"flipY")
        self.flipY.setCheckable(True)

        self.turnNav.addWidget(self.flipY)


        self.zoomPageLayout.addLayout(self.turnNav)

        self.reset = QToolButton(self.zoomPage)
        self.reset.setObjectName(u"reset")

        self.zoomPageLayout.addWidget(self.reset)

        self.zoomSpacer = QSpacerItem(0, 0, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.zoomPageLayout.addItem(self.zoomSpacer)

        self.buttons.addWidget(self.zoomPage)
        self.scalePage = QWidget()
        self.scalePage.setObjectName(u"scalePage")
        self.scalePageLayout = QVBoxLayout(self.scalePage)
        self.scalePageLayout.setObjectName(u"scalePageLayout")
        self.scalePageLayout.setContentsMargins(0, 0, 0, 0)
        self.scaleRow = QHBoxLayout()
        self.scaleRow.setObjectName(u"scaleRow")
        self.scaleButtons = QHBoxLayout()
        self.scaleButtons.setObjectName(u"scaleButtons")
        self.scaleButtons.setContentsMargins(0, 0, 0, 0)

        self.scaleRow.addLayout(self.scaleButtons)

        self.scaleSpacer = QSpacerItem(0, 0, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.scaleRow.addItem(self.scaleSpacer)


        self.scalePageLayout.addLayout(self.scaleRow)

        self.limitRow = QHBoxLayout()
        self.limitRow.setObjectName(u"limitRow")
        self.limitButtons = QHBoxLayout()
        self.limitButtons.setObjectName(u"limitButtons")
        self.limitButtons.setContentsMargins(0, 0, 0, 0)

        self.limitRow.addLayout(self.limitButtons)

        self.perFrame = QCheckBox(self.scalePage)
        self.perFrame.setObjectName(u"perFrame")
        self.perFrame.setChecked(False)

        self.limitRow.addWidget(self.perFrame, 0, Qt.AlignmentFlag.AlignVCenter)

        self.limitSpacer = QSpacerItem(0, 0, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.limitRow.addItem(self.limitSpacer)


        self.scalePageLayout.addLayout(self.limitRow)

        self.buttons.addWidget(self.scalePage)
        self.colorPage = QWidget()
        self.colorPage.setObjectName(u"colorPage")
        self.colorPageLayout = QVBoxLayout(self.colorPage)
        self.colorPageLayout.setObjectName(u"colorPageLayout")
        self.colorPageLayout.setContentsMargins(0, 0, 0, 0)
        self.colorRow = QHBoxLayout()
        self.colorRow.setObjectName(u"colorRow")
        self.colorButtons = QHBoxLayout()
        self.colorButtons.setObjectName(u"colorButtons")
        self.colorButtons.setContentsMargins(0, 0, 0, 0)

        self.colorRow.addLayout(self.colorButtons)

        self.colorSpacer = QSpacerItem(0, 0, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.colorRow.addItem(self.colorSpacer)


        self.colorPageLayout.addLayout(self.colorRow)

        self.mapRow = QHBoxLayout()
        self.mapRow.setObjectName(u"mapRow")
        self.colorMap = QComboBox(self.colorPage)
        self.colorMap.setObjectName(u"colorMap")

        self.mapRow.addWidget(self.colorMap)

        self.invert = QCheckBox(self.colorPage)
        self.invert.setObjectName(u"invert")
        self.invert.setChecked(False)

        self.mapRow.addWidget(self.invert, 0, Qt.AlignmentFlag.AlignVCenter)

        self.mapSpacer = QSpacerItem(0, 0, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.mapRow.addItem(self.mapSpacer)


        self.colorPageLayout.addLayout(self.mapRow)

        self.buttons.addWidget(self.colorPage)
        self.regionPage = QWidget()
        self.regionPage.setObjectName(u"regionPage")
        self.regionPageLayout = QVBoxLayout(self.regionPage)
        self.regionPageLayout.setObjectName(u"regionPageLayout")
        self.regionPageLayout.setContentsMargins(0, 0, 0, 0)
        self.regionRow = QHBoxLayout()
        self.regionRow.setObjectName(u"regionRow")
        self.regionButtons = QHBoxLayout()
        self.regionButtons.setObjectName(u"regionButtons")

        self.regionRow.addLayout(self.regionButtons)

        self.regionSpacer = QSpacerItem(0, 0, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.regionRow.addItem(self.regionSpacer)


        self.regionPageLayout.addLayout(self.regionRow)

        self.moreRegionRow = QHBoxLayout()
        self.moreRegionRow.setObjectName(u"moreRegionRow")
        self.moreRegionButtons = QHBoxLayout()
        self.moreRegionButtons.setObjectName(u"moreRegionButtons")

        self.moreRegionRow.addLayout(self.moreRegionButtons)

        self.moreRegionSpacer = QSpacerItem(0, 0, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.moreRegionRow.addItem(self.moreRegionSpacer)


        self.regionPageLayout.addLayout(self.moreRegionRow)

        self.buttons.addWidget(self.regionPage)
        self.analysisPage = QWidget()
        self.analysisPage.setObjectName(u"analysisPage")
        self.analysisPageLayout = QHBoxLayout(self.analysisPage)
        self.analysisPageLayout.setObjectName(u"analysisPageLayout")
        self.analysisPageLayout.setContentsMargins(0, 0, 0, 0)
        self.analysisNote = QLabel(self.analysisPage)
        self.analysisNote.setObjectName(u"analysisNote")

        self.analysisPageLayout.addWidget(self.analysisNote)

        self.buttons.addWidget(self.analysisPage)
        self.comparePage = QWidget()
        self.comparePage.setObjectName(u"comparePage")
        self.comparePageLayout = QHBoxLayout(self.comparePage)
        self.comparePageLayout.setObjectName(u"comparePageLayout")
        self.comparePageLayout.setContentsMargins(0, 0, 0, 0)
        self.swap = QToolButton(self.comparePage)
        self.swap.setObjectName(u"swap")

        self.comparePageLayout.addWidget(self.swap)

        self.difference = QToolButton(self.comparePage)
        self.difference.setObjectName(u"difference")
        self.difference.setCheckable(True)

        self.comparePageLayout.addWidget(self.difference)

        self.compareSpacer = QSpacerItem(0, 0, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.comparePageLayout.addItem(self.compareSpacer)

        self.buttons.addWidget(self.comparePage)

        self.buttonsHostLayout.addWidget(self.buttons)


        self.layout.addWidget(self.buttonsHost)

        self.pickBar = QWidget(Viewer)
        self.pickBar.setObjectName(u"pickBar")
        self.pickBarLayout = QHBoxLayout(self.pickBar)
        self.pickBarLayout.setObjectName(u"pickBarLayout")
        self.pickBarLayout.setContentsMargins(10, 3, 3, 3)
        self.pickLabel = QLabel(self.pickBar)
        self.pickLabel.setObjectName(u"pickLabel")
        sizePolicy1 = QSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        sizePolicy1.setHorizontalStretch(1)
        sizePolicy1.setVerticalStretch(0)
        sizePolicy1.setHeightForWidth(self.pickLabel.sizePolicy().hasHeightForWidth())
        self.pickLabel.setSizePolicy(sizePolicy1)

        self.pickBarLayout.addWidget(self.pickLabel)

        self.pickDone = QToolButton(self.pickBar)
        self.pickDone.setObjectName(u"pickDone")

        self.pickBarLayout.addWidget(self.pickDone)


        self.layout.addWidget(self.pickBar)

        self.canvasHost = QFrame(Viewer)
        self.canvasHost.setObjectName(u"canvasHost")
        sizePolicy2 = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        sizePolicy2.setHorizontalStretch(0)
        sizePolicy2.setVerticalStretch(1)
        sizePolicy2.setHeightForWidth(self.canvasHost.sizePolicy().hasHeightForWidth())
        self.canvasHost.setSizePolicy(sizePolicy2)
        self.canvasHostLayout = QVBoxLayout(self.canvasHost)
        self.canvasHostLayout.setObjectName(u"canvasHostLayout")
        self.canvasHostLayout.setContentsMargins(0, 0, 0, 0)

        self.layout.addWidget(self.canvasHost)

        self.colorbarHost = QFrame(Viewer)
        self.colorbarHost.setObjectName(u"colorbarHost")
        self.colorbarHost.setMinimumSize(QSize(0, 40))
        self.colorbarHost.setMaximumSize(QSize(16777215, 40))
        self.colorbarHostLayout = QVBoxLayout(self.colorbarHost)
        self.colorbarHostLayout.setObjectName(u"colorbarHostLayout")
        self.colorbarHostLayout.setContentsMargins(0, 0, 0, 0)

        self.layout.addWidget(self.colorbarHost)


        self.retranslateUi(Viewer)

        QMetaObject.connectSlotsByName(Viewer)
    # setupUi

    def retranslateUi(self, Viewer):
        Viewer.setWindowTitle(QCoreApplication.translate("Viewer", u"Display", None))
        self.fileValueLabel.setText(QCoreApplication.translate("Viewer", u"File", None))
        self.objectValueLabel.setText(QCoreApplication.translate("Viewer", u"Object", None))
        self.valueValueLabel.setText(QCoreApplication.translate("Viewer", u"Value", None))
        self.wcsValueLabel.setText(QCoreApplication.translate("Viewer", u"WCS", None))
        self.imageValueLabel.setText(QCoreApplication.translate("Viewer", u"Image", None))
        self.viewValueLabel.setText(QCoreApplication.translate("Viewer", u"View", None))
#if QT_CONFIG(tooltip)
        self.viewValue.setToolTip(QCoreApplication.translate("Viewer", u"Pixels of the screen for one of the image; the angle is counter-clockwise", None))
#endif // QT_CONFIG(tooltip)
        self.frameValueLabel.setText(QCoreApplication.translate("Viewer", u"Frame", None))
        self.groupCompare.setText(QCoreApplication.translate("Viewer", u"compare", None))
#if QT_CONFIG(tooltip)
        self.groupCompare.setToolTip(QCoreApplication.translate("Viewer", u"Show the compare buttons", None))
#endif // QT_CONFIG(tooltip)
        self.groupFrame.setText(QCoreApplication.translate("Viewer", u"frame", None))
#if QT_CONFIG(tooltip)
        self.groupFrame.setToolTip(QCoreApplication.translate("Viewer", u"Show the frame buttons", None))
#endif // QT_CONFIG(tooltip)
        self.groupZoom.setText(QCoreApplication.translate("Viewer", u"zoom", None))
#if QT_CONFIG(tooltip)
        self.groupZoom.setToolTip(QCoreApplication.translate("Viewer", u"Show the zoom buttons", None))
#endif // QT_CONFIG(tooltip)
        self.groupScale.setText(QCoreApplication.translate("Viewer", u"scale", None))
#if QT_CONFIG(tooltip)
        self.groupScale.setToolTip(QCoreApplication.translate("Viewer", u"Show the scale buttons", None))
#endif // QT_CONFIG(tooltip)
        self.groupColor.setText(QCoreApplication.translate("Viewer", u"color", None))
#if QT_CONFIG(tooltip)
        self.groupColor.setToolTip(QCoreApplication.translate("Viewer", u"Show the color buttons", None))
#endif // QT_CONFIG(tooltip)
        self.groupRegion.setText(QCoreApplication.translate("Viewer", u"region", None))
#if QT_CONFIG(tooltip)
        self.groupRegion.setToolTip(QCoreApplication.translate("Viewer", u"Show the region buttons", None))
#endif // QT_CONFIG(tooltip)
        self.groupAnalysis.setText(QCoreApplication.translate("Viewer", u"analysis", None))
#if QT_CONFIG(tooltip)
        self.groupAnalysis.setToolTip(QCoreApplication.translate("Viewer", u"Show the analysis buttons", None))
#endif // QT_CONFIG(tooltip)
        self.first.setText(QCoreApplication.translate("Viewer", u"|\u25c0", None))
#if QT_CONFIG(tooltip)
        self.first.setToolTip(QCoreApplication.translate("Viewer", u"First frame (Ctrl+Left)", None))
#endif // QT_CONFIG(tooltip)
        self.previous.setText(QCoreApplication.translate("Viewer", u"\u25c0", None))
#if QT_CONFIG(tooltip)
        self.previous.setToolTip(QCoreApplication.translate("Viewer", u"Previous frame (Left)", None))
#endif // QT_CONFIG(tooltip)
        self.next.setText(QCoreApplication.translate("Viewer", u"\u25b6|", None))
#if QT_CONFIG(tooltip)
        self.next.setToolTip(QCoreApplication.translate("Viewer", u"Next frame (Right)", None))
#endif // QT_CONFIG(tooltip)
        self.last.setText(QCoreApplication.translate("Viewer", u"\u25b6\u25b6|", None))
#if QT_CONFIG(tooltip)
        self.last.setToolTip(QCoreApplication.translate("Viewer", u"Last frame (Ctrl+Right)", None))
#endif // QT_CONFIG(tooltip)
        self.play.setText(QCoreApplication.translate("Viewer", u"\u25b6", None))
#if QT_CONFIG(tooltip)
        self.play.setToolTip(QCoreApplication.translate("Viewer", u"Play or pause (Space)", None))
#endif // QT_CONFIG(tooltip)
        self.blink.setText(QCoreApplication.translate("Viewer", u"blink", None))
#if QT_CONFIG(tooltip)
        self.blink.setToolTip(QCoreApplication.translate("Viewer", u"Switch between this frame and the next (B)", None))
#endif // QT_CONFIG(tooltip)
        self.frameLabel.setText(QCoreApplication.translate("Viewer", u"1 / 1", None))
        self.fps.setSuffix(QCoreApplication.translate("Viewer", u" fps", None))
        self.loop.setText(QCoreApplication.translate("Viewer", u"Loop", None))
#if QT_CONFIG(tooltip)
        self.loop.setToolTip(QCoreApplication.translate("Viewer", u"Start again after the last frame", None))
#endif // QT_CONFIG(tooltip)
        self.fit.setText(QCoreApplication.translate("Viewer", u"fit", None))
#if QT_CONFIG(tooltip)
        self.fit.setToolTip(QCoreApplication.translate("Viewer", u"Fit the image to the window (Home)", None))
#endif // QT_CONFIG(tooltip)
        self.oneToOne.setText(QCoreApplication.translate("Viewer", u"1:1", None))
#if QT_CONFIG(tooltip)
        self.oneToOne.setToolTip(QCoreApplication.translate("Viewer", u"One image pixel per screen pixel", None))
#endif // QT_CONFIG(tooltip)
        self.zoomIn.setText(QCoreApplication.translate("Viewer", u"in", None))
#if QT_CONFIG(tooltip)
        self.zoomIn.setToolTip(QCoreApplication.translate("Viewer", u"Zoom in, x2 (+)", None))
#endif // QT_CONFIG(tooltip)
        self.zoomOut.setText(QCoreApplication.translate("Viewer", u"out", None))
#if QT_CONFIG(tooltip)
        self.zoomOut.setToolTip(QCoreApplication.translate("Viewer", u"Zoom out, /2 (-)", None))
#endif // QT_CONFIG(tooltip)
        self.rotate90.setText(QCoreApplication.translate("Viewer", u"\u21bb90", None))
#if QT_CONFIG(tooltip)
        self.rotate90.setToolTip(QCoreApplication.translate("Viewer", u"Rotate the view by 90\u00b0 clockwise; Shift+wheel: by 5\u00b0", None))
#endif // QT_CONFIG(tooltip)
        self.flipX.setText(QCoreApplication.translate("Viewer", u"flip x", None))
#if QT_CONFIG(tooltip)
        self.flipX.setToolTip(QCoreApplication.translate("Viewer", u"Flip the view left to right", None))
#endif // QT_CONFIG(tooltip)
        self.flipY.setText(QCoreApplication.translate("Viewer", u"flip y", None))
#if QT_CONFIG(tooltip)
        self.flipY.setToolTip(QCoreApplication.translate("Viewer", u"Flip the view top to bottom", None))
#endif // QT_CONFIG(tooltip)
        self.reset.setText(QCoreApplication.translate("Viewer", u"reset", None))
#if QT_CONFIG(tooltip)
        self.reset.setToolTip(QCoreApplication.translate("Viewer", u"Reset zoom, rotation, flips and contrast", None))
#endif // QT_CONFIG(tooltip)
        self.perFrame.setText(QCoreApplication.translate("Viewer", u"per frame", None))
#if QT_CONFIG(tooltip)
        self.perFrame.setToolTip(QCoreApplication.translate("Viewer", u"Compute the limits on each frame; off: every frame uses the same limits", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.colorMap.setToolTip(QCoreApplication.translate("Viewer", u"Every colour map", None))
#endif // QT_CONFIG(tooltip)
        self.invert.setText(QCoreApplication.translate("Viewer", u"invert", None))
#if QT_CONFIG(tooltip)
        self.invert.setToolTip(QCoreApplication.translate("Viewer", u"Invert the colour map", None))
#endif // QT_CONFIG(tooltip)
        self.analysisNote.setText(QCoreApplication.translate("Viewer", u"Not available yet.", None))
        self.swap.setText(QCoreApplication.translate("Viewer", u"swap", None))
#if QT_CONFIG(tooltip)
        self.swap.setToolTip(QCoreApplication.translate("Viewer", u"Exchange A and B", None))
#endif // QT_CONFIG(tooltip)
        self.difference.setText(QCoreApplication.translate("Viewer", u"A \u2212 B", None))
#if QT_CONFIG(tooltip)
        self.difference.setToolTip(QCoreApplication.translate("Viewer", u"Show A \u2212 B beside them", None))
#endif // QT_CONFIG(tooltip)
        self.pickDone.setText(QCoreApplication.translate("Viewer", u"Finish", None))
    # retranslateUi

