import sys
import os
import subprocess
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QTextEdit, QFileDialog, QMenu
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QSettings, QPoint, QEvent
from PyQt5.QtGui import QFont, QColor, QIcon, QPainter, QPen, QBrush, QPixmap, QLinearGradient, QPainterPath, QRegion

TOOL_DIR = r"D:\Program files\20-Projects\so_analysis\ELF工具集合"
BAT_SCRIPT = os.path.join(TOOL_DIR, "analyze_so.bat")
ICON_PATH = os.path.join(os.path.dirname(__file__), "icon.png")

FLOATING_SIZE = 72
EXPANDED_WIDTH = 480
EXPANDED_HEIGHT = 640
MIN_WIDTH = 440
MIN_HEIGHT = 580


class FloatingScheme:
    def __init__(self, name, outer_color, outer_width, glow_color,
                 inner_bg, inner_border, inner_border_width,
                 hover_outer, hover_glow, icon_color):
        self.name = name
        self.outer_color = outer_color
        self.outer_width = outer_width
        self.glow_color = glow_color
        self.inner_bg = inner_bg
        self.inner_border = inner_border
        self.inner_border_width = inner_border_width
        self.hover_outer = hover_outer
        self.hover_glow = hover_glow
        self.icon_color = icon_color


SCHEMES = {
    "black_gold": FloatingScheme(
        name="琥珀黑金",
        outer_color="#D4A574",
        outer_width=4,
        glow_color=20,
        inner_bg="#0D1117",
        inner_border="#30363D",
        inner_border_width=1.5,
        hover_outer="#EEC89E",
        hover_glow=35,
        icon_color="#D4A574"
    ),
    "tech_blue": FloatingScheme(
        name="星渊蓝光",
        outer_color="#2F81F7",
        outer_width=3.5,
        glow_color=25,
        inner_bg="#0D1117",
        inner_border="#21262D",
        inner_border_width=1.5,
        hover_outer="#58a6ff",
        hover_glow=40,
        icon_color="#2F81F7"
    ),
    "gradient": FloatingScheme(
        name="极光幻彩",
        outer_color="gradient",
        outer_width=2.8,
        glow_color=20,
        inner_bg="#0D1117",
        inner_border="#30363D",
        inner_border_width=1.5,
        hover_outer="gradient_bright",
        hover_glow=30,
        icon_color="#A855F7"
    )
}


