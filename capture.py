import sys
import traceback
from PySide6.QtCore import Qt, QRect, QPoint, Signal
from PySide6.QtGui import QPainter, QColor, QPen, QBrush, QPixmap, QCursor, QImage
from PySide6.QtWidgets import QWidget, QApplication
from PIL import Image

class ScreenCaptureWidget(QWidget):
    # Sinal emitido para logs em tempo real na janela de diagnóstico
    log_signal = Signal(str)
    # Sinal emitido quando a captura é concluída: (PIL.Image, QRect, erro_str)
    capture_completed = Signal(object, object, str)

    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | 
                            Qt.WindowType.WindowStaysOnTopHint | 
                            Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        
        # Detectar em qual tela o cursor do mouse está no momento
        cursor_pos = QCursor.pos()
        screen = QApplication.screenAt(cursor_pos)
        if not screen:
            screen = QApplication.primaryScreen()
            
        self.screen_geo = screen.geometry()
        self.setGeometry(self.screen_geo)
        self.setWindowState(Qt.WindowState.WindowFullScreen)
        
        self.log_signal.emit(f"[Captura] Tela selecionada: {screen.name()} ({self.screen_geo.width()}x{self.screen_geo.height()})")
        
        try:
            # Capturar apenas o screenshot da tela ativa
            pixmap = screen.grabWindow(0)
            
            # Redimensionar a imagem física da tela ativa para coincidir com as coordenadas lógicas dela
            self.original_pixmap = pixmap.scaled(
                self.screen_geo.size(),
                Qt.AspectRatioMode.IgnoreAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
        except Exception as e:
            err_str = f"Erro ao inicializar captura de tela: {e}\n{traceback.format_exc()}"
            print(err_str)
            self.original_pixmap = QPixmap(self.screen_geo.size())
            self.original_pixmap.fill(Qt.GlobalColor.black)
        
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
            self.log_signal.emit(f"[Seleção] Clique inicial em: X={self.begin_point.x()}, Y={self.begin_point.y()}")
            self.update()

    def mouseMoveEvent(self, event):
        if self.is_selecting:
            self.end_point = event.position().toPoint()
            self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.is_selecting:
            self.is_selecting = False
            selection_rect = QRect(self.begin_point, self.end_point).normalized()
            self.log_signal.emit(f"[Seleção] Mouse solto em: X={self.end_point.x()}, Y={self.end_point.y()}")
            self.log_signal.emit(f"[Seleção] Retângulo local: W={selection_rect.width()}, H={selection_rect.height()}")
            
            if selection_rect.width() > 5 and selection_rect.height() > 5:
                try:
                    cropped_pixmap = self.original_pixmap.copy(selection_rect)
                    
                    if cropped_pixmap.isNull():
                        raise ValueError("O QPixmap recortado retornou NULO (limites inválidos).")
                    
                    # Obter o QImage e converter para o formato RGBA padronizado
                    qimage = cropped_pixmap.toImage()
                    qimage = qimage.convertToFormat(QImage.Format.Format_RGBA8888)
                    
                    width = qimage.width()
                    height = qimage.height()
                    bytes_per_line = qimage.bytesPerLine()
                    
                    # Ler os bytes brutos da memória do QImage usando constBits()
                    raw_bytes = bytes(qimage.constBits())
                    
                    # Garantir que o stride coincide com a largura lógica
                    if bytes_per_line == width * 4:
                        pil_image = Image.frombytes("RGBA", (width, height), raw_bytes)
                    else:
                        cleaned_data = bytearray()
                        for y in range(height):
                            start = y * bytes_per_line
                            cleaned_data.extend(raw_bytes[start : start + width * 4])
                        pil_image = Image.frombytes("RGBA", (width, height), bytes(cleaned_data))
                    
                    pil_image.load()
                    
                    # Converter as coordenadas lógicas locais da janela para coordenadas absolutas da tela (global)
                    global_rect = QRect(
                        selection_rect.x() + self.screen_geo.x(),
                        selection_rect.y() + self.screen_geo.y(),
                        selection_rect.width(),
                        selection_rect.height()
                    )
                    self.log_signal.emit(f"[Seleção] Coordenada global calculada: X={global_rect.x()}, Y={global_rect.y()}")
                    
                    self.log_signal.emit("[Seleção] Imagem recortada carregada via cópia direta com sucesso.")
                    self.capture_completed.emit(pil_image, global_rect, "")
                except Exception as e:
                    tb_str = traceback.format_exc()
                    err_msg = f"Erro no processamento da imagem: {e}\n{tb_str}"
                    self.log_signal.emit(f"[Erro Seleção] {err_msg}")
                    self.capture_completed.emit(None, None, err_msg)
            else:
                self.log_signal.emit("[Seleção] Seleção muito pequena (menor que 5px), ignorando.")
                self.capture_completed.emit(None, None, "cancelado")
                
            self.close()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.log_signal.emit("[Seleção] Captura cancelada por tecla ESC.")
            self.capture_completed.emit(None, None, "cancelado")
            self.close()
