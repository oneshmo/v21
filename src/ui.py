import string

from pathlib import Path

import moderngl_window
import moderngl_window.context.pyqt5.window as qtw

from PyQt5 import QtOpenGL, QtWidgets
from PyQt5.QtCore import QSize, Qt, QTimer, QRect
from PyQt5.QtGui import QScreen, QColor, QFontMetrics
from PyQt5.Qt import QPainter, QWidget, pyqtSlot, QEvent

from config import Config, ConfigVal

from const import WINDOW_SIZE_X, WINDOW_SIZE_Y

_g_ui_widget = None

_g_scaling_factor = 1
def update_scaling_factor(app: QtWidgets.QApplication):
    global _g_scaling_factor

    alphabet = string.ascii_lowercase[:14]
    test_label = QtWidgets.QLabel(alphabet)
    test_label.setStyleSheet(app.styleSheet())
    test_label.ensurePolished()

    font_height = test_label.fontMetrics().height()

    _g_scaling_factor = font_height / 13

def get_scaling_factor():
    return _g_scaling_factor

def set_target_size(widget: QtWidgets.QWidget):
    base_size = QSize(*widget.SIZE)
    base_size.setWidth(round(base_size.width() * get_scaling_factor()))
    base_size.setHeight(round(base_size.height() * get_scaling_factor()))
    min_size = widget.sizeHint()

    size = QSize(max(base_size.width(), min_size.width()), max(base_size.height(), min_size.height()))
    widget.setFixedSize(size)
    widget.resize(size)

class QConfigVal(QWidget):
    FLOAT_SLIDER_PREC = 100

    def __init__(self, name: str, config_val: ConfigVal):
        QWidget.__init__(self)

        self.name = name
        self.config_val = config_val

        self.setAttribute(Qt.WA_StyledBackground)
        self.setAutoFillBackground(True)

        self.layout = QtWidgets.QVBoxLayout(self)
        self.layout.setAlignment(Qt.AlignTop)
        self.layout.setContentsMargins(2, 2, 2, 2)
        self.layout.setSpacing(1)

        self.label = QtWidgets.QLabel("...")

        self.slider = QtWidgets.QSlider(Qt.Horizontal, self)
        self.slider.setFixedHeight(round(10 * get_scaling_factor()))

        self.float_mode = (config_val.max - config_val.min) < 10

        if self.float_mode:
            self.slider.setRange(0, self.FLOAT_SLIDER_PREC)
            val_frac = (config_val.val - config_val.min) / (config_val.max - config_val.min)
            self.slider.setValue(round(val_frac * self.FLOAT_SLIDER_PREC))
        else:
            self.slider.setRange(round(config_val.min), round(config_val.max))
            self.slider.setValue(round(config_val.val))

        self.slider.valueChanged.connect(self.on_val_changed)
        self.on_val_changed()

        self.layout.addWidget(self.label)
        self.layout.addWidget(self.slider)

    def get_beautified_name(self):
        return self.name.replace('_', ' ').capitalize()

    @pyqtSlot()
    def on_val_changed(self):
        if self.float_mode:
            slider_frac = self.slider.value() / self.FLOAT_SLIDER_PREC
            self.config_val.val = self.config_val.min + (self.config_val.max - self.config_val.min) * slider_frac
        else:
            self.config_val.val = self.slider.value()
        self.label.setText(self.get_beautified_name() + ": " + str(self.config_val.val))