class AnalyzeThread(QThread):
    finished = pyqtSignal(str)
    error = pyqtSignal(str)

    def __init__(self, so_file):
        super().__init__()
        self.so_file = so_file

    def run(self):
        try:
            subprocess.run(
                [BAT_SCRIPT, self.so_file],
                capture_output=True,
                text=True,
                shell=True,
                cwd=TOOL_DIR
            )

            simple_file = self.so_file + ".simple.txt"
            analysis_file = self.so_file + ".analysis.txt"

            if os.path.exists(simple_file):
                with open(simple_file, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                self.finished.emit(content)
            elif os.path.exists(analysis_file):
                with open(analysis_file, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                self.finished.emit(content)
            else:
                self.error.emit("未找到分析结果文件")
        except Exception as e:
            self.error.emit(str(e))


class SOAnalyzer(QWidget):
    def __init__(self):
        super().__init__()
        self.settings = QSettings("SOAnalyzer", "Floating")
        self.current_so_file = None
        self.analyze_thread = None
        self.is_expanded = False
        self.is_dragging = False
        self.is_drag_over = False
        self.drag_position = QPoint()
        self.is_hovering = False
        self.is_topmost = False
        self._floating_pos = None

        self.init_ui()
        self.load_position()

    def init_ui(self):
        self.setWindowTitle("SO分析工具")
        self.resize(FLOATING_SIZE, FLOATING_SIZE)
        self.setWindowFlags(Qt.WindowStaysOnTopHint | Qt.FramelessWindowHint | Qt.Tool)
        self.setAcceptDrops(True)
        self.setAttribute(Qt.WA_StyledBackground)
        self.setAttribute(Qt.WA_TranslucentBackground, True)

        self.setMinimumSize(FLOATING_SIZE, FLOATING_SIZE)
        self.setMaximumSize(FLOATING_SIZE, FLOATING_SIZE)

        radius = FLOATING_SIZE // 2
        center = FLOATING_SIZE // 2
        region = QRegion(center - radius, center - radius, radius * 2, radius * 2, QRegion.Ellipse)
        self.setMask(region)

        scheme_name = self.settings.value("floating_ball_scheme", "black_gold")
        self.current_scheme = SCHEMES.get(scheme_name, SCHEMES["black_gold"])

        self.setStyleSheet("""
            QWidget {
                background-color: transparent;
            }
        """)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self.title_bar = self.create_title_bar()
        main_layout.addWidget(self.title_bar)

        self.status_area = self.create_status_area()
        main_layout.addWidget(self.status_area)

        self.drop_area = self.create_drop_area()
        main_layout.addWidget(self.drop_area)

        self.result_text = self.create_result_area()
        main_layout.addWidget(self.result_text)

        self.button_bar = self.create_button_bar()
        main_layout.addWidget(self.button_bar)

        self.is_expanded = False
        self.collapse_to_floating()

        self.drop_area.installEventFilter(self)

    def create_result_area(self):
        text_edit = QTextEdit()
        text_edit.setReadOnly(True)
        text_edit.setStyleSheet("""
            QTextEdit {
                background-color: #0D1117;
                color: #E6EDF3;
                border: 1px solid #30363D;
                border-radius: 8px;
                font-family: Consolas, Fira Code, JetBrains Mono, monospace;
                font-size: 12px;
                padding: 12px;
                selection-background-color: #1F3A6B;
                selection-color: #FFFFFF;
            }
            QTextEdit QScrollBar:vertical {
                background: #0D1117;
                width: 10px;
                border-radius: 5px;
            }
            QTextEdit QScrollBar::handle:vertical {
                background: #30363D;
                border-radius: 5px;
                min-height: 30px;
            }
            QTextEdit QScrollBar::handle:vertical:hover {
                background: #6E7681;
            }
            QTextEdit QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0;
            }
        """)
        text_edit.setFont(QFont("Consolas", 12))
        return text_edit

    def create_title_bar(self):
        title_bar = QWidget()
        title_bar.setFixedHeight(48)
        title_bar.setStyleSheet("""
            QWidget {
                background-color: #161B22;
            }
        """)
        layout = QHBoxLayout(title_bar)
        layout.setContentsMargins(12, 0, 8, 0)

        title_icon = QLabel("🔍")
        title_icon.setStyleSheet("QLabel { font-size: 16px; }")
        layout.addWidget(title_icon)

        title_label = QLabel("SO分析工具")
        title_label.setStyleSheet("""
            QLabel {
                color: #E6EDF3;
                font-size: 14px;
                font-weight: 600;
            }
        """)
        title_label.setFont(QFont("Microsoft YaHei UI", 14, QFont.Bold))
        layout.addWidget(title_label)

        layout.addStretch(1)

        self.pin_button = QPushButton("📌")
        self.pin_button.setFixedSize(32, 32)
        self.pin_button.setToolTip("切换置顶")
        self.pin_button.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                border: none;
                color: #8B949E;
                font-size: 14px;
            }
            QPushButton:hover {
                color: #2F81F7;
            }
        """)
        self.pin_button.clicked.connect(self.toggle_topmost)
        layout.addWidget(self.pin_button)

        settings_menu = QMenu(self)
        for scheme_key, scheme in SCHEMES.items():
            action = settings_menu.addAction(f"○ {scheme.name}")
            action.triggered.connect(lambda checked, key=scheme_key: self.change_scheme(key))

        self.settings_button = QPushButton("⚙️")
        self.settings_button.setFixedSize(32, 32)
        self.settings_button.setToolTip("悬浮球配色")
        self.settings_button.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                border: none;
                color: #8B949E;
                font-size: 14px;
            }
            QPushButton:hover {
                color: #E6EDF3;
            }
        """)
        self.settings_button.setMenu(settings_menu)
        layout.addWidget(self.settings_button)

        self.min_button = QPushButton("—")
        self.min_button.setFixedSize(32, 32)
        self.min_button.setToolTip("最小化")
        self.min_button.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                border: none;
                color: #8B949E;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #30363D;
                color: #E6EDF3;
            }
        """)
        self.min_button.clicked.connect(self.collapse_to_floating)
        layout.addWidget(self.min_button)

        self.close_button = QPushButton("✕")
        self.close_button.setFixedSize(32, 32)
        self.close_button.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                border: none;
                color: #8B949E;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #F85149;
                color: #FFFFFF;
            }
        """)
        self.close_button.clicked.connect(self.quit_app)
        layout.addWidget(self.close_button)

        title_bar.mousePressEvent = self.title_bar_mousePressEvent
        title_bar.mouseMoveEvent = self.title_bar_mouseMoveEvent
        title_bar.mouseReleaseEvent = self.title_bar_mouseReleaseEvent

        return title_bar

    def create_status_area(self):
        status_area = QWidget()
        status_area.setFixedHeight(36)
        status_area.setStyleSheet("""
            QWidget {
                background-color: transparent;
            }
        """)
        layout = QHBoxLayout(status_area)
        layout.setContentsMargins(16, 0, 0, 0)

        self.status_icon = QLabel("⚡")
        self.status_icon.setStyleSheet("QLabel { font-size: 14px; }")
        layout.addWidget(self.status_icon)

        self.status_label = QLabel("就绪")
        self.status_label.setStyleSheet("""
            QLabel {
                color: #8B949E;
                font-size: 12px;
            }
        """)
        layout.addWidget(self.status_label)

        layout.addStretch(1)

        return status_area

    def create_drop_area(self):
        drop_area = QWidget()
        drop_area.setFixedHeight(100)
        drop_area.setStyleSheet("""
            QWidget {
                background-color: #161B22;
                border: 2px dashed #30363D;
                border-radius: 12px;
                margin: 0 16px;
            }
            QWidget[dragging="true"] {
                background-color: #1F3A6B;
                border: 2px solid #2F81F7;
            }
            QWidget[hovering="true"] {
                background-color: #1A2332;
                border: 2px dashed #2F81F7;
            }
        """)
        drop_area.setProperty("dragging", "false")
        drop_area.setProperty("hovering", "false")

        layout = QVBoxLayout(drop_area)
        layout.setContentsMargins(16, 12, 16, 12)

        self.drop_icon = QLabel("📂")
        self.drop_icon.setAlignment(Qt.AlignCenter)
        self.drop_icon.setStyleSheet("QLabel { font-size: 32px; color: #6E7681; }")
        layout.addWidget(self.drop_icon)

        self.drop_label = QLabel("拖拽文件到此处，或双击展开窗口")
        self.drop_label.setAlignment(Qt.AlignCenter)
        self.drop_label.setStyleSheet("""
            QLabel {
                color: #6E7681;
                font-size: 13px;
            }
        """)
        layout.addWidget(self.drop_label)

        return drop_area

    def drop_area_enterEvent(self, event):
        if not self.is_drag_over:
            self.drop_area.setProperty("hovering", "true")
            self.drop_area.style().unpolish(self.drop_area)
            self.drop_area.style().polish(self.drop_area)
        super(QWidget, self.drop_area).enterEvent(event)

    def drop_area_leaveEvent(self, event):
        if not self.is_drag_over:
            self.drop_area.setProperty("hovering", "false")
            self.drop_area.style().unpolish(self.drop_area)
            self.drop_area.style().polish(self.drop_area)
        super(QWidget, self.drop_area).leaveEvent(event)

    def drop_area_mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            file_path, _ = QFileDialog.getOpenFileName(
                self,
                "选择文件",
                "",
                "所有文件 (*.*)"
            )
            if file_path:
                self.analyze_file(file_path)

    def title_bar_mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.is_dragging = True
            self.drag_position = event.globalPos() - self.frameGeometry().topLeft()
            event.accept()

    def title_bar_mouseMoveEvent(self, event):
        if event.buttons() == Qt.LeftButton and self.is_dragging:
            self.move(event.globalPos() - self.drag_position)
            event.accept()

    def title_bar_mouseReleaseEvent(self, event):
        self.is_dragging = False

    def eventFilter(self, obj, event):
        if obj == self.drop_area:
            if event.type() == QEvent.Enter:
                if not self.is_drag_over:
                    self.drop_area.setProperty("hovering", "true")
                    self.drop_area.style().unpolish(self.drop_area)
                    self.drop_area.style().polish(self.drop_area)
                return True
            elif event.type() == QEvent.Leave:
                if not self.is_drag_over:
                    self.drop_area.setProperty("hovering", "false")
                    self.drop_area.style().unpolish(self.drop_area)
                    self.drop_area.style().polish(self.drop_area)
                return True
            elif event.type() == QEvent.MouseButtonPress:
                if event.button() == Qt.LeftButton:
                    file_path, _ = QFileDialog.getOpenFileName(
                        self,
                        "选择文件",
                        "",
                        "所有文件 (*.*)"
                    )
                    if file_path:
                        self.analyze_file(file_path)
                    return True
        return super().eventFilter(obj, event)

    def toggle_topmost(self):
        self.is_topmost = not self.is_topmost
        if self.is_topmost:
            self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)
            self.pin_button.setStyleSheet("""
                QPushButton {
                    background-color: transparent;
                    border: none;
                    color: #2F81F7;
                    font-size: 14px;
                }
            """)
        else:
            self.setWindowFlags(self.windowFlags() & ~Qt.WindowStaysOnTopHint)
            self.pin_button.setStyleSheet("""
                QPushButton {
                    background-color: transparent;
                    border: none;
                    color: #8B949E;
                    font-size: 14px;
                }
                QPushButton:hover {
                    color: #2F81F7;
                }
            """)
        self.show()
        self.activateWindow()

    def change_scheme(self, scheme_key):
        self.current_scheme = SCHEMES[scheme_key]
        self.settings.setValue("floating_ball_scheme", scheme_key)
        self.update()

    def create_button_bar(self):
        button_bar = QWidget()
        button_bar.setFixedHeight(52)
        button_bar.setStyleSheet("""
            QWidget {
                background-color: #161B22;
                border-top: 1px solid #30363D;
            }
        """)
        layout = QHBoxLayout(button_bar)
        layout.setContentsMargins(0, 0, 16, 0)

        layout.addStretch(1)

        btn_style_secondary = """
            QPushButton {
                background-color: #21262D;
                color: #E6EDF3;
                border: 1px solid #30363D;
                border-radius: 6px;
                font-size: 12px;
                min-width: 88px;
                min-height: 32px;
                padding: 0 12px;
            }
            QPushButton:hover {
                background-color: #30363D;
                border-color: #2F81F7;
            }
            QPushButton:pressed {
                background-color: #21262D;
            }
        """

        btn_style_primary = """
            QPushButton {
                background-color: #2F81F7;
                color: #FFFFFF;
                border: none;
                border-radius: 6px;
                font-size: 12px;
                min-width: 88px;
                min-height: 32px;
                padding: 0 12px;
            }
            QPushButton:hover {
                background-color: #5298FF;
            }
            QPushButton:pressed {
                background-color: #1B6EC7;
            }
        """

        btn_clear = QPushButton("清空")
        btn_clear.setStyleSheet(btn_style_secondary)
        btn_clear.clicked.connect(self.clear_results)
        layout.addWidget(btn_clear)

        btn_copy = QPushButton("复制结果")
        btn_copy.setStyleSheet(btn_style_primary)
        btn_copy.clicked.connect(self.copy_results)
        layout.addWidget(btn_copy)

        btn_open = QPushButton("📁 打开")
        btn_open.setStyleSheet(btn_style_secondary)
        btn_open.clicked.connect(self.open_folder)
        layout.addWidget(btn_open)

        btn_reanalyze = QPushButton("重新分析")
        btn_reanalyze.setStyleSheet(btn_style_secondary)
        btn_reanalyze.clicked.connect(self.reanalyze)
        layout.addWidget(btn_reanalyze)

        return button_bar

    def expand_to_window(self):
        self.is_expanded = True

        self._floating_pos = self.pos()

        self.setMask(QRegion())
        self.setAttribute(Qt.WA_TranslucentBackground, False)

        self.resize(EXPANDED_WIDTH, EXPANDED_HEIGHT)
        self.setMinimumSize(EXPANDED_WIDTH, EXPANDED_HEIGHT)
        self.setMaximumSize(EXPANDED_WIDTH, EXPANDED_HEIGHT)

        self.setStyleSheet("""
            QWidget {
                background-color: #0D1117;
                border: 1px solid #30363D;
            }
        """)

        self.title_bar.show()
        self.status_area.show()
        self.drop_area.show()
        self.result_text.show()
        self.button_bar.show()

        self.updateGeometry()
        if self.layout():
            self.layout().activate()

        new_x = self._floating_pos.x() - (EXPANDED_WIDTH - FLOATING_SIZE) // 2
        new_y = self._floating_pos.y() - 20
        screen = QApplication.primaryScreen().geometry()
        new_x = max(0, min(new_x, screen.width() - EXPANDED_WIDTH))
        new_y = max(0, min(new_y, screen.height() - EXPANDED_HEIGHT))
        self.move(new_x, new_y)

        self.update()
        QApplication.processEvents()

        self.show()
        self.activateWindow()

    def collapse_to_floating(self):
        self.is_expanded = False

        current_pos = self.pos()

        self.clearMask()
        self.setAttribute(Qt.WA_TranslucentBackground, True)

        self.resize(FLOATING_SIZE, FLOATING_SIZE)
        self.setMinimumSize(FLOATING_SIZE, FLOATING_SIZE)
        self.setMaximumSize(FLOATING_SIZE, FLOATING_SIZE)

        radius = FLOATING_SIZE // 2
        center = FLOATING_SIZE // 2
        region = QRegion(center - radius, center - radius, radius * 2, radius * 2, QRegion.Ellipse)
        self.setMask(region)

        self.title_bar.hide()
        self.status_area.hide()
        self.drop_area.hide()
        self.result_text.hide()
        self.button_bar.hide()

        self.setStyleSheet("""
            QWidget {
                background-color: transparent;
            }
        """)

        if self._floating_pos:
            self.move(self._floating_pos)
        else:
            self.move(current_pos.x() + (EXPANDED_WIDTH - FLOATING_SIZE) // 2,
                     current_pos.y() + 20)

        self.update()
        QApplication.processEvents()

        self.show()
        self.activateWindow()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)

        if self.is_expanded:
            return

        center = FLOATING_SIZE // 2
        base_radius = FLOATING_SIZE // 2
        scheme = self.current_scheme
        is_active = self.is_hovering or self.is_drag_over

        outer_radius = base_radius - 1
        inner_bg_radius = base_radius - 4
        inner_border_radius = base_radius - 3

        if scheme.outer_color == "gradient":
            gradient = QLinearGradient(0, 0, self.width(), self.height())
            if is_active:
                gradient.setColorAt(0, QColor(91, 140, 255))
                gradient.setColorAt(0.5, QColor(180, 90, 255))
                gradient.setColorAt(1, QColor(217, 110, 255))
            else:
                gradient.setColorAt(0, QColor(47, 129, 247))
                gradient.setColorAt(0.5, QColor(168, 85, 247))
                gradient.setColorAt(1, QColor(192, 132, 252))
            painter.setPen(QPen(gradient, scheme.outer_width))
            painter.setBrush(QBrush(QColor(scheme.inner_bg)))
            painter.drawEllipse(center - outer_radius, center - outer_radius,
                              outer_radius * 2, outer_radius * 2)
        else:
            color = scheme.hover_outer if is_active else scheme.outer_color
            painter.setPen(QPen(QColor(color), scheme.outer_width))
            painter.setBrush(QBrush(QColor(scheme.inner_bg)))
            painter.drawEllipse(center - outer_radius, center - outer_radius,
                              outer_radius * 2, outer_radius * 2)

        if is_active:
            glow_alpha = scheme.hover_glow if self.is_hovering else scheme.glow_color
            glow_color = QColor(212, 165, 116, glow_alpha) if scheme.name == "琥珀黑金" else \
                        QColor(47, 129, 247, glow_alpha) if scheme.name == "星渊蓝光" else \
                        QColor(168, 85, 247, glow_alpha)
            painter.setPen(Qt.NoPen)
            painter.setBrush(QBrush(glow_color))
            painter.drawEllipse(center - outer_radius - 3, center - outer_radius - 3,
                             (outer_radius + 3) * 2, (outer_radius + 3) * 2)

        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(QColor(scheme.inner_bg)))
        painter.drawEllipse(center - inner_bg_radius, center - inner_bg_radius,
                         inner_bg_radius * 2, inner_bg_radius * 2)

        painter.setPen(QPen(QColor(scheme.inner_border), scheme.inner_border_width))
        painter.setBrush(Qt.NoBrush)
        painter.drawEllipse(center - inner_border_radius, center - inner_border_radius,
                          inner_border_radius * 2, inner_border_radius * 2)

        icon_color = QColor(scheme.icon_color)
        if is_active and scheme.name == "极光幻彩":
            icon_color = QColor(192, 132, 252)

        icon_radius = base_radius - 15

        if scheme.name == "琥珀黑金":
            painter.setBrush(QBrush(QColor(icon_color)))
            painter.setPen(Qt.NoPen)
            painter.drawEllipse(center - icon_radius, center - icon_radius,
                               icon_radius * 2, icon_radius * 2)
            painter.setBrush(QBrush(QColor(scheme.inner_bg)))
            painter.drawEllipse(center - icon_radius + 2, center - icon_radius + 2,
                              (icon_radius - 2) * 2, (icon_radius - 2) * 2)
            painter.setPen(QPen(QColor(icon_color), 2))
            painter.drawLine(center - 5, center, center + 5, center)
            painter.drawLine(center, center - 5, center, center + 5)
            painter.setBrush(QBrush(QColor(icon_color)))
            painter.drawEllipse(center - 3, center - 3, 6, 6)

        elif scheme.name == "星渊蓝光":
            painter.setBrush(QBrush(QColor(icon_color)))
            path = QPainterPath()
            path.moveTo(center, center - 8)
            path.lineTo(center + 5, center)
            path.lineTo(center + 2, center)
            path.lineTo(center + 2, center + 6)
            path.lineTo(center - 2, center + 6)
            path.lineTo(center - 2, center)
            path.lineTo(center - 5, center)
            path.closeSubpath()
            painter.fillPath(path, QColor(icon_color))
            painter.setBrush(QBrush(QColor(scheme.inner_bg)))
            painter.drawEllipse(center - 4, center - 4, 8, 8)
            painter.setBrush(QBrush(QColor(icon_color)))
            painter.drawEllipse(center - 2, center - 2, 4, 4)

        else:
            painter.setBrush(QBrush(QColor(icon_color)))
            path = QPainterPath()
            path.moveTo(center, center - 9)
            path.lineTo(center + 6, center)
            path.lineTo(center, center + 9)
            path.lineTo(center - 6, center)
            path.closeSubpath()
            painter.fillPath(path, QColor(icon_color))
            painter.setBrush(QBrush(QColor(scheme.inner_bg)))
            path2 = QPainterPath()
            path2.moveTo(center, center - 4)
            path2.lineTo(center + 3, center)
            path2.lineTo(center, center + 4)
            path2.lineTo(center - 3, center)
            path2.closeSubpath()
            painter.fillPath(path2, QColor(scheme.inner_bg))
            painter.setBrush(QBrush(QColor(icon_color)))
            painter.drawEllipse(center - 2, center - 2, 4, 4)

    def enterEvent(self, event):
        self.is_hovering = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.is_hovering = False
        self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and not self.is_expanded:
            self.is_dragging = True
            self.drag_position = event.globalPos() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.LeftButton and self.is_dragging and not self.is_expanded:
            self.move(event.globalPos() - self.drag_position)
            event.accept()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.is_dragging = False

    def mouseDoubleClickEvent(self, event):
        if not self.is_expanded:
            self.reset_status()
            self.expand_to_window()

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self.is_drag_over = True
            self.update()
            return
        event.ignore()

    def dragLeaveEvent(self, event):
        self.is_drag_over = False
        self.update()

    def dropEvent(self, event):
        self.is_drag_over = False
        self.update()
        
        if event.mimeData().hasUrls():
            url = event.mimeData().urls()[0]
            file_path = url.toLocalFile()
            if file_path:
                self.analyze_file(file_path)

    def analyze_file(self, file_path):
        if not os.path.exists(file_path):
            self.update_status("❌", "文件不存在", "#F85149")
            return

        self.current_so_file = file_path
        self.reset_status()
        self.expand_to_window()
        self.update_status("🔄", "分析中...请稍候", "#D29922")
        self.result_text.clear()

        self.analyze_thread = AnalyzeThread(file_path)
        self.analyze_thread.finished.connect(self.on_analysis_finished)
        self.analyze_thread.error.connect(self.on_analysis_error)
        self.analyze_thread.start()

    def update_status(self, icon, text, color):
        self.status_icon.setText(icon)
        self.status_label.setText(text)
        self.status_label.setStyleSheet(f"QLabel {{ color: {color}; font-size: 12px; }}")

    def reset_status(self):
        self.status_icon.setText("⚡")
        self.status_label.setText("就绪")
        self.status_label.setStyleSheet("QLabel { color: #8B949E; font-size: 12px; }")

    def on_analysis_finished(self, content):
        self.result_text.setPlainText(content)
        self.update_status("✅", "分析完成", "#3FB950")

    def on_analysis_error(self, error_msg):
        self.update_status("❌", f"分析失败: {error_msg}", "#F85149")

    def clear_results(self):
        self.result_text.clear()
        self.reset_status()

    def copy_results(self):
        clipboard = QApplication.clipboard()
        clipboard.setText(self.result_text.toPlainText())
        self.update_status("✅", "已复制到剪贴板", "#3FB950")

    def open_folder(self):
        if self.current_so_file:
            folder = os.path.dirname(self.current_so_file)
            os.startfile(folder)

    def reanalyze(self):
        if self.current_so_file:
            self.analyze_file(self.current_so_file)

    def load_position(self):
        x = self.settings.value("x", -1)
        y = self.settings.value("y", -1)
        if x != -1 and y != -1:
            self.move(int(x), int(y))
        else:
            screen = QApplication.desktop().screenGeometry()
            self.move(screen.width() - 80, screen.height() - 120)

    def quit_app(self):
        self.settings.setValue("x", self.x())
        self.settings.setValue("y", self.y())
        
        if self.analyze_thread and self.analyze_thread.isRunning():
            self.analyze_thread.terminate()
            self.analyze_thread.wait(1000)
        
        sys.exit(0)

    def closeEvent(self, event):
        self.quit_app()


def main():
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    if os.path.exists(ICON_PATH):
        app.setWindowIcon(QIcon(ICON_PATH))

    window = SOAnalyzer()
    window.show()
    sys.exit(app.exec_())


def exception_handler(exc_type, exc_value, exc_traceback):
    if issubclass(exc_type, KeyboardInterrupt):
        sys.__excepthook__(exc_type, exc_value, exc_traceback)
        return
    print(f"Error: {exc_type.__name__}: {exc_value}")


if __name__ == "__main__":
    sys.excepthook = exception_handler
    main()