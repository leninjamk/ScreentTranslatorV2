import sys
from PySide6.QtCore import Qt, QRect, QPoint, Signal
from PySide6.QtGui import QPainter, QColor, QPen, QBrush, QPixmap, QCursor
from PySide6.QtWidgets import QWidget, QApplication
from PIL import Image
import io

class ScreenCaptureWidget(QWidget):
    # Sinal emitido quando a captura é concluída: (PIL.Image, QRect)
    capture_completed = Signal(object, object)

    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | 
                            Qt.WindowType.WindowStaysOnTopHint | 
                            Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        
        desktop = QApplication.primaryScreen().virtualGeometry()
        self.setGeometry(desktop)
        
        screen = QApplication.primaryScreen()
        self.original_pixmap = screen.grabWindow(0, desktop.x(), desktop.y(), desktop.width(), desktop.height())
        
        self.begin_point = QPoint()
        self.end_point = QPoint()
        self.is_selecting = False
        
        self.setCursor(Qt.CursorShape.CrossCursor)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.drawPixmap(self.rect(), self.original_pixmap)
        painter.fillRect(self.rect(), QColor(0, 0, 0, 120))
        
        if self.is_selecting:
            selection_rect = QRect(self.begin_point, self.end_point).normalized()
            if not selection_rect.isEmpty():
                painter.drawPixmap(selection_rect, self.original_pixmap, selection_rect)
                
                pen = QPen(QColor(0, 162, 232), 2, Qt.PenStyle.SolidLine)
                painter.setPen(pen)
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawRect(selection_rect)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.begin_point = event.position().toPoint()
            self.end_point = self.begin_point
            self.is_selecting = True
            self.update()

    def mouseMoveEvent(self, event):
        if self.is_selecting:
            self.end_point = event.position().toPoint()
            self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.is_selecting:
            self.is_selecting = False
            selection_rect = QRect(self.begin_point, self.end_point).normalized()
            self.close()
            
            if selection_rect.width() > 5 and selection_rect.height() > 5:
                # Recortar a região selecionada do pixmap original
                cropped_pixmap = self.original_pixmap.copy(selection_rect)
                
                buffer = io.BytesIO()
                cropped_pixmap.toImage().save(buffer, "PNG")
                buffer.seek(0)
                pil_image = Image.open(buffer)
                pil_image.load()
                
                self.capture_completed.emit(pil_image, selection_rect)
            else:
                self.capture_completed.emit(None, None)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.close()
            self.capture_completed.emit(None, None)