class QColorPicker(QWidget):
    FLOAT_SLIDER_PREC = 255

    def __init__(self, name: str, config, color_attr: str):
        QWidget.__init__(self)

        self.name = name
        self.config = config
        self.color_attr = color_attr

        self.setAttribute(Qt.WA_StyledBackground)
        self.setAutoFillBackground(True)

        self.layout = QtWidgets.QVBoxLayout(self)
        self.layout.setAlignment(Qt.AlignTop)
        self.layout.setContentsMargins(2, 2, 2, 2)
        self.layout.setSpacing(2)

        # Title label
        self.label = QtWidgets.QLabel(self.get_beautified_name())
        self.layout.addWidget(self.label)

        # Color preview
        self.color_preview = QtWidgets.QLabel()
        self.color_preview.setFixedHeight(18)
        self.color_preview.setAlignment(Qt.AlignCenter)
        self.layout.addWidget(self.color_preview)

        # RGB sliders
        self.sliders = {}
        self.sliders['r'] = self.create_color_slider('R', 0, 255, 255, (255, 100, 100))
        self.sliders['g'] = self.create_color_slider('G', 0, 255, 255, (100, 255, 100))
        self.sliders['b'] = self.create_color_slider('B', 0, 255, 255, (100, 100, 255))
        self.sliders['a'] = self.create_color_slider('A', 0, 255, 255, (255, 255, 255))

        # Initialize from config
        self.load_from_config()

    def create_color_slider(self, label, min_val, max_val, init_val, color):
        container = QtWidgets.QWidget()
        container_layout = QtWidgets.QHBoxLayout(container)
        container_layout.setContentsMargins(0, 0, 0, 0)
        container_layout.setSpacing(4)

        slider_label = QtWidgets.QLabel(label)
        slider_label.setFixedWidth(25)

        slider = QtWidgets.QSlider(Qt.Horizontal)
        slider.setFixedHeight(round(12 * get_scaling_factor()))
        slider.setRange(int(min_val), int(max_val))
        slider.setValue(int(init_val))
        slider.valueChanged.connect(self.on_val_changed)

        value_label = QtWidgets.QLabel(str(int(init_val)))
        value_label.setFixedWidth(35)

        container_layout.addWidget(slider_label)
        container_layout.addWidget(slider)
        container_layout.addWidget(value_label)

        self.layout.addWidget(container)

        # Store references
        return {
            'slider': slider,
            'label': value_label,
            'color': color
        }

    def get_beautified_name(self):
        return self.name.replace('_', ' ').capitalize()

    def get_current_color(self):
        color = getattr(self.config, self.color_attr)
        r = int(color[0] * 255)
        g = int(color[1] * 255)
        b = int(color[2] * 255)
        a = int(color[3] * 255)
        return (r, g, b, a)

    def set_current_color(self, r, g, b, a):
        color = list(getattr(self.config, self.color_attr))
        color[0] = r / 255.0
        color[1] = g / 255.0
        color[2] = b / 255.0
        color[3] = a / 255.0
        setattr(self.config, self.color_attr, tuple(color))

    def load_from_config(self):
        r, g, b, a = self.get_current_color()

        for channel, key in [('r', 0), ('g', 1), ('b', 2), ('a', 3)]:
            val = [r, g, b, a][key]
            self.sliders[channel]['slider'].blockSignals(True)
            self.sliders[channel]['slider'].setValue(int(val))
            self.sliders[channel]['slider'].blockSignals(False)
            self.sliders[channel]['label'].setText(str(int(val)))

        self.update_preview()

    def update_preview(self):
        r, g, b, a = self.get_current_color()
        self.color_preview.setStyleSheet(f"""
            QLabel {{
                background-color: rgba({r}, {g}, {b}, {a});
                border: 1px solid rgba(255, 255, 255, 0.3);
                border-radius: 4px;
            }}
        """)

    @pyqtSlot()
    def on_val_changed(self):
        r = self.sliders['r']['slider'].value()
        g = self.sliders['g']['slider'].value()
        b = self.sliders['b']['slider'].value()
        a = self.sliders['a']['slider'].value()

        self.sliders['r']['label'].setText(str(r))
        self.sliders['g']['label'].setText(str(g))
        self.sliders['b']['label'].setText(str(b))
        self.sliders['a']['label'].setText(str(a))

        self.set_current_color(r, g, b, a)
        self.update_preview()

