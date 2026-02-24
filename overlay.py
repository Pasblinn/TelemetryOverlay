"""
Racing Telemetry Overlay - Direct Wheel Input
Reads throttle/brake directly from the wheel via pygame.
Works with any game, no shared memory needed.
"""

import sys
import json
import os
from collections import deque

import pygame
from PyQt5.QtWidgets import (
    QApplication, QWidget, QDialog, QVBoxLayout, QHBoxLayout,
    QLabel, QComboBox, QCheckBox, QPushButton, QGroupBox
)
from PyQt5.QtCore import QTimer, Qt, QPointF, QRectF
from PyQt5.QtGui import (
    QPainter, QColor, QPen, QLinearGradient,
    QFont, QPainterPath, QBrush
)

# ── Config ────────────────────────────────────────────────────────
WINDOW_W = 420
WINDOW_H = 210
MIN_W = 160
MIN_H = 90
FPS = 60
GRAPH_HISTORY = 360  # ~6 seconds at 60fps
BG_OPACITY = 180     # 0-255
SMOOTHING_BARS = 0.45   # bars: responsive, immediate feedback
SMOOTHING_GRAPH = 0.15  # graph: smooth curve for trail braking analysis

CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")

# ── Colors ────────────────────────────────────────────────────────
COL_BG = QColor(15, 15, 20, BG_OPACITY)
COL_PANEL = QColor(25, 25, 35, 200)
COL_THROTTLE = QColor(0, 220, 80)
COL_THROTTLE_DIM = QColor(0, 220, 80, 40)
COL_BRAKE = QColor(230, 40, 40)
COL_BRAKE_DIM = QColor(230, 40, 40, 40)
COL_GRID = QColor(255, 255, 255, 20)
COL_TEXT = QColor(180, 180, 190)
COL_BORDER = QColor(60, 60, 75, 150)
COL_GEAR = QColor(130, 130, 145)
COL_GEAR_HOVER = QColor(200, 200, 215)

# ── Default axis config ──────────────────────────────────────────
DEFAULT_CONFIG = {
    "throttle_axis": 1,
    "brake_axis": 3,
    "axis_inverted": True,
}


def load_config():
    try:
        with open(CONFIG_FILE, "r") as f:
            cfg = json.load(f)
        # Merge with defaults
        for k, v in DEFAULT_CONFIG.items():
            if k not in cfg:
                cfg[k] = v
        return cfg
    except Exception:
        return dict(DEFAULT_CONFIG)


def save_config(cfg):
    try:
        with open(CONFIG_FILE, "w") as f:
            json.dump(cfg, f, indent=2)
    except Exception:
        pass


def init_wheel():
    """Initialize pygame joystick and return the device."""
    pygame.init()
    pygame.joystick.init()

    count = pygame.joystick.get_count()
    if count == 0:
        print("No joystick/wheel detected!")
        return None

    for i in range(count):
        js = pygame.joystick.Joystick(i)
        js.init()
        name = js.get_name().lower()
        print(f"  [{i}] {js.get_name()} — axes: {js.get_numaxes()}")
        if "g920" in name or "g29" in name or "logitech" in name:
            print(f"  -> Using: {js.get_name()}")
            return js

    js = pygame.joystick.Joystick(0)
    js.init()
    print(f"  -> Using first device: {js.get_name()}")
    return js


# ── Settings Dialog ──────────────────────────────────────────────

