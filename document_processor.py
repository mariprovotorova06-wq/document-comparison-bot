import os
import tempfile
from pathlib import Path
import PyPDF2
import docx
from docx import Document
from PIL import Image
import pytesseract
import io
from config import Config

class DocumentProcessor:
    def __init__(self):
        self.temp_dir = Config.TEMP_DIR
        os.makedirs(self.temp_dir, exist_ok=True)
    
    def extract_text_from_pdf(self, file_path):
        """Извлечение текста из PDF"""
        try:
            text = []
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                for page in pdf_reader.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text.append(page_text)
            return '\n'.join(text)
        except Exception as e:
            raise ValueError(f"Ошибка при чтении PDF: {str(e)}")
    
    def extract_text_from_docx(self, file_path):
        """Извлечение текста из DOCX с отладкой"""
        try:
            doc = docx.Document(file_path)
            text = []
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    text.append(paragraph.text)
            
            full_text = '\n'.join(text)
            print("=" * 60)
            print("📄 ТЕКСТ ИЗ ДОКУМЕНТА (первые 500 символов):")
            print("-" * 60)
            print(repr(full_text[:500]))  # repr() покажет скрытые символы
            print("=" * 60)
            # ===== ОТЛАДКА: ПЕЧАТАЕМ ИЗВЛЕЧЁННЫЙ ТЕКСТ =====
            print("=" * 60)
            print("📄 ИЗВЛЕЧЁННЫЙ ТЕКСТ ИЗ DOCX:")
            print("-" * 60)
            print(full_text[:1000])  # Печатаем первые 1000 символов
            if len(full_text) > 1000:
                print(f"... и еще {len(full_text) - 1000} символов")
            print("=" * 60)
            # =============================================
            
            return full_text
        except Exception as e:
            raise ValueError(f"Ошибка при чтении DOCX: {str(e)}")
    
    def extract_text_from_image(self, file_path):
        """Извлечение текста из изображения через OCR"""
        try:
            image = Image.open(file_path)
            text = pytesseract.image_to_string(image, lang='rus+eng')
            return text
        except Exception as e:
            raise ValueError(f"Ошибка при OCR: {str(e)}")
    
    def process_document(self, file_content, file_name):
        """
        Обработка документа любого формата.
        file_content - содержимое файла в байтах
        file_name - имя файла
        """
        # Проверка на пустой файл
        if not file_content:
            raise ValueError("Файл пуст или поврежден")
        
        # Определяем расширение
        ext = Path(file_name).suffix.lower()
        
        # Создаем временный файл
        with tempfile.NamedTemporaryFile(
            suffix=ext, 
            delete=False, 
            dir=self.temp_dir
        ) as tmp_file:
            tmp_file.write(file_content)
            tmp_path = tmp_file.name
        
        try:
            # Обрабатываем в зависимости от формата
            if ext == '.pdf':
                text = self.extract_text_from_pdf(tmp_path)
            elif ext == '.docx':
                text = self.extract_text_from_docx(tmp_path)
            elif ext in ['.jpg', '.jpeg', '.png', '.bmp', '.tiff']:
                text = self.extract_text_from_image(tmp_path)
            else:
                raise ValueError(f"Неподдерживаемый формат: {ext}")
            
            # Проверяем, что текст извлечен
            if not text or not text.strip():
                raise ValueError("Не удалось извлечь текст из файла. Возможно, файл поврежден или не содержит текста.")
            
            return text
            
        except Exception as e:
            raise e
        finally:
            # Удаляем временный файл в любом случае
            if os.path.exists(tmp_path):
                try:
                    os.unlink(tmp_path)
                except:
                    pass
    
    def save_document(self, text, format='docx'):
        """
        Сохранение документа в указанном формате
        text - текст для сохранения
        format - формат ('docx' или 'pdf')
        """
        if not text or not text.strip():
            raise ValueError("Нет текста для сохранения")
        
        if format == 'docx':
            doc = Document()
            
            # Разбиваем текст на строки и добавляем параграфы
            for paragraph in text.split('\n'):
                if paragraph.strip():
                    doc.add_paragraph(paragraph.strip())
                else:
                    doc.add_paragraph()
            
            # Сохраняем с уникальным именем
            temp_path = os.path.join(self.temp_dir, 'final_document.docx')
            doc.save(temp_path)
            return temp_path
            
        elif format == 'pdf':
            try:
                from docx2pdf import convert
                docx_path = self.save_document(text, 'docx')
                pdf_path = docx_path.replace('.docx', '.pdf')
                convert(docx_path, pdf_path)
                
                if os.path.exists(docx_path):
                    os.unlink(docx_path)
                    
                return pdf_path
            except ImportError:
                raise ValueError("Для конвертации в PDF установите библиотеку docx2pdf")
        else:
            raise ValueError(f"Неподдерживаемый формат: {format}")
    
    def get_file_info(self, file_content):
        """Получение информации о файле (размер, тип)"""
        size = len(file_content)
        if size > 1024 * 1024:
            size_str = f"{size / (1024 * 1024):.2f} MB"
        elif size > 1024:
            size_str = f"{size / 1024:.2f} KB"
        else:
            size_str = f"{size} B"
        
        return {
            'size': size,
            'size_str': size_str
        }