class QEditConfigWidget(QWidget):
    SIZE = (280, 680)

    def __init__(self, config: Config):
        QWidget.__init__(self)

        self.setAttribute(Qt.WA_StyledBackground)
        self.setAutoFillBackground(True)

        self.setObjectName("EditConfigContainer")

        # Apply dark theme styling to match main UI
        self.setStyleSheet("""
            QWidget#EditConfigContainer {
                background-color: rgba(10, 10, 10, 0.95);
                border: 2px solid rgba(60, 60, 60, 0.8);
                border-radius: 6px;
            }
            QGroupBox {
                background-color: rgba(20, 20, 20, 0.8);
                border: 1px solid rgba(80, 80, 80, 0.6);
                border-radius: 4px;
                color: white;
                font-weight: bold;
                padding-top: 10px;
                margin-top: 2px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 8px;
                top: -10px;
                color: white;
                background-color: rgba(10, 10, 10, 0.95);
            }
            QLabel {
                color: white;
                font-size: 11px;
            }
            QLineEdit {
                background-color: rgba(40, 40, 40, 0.8);
                border: 1px solid rgba(80, 80, 80, 0.8);
                border-radius: 3px;
                color: white;
                padding: 2px 4px;
                font-size: 11px;
            }
            QLineEdit:focus {
                border-color: rgba(100, 100, 100, 0.9);
            }
            QCheckBox {
                color: white;
                font-size: 11px;
            }
            QCheckBox::indicator {
                background-color: rgba(40, 40, 40, 0.8);
                border: 1px solid rgba(80, 80, 80, 0.8);
                border-radius: 2px;
            }
            QCheckBox::indicator:checked {
                background-color: rgba(100, 100, 100, 0.8);
            }
            QSlider {
                background-color: transparent;
            }
            QSlider {
                background-color: rgba(10, 10, 10, 0.95);
            }
            QSlider::groove:horizontal {
                background-color: rgba(10, 10, 10, 0.95);
                border: 2px solid rgba(60, 60, 60, 0.8);
                height: 4px;
                border-radius: 2px;
            }
            QSlider::add-page:horizontal {
                background-color: rgba(10, 10, 10, 0.95);
            }
            QSlider::sub-page:horizontal {
                background-color: rgba(10, 10, 10, 0.95);
            }
            QSlider::handle:horizontal {
                background-color: white;
                border: 2px solid rgba(60, 60, 60, 0.8);
                width: 16px;
                height: 16px;
                border-radius: 8px;
                margin: -6px 0;
            }
            QSlider::handle:horizontal:hover {
                background-color: rgba(240, 240, 240, 1.0);
            }
            QSpinBox {
                background-color: rgba(40, 40, 40, 0.8);
                border: 1px solid rgba(80, 80, 80, 0.8);
                border-radius: 3px;
                color: white;
                padding: 2px 4px;
                font-size: 11px;
            }
            QSpinBox::up-button, QSpinBox::down-button {
                background-color: rgba(60, 60, 60, 0.8);
                border: 1px solid rgba(80, 80, 80, 0.8);
                width: 16px;
            }
            QSpinBox::up-button:hover, QSpinBox::down-button:hover {
                background-color: rgba(80, 80, 80, 0.8);
            }
        """)

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        self.config = config

        # Car Colors section
        colors_box = QtWidgets.QGroupBox()
        colors_layout = QtWidgets.QVBoxLayout()
        colors_layout.setContentsMargins(3, 3, 3, 3)
        colors_layout.setSpacing(3)

        # Blue team color
        blue_picker = QColorPicker("Blue Team Color", config, "car_blue_color")
        colors_layout.addWidget(blue_picker)

        # Red team color
        red_picker = QColorPicker("Red Team Color", config, "car_orange_color")
        colors_layout.addWidget(red_picker)

        colors_box.setLayout(colors_layout)
        layout.addWidget(colors_box)

        if hasattr(self.config, "camera_fov"):
            self.config.camera_fov.val = 85

        camera_settings_box = QtWidgets.QGroupBox()
        camera_layout = QtWidgets.QVBoxLayout()
        camera_layout.setContentsMargins(2, 2, 2, 2)
        camera_layout.setSpacing(1)

        for name, obj in self.config.__dict__.items():
            if isinstance(obj, ConfigVal) and name.startswith("camera_"):
                widget = QConfigVal(name, obj)
                camera_layout.addWidget(widget)

        camera_settings_box.setLayout(camera_layout)
        layout.addWidget(camera_settings_box)

        set_target_size(self)