class SettingsDialog(QDialog):
    def __init__(self, parent, wheel, config):
        super().__init__(parent)
        self.config = config
        self.wheel = wheel
        self.setWindowTitle("Pedal Configuration")
        self.setFixedSize(320, 280)
        self.setStyleSheet("""
            QDialog { background: #1a1a24; }
            QLabel { color: #b4b4be; font: 9pt Consolas; }
            QGroupBox { color: #8888a0; font: 8pt Consolas; border: 1px solid #3c3c4b;
                         border-radius: 4px; margin-top: 8px; padding-top: 14px; }
            QGroupBox::title { subcontrol-position: top left; padding: 2px 6px; }
            QComboBox { background: #25252e; color: #e0e0e8; border: 1px solid #3c3c4b;
                        border-radius: 3px; padding: 4px 8px; font: 9pt Consolas; }
            QComboBox::drop-down { border: none; }
            QComboBox QAbstractItemView { background: #25252e; color: #e0e0e8;
                                           selection-background-color: #3c3c5b; }
            QCheckBox { color: #b4b4be; font: 9pt Consolas; }
            QCheckBox::indicator { width: 14px; height: 14px; }
            QPushButton { background: #2a2a3a; color: #e0e0e8; border: 1px solid #3c3c4b;
                          border-radius: 4px; padding: 6px 16px; font: 9pt Consolas; }
            QPushButton:hover { background: #3a3a4f; }
        """)

        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        # Device info
        dev_name = wheel.get_name() if wheel else "No device"
        num_axes = wheel.get_numaxes() if wheel else 0
        info = QLabel(f"{dev_name}\n{num_axes} axes detected")
        info.setStyleSheet("color: #7878a0; font: 8pt Consolas;")
        layout.addWidget(info)

        # Axis group
        group = QGroupBox("Axis Mapping")
        gl = QVBoxLayout(group)

        # Live axis values label
        self.live_label = QLabel("Press a pedal to see axis values...")
        self.live_label.setStyleSheet("color: #5a5a7a; font: 7pt Consolas;")
        gl.addWidget(self.live_label)

        # Throttle
        row_t = QHBoxLayout()
        row_t.addWidget(QLabel("Throttle axis:"))
        self.throttle_combo = QComboBox()
        for i in range(num_axes):
            self.throttle_combo.addItem(f"Axis {i}", i)
        self.throttle_combo.setCurrentIndex(config["throttle_axis"])
        row_t.addWidget(self.throttle_combo)
        gl.addLayout(row_t)

        # Brake
        row_b = QHBoxLayout()
        row_b.addWidget(QLabel("Brake axis:"))
        self.brake_combo = QComboBox()
        for i in range(num_axes):
            self.brake_combo.addItem(f"Axis {i}", i)
        self.brake_combo.setCurrentIndex(config["brake_axis"])
        row_b.addWidget(self.brake_combo)
        gl.addLayout(row_b)

        # Inverted
        self.invert_check = QCheckBox("Inverted axes (G920/G29 default)")
        self.invert_check.setChecked(config["axis_inverted"])
        gl.addWidget(self.invert_check)

        layout.addWidget(group)

        # Buttons
        btn_row = QHBoxLayout()
        save_btn = QPushButton("Save")
        save_btn.clicked.connect(self.on_save)
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(save_btn)
        btn_row.addWidget(cancel_btn)
        layout.addLayout(btn_row)

        # Live update timer
        self.live_timer = QTimer(self)
        self.live_timer.timeout.connect(self.update_live)
        self.live_timer.start(50)

    def update_live(self):
        if not self.wheel:
            return
        pygame.event.pump()
        n = self.wheel.get_numaxes()
        vals = []
        for i in range(min(n, 6)):
            v = self.wheel.get_axis(i)
            vals.append(f"A{i}:{v:+.2f}")
        self.live_label.setText("  ".join(vals))

    def on_save(self):
        self.config["throttle_axis"] = self.throttle_combo.currentData()
        self.config["brake_axis"] = self.brake_combo.currentData()
        self.config["axis_inverted"] = self.invert_check.isChecked()
        save_config(self.config)
        self.accept()


# ── Overlay ──────────────────────────────────────────────────────

