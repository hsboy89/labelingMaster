"""
YOLO Segmentation Labeling Tool
Made by Anti-Gravity

PyQt5 기반 폴리곤 라벨링 도구
출력 형식: YOLO Segmentation (.txt)
"""

import sys
import os
import json
from pathlib import Path
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QListWidget, QListWidgetItem, QFileDialog,
    QInputDialog, QMessageBox, QScrollArea, QSplitter, QGroupBox,
    QShortcut, QStatusBar, QToolBar, QAction, QComboBox, QSpinBox
)
from PyQt5.QtCore import Qt, QPoint, QPointF, QRectF
from PyQt5.QtGui import (
    QPixmap, QPainter, QPen, QColor, QBrush, QPolygonF,
    QKeySequence, QImage, QWheelEvent, QMouseEvent
)


class ImageCanvas(QLabel):
    """이미지 캔버스 - 폴리곤 그리기 영역"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent_window = parent
        self.setMouseTracking(True)
        self.setAlignment(Qt.AlignCenter)
        
        # 이미지 관련
        self.original_pixmap = None
        self.scale_factor = 1.0
        self.offset = QPoint(0, 0)
        
        # 폴리곤 관련
        self.polygons = []  # [(label, [QPointF, ...]), ...]
        self.current_polygon = []  # 현재 그리는 중인 폴리곤
        self.current_label = None
        
        # BBox 관련 (Detection 모드)
        self.bboxes = []  # [(label, QRectF), ...]
        self.current_bbox_start = None
        self.current_bbox_end = None
        self.selected_bbox_idx = -1
        
        # 모드: "segmentation" or "detection"
        self.annotation_mode = "segmentation"
        
        # 편집 모드
        self.drawing_mode = False
        self.editing_mode = False
        self.selected_polygon_idx = -1
        self.selected_point_idx = -1
        self.dragging = False
        self.bbox_drag_type = None  # 'move', 'resize_tl', 'resize_tr', 'resize_bl', 'resize_br'
        self.bbox_drag_offset = None
        self.polygon_drag_offset = None  # 폴리곤 전체 이동 시 오프셋
        
        # 마우스 위치
        self.mouse_pos = QPoint(0, 0)
        
        # 색상 팔레트
        self.colors = [
            QColor(255, 0, 0, 150),      # 빨강
            QColor(0, 255, 0, 150),      # 초록
            QColor(0, 0, 255, 150),      # 파랑
            QColor(255, 255, 0, 150),    # 노랑
            QColor(255, 0, 255, 150),    # 마젠타
            QColor(0, 255, 255, 150),    # 시안
            QColor(255, 128, 0, 150),    # 주황
            QColor(128, 0, 255, 150),    # 보라
        ]
    
    def set_image(self, pixmap):
        """이미지 설정"""
        self.original_pixmap = pixmap
        self.scale_factor = 1.0
        self.polygons = []
        self.current_polygon = []
        self.bboxes = []
        self.current_bbox_start = None
        self.current_bbox_end = None
        self.selected_bbox_idx = -1
        self.update_display()
    
    def update_display(self):
        """화면 갱신"""
        if self.original_pixmap is None:
            return
        
        # 스케일 적용
        scaled_pixmap = self.original_pixmap.scaled(
            int(self.original_pixmap.width() * self.scale_factor),
            int(self.original_pixmap.height() * self.scale_factor),
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation
        )
        
        # 폴리곤 그리기
        canvas = QPixmap(scaled_pixmap)
        painter = QPainter(canvas)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # 완성된 폴리곤 그리기
        for idx, (label, points) in enumerate(self.polygons):
            color = self.colors[hash(label) % len(self.colors)]
            
            # 선택된 폴리곤 강조
            if idx == self.selected_polygon_idx:
                pen = QPen(QColor(255, 255, 255), 3)
            else:
                pen = QPen(color.darker(150), 2)
            
            painter.setPen(pen)
            painter.setBrush(QBrush(color))
            
            # 스케일 적용된 좌표
            scaled_points = [QPointF(p.x() * self.scale_factor, p.y() * self.scale_factor) for p in points]
            polygon = QPolygonF(scaled_points)
            painter.drawPolygon(polygon)
            
            # 꼭짓점 표시
            painter.setBrush(QBrush(Qt.white))
            painter.setPen(QPen(Qt.black, 1))
            for i, p in enumerate(scaled_points):
                if idx == self.selected_polygon_idx and i == self.selected_point_idx:
                    painter.setBrush(QBrush(Qt.yellow))
                    painter.drawEllipse(p, 8, 8)
                    painter.setBrush(QBrush(Qt.white))
                else:
                    painter.drawEllipse(p, 5, 5)
            
            # 라벨 텍스트
            if scaled_points:
                painter.setPen(QPen(Qt.white))
                painter.drawText(scaled_points[0] + QPointF(5, -5), label)
        
        # 현재 그리는 중인 폴리곤
        if self.current_polygon:
            painter.setPen(QPen(QColor(0, 255, 0), 2, Qt.DashLine))
            painter.setBrush(QBrush(QColor(0, 255, 0, 80)))
            
            scaled_points = [QPointF(p.x() * self.scale_factor, p.y() * self.scale_factor) for p in self.current_polygon]
            
            # 점들 연결
            for i in range(len(scaled_points) - 1):
                painter.drawLine(scaled_points[i], scaled_points[i + 1])
            
            # 마우스까지 가상 연결선 (마우스 좌표를 이미지 좌표로 변환 후 스케일링)
            if self.drawing_mode and scaled_points:
                mouse_img = self.image_coords(self.mouse_pos)
                mouse_scaled = QPointF(mouse_img.x() * self.scale_factor, mouse_img.y() * self.scale_factor)
                painter.drawLine(scaled_points[-1], mouse_scaled)
            
            # 꼭짓점 표시
            painter.setBrush(QBrush(Qt.green))
            for idx_pt, p in enumerate(scaled_points):
                # 첫 번째 점: 3점 이상이고 마우스가 가까우면 빨간색으로 크게 강조
                if idx_pt == 0 and len(scaled_points) >= 3 and self.drawing_mode:
                    mouse_img = self.image_coords(self.mouse_pos)
                    first_pt = self.current_polygon[0]
                    dist = ((first_pt.x() - mouse_img.x())**2 + (first_pt.y() - mouse_img.y())**2)**0.5
                    if dist < 15 / self.scale_factor:
                        # 닫기 가능 표시 - 빨간 원으로 강조
                        painter.setBrush(QBrush(QColor(255, 50, 50)))
                        painter.setPen(QPen(QColor(255, 255, 255), 2))
                        painter.drawEllipse(p, 10, 10)
                        painter.setPen(QPen(QColor(0, 255, 0), 2, Qt.DashLine))
                        painter.setBrush(QBrush(Qt.green))
                        continue
                painter.drawEllipse(p, 5, 5)
        
        # ===== BBox 렌더링 (Detection 모드) =====
        # 완성된 바운딩 박스
        for idx, (label, rect) in enumerate(self.bboxes):
            color = self.colors[hash(label) % len(self.colors)]
            
            if idx == self.selected_bbox_idx:
                pen = QPen(QColor(255, 255, 255), 3)
            else:
                pen = QPen(color.darker(150), 2)
            
            painter.setPen(pen)
            fill_color = QColor(color)
            fill_color.setAlpha(60)
            painter.setBrush(QBrush(fill_color))
            
            scaled_rect = QRectF(
                rect.x() * self.scale_factor, rect.y() * self.scale_factor,
                rect.width() * self.scale_factor, rect.height() * self.scale_factor
            )
            painter.drawRect(scaled_rect)
            
            # 코너 핸들
            painter.setBrush(QBrush(Qt.white))
            painter.setPen(QPen(Qt.black, 1))
            corners = [scaled_rect.topLeft(), scaled_rect.topRight(),
                       scaled_rect.bottomLeft(), scaled_rect.bottomRight()]
            for c in corners:
                size = 7 if idx == self.selected_bbox_idx else 5
                painter.drawRect(QRectF(c.x() - size/2, c.y() - size/2, size, size))
            
            # 라벨 텍스트
            painter.setPen(QPen(Qt.white))
            painter.drawText(scaled_rect.topLeft() + QPointF(5, -5), label)
        
        # 현재 드래그 중인 bbox
        if self.current_bbox_start and self.current_bbox_end:
            painter.setPen(QPen(QColor(0, 255, 0), 2, Qt.DashLine))
            painter.setBrush(QBrush(QColor(0, 255, 0, 40)))
            sx = self.current_bbox_start.x() * self.scale_factor
            sy = self.current_bbox_start.y() * self.scale_factor
            ex = self.current_bbox_end.x() * self.scale_factor
            ey = self.current_bbox_end.y() * self.scale_factor
            painter.drawRect(QRectF(QPointF(sx, sy), QPointF(ex, ey)).normalized())
        
        painter.end()
        self.setPixmap(canvas)
    
    def image_coords(self, pos):
        """화면 좌표 → 이미지 좌표 변환"""
        # 캔버스 내에서의 실제 이미지 위치 계산
        pixmap_rect = self.pixmap().rect()
        label_rect = self.rect()
        
        # 중앙 정렬 오프셋
        offset_x = (label_rect.width() - pixmap_rect.width()) / 2
        offset_y = (label_rect.height() - pixmap_rect.height()) / 2
        
        # 이미지 좌표로 변환
        img_x = (pos.x() - offset_x) / self.scale_factor
        img_y = (pos.y() - offset_y) / self.scale_factor
        
        return QPointF(img_x, img_y)
    
    def mousePressEvent(self, event: QMouseEvent):
        if self.original_pixmap is None:
            return
        
        img_pos = self.image_coords(event.pos())
        
        if event.button() == Qt.LeftButton:
            # ===== Detection 모드 =====
            if self.annotation_mode == "detection":
                if self.drawing_mode:
                    self.current_bbox_start = img_pos
                    self.current_bbox_end = img_pos
                elif self.editing_mode:
                    # 코너 핸들 클릭 체크
                    for bbox_idx, (label, rect) in enumerate(self.bboxes):
                        nr = rect.normalized()
                        corners = {'resize_tl': nr.topLeft(), 'resize_tr': nr.topRight(),
                                   'resize_bl': nr.bottomLeft(), 'resize_br': nr.bottomRight()}
                        for drag_type, corner in corners.items():
                            dist = ((corner.x() - img_pos.x())**2 + (corner.y() - img_pos.y())**2)**0.5
                            if dist < 10 / self.scale_factor:
                                self.selected_bbox_idx = bbox_idx
                                self.dragging = True
                                self.bbox_drag_type = drag_type
                                self.update_display()
                                return
                    # 박스 내부 클릭 - 이동
                    for bbox_idx, (label, rect) in enumerate(self.bboxes):
                        if rect.normalized().contains(img_pos):
                            self.selected_bbox_idx = bbox_idx
                            self.dragging = True
                            self.bbox_drag_type = 'move'
                            self.bbox_drag_offset = QPointF(img_pos.x() - rect.normalized().x(),
                                                             img_pos.y() - rect.normalized().y())
                            self.update_display()
                            return
                    self.selected_bbox_idx = -1
                    self.update_display()
                return
            
            # ===== Segmentation 모드 (기존) =====
            if self.drawing_mode:
                if len(self.current_polygon) >= 3:
                    first_pt = self.current_polygon[0]
                    dist = ((first_pt.x() - img_pos.x())**2 + (first_pt.y() - img_pos.y())**2)**0.5
                    if dist < 15 / self.scale_factor:
                        self.finish_polygon()
                        return
                self.current_polygon.append(img_pos)
                self.update_display()
            
            elif self.editing_mode:
                for poly_idx, (label, points) in enumerate(self.polygons):
                    for pt_idx, pt in enumerate(points):
                        dist = ((pt.x() - img_pos.x())**2 + (pt.y() - img_pos.y())**2)**0.5
                        if dist < 10 / self.scale_factor:
                            self.selected_polygon_idx = poly_idx
                            self.selected_point_idx = pt_idx
                            self.dragging = True
                            self.update_display()
                            return
                for poly_idx, (label, points) in enumerate(self.polygons):
                    polygon = QPolygonF(points)
                    if polygon.containsPoint(img_pos, Qt.OddEvenFill):
                        self.selected_polygon_idx = poly_idx
                        self.selected_point_idx = -1
                        self.dragging = True
                        self.polygon_drag_offset = QPointF(img_pos.x(), img_pos.y())
                        self.update_display()
                        return
                self.selected_polygon_idx = -1
                self.selected_point_idx = -1
                self.update_display()
        
        elif event.button() == Qt.RightButton:
            if self.annotation_mode == "segmentation":
                if self.drawing_mode and len(self.current_polygon) >= 3:
                    self.finish_polygon()
    
    def mouseMoveEvent(self, event: QMouseEvent):
        self.mouse_pos = event.pos()
        
        if self.original_pixmap is None:
            return
        
        img_pos = self.image_coords(event.pos())
        
        # Detection 모드 드래그
        if self.annotation_mode == "detection":
            if self.drawing_mode and self.current_bbox_start:
                self.current_bbox_end = img_pos
                self.update_display()
            elif self.dragging and self.selected_bbox_idx >= 0:
                label, rect = self.bboxes[self.selected_bbox_idx]
                nr = rect.normalized()
                if self.bbox_drag_type == 'move' and self.bbox_drag_offset:
                    new_x = img_pos.x() - self.bbox_drag_offset.x()
                    new_y = img_pos.y() - self.bbox_drag_offset.y()
                    new_rect = QRectF(new_x, new_y, nr.width(), nr.height())
                    self.bboxes[self.selected_bbox_idx] = (label, new_rect)
                elif self.bbox_drag_type == 'resize_tl':
                    self.bboxes[self.selected_bbox_idx] = (label, QRectF(img_pos, nr.bottomRight()))
                elif self.bbox_drag_type == 'resize_tr':
                    self.bboxes[self.selected_bbox_idx] = (label, QRectF(QPointF(nr.left(), img_pos.y()), QPointF(img_pos.x(), nr.bottom())))
                elif self.bbox_drag_type == 'resize_bl':
                    self.bboxes[self.selected_bbox_idx] = (label, QRectF(QPointF(img_pos.x(), nr.top()), QPointF(nr.right(), img_pos.y())))
                elif self.bbox_drag_type == 'resize_br':
                    self.bboxes[self.selected_bbox_idx] = (label, QRectF(nr.topLeft(), img_pos))
                self.update_display()
            return
        
        # Segmentation 모드
        if self.dragging and self.selected_point_idx >= 0:
            self.polygons[self.selected_polygon_idx][1][self.selected_point_idx] = img_pos
            self.update_display()
        elif self.dragging and self.selected_polygon_idx >= 0 and self.polygon_drag_offset:
            # 폴리곤 전체 이동
            dx = img_pos.x() - self.polygon_drag_offset.x()
            dy = img_pos.y() - self.polygon_drag_offset.y()
            label, points = self.polygons[self.selected_polygon_idx]
            new_points = [QPointF(p.x() + dx, p.y() + dy) for p in points]
            self.polygons[self.selected_polygon_idx] = (label, new_points)
            self.polygon_drag_offset = QPointF(img_pos.x(), img_pos.y())
            self.update_display()
        elif self.drawing_mode:
            self.update_display()
    
    def mouseReleaseEvent(self, event: QMouseEvent):
        if self.annotation_mode == "detection" and self.drawing_mode and self.current_bbox_start and self.current_bbox_end:
            img_pos = self.image_coords(event.pos())
            self.current_bbox_end = img_pos
            rect = QRectF(self.current_bbox_start, self.current_bbox_end).normalized()
            if rect.width() > 3 and rect.height() > 3 and self.current_label:
                self.bboxes.append((self.current_label, rect))
                if self.parent_window:
                    self.parent_window.update_annotation_list()
                    self.parent_window.statusBar.showMessage(
                        f"✅ BBox 완성! (총 {len(self.bboxes)}개) - 라벨: {self.current_label}")
            self.current_bbox_start = None
            self.current_bbox_end = None
            self.update_display()
            # 자동 저장
            if self.parent_window and rect.width() > 3 and rect.height() > 3 and self.current_label:
                self.parent_window.save_labels()
        # 폴리곤 전체 이동 후 자동 저장
        if self.dragging and self.polygon_drag_offset and self.selected_polygon_idx >= 0:
            if self.parent_window:
                self.parent_window.save_labels()
        self.dragging = False
        self.bbox_drag_type = None
        self.bbox_drag_offset = None
        self.polygon_drag_offset = None
    
    def wheelEvent(self, event: QWheelEvent):
        """마우스 휠 줌"""
        if self.original_pixmap is None:
            return
        
        delta = event.angleDelta().y()
        if delta > 0:
            self.scale_factor *= 1.1
        else:
            self.scale_factor /= 1.1
        
        self.scale_factor = max(0.1, min(5.0, self.scale_factor))
        self.update_display()
        
        if self.parent_window:
            self.parent_window.update_status()
    
    def finish_polygon(self):
        """현재 폴리곤 완성"""
        if len(self.current_polygon) >= 3 and self.current_label:
            self.polygons.append((self.current_label, self.current_polygon.copy()))
            self.current_polygon = []
            self.update_display()
            
            if self.parent_window:
                self.parent_window.update_polygon_list()
                count = len(self.polygons)
                self.parent_window.statusBar.showMessage(
                    f"✅ 폴리곤 완성! (총 {count}개) - 라벨: {self.current_label}"
                )
            
            # 완성 효과: 잠깐 반짝임
            from PyQt5.QtCore import QTimer
            original_polygons = self.polygons
            last_idx = len(self.polygons) - 1
            
            def flash_effect():
                self.update_display()
            
            # 완성된 폴리곤을 강조하기 위해 선택 표시 잠깐 켜졌다 꺼짐
            self.selected_polygon_idx = last_idx
            self.update_display()
            QTimer.singleShot(500, self._clear_flash)
            
            # 자동 저장
            if self.parent_window:
                self.parent_window.save_labels()
    
    def _clear_flash(self):
        """폴리곤 완성 반짝임 효과 해제"""
        self.selected_polygon_idx = -1
        self.selected_point_idx = -1
        self.update_display()
    
    def delete_selected_polygon(self):
        """선택된 폴리곤 삭제"""
        if 0 <= self.selected_polygon_idx < len(self.polygons):
            del self.polygons[self.selected_polygon_idx]
            self.selected_polygon_idx = -1
            self.selected_point_idx = -1
            self.update_display()
            
            if self.parent_window:
                self.parent_window.update_annotation_list()
                self.parent_window.save_labels()
    
    def delete_selected_bbox(self):
        """선택된 BBox 삭제"""
        if 0 <= self.selected_bbox_idx < len(self.bboxes):
            del self.bboxes[self.selected_bbox_idx]
            self.selected_bbox_idx = -1
            self.update_display()
            
            if self.parent_window:
                self.parent_window.update_annotation_list()
                self.parent_window.save_labels()
    
    def get_yolo_format(self):
        """YOLO segmentation 형식으로 변환"""
        if self.original_pixmap is None:
            return []
        
        img_w = self.original_pixmap.width()
        img_h = self.original_pixmap.height()
        
        lines = []
        for label, points in self.polygons:
            class_id = self.parent_window.get_class_id(label) if self.parent_window else 0
            coords = []
            for p in points:
                x_norm = max(0, min(1, p.x() / img_w))
                y_norm = max(0, min(1, p.y() / img_h))
                coords.append(f"{x_norm:.6f}")
                coords.append(f"{y_norm:.6f}")
            line = f"{class_id} " + " ".join(coords)
            lines.append(line)
        
        return lines
    
    def get_yolo_detection_format(self):
        """YOLO detection 형식으로 변환 (class_id x_center y_center width height)"""
        if self.original_pixmap is None:
            return []
        
        img_w = self.original_pixmap.width()
        img_h = self.original_pixmap.height()
        
        lines = []
        for label, rect in self.bboxes:
            class_id = self.parent_window.get_class_id(label) if self.parent_window else 0
            nr = rect.normalized()
            x_center = max(0, min(1, (nr.x() + nr.width() / 2) / img_w))
            y_center = max(0, min(1, (nr.y() + nr.height() / 2) / img_h))
            w = max(0, min(1, nr.width() / img_w))
            h = max(0, min(1, nr.height() / img_h))
            line = f"{class_id} {x_center:.6f} {y_center:.6f} {w:.6f} {h:.6f}"
            lines.append(line)
        
        return lines


class YOLOSegLabeler(QMainWindow):
    """메인 윈도우"""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("YOLO Segmentation Labeler - Anti-Gravity")
        self.setGeometry(100, 100, 1400, 900)
        
        # 데이터
        self.image_dir = None
        self.image_files = []
        self.current_idx = -1
        self.classes = []  # 클래스 목록
        
        self.init_ui()
        self.init_shortcuts()
        self.load_config()
    
    def init_ui(self):
        """UI 초기화"""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QHBoxLayout(central_widget)
        
        # ===== 왼쪽 툴바 =====
        left_panel = QVBoxLayout()
        
        # 파일 버튼들
        file_group = QGroupBox("File")
        file_layout = QVBoxLayout()
        
        self.btn_open = QPushButton("📂 Open")
        self.btn_open.clicked.connect(self.open_image)
        file_layout.addWidget(self.btn_open)
        
        self.btn_open_dir = QPushButton("📁 Open Dir")
        self.btn_open_dir.clicked.connect(self.open_directory)
        file_layout.addWidget(self.btn_open_dir)
        
        self.btn_save = QPushButton("💾 Save")
        self.btn_save.clicked.connect(self.save_labels)
        file_layout.addWidget(self.btn_save)
        
        file_group.setLayout(file_layout)
        left_panel.addWidget(file_group)
        
        # 모드 선택
        mode_group = QGroupBox("Mode")
        mode_layout = QVBoxLayout()
        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["🔷 Segmentation", "🔶 Detection"])
        self.mode_combo.currentIndexChanged.connect(self.switch_mode)
        self.mode_combo.setStyleSheet("font-size: 12px; font-weight: bold; padding: 4px;")
        mode_layout.addWidget(self.mode_combo)
        mode_group.setLayout(mode_layout)
        left_panel.addWidget(mode_group)
        
        # 네비게이션
        nav_group = QGroupBox("Navigation")
        nav_layout = QVBoxLayout()
        
        self.btn_prev = QPushButton("⬅ Prev Image")
        self.btn_prev.clicked.connect(self.prev_image)
        nav_layout.addWidget(self.btn_prev)
        
        self.btn_next = QPushButton("➡ Next Image")
        self.btn_next.clicked.connect(self.next_image)
        nav_layout.addWidget(self.btn_next)
        
        nav_group.setLayout(nav_layout)
        left_panel.addWidget(nav_group)
        
        # Segmentation 도구 버튼들
        self.seg_tool_group = QGroupBox("Seg Tools")
        tool_layout = QVBoxLayout()
        
        self.btn_create = QPushButton("✏️ Create Polygon")
        self.btn_create.setCheckable(True)
        self.btn_create.clicked.connect(self.toggle_draw_mode)
        tool_layout.addWidget(self.btn_create)
        
        self.btn_edit = QPushButton("🔧 Edit Polygon")
        self.btn_edit.setCheckable(True)
        self.btn_edit.clicked.connect(self.toggle_edit_mode)
        tool_layout.addWidget(self.btn_edit)
        
        self.btn_delete = QPushButton("🗑️ Delete Polygon")
        self.btn_delete.clicked.connect(self.delete_polygon)
        tool_layout.addWidget(self.btn_delete)
        
        self.btn_undo = QPushButton("↩️ Undo Point")
        self.btn_undo.clicked.connect(self.undo_point)
        tool_layout.addWidget(self.btn_undo)
        
        self.seg_tool_group.setLayout(tool_layout)
        left_panel.addWidget(self.seg_tool_group)
        
        # Detection 도구 버튼들
        self.det_tool_group = QGroupBox("Det Tools")
        det_tool_layout = QVBoxLayout()
        
        self.btn_create_bbox = QPushButton("📦 Create BBox")
        self.btn_create_bbox.setCheckable(True)
        self.btn_create_bbox.clicked.connect(self.toggle_draw_mode)
        det_tool_layout.addWidget(self.btn_create_bbox)
        
        self.btn_edit_bbox = QPushButton("🔧 Edit BBox")
        self.btn_edit_bbox.setCheckable(True)
        self.btn_edit_bbox.clicked.connect(self.toggle_edit_mode)
        det_tool_layout.addWidget(self.btn_edit_bbox)
        
        self.btn_delete_bbox = QPushButton("🗑️ Delete BBox")
        self.btn_delete_bbox.clicked.connect(self.delete_polygon)
        det_tool_layout.addWidget(self.btn_delete_bbox)
        
        self.det_tool_group.setLayout(det_tool_layout)
        self.det_tool_group.setVisible(False)  # 초기에 숨김
        left_panel.addWidget(self.det_tool_group)
        
        # 줌
        zoom_group = QGroupBox("Zoom")
        zoom_layout = QVBoxLayout()
        
        self.btn_zoom_in = QPushButton("🔍+ Zoom In")
        self.btn_zoom_in.clicked.connect(self.zoom_in)
        zoom_layout.addWidget(self.btn_zoom_in)
        
        self.btn_zoom_out = QPushButton("🔍- Zoom Out")
        self.btn_zoom_out.clicked.connect(self.zoom_out)
        zoom_layout.addWidget(self.btn_zoom_out)
        
        self.btn_fit = QPushButton("📐 Fit Window")
        self.btn_fit.clicked.connect(self.fit_window)
        zoom_layout.addWidget(self.btn_fit)
        
        self.zoom_label = QLabel("100%")
        self.zoom_label.setAlignment(Qt.AlignCenter)
        zoom_layout.addWidget(self.zoom_label)
        
        zoom_group.setLayout(zoom_layout)
        left_panel.addWidget(zoom_group)
        
        # 단축키 설명
        shortcut_group = QGroupBox("Shortcuts")
        shortcut_layout = QVBoxLayout()
        shortcut_label = QLabel(
            "Ctrl+O: Open Image\n"
            "Ctrl+S: Save\n"
            "A / D: Prev / Next\n"
            "W: Draw Mode\n"
            "E: Edit Mode\n"
            "V: Copy Prev Label\n"
            "Delete: Del Polygon\n"
            "Ctrl+Z: Undo Point\n"
            "Esc: Cancel Draw\n"
            "Wheel: Zoom In/Out"
        )
        shortcut_label.setStyleSheet("color: #555; font-size: 11px;")
        shortcut_layout.addWidget(shortcut_label)
        shortcut_group.setLayout(shortcut_layout)
        left_panel.addWidget(shortcut_group)
        
        left_panel.addStretch()
        
        # ===== 중앙 캔버스 =====
        self.scroll_area = QScrollArea()
        self.canvas = ImageCanvas(self)
        self.canvas.setMinimumSize(800, 600)
        self.scroll_area.setWidget(self.canvas)
        self.scroll_area.setWidgetResizable(True)
        
        # ===== 오른쪽 패널 =====
        right_panel = QVBoxLayout()
        
        # 클래스 목록
        class_group = QGroupBox("Classes")
        class_layout = QVBoxLayout()
        
        class_btn_layout = QHBoxLayout()
        self.btn_add_class = QPushButton("+ Add")
        self.btn_add_class.clicked.connect(self.add_class)
        class_btn_layout.addWidget(self.btn_add_class)
        
        self.btn_remove_class = QPushButton("- Remove")
        self.btn_remove_class.clicked.connect(self.remove_class)
        class_btn_layout.addWidget(self.btn_remove_class)
        class_layout.addLayout(class_btn_layout)
        
        self.class_list = QListWidget()
        self.class_list.itemClicked.connect(self.select_class)
        class_layout.addWidget(self.class_list)
        
        class_group.setLayout(class_layout)
        right_panel.addWidget(class_group)
        
        # 현재 라벨
        label_group = QGroupBox("Current Label")
        label_layout = QVBoxLayout()
        self.current_label_display = QLabel("(None)")
        self.current_label_display.setStyleSheet("font-size: 14px; font-weight: bold; color: #00AA00;")
        label_layout.addWidget(self.current_label_display)
        label_group.setLayout(label_layout)
        right_panel.addWidget(label_group)
        
        # 어노테이션 목록 (폴리곤/BBox)
        self.annotation_group = QGroupBox("Polygons")
        polygon_layout = QVBoxLayout()
        
        self.polygon_list = QListWidget()
        self.polygon_list.itemClicked.connect(self.select_polygon_from_list)
        polygon_layout.addWidget(self.polygon_list)
        
        self.annotation_group.setLayout(polygon_layout)
        right_panel.addWidget(self.annotation_group)
        
        # 이미지 목록
        image_group = QGroupBox("Images")
        image_layout = QVBoxLayout()
        
        self.image_list = QListWidget()
        self.image_list.itemDoubleClicked.connect(self.load_image_from_list)
        image_layout.addWidget(self.image_list)
        
        image_group.setLayout(image_layout)
        right_panel.addWidget(image_group)
        
        # 레이아웃 조합
        left_widget = QWidget()
        left_widget.setLayout(left_panel)
        left_widget.setFixedWidth(150)
        
        right_widget = QWidget()
        right_widget.setLayout(right_panel)
        right_widget.setFixedWidth(200)
        
        main_layout.addWidget(left_widget)
        main_layout.addWidget(self.scroll_area, 1)
        main_layout.addWidget(right_widget)
        
        # 상태바
        self.statusBar = QStatusBar()
        self.setStatusBar(self.statusBar)
        self.statusBar.showMessage("Ready - Open an image or directory to start")
    
    def init_shortcuts(self):
        """단축키 설정"""
        QShortcut(QKeySequence("Ctrl+O"), self, self.open_image)
        QShortcut(QKeySequence("Ctrl+S"), self, self.save_and_next)
        QShortcut(QKeySequence("Return"), self, self.save_and_next)
        QShortcut(QKeySequence("D"), self, self.next_image)
        QShortcut(QKeySequence("A"), self, self.prev_image)
        QShortcut(QKeySequence("W"), self, self.toggle_draw_mode)
        QShortcut(QKeySequence("E"), self, self.toggle_edit_mode)
        QShortcut(QKeySequence("Delete"), self, self.delete_polygon)
        QShortcut(QKeySequence("Ctrl+Z"), self, self.undo_point)
        QShortcut(QKeySequence("Escape"), self, self.cancel_drawing)
        QShortcut(QKeySequence("V"), self, self.copy_previous_labels)
    
    def load_config(self):
        """설정 파일 로드"""
        config_path = Path("labeler_config.json")
        if config_path.exists():
            try:
                with open(config_path) as f:
                    config = json.load(f)
                    self.classes = config.get("classes", [])
                    self.update_class_list()
            except:
                pass
    
    def save_config(self):
        """설정 파일 저장"""
        config = {"classes": self.classes}
        with open("labeler_config.json", "w") as f:
            json.dump(config, f, indent=2)
    
    def update_class_list(self):
        """클래스 목록 UI 갱신"""
        self.class_list.clear()
        for i, cls in enumerate(self.classes):
            item = QListWidgetItem(f"{i}: {cls}")
            color = self.canvas.colors[hash(cls) % len(self.canvas.colors)]
            item.setBackground(color)
            self.class_list.addItem(item)
    
    def update_polygon_list(self):
        """폴리곤/BBox 목록 UI 갱신"""
        self.polygon_list.clear()
        if self.canvas.annotation_mode == "detection":
            for i, (label, rect) in enumerate(self.canvas.bboxes):
                nr = rect.normalized()
                item = QListWidgetItem(f"{i}: {label} ({int(nr.width())}x{int(nr.height())})")
                self.polygon_list.addItem(item)
        else:
            for i, (label, points) in enumerate(self.canvas.polygons):
                item = QListWidgetItem(f"{i}: {label} ({len(points)} pts)")
                self.polygon_list.addItem(item)
    
    def update_annotation_list(self):
        """어노테이션 목록 갱신 (update_polygon_list 래퍼)"""
        self.update_polygon_list()
    
    def switch_mode(self, index):
        """Segmentation ↔ Detection 모드 전환"""
        # 도구 모드 초기화
        self.canvas.drawing_mode = False
        self.canvas.editing_mode = False
        self.canvas.current_polygon = []
        self.canvas.current_bbox_start = None
        self.canvas.current_bbox_end = None
        self.btn_create.setChecked(False)
        self.btn_edit.setChecked(False)
        self.btn_create_bbox.setChecked(False)
        self.btn_edit_bbox.setChecked(False)
        
        if index == 0:
            self.canvas.annotation_mode = "segmentation"
            self.seg_tool_group.setVisible(True)
            self.det_tool_group.setVisible(False)
            self.annotation_group.setTitle("Polygons")
            self.setWindowTitle("YOLO Segmentation Labeler - Anti-Gravity")
        else:
            self.canvas.annotation_mode = "detection"
            self.seg_tool_group.setVisible(False)
            self.det_tool_group.setVisible(True)
            self.annotation_group.setTitle("BBoxes")
            self.setWindowTitle("YOLO Detection Labeler - Anti-Gravity")
        
        # 현재 이미지가 있으면 해당 모드의 라벨 로드
        if self.current_idx >= 0 and self.image_files:
            # 이미지는 유지, 어노테이션만 다시 로드
            self.canvas.polygons = []
            self.canvas.bboxes = []
            self.load_existing_labels()
            self.update_polygon_list()
            self.canvas.update_display()
        
        self.update_status()
        mode_name = "Segmentation" if index == 0 else "Detection"
        self.statusBar.showMessage(f"Mode: {mode_name}")
    
    def update_image_list(self):
        """이미지 목록 UI 갱신"""
        self.image_list.clear()
        for i, img_path in enumerate(self.image_files):
            name = Path(img_path).name
            item = QListWidgetItem(f"{i+1}. {name}")
            
            label_path = self.get_label_path(img_path)
            if label_path.exists():
                item.setForeground(QColor(0, 150, 0))
            
            if i == self.current_idx:
                item.setBackground(QColor(200, 200, 255))
            
            self.image_list.addItem(item)
    
    def update_status(self):
        """상태바 갱신"""
        zoom_pct = int(self.canvas.scale_factor * 100)
        self.zoom_label.setText(f"{zoom_pct}%")
        
        if self.current_idx >= 0 and self.image_files:
            img_name = Path(self.image_files[self.current_idx]).name
            mode = "Seg" if self.canvas.annotation_mode == "segmentation" else "Det"
            count = len(self.canvas.polygons) if self.canvas.annotation_mode == "segmentation" else len(self.canvas.bboxes)
            ann_type = "Polygons" if self.canvas.annotation_mode == "segmentation" else "BBoxes"
            self.statusBar.showMessage(
                f"[{mode}] {img_name} | "
                f"{self.current_idx + 1}/{len(self.image_files)} | "
                f"Zoom: {zoom_pct}% | "
                f"{ann_type}: {count}"
            )
    
    def get_class_id(self, label):
        """라벨 → 클래스 ID"""
        if label in self.classes:
            return self.classes.index(label)
        return 0
    
    def get_label_path(self, image_path):
        """이미지 경로 → 라벨 파일 경로"""
        img_path = Path(image_path)
        
        parts = list(img_path.parts)
        target_folder = "labels_det" if self.canvas.annotation_mode == "detection" else "labels_seg"
        
        replaced = False
        for i, p in enumerate(parts):
            if p == "images":
                parts[i] = target_folder
                replaced = True
                break
        
        if not replaced:
            # images 폴더가 없으면 같은 디렉토리에 저장
            return img_path.with_suffix(".txt")
        
        label_path = Path(*parts).with_suffix(".txt")
        return label_path
    
    # ===== 파일 작업 =====
    
    def open_image(self):
        """단일 이미지 열기"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Open Image", "",
            "Images (*.png *.jpg *.jpeg *.bmp *.gif)"
        )
        if file_path:
            self.image_files = [file_path]
            self.current_idx = 0
            self.load_current_image()
    
    def open_directory(self):
        """폴더 열기"""
        dir_path = QFileDialog.getExistingDirectory(self, "Open Directory")
        if dir_path:
            self.image_dir = dir_path
            
            extensions = [".png", ".jpg", ".jpeg", ".bmp", ".gif"]
            self.image_files = []
            
            for ext in extensions:
                self.image_files.extend(Path(dir_path).glob(f"*{ext}"))
            
            seen = set()
            unique_files = []
            for p in self.image_files:
                key = str(p).lower()
                if key not in seen:
                    seen.add(key)
                    unique_files.append(p)
            self.image_files = sorted([str(p) for p in unique_files])
            
            if self.image_files:
                self.current_idx = 0
                self.load_current_image()
                self.update_image_list()
                self.statusBar.showMessage(f"Loaded {len(self.image_files)} images from {dir_path}")
            else:
                QMessageBox.warning(self, "Warning", "No images found in directory")
    
    def load_current_image(self):
        """현재 인덱스의 이미지 로드"""
        if 0 <= self.current_idx < len(self.image_files):
            img_path = self.image_files[self.current_idx]
            pixmap = QPixmap(img_path)
            
            if not pixmap.isNull():
                self.canvas.set_image(pixmap)
                self.load_existing_labels()
                self.update_polygon_list()
                self.update_image_list()
                self.update_status()
    
    def load_existing_labels(self):
        """기존 라벨 파일 로드"""
        if self.current_idx < 0:
            return
        
        label_path = self.get_label_path(self.image_files[self.current_idx])
        
        if not label_path.exists():
            return
        
        try:
            with open(label_path) as f:
                lines = f.readlines()
            
            img_w = self.canvas.original_pixmap.width()
            img_h = self.canvas.original_pixmap.height()
            
            if self.canvas.annotation_mode == "detection":
                # Detection 포맷: class_id x_center y_center width height
                for line in lines:
                    parts = line.strip().split()
                    if len(parts) != 5:
                        continue
                    class_id = int(parts[0])
                    xc, yc, w, h = [float(x) for x in parts[1:]]
                    
                    if class_id < len(self.classes):
                        label = self.classes[class_id]
                    else:
                        label = f"class_{class_id}"
                    
                    x = (xc - w/2) * img_w
                    y = (yc - h/2) * img_h
                    bw = w * img_w
                    bh = h * img_h
                    self.canvas.bboxes.append((label, QRectF(x, y, bw, bh)))
            else:
                # Segmentation 포맷
                for line in lines:
                    parts = line.strip().split()
                    if len(parts) < 7:
                        continue
                    class_id = int(parts[0])
                    coords = [float(x) for x in parts[1:]]
                    
                    if class_id < len(self.classes):
                        label = self.classes[class_id]
                    else:
                        label = f"class_{class_id}"
                    
                    points = []
                    for i in range(0, len(coords), 2):
                        x = coords[i] * img_w
                        y = coords[i + 1] * img_h
                        points.append(QPointF(x, y))
                    self.canvas.polygons.append((label, points))
            
            self.canvas.update_display()
            self.update_polygon_list()
            
        except Exception as e:
            print(f"Error loading labels: {e}")
    
    def save_labels(self):
        """라벨 저장"""
        if self.current_idx < 0 or not self.image_files:
            print("[DEBUG] save_labels: no image loaded")
            return
        
        if self.canvas.annotation_mode == "segmentation":
            if len(self.canvas.current_polygon) >= 3:
                self.canvas.finish_polygon()
        
        label_path = self.get_label_path(self.image_files[self.current_idx])
        print(f"[DEBUG] save_labels: mode={self.canvas.annotation_mode}, path={label_path}")
        label_path.parent.mkdir(parents=True, exist_ok=True)
        
        if self.canvas.annotation_mode == "detection":
            lines = self.canvas.get_yolo_detection_format()
        else:
            lines = self.canvas.get_yolo_format()
        
        print(f"[DEBUG] save_labels: {len(lines)} lines to write")
        
        with open(label_path, "w") as f:
            f.write("\n".join(lines))
        
        mode = "Det" if self.canvas.annotation_mode == "detection" else "Seg"
        self.statusBar.showMessage(f"[{mode}] Saved: {label_path}")
        self.update_image_list()
    
    def save_and_next(self):
        """저장 후 다음 이미지로 이동"""
        self.save_labels()
        self.next_image()
    
    # ===== 네비게이션 =====
    
    def prev_image(self):
        """이전 이미지"""
        if self.current_idx > 0:
            self.current_idx -= 1
            self.load_current_image()
    
    def next_image(self):
        """다음 이미지"""
        if self.current_idx < len(self.image_files) - 1:
            self.current_idx += 1
            self.load_current_image()
    
    def load_image_from_list(self, item):
        """목록에서 이미지 선택"""
        idx = self.image_list.row(item)
        if idx != self.current_idx:
            self.current_idx = idx
            self.load_current_image()
    
    # ===== 도구 =====
    
    def toggle_draw_mode(self):
        """그리기 모드 토글"""
        self.canvas.drawing_mode = not self.canvas.drawing_mode
        self.canvas.editing_mode = False
        
        is_det = self.canvas.annotation_mode == "detection"
        
        if is_det:
            self.btn_create_bbox.setChecked(self.canvas.drawing_mode)
            self.btn_edit_bbox.setChecked(False)
        else:
            self.btn_create.setChecked(self.canvas.drawing_mode)
            self.btn_edit.setChecked(False)
        
        if self.canvas.drawing_mode:
            if not self.canvas.current_label:
                if self.classes:
                    self.canvas.current_label = self.classes[0]
                else:
                    QMessageBox.warning(self, "Warning", "Please add a class first!")
                    self.canvas.drawing_mode = False
                    if is_det:
                        self.btn_create_bbox.setChecked(False)
                    else:
                        self.btn_create.setChecked(False)
                    return
            
            tool = "BBox" if is_det else "Polygon"
            self.statusBar.showMessage(f"Drawing {tool} - Label: {self.canvas.current_label}")
        else:
            self.statusBar.showMessage("Drawing mode OFF")
    
    def toggle_edit_mode(self):
        """편집 모드 토글"""
        self.canvas.editing_mode = not self.canvas.editing_mode
        self.canvas.drawing_mode = False
        
        is_det = self.canvas.annotation_mode == "detection"
        
        if is_det:
            self.btn_edit_bbox.setChecked(self.canvas.editing_mode)
            self.btn_create_bbox.setChecked(False)
        else:
            self.btn_edit.setChecked(self.canvas.editing_mode)
            self.btn_create.setChecked(False)
        
        if self.canvas.editing_mode:
            tool = "BBox" if is_det else "Polygon"
            self.statusBar.showMessage(f"Edit {tool} - Click to select, drag to move/resize")
        else:
            self.statusBar.showMessage("Edit mode OFF")
    
    def delete_polygon(self):
        """선택된 어노테이션 삭제"""
        if self.canvas.annotation_mode == "detection":
            self.canvas.delete_selected_bbox()
        else:
            self.canvas.delete_selected_polygon()
    
    def undo_point(self):
        """마지막 작업 되돌리기 (Ctrl+Z)"""
        if self.canvas.annotation_mode == "detection":
            # Detection: 마지막 BBox 제거
            if self.canvas.bboxes:
                self.canvas.bboxes.pop()
                self.canvas.selected_bbox_idx = -1
                self.canvas.update_display()
                self.update_polygon_list()
                self.save_labels()
                self.statusBar.showMessage(f"↩️ BBox 되돌리기 (남은: {len(self.canvas.bboxes)}개)")
            else:
                self.statusBar.showMessage("⚠️ 되돌릴 BBox가 없습니다")
        else:
            # Segmentation: 그리는 중이면 마지막 점, 아니면 마지막 폴리곤 제거
            if self.canvas.current_polygon:
                self.canvas.current_polygon.pop()
                self.canvas.update_display()
                self.statusBar.showMessage(f"↩️ 점 되돌리기 (남은: {len(self.canvas.current_polygon)}개)")
            elif self.canvas.polygons:
                self.canvas.polygons.pop()
                self.canvas.selected_polygon_idx = -1
                self.canvas.update_display()
                self.update_polygon_list()
                self.save_labels()
                self.statusBar.showMessage(f"↩️ 폴리곤 되돌리기 (남은: {len(self.canvas.polygons)}개)")
            else:
                self.statusBar.showMessage("⚠️ 되돌릴 폴리곤이 없습니다")
    
    def cancel_drawing(self):
        """그리기 취소"""
        if self.canvas.annotation_mode == "detection":
            self.canvas.current_bbox_start = None
            self.canvas.current_bbox_end = None
            self.canvas.drawing_mode = False
            self.btn_create_bbox.setChecked(False)
        else:
            self.canvas.current_polygon = []
            self.canvas.drawing_mode = False
            self.btn_create.setChecked(False)
        self.canvas.update_display()
        self.statusBar.showMessage("Drawing cancelled")
    
    def copy_previous_labels(self):
        """이전 이미지의 라벨을 현재 이미지로 복사"""
        if self.current_idx <= 0 or not self.image_files:
            self.statusBar.showMessage("⚠️ 이전 이미지가 없습니다")
            return
        
        # 이전 이미지의 라벨 파일 경로
        prev_idx = self.current_idx - 1
        
        # 현재 모드를 유지한 채로 이전 이미지의 라벨 경로 구하기
        prev_label_path = self.get_label_path(self.image_files[prev_idx])
        
        if not prev_label_path.exists():
            self.statusBar.showMessage("⚠️ 이전 이미지에 라벨이 없습니다")
            return
        
        try:
            with open(prev_label_path) as f:
                lines = f.readlines()
            
            img_w = self.canvas.original_pixmap.width()
            img_h = self.canvas.original_pixmap.height()
            
            count = 0
            
            if self.canvas.annotation_mode == "detection":
                for line in lines:
                    parts = line.strip().split()
                    if len(parts) != 5:
                        continue
                    class_id = int(parts[0])
                    xc, yc, w, h = [float(x) for x in parts[1:]]
                    
                    label = self.classes[class_id] if class_id < len(self.classes) else f"class_{class_id}"
                    
                    x = (xc - w/2) * img_w
                    y = (yc - h/2) * img_h
                    bw = w * img_w
                    bh = h * img_h
                    self.canvas.bboxes.append((label, QRectF(x, y, bw, bh)))
                    count += 1
            else:
                for line in lines:
                    parts = line.strip().split()
                    if len(parts) < 7:
                        continue
                    class_id = int(parts[0])
                    coords = [float(x) for x in parts[1:]]
                    
                    label = self.classes[class_id] if class_id < len(self.classes) else f"class_{class_id}"
                    
                    points = []
                    for i in range(0, len(coords), 2):
                        x = coords[i] * img_w
                        y = coords[i + 1] * img_h
                        points.append(QPointF(x, y))
                    self.canvas.polygons.append((label, points))
                    count += 1
            
            self.canvas.update_display()
            self.update_polygon_list()
            
            prev_name = Path(self.image_files[prev_idx]).name
            ann_type = "BBox" if self.canvas.annotation_mode == "detection" else "Polygon"
            self.statusBar.showMessage(
                f"✅ 이전 라벨 복사 완료! {prev_name} → {count}개 {ann_type} 복사됨 (Edit 모드로 미세조정하세요)")
            
        except Exception as e:
            self.statusBar.showMessage(f"❌ 라벨 복사 실패: {e}")
    
    def zoom_in(self):
        """줌 인"""
        self.canvas.scale_factor *= 1.2
        self.canvas.scale_factor = min(5.0, self.canvas.scale_factor)
        self.canvas.update_display()
        self.update_status()
    
    def zoom_out(self):
        """줌 아웃"""
        self.canvas.scale_factor /= 1.2
        self.canvas.scale_factor = max(0.1, self.canvas.scale_factor)
        self.canvas.update_display()
        self.update_status()
    
    def fit_window(self):
        """창에 맞춤"""
        if self.canvas.original_pixmap is None:
            return
        
        # 스크롤 영역 크기에 맞춤
        scroll_size = self.scroll_area.size()
        img_size = self.canvas.original_pixmap.size()
        
        scale_w = (scroll_size.width() - 20) / img_size.width()
        scale_h = (scroll_size.height() - 20) / img_size.height()
        
        self.canvas.scale_factor = min(scale_w, scale_h, 1.0)
        self.canvas.update_display()
        self.update_status()
    
    # ===== 클래스 관리 =====
    
    def add_class(self):
        """클래스 추가"""
        name, ok = QInputDialog.getText(self, "Add Class", "Class name:")
        if ok and name:
            if name not in self.classes:
                self.classes.append(name)
                self.update_class_list()
                self.save_config()
    
    def remove_class(self):
        """클래스 제거"""
        current = self.class_list.currentRow()
        if current >= 0:
            del self.classes[current]
            self.update_class_list()
            self.save_config()
    
    def select_class(self, item):
        """클래스 선택"""
        idx = self.class_list.row(item)
        if 0 <= idx < len(self.classes):
            self.canvas.current_label = self.classes[idx]
            self.current_label_display.setText(self.canvas.current_label)
    
    def select_polygon_from_list(self, item):
        """목록에서 어노테이션 선택"""
        idx = self.polygon_list.row(item)
        if self.canvas.annotation_mode == "detection":
            self.canvas.selected_bbox_idx = idx
        else:
            self.canvas.selected_polygon_idx = idx
            self.canvas.selected_point_idx = -1
        self.canvas.update_display()
    
    def closeEvent(self, event):
        """종료 시 저장 확인"""
        has_data = (self.canvas.polygons or self.canvas.current_polygon or
                    self.canvas.bboxes)
        if has_data:
            reply = QMessageBox.question(
                self, "Save?", "Save current labels before exit?",
                QMessageBox.Yes | QMessageBox.No | QMessageBox.Cancel
            )
            
            if reply == QMessageBox.Yes:
                self.save_labels()
            elif reply == QMessageBox.Cancel:
                event.ignore()
                return
        
        event.accept()


def main():
    app = QApplication(sys.argv)
    
    # 스타일 설정
    app.setStyle("Fusion")
    
    window = YOLOSegLabeler()
    window.show()
    
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