class QUIBarWidget(QWidget):
    SIZE = (400, 280)

    def __init__(self, parent_window):
        QWidget.__init__(self)

        self.config_edit_popup = None
        self.parent_window = parent_window
        self.show_controls = parent_window.gl_widget.config.show_controls

        self.setAttribute(Qt.WA_StyledBackground)
        self.setAutoFillBackground(True)

        # Set consistent styling to match scoreboard
        self.setStyleSheet("""
            QWidget {
                background-color: rgba(10, 10, 10, 0.95);
                border: 2px solid rgba(60, 60, 60, 0.8);
                border-radius: 6px;
                padding: 8px;
            }
            QPushButton {
                background-color: rgba(60, 60, 60, 0.8);
                color: white;
                border: 1px solid rgba(100, 100, 100, 0.8);
                border-radius: 4px;
                padding: 6px 12px;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: rgba(80, 80, 80, 0.8);
            }
        """)

        vbox = QtWidgets.QVBoxLayout()

        self.text_label = QtWidgets.QLabel("...")
        vbox.addWidget(self.text_label)

        # Button layout (horizontal)
        button_layout = QtWidgets.QHBoxLayout()

        self.show_controls_button = QtWidgets.QPushButton("Show Controls")
        self.show_controls_button.clicked.connect(self.on_toggle_controls)
        self.show_controls_button.setAutoDefault(False)
        self.show_controls_button.setDefault(False)
        self.show_controls_button.setFocusPolicy(Qt.NoFocus)
        button_layout.addWidget(self.show_controls_button)

        self.edit_config_button = QtWidgets.QPushButton("Edit Settings")
        self.edit_config_button.clicked.connect(self.on_edit_config)
        self.edit_config_button.setAutoDefault(False)
        self.edit_config_button.setDefault(False)
        self.edit_config_button.setFocusPolicy(Qt.NoFocus)
        button_layout.addWidget(self.edit_config_button)

        self.save_config_button = QtWidgets.QPushButton("Save Config")
        self.save_config_button.clicked.connect(self.on_save_config)
        self.save_config_button.setAutoDefault(False)
        self.save_config_button.setDefault(False)
        self.save_config_button.setFocusPolicy(Qt.NoFocus)
        button_layout.addWidget(self.save_config_button)

        self.toggle_prediction_button = QtWidgets.QPushButton("Ball Prediction: OFF")
        self.toggle_prediction_button.clicked.connect(self.on_toggle_prediction)
        self.toggle_prediction_button.setAutoDefault(False)
        self.toggle_prediction_button.setDefault(False)
        self.toggle_prediction_button.setFocusPolicy(Qt.NoFocus)
        button_layout.addWidget(self.toggle_prediction_button)

        vbox.addLayout(button_layout)

        self.setLayout(vbox)

        set_target_size(self)

        self.toggle_prediction_button.setText("Ball Prediction: ON" if self.parent_window.gl_widget.show_ball_prediction else "Ball Prediction: OFF")
        self.show_controls_button.setText("Hide Controls" if self.show_controls else "Show Controls")

        global _g_ui_widget
        _g_ui_widget = self

    def update(self):
        super().update()

    @pyqtSlot()
    def on_edit_config(self):
        self.parent_window.toggle_edit_config()

    @pyqtSlot()
    def on_save_config(self):
        self.parent_window.gl_widget.config.save_to_file()

    @pyqtSlot()
    def on_toggle_prediction(self):
        self.parent_window.gl_widget.show_ball_prediction = not self.parent_window.gl_widget.show_ball_prediction
        self.parent_window.gl_widget.config.show_ball_prediction = self.parent_window.gl_widget.show_ball_prediction
        self.toggle_prediction_button.setText("Ball Prediction: ON" if self.parent_window.gl_widget.show_ball_prediction else "Ball Prediction: OFF")

    @pyqtSlot()
    def on_toggle_controls(self):
        self.show_controls = not self.show_controls
        self.parent_window.gl_widget.config.show_controls = self.show_controls
        self.show_controls_button.setText("Hide Controls" if self.show_controls else "Show Controls")
        # Force UI update
        self.update()
        # The text will be updated by main render loop

    def set_scoreboard(self, blue_score: int, orange_score: int, window_width: int, window_height: int, blue_color=None, red_color=None):
        """Display scoreboard in top center with team colors and dark background"""
        if not hasattr(self, "scoreboard_label"):
            self.scoreboard_label = QtWidgets.QLabel("", self.parent_window)
            self.scoreboard_label.setStyleSheet("""
                QLabel {
                    background-color: rgba(10, 10, 10, 0.95);
                    border: 2px solid rgba(60, 60, 60, 0.8);
                    border-radius: 6px;
                    padding: 8px 16px;
                }
            """)
            self.scoreboard_label.setAlignment(Qt.AlignCenter)
            self.scoreboard_label.hide()

        # Use provided colors or defaults
        if blue_color is None:
            blue_hex = "#007fff"
        else:
            blue_rgb = [int(c * 255) for c in blue_color]
            blue_hex = f"#{blue_rgb[0]:02x}{blue_rgb[1]:02x}{blue_rgb[2]:02x}"

        if red_color is None:
            red_hex = "#ff0000"
        else:
            red_rgb = [int(c * 255) for c in red_color]
            red_hex = f"#{red_rgb[0]:02x}{red_rgb[1]:02x}{red_rgb[2]:02x}"

        # Team colored numbers
        self.scoreboard_label.setText(f'<span style="color: {blue_hex}; font-size: 36px; font-weight: bold;">{blue_score}</span> - <span style="color: {red_hex}; font-size: 36px; font-weight: bold;">{orange_score}</span>')
        self.scoreboard_label.adjustSize()
        label_width = self.scoreboard_label.width()
        label_height = self.scoreboard_label.height()
        center_x = window_width // 2
        top_margin = 25
        # Ensure it doesn't go off screen edges (accounting for borders/margins)
        left_pos = max(10, center_x - label_width // 2)
        right_pos = min(window_width - 10, left_pos + label_width)
        actual_width = right_pos - left_pos
        self.scoreboard_label.setGeometry(
            left_pos,
            top_margin,
            actual_width,
            label_height
        )
        self.scoreboard_label.update()  # Force update
        self.scoreboard_label.show()

    def set_text(self, text: str):
        self.text_label.setText(text)

        # Force layout update to calculate proper size
        self.layout().invalidate()
        self.layout().activate()

        # Resize widget to fit content perfectly
        self.adjustSize()

        # Ensure minimum dimensions when controls are shown
        if self.show_controls:
            min_width = 350  # Minimum width for controls
            min_height = 250  # Increased minimum height for multi-line controls
            current_width = self.width()
            current_height = self.height()

            new_width = max(current_width, min_width)
            new_height = max(current_height, min_height)

            if new_width != current_width or new_height != current_height:
                self.resize(new_width, new_height)

    def set_boost(self, boost_amount: float, window_width: int, window_height: int):
        """Display numeric boost text at bottom right"""
        if not hasattr(self, "boost_label"):
            self.boost_label = QtWidgets.QLabel("", self.parent_window)
            self.boost_label.setStyleSheet("""
                QLabel {
                    color: white;
                    font-size: 24px;
                    font-weight: bold;
                    background-color: transparent;
                }
            """)
            self.boost_label.setAlignment(Qt.AlignCenter)
            self.boost_label.hide()

        if boost_amount >= 0:
            self.boost_label.setText(str(int(boost_amount)))
            radius = 50
            margin = 30
            center_x = window_width - radius - margin
            center_y = window_height - radius - margin
            label_width = 60
            label_height = 40
            self.boost_label.setGeometry(
                center_x - label_width // 2,
                center_y - label_height // 2,
                label_width,
                label_height
            )
            self.boost_label.show()
        else:
            self.boost_label.hide()

def get_ui():
    return _g_ui_widget

class QRSVWindow(QtWidgets.QMainWindow):
    def __init__(self, gl_widget):
        super().__init__()

        self.setWindowTitle("RocketSimVis")

        path = Path(__file__).parent.resolve() / "qt_style_sheet.css"
        self.setStyleSheet(path.read_text())

        self.gl_widget = gl_widget
        self.setCentralWidget(self.gl_widget)

        self.base_layout = QtWidgets.QVBoxLayout(self)

        self.bar_widget = QUIBarWidget(self)
        self.layout().addWidget(self.bar_widget)

        self.edit_config_widget = QEditConfigWidget(self.gl_widget.config)
        self.layout().addWidget(self.edit_config_widget)
        self.edit_config_widget.hide()

        self.version_label = QtWidgets.QLabel("rocketsimvis - v2.1 public", self.gl_widget)
        self.version_label.setStyleSheet("""
            QLabel {
                background-color: rgba(10, 10, 10, 0.95);
                border: 2px solid rgba(60, 60, 60, 0.8);
                border-radius: 6px;
                padding: 8px 16px;
                color: white;
                font-size: 16px;
            }
        """)
        self.version_label.adjustSize()
        self.version_label.hide()

        self.resize(WINDOW_SIZE_X, WINDOW_SIZE_Y)

        self.installEventFilter(self)
        self.centralWidget().installEventFilter(self)

    def showEvent(self, event):
        super().showEvent(event)
        self.update_version_label()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.update_version_label()

    def update_version_label(self):
        if hasattr(self, 'version_label'):
            margin = 10
            label_width = self.version_label.sizeHint().width()
            label_height = self.version_label.sizeHint().height()
            x = margin
            y = self.height() - margin - label_height
            self.version_label.setGeometry(x, y, label_width, label_height)
            self.version_label.show()

    def eventFilter(self, obj, event):
        if event.type() == QEvent.MouseButtonPress:
            if event.button() == Qt.LeftButton:
                press_pos = event.pos()
                if self.edit_config_widget.isVisible():
                    if not (press_pos in self.edit_config_widget.geometry()):
                        self.toggle_edit_config()
        elif event.type() == QEvent.KeyPress:
            if event.key() == Qt.Key_Space:
                self.gl_widget.keyPressEvent(event)
                return True
            else:
                self.gl_widget.keyPressEvent(event)

        return super().eventFilter(obj, event)

    def toggle_edit_config(self):
        if not self.edit_config_widget.isVisible():
            self.edit_config_widget.show()

            size = self.edit_config_widget.size()
            size.setWidth(min(size.width(), self.width()))
            size.setHeight(min(size.height(), self.height()))

            self.edit_config_widget.setFixedSize(size)

            self.edit_config_widget.setGeometry(
                0, self.bar_widget.height() + 20,
                size.width(), size.height()
            )
        else:
            self.edit_config_widget.hide()