class TelemetryOverlay(QWidget):
    def __init__(self):
        super().__init__()

        # ── Wheel ──
        print("Scanning input devices...")
        self.wheel = init_wheel()
        self.config = load_config()

        if self.wheel:
            n = self.wheel.get_numaxes()
            print(f"  Axes available: {n}")

        # ── State ──
        self.throttle = 0.0
        self.brake = 0.0
        self.smooth_throttle = 0.0
        self.smooth_brake = 0.0
        self.graph_throttle = 0.0
        self.graph_brake = 0.0
        self.throttle_history = deque([0.0] * GRAPH_HISTORY, maxlen=GRAPH_HISTORY)
        self.brake_history = deque([0.0] * GRAPH_HISTORY, maxlen=GRAPH_HISTORY)
        self.drag_pos = None
        self.gear_hovered = False

        # ── Resize state ──
        self.resize_edge = None
        self.resize_margin = 8

        # ── Window setup ──
        self.setWindowTitle("Telemetry")
        self.resize(WINDOW_W, WINDOW_H)
        self.setMinimumSize(MIN_W, MIN_H)
        self.setWindowFlags(
            Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setMouseTracking(True)

        # ── Fonts ──
        self.font_label = QFont("Consolas", 8, QFont.Bold)
        self.font_value = QFont("Consolas", 11, QFont.Bold)
        self.font_title = QFont("Consolas", 7)
        self.font_gear = QFont("Segoe UI Symbol", 10)

        # ── Timer ──
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(1000 // FPS)

    # ── Gear icon hit area ───────────────────────────────────────

    def _gear_rect(self):
        return QRectF(self.width() - 22, 4, 18, 18)

    # ── Data Reading ─────────────────────────────────────────────

    def read_pedals(self):
        if not self.wheel:
            return 0.0, 0.0

        pygame.event.pump()

        try:
            raw_t = self.wheel.get_axis(self.config["throttle_axis"])
            raw_b = self.wheel.get_axis(self.config["brake_axis"])
        except Exception:
            return 0.0, 0.0

        if self.config["axis_inverted"]:
            throttle = (1.0 - raw_t) / 2.0
            brake = (1.0 - raw_b) / 2.0
        else:
            throttle = max(0.0, raw_t)
            brake = max(0.0, raw_b)

        return max(0.0, min(1.0, throttle)), max(0.0, min(1.0, brake))

    def tick(self):
        raw_t, raw_b = self.read_pedals()

        self.smooth_throttle += SMOOTHING_BARS * (raw_t - self.smooth_throttle)
        self.smooth_brake += SMOOTHING_BARS * (raw_b - self.smooth_brake)
        self.throttle = self.smooth_throttle
        self.brake = self.smooth_brake

        self.graph_throttle += SMOOTHING_GRAPH * (raw_t - self.graph_throttle)
        self.graph_brake += SMOOTHING_GRAPH * (raw_b - self.graph_brake)
        self.throttle_history.append(self.graph_throttle)
        self.brake_history.append(self.graph_brake)

        self.update()

    # ── Painting ─────────────────────────────────────────────────

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        w = self.width()
        h = self.height()

        self.draw_background(p, w, h)

        margin = 10
        bar_w = 32
        bar_gap = 8
        bars_total_w = bar_w * 2 + bar_gap
        bar_x = margin + 4
        bar_top = 30
        bar_h = h - bar_top - margin - 18

        graph_x = bar_x + bars_total_w + 18
        graph_w = w - graph_x - margin
        graph_top = bar_top
        graph_h = bar_h

        self.draw_title(p, margin, w)
        self.draw_gear_icon(p)
        self.draw_bar(p, bar_x, bar_top, bar_w, bar_h,
                      self.throttle, COL_THROTTLE, COL_THROTTLE_DIM, "THR")
        self.draw_bar(p, bar_x + bar_w + bar_gap, bar_top, bar_w, bar_h,
                      self.brake, COL_BRAKE, COL_BRAKE_DIM, "BRK")
        self.draw_graph(p, graph_x, graph_top, graph_w, graph_h)

        p.end()

    def draw_background(self, p, w, h):
        path = QPainterPath()
        path.addRoundedRect(QRectF(0, 0, w, h), 8, 8)
        p.fillPath(path, COL_BG)
        p.setPen(QPen(COL_BORDER, 1))
        p.drawPath(path)

    def draw_title(self, p, margin, w):
        device = self.wheel.get_name() if self.wheel else "NO DEVICE"
        p.setFont(self.font_title)
        p.setPen(QColor(100, 100, 115))
        p.drawText(margin + 2, 16, f"TELEMETRY  -  {device}")

    def draw_gear_icon(self, p):
        """Draw a small gear/cog icon."""
        r = self._gear_rect()
        cx = r.center().x()
        cy = r.center().y()
        color = COL_GEAR_HOVER if self.gear_hovered else COL_GEAR

        import math
        p.setPen(QPen(color, 1.5))
        p.setBrush(Qt.NoBrush)

        # Outer cog teeth
        outer = 7.0
        inner = 5.0
        teeth = 8
        path = QPainterPath()
        for i in range(teeth * 2):
            angle = math.pi * 2 * i / (teeth * 2)
            rad = outer if i % 2 == 0 else inner
            px = cx + rad * math.cos(angle)
            py = cy + rad * math.sin(angle)
            if i == 0:
                path.moveTo(px, py)
            else:
                path.lineTo(px, py)
        path.closeSubpath()
        p.drawPath(path)

        # Center hole
        p.drawEllipse(QPointF(cx, cy), 2.0, 2.0)

    def draw_bar(self, p, x, y, w, h, value, color, dim_color, label):
        bg_rect = QRectF(x, y, w, h)
        p.fillRect(bg_rect, COL_PANEL)
        p.setPen(QPen(COL_BORDER, 1))
        p.drawRect(bg_rect)

        fill_h = h * value
        fill_y = y + h - fill_h

        grad = QLinearGradient(x, fill_y, x, y + h)
        bright = QColor(color)
        bright.setAlpha(220)
        grad.setColorAt(0.0, bright)
        dark = QColor(color)
        dark.setAlpha(140)
        grad.setColorAt(1.0, dark)

        fill_rect = QRectF(x + 1, fill_y, w - 2, fill_h)
        p.fillRect(fill_rect, QBrush(grad))

        if value > 0.01:
            glow = QColor(color)
            glow.setAlpha(180)
            p.setPen(QPen(glow, 2))
            p.drawLine(QPointF(x + 2, fill_y), QPointF(x + w - 2, fill_y))

        p.setPen(QPen(COL_GRID, 1, Qt.DotLine))
        for frac in [0.25, 0.50, 0.75]:
            gy = y + h * (1 - frac)
            p.drawLine(QPointF(x + 1, gy), QPointF(x + w - 1, gy))

        p.setFont(self.font_label)
        p.setPen(COL_TEXT)
        p.drawText(QRectF(x, y + h + 3, w, 14), Qt.AlignCenter, label)

        pct = round(value * 100)
        p.setFont(self.font_value)
        p.setPen(QColor(color))
        p.drawText(QRectF(x, y + h * 0.5 - 10, w, 20), Qt.AlignCenter, f"{pct}")

    def draw_graph(self, p, x, y, w, h):
        bg_rect = QRectF(x, y, w, h)
        p.fillRect(bg_rect, COL_PANEL)
        p.setPen(QPen(COL_BORDER, 1))
        p.drawRect(bg_rect)

        p.setPen(QPen(COL_GRID, 1, Qt.DotLine))
        for frac in [0.25, 0.50, 0.75]:
            gy = y + h * (1 - frac)
            p.drawLine(QPointF(x, gy), QPointF(x + w, gy))

        n = len(self.throttle_history)
        if n < 2:
            return

        dx = w / (n - 1)

        self.draw_trace(p, x, y, h, dx, self.brake_history, COL_BRAKE, COL_BRAKE_DIM)
        self.draw_trace(p, x, y, h, dx, self.throttle_history, COL_THROTTLE, COL_THROTTLE_DIM)

    def draw_trace(self, p, x, y, h, dx, data, color, fill_color):
        n = len(data)
        path = QPainterPath()
        fill_path = QPainterPath()

        first_x = x
        first_y = y + h - data[0] * h

        path.moveTo(first_x, first_y)
        fill_path.moveTo(first_x, y + h)
        fill_path.lineTo(first_x, first_y)

        for i in range(1, n):
            px = x + i * dx
            py = y + h - data[i] * h
            path.lineTo(px, py)
            fill_path.lineTo(px, py)

        fill_path.lineTo(x + (n - 1) * dx, y + h)
        fill_path.closeSubpath()

        fill_col = QColor(fill_color)
        fill_col.setAlpha(30)
        p.fillPath(fill_path, fill_col)

        pen = QPen(color, 1.5)
        pen.setCosmetic(True)
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)

    # ── Interaction ──────────────────────────────────────────────

    def _hit_edge(self, pos):
        m = self.resize_margin
        x, y = pos.x(), pos.y()
        w, h = self.width(), self.height()
        edge = ""
        if y >= h - m:
            edge += "b"
        if x >= w - m:
            edge += "r"
        return edge if edge else None

    def _hit_gear(self, pos):
        return self._gear_rect().contains(QPointF(pos.x(), pos.y()))

    def open_settings(self):
        self.timer.stop()
        dlg = SettingsDialog(self, self.wheel, dict(self.config))
        if dlg.exec_() == QDialog.Accepted:
            self.config = dlg.config
            print(f"Config updated: throttle=axis {self.config['throttle_axis']}, "
                  f"brake=axis {self.config['brake_axis']}, "
                  f"inverted={self.config['axis_inverted']}")
        self.timer.start(1000 // FPS)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            if self._hit_gear(event.pos()):
                self.open_settings()
                return
            edge = self._hit_edge(event.pos())
            if edge:
                self.resize_edge = edge
                self.drag_pos = event.globalPos()
            else:
                self.resize_edge = None
                self.drag_pos = event.globalPos() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, event):
        # Gear hover
        gear_hit = self._hit_gear(event.pos())
        if gear_hit != self.gear_hovered:
            self.gear_hovered = gear_hit
            self.update()

        if not (event.buttons() & Qt.LeftButton):
            if gear_hit:
                self.setCursor(Qt.PointingHandCursor)
                return
            edge = self._hit_edge(event.pos())
            if edge == "br":
                self.setCursor(Qt.SizeFDiagCursor)
            elif edge == "r":
                self.setCursor(Qt.SizeHorCursor)
            elif edge == "b":
                self.setCursor(Qt.SizeVerCursor)
            else:
                self.setCursor(Qt.ArrowCursor)
            return

        if self.resize_edge:
            delta = event.globalPos() - self.drag_pos
            self.drag_pos = event.globalPos()
            new_w = self.width()
            new_h = self.height()
            if "r" in self.resize_edge:
                new_w = max(MIN_W, new_w + delta.x())
            if "b" in self.resize_edge:
                new_h = max(MIN_H, new_h + delta.y())
            self.resize(new_w, new_h)
        elif self.drag_pos:
            self.move(event.globalPos() - self.drag_pos)

    def mouseReleaseEvent(self, event):
        self.drag_pos = None
        self.resize_edge = None

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Insert:
            self.close()

    def closeEvent(self, event):
        pygame.quit()
        event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    overlay = TelemetryOverlay()
    overlay.show()
    sys.exit(app.exec_())
