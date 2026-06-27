import logging
import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder, 
    CommandHandler, 
    MessageHandler, 
    CallbackQueryHandler,
    ContextTypes, 
    filters
)
from config import Config
from document_processor import DocumentProcessor
from comparator import DocumentComparator
from protocol_parser import ProtocolParser

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

class DocumentComparisonBot:
    def __init__(self):
        self.doc_processor = DocumentProcessor()
        self.comparator = DocumentComparator()
        self.protocol_parser = ProtocolParser()
        self.user_data = {}
        
    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        welcome_text = """
🤖 Привет! Я бот для сравнения документов!

📋 Что я умею:
• Сравнивать две версии документов
• Подсвечивать добавленные, удалённые и изменённые фрагменты
• Анализировать протокол разногласий
• Автоматически применять изменения к выбранной версии
• Создавать итоговый документ в формате DOCX

📂 Как работать со мной:

1️⃣ Загрузите первую версию документа
2️⃣ Загрузите вторую версию документа
3️⃣ Нажмите «Сравнить документы»
4️⃣ Загрузите протокол разногласий
5️⃣ Нажмите «Применить протокол» и выберите версию

📌 Поддерживаемые форматы:
📄 PDF  •  📝 DOCX  •  🖼️ JPG  •  🖼️ PNG

⚙️ Команды:
/start — показать это сообщение
/help — подробная помощь
/clear — очистить все данные

💡 Пример протокола:
пункт 3.2 изложить в редакции "Новый текст"
добавить пункт 5.1 "О форс-мажоре"
удалить пункт 4.1

Готовы начать? Загрузите первый файл
"""
        await update.message.reply_text(welcome_text)
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        help_text = """
📚 ПОДРОБНАЯ ПОМОЩЬ

🔹 ШАГ 1: Загрузите первую версию
🔹 ШАГ 2: Загрузите вторую версию
🔹 ШАГ 3: Нажмите «Сравнить документы»
🔹 ШАГ 4: Загрузите протокол
🔹 ШАГ 5: Нажмите «Применить протокол» и выберите версию

📌 Поддерживаемые форматы:
   • PDF — .pdf
   • Word — .docx
   • Изображения — .jpg, .jpeg, .png

📝 Формат протокола:
   • пункт 1.2 изложить в редакции "..."
   • добавить пункт 2.3 "..."
   • удалить пункт 3.1

📱 Команды:
/start — главное меню
/help — эта справка
/clear — очистить данные
"""
        await update.message.reply_text(help_text)
    
    async def handle_document(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        
        if user_id not in self.user_data:
            self.user_data[user_id] = {
                'doc1': None,
                'doc2': None,
                'protocol': None,
                'file1_name': None,
                'file2_name': None
            }
        
        document = update.message.document
        file_name = document.file_name
        ext = os.path.splitext(file_name)[1].lower()
        
        if ext not in Config.ALLOWED_EXTENSIONS:
            await update.message.reply_text(f"❌ Формат {ext} не поддерживается.")
            return
        
        file = await document.get_file()
        file_content = await file.download_as_bytearray()
        
        try:
            text = self.doc_processor.process_document(file_content, file_name)
            context.user_data['pending_text'] = text
            context.user_data['pending_name'] = file_name
            
            keyboard = [
                [
                    InlineKeyboardButton("📄 Первая версия", callback_data='doc1'),
                    InlineKeyboardButton("📄 Вторая версия", callback_data='doc2'),
                    InlineKeyboardButton("📋 Протокол", callback_data='protocol')
                ]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await update.message.reply_text(
                f"✅ Файл '{file_name}' загружен!\nВыберите тип документа:",
                reply_markup=reply_markup
            )
            
        except Exception as e:
            await update.message.reply_text(f"❌ Ошибка: {str(e)}")
    
    async def handle_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()
        
        user_id = query.from_user.id
        doc_type = query.data
        
        if doc_type == 'compare_now':
            await self.compare_documents(update, context)
            return
        
        if doc_type == 'apply_protocol':
            await self.apply_protocol(update, context)
            return
        
        if doc_type == 'apply_to_v1':
            await self.apply_protocol_to_version(update, context, 'doc1')
            return
        
        if doc_type == 'apply_to_v2':
            await self.apply_protocol_to_version(update, context, 'doc2')
            return
        
        pending_text = context.user_data.get('pending_text')
        pending_name = context.user_data.get('pending_name')
        
        if not pending_text:
            await query.edit_message_text("❌ Файл не найден. Загрузите заново.")
            return
        
        if user_id not in self.user_data:
            self.user_data[user_id] = {
                'doc1': None,
                'doc2': None,
                'protocol': None,
                'file1_name': None,
                'file2_name': None
            }
        
        if doc_type == 'doc1':
            self.user_data[user_id]['doc1'] = pending_text
            self.user_data[user_id]['file1_name'] = pending_name
            await query.edit_message_text(f"✅ Первая версия сохранена! ({pending_name})")
        elif doc_type == 'doc2':
            self.user_data[user_id]['doc2'] = pending_text
            self.user_data[user_id]['file2_name'] = pending_name
            await query.edit_message_text(f"✅ Вторая версия сохранена! ({pending_name})")
        elif doc_type == 'protocol':
            self.user_data[user_id]['protocol'] = pending_text
            await query.edit_message_text(f"✅ Протокол сохранен! ({pending_name})")
        
        context.user_data['pending_text'] = None
        context.user_data['pending_name'] = None
        
        data = self.user_data[user_id]
        
        keyboard = []
        if data.get('doc1') and data.get('doc2'):
            keyboard.append([InlineKeyboardButton("🔍 Сравнить документы", callback_data='compare_now')])
        if data.get('protocol') and (data.get('doc1') or data.get('doc2')):
            keyboard.append([InlineKeyboardButton("📋 Применить протокол", callback_data='apply_protocol')])
        
        if keyboard:
            reply_markup = InlineKeyboardMarkup(keyboard)
            status_parts = []
            if data.get('doc1'):
                status_parts.append(f"1️⃣ {data['file1_name']}")
            if data.get('doc2'):
                status_parts.append(f"2️⃣ {data['file2_name']}")
            if data.get('protocol'):
                status_parts.append(f"📋 Протокол загружен")
            
            await query.message.reply_text(
                "📄 Статус:\n" + "\n".join(status_parts),
                reply_markup=reply_markup
            )
    
    async def compare_documents(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        data = self.user_data.get(user_id)
        
        if update.callback_query:
            message = update.callback_query.message
        else:
            message = update.message
        
        if not message:
            return
        
        if not data:
            await message.reply_text("❌ Данные не найдены!")
            return
        
        if not data.get('doc1'):
            await message.reply_text("❌ Первая версия не загружена!")
            return
        
        if not data.get('doc2'):
            await message.reply_text("❌ Вторая версия не загружена!")
            return
        
        try:
            await message.reply_text("🔄 Сравниваю документы...")
            
            differences = self.comparator.compare_documents(data['doc1'], data['doc2'])
            report = self.comparator.generate_diff_report(differences)
            
            if len(report) > 4000:
                for i in range(0, len(report), 4000):
                    await message.reply_text(report[i:i+4000])
            else:
                await message.reply_text(report)
            
            if data.get('protocol'):
                keyboard = [
                    [InlineKeyboardButton("📋 Применить протокол", callback_data='apply_protocol')]
                ]
                reply_markup = InlineKeyboardMarkup(keyboard)
                await message.reply_text(
                    "📋 Протокол загружен. Хотите применить изменения?",
                    reply_markup=reply_markup
                )
            else:
                await message.reply_text(
                    "📋 Загрузите протокол для применения изменений."
                )
                
        except Exception as e:
            await message.reply_text(f"❌ Ошибка: {str(e)}")
    
    async def apply_protocol(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Показать кнопки выбора версии для применения протокола"""
        user_id = update.effective_user.id
        data = self.user_data.get(user_id)
        
        if update.callback_query:
            message = update.callback_query.message
            await update.callback_query.answer()
        else:
            message = update.message
        
        if not data:
            await message.reply_text("❌ Данные не найдены!")
            return
        
        if not data.get('protocol'):
            await message.reply_text("❌ Протокол не загружен!")
            return
        
        if not data.get('doc1') and not data.get('doc2'):
            await message.reply_text("❌ Загрузите хотя бы одну версию документа!")
            return
        
        keyboard = []
        if data.get('doc1'):
            keyboard.append([InlineKeyboardButton("📄 Применить к версии 1", callback_data='apply_to_v1')])
        if data.get('doc2'):
            keyboard.append([InlineKeyboardButton("📄 Применить к версии 2", callback_data='apply_to_v2')])
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await message.reply_text(
            "📋 К какой версии применить изменения из протокола?",
            reply_markup=reply_markup
        )
    
    async def apply_protocol_to_version(self, update: Update, context: ContextTypes.DEFAULT_TYPE, version: str):
        """Применение протокола к выбранной версии"""
        user_id = update.effective_user.id
        data = self.user_data.get(user_id)
        
        if update.callback_query:
            message = update.callback_query.message
            await update.callback_query.answer()
        else:
            message = update.message
        
        if not data:
            await message.reply_text("❌ Данные не найдены!")
            return
        
        if not data.get('protocol'):
            await message.reply_text("❌ Протокол не загружен!")
            return
        
        if not data.get(version):
            version_name = "первая" if version == 'doc1' else "вторая"
            await message.reply_text(f"❌ {version_name.capitalize()} версия не загружена!")
            return
        
        try:
            await message.reply_text("🔄 Анализирую протокол...")
            
            changes = self.protocol_parser.parse_protocol(data['protocol'], data.get(version))
            
            if not changes:
                await message.reply_text(
                    "⚠️ Не найдено инструкций в протоколе.\n\n"
                    "Используйте формат:\n"
                    "📌 'пункт 3.2 изложить в редакции ...'\n"
                    "📌 'добавить пункт 5.1 ...'\n"
                    "📌 'удалить пункт 4.1'"
                )
                return
            
            base_doc = data.get(version)
            final_doc_text = self.protocol_parser.apply_changes(base_doc, changes)
            docx_path = self.doc_processor.save_document(final_doc_text, 'docx')
            
            version_name = "первой" if version == 'doc1' else "второй"
            
            with open(docx_path, 'rb') as f:
                await message.reply_document(
                    document=f,
                    filename=f'final_document_{version}.docx',
                    caption=f'✅ Итоговый документ на основе {version_name} версии!\n\n📝 Изменений: {len(changes)}'
                )
            
            change_list = "\n".join([f"• {c['type']}: пункт {c.get('section', '')}" for c in changes])
            await message.reply_text(
                f"✅ Изменения применены к {version_name} версии!\n\n"
                f"📊 Статистика:\n"
                f"• Всего изменений: {len(changes)}\n"
                f"• Базовая версия: {version_name}\n\n"
                f"📝 Список изменений:\n{change_list}"
            )
            
            if os.path.exists(docx_path):
                os.unlink(docx_path)
            
        except Exception as e:
            await message.reply_text(f"❌ Ошибка: {str(e)}")
    
    async def clear_data(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        if user_id in self.user_data:
            self.user_data[user_id] = {
                'doc1': None,
                'doc2': None,
                'protocol': None,
                'file1_name': None,
                'file2_name': None
            }
        context.user_data.clear()
        await update.message.reply_text("🗑️ Данные очищены! Можно начать заново.")
    
    def run(self):
        app = ApplicationBuilder().token(Config.TELEGRAM_TOKEN).build()
        
        app.add_handler(CommandHandler("start", self.start))
        app.add_handler(CommandHandler("help", self.help_command))
        app.add_handler(CommandHandler("clear", self.clear_data))
        
        app.add_handler(MessageHandler(
            filters.Document.ALL & ~filters.COMMAND,
            self.handle_document
        ))
        
        app.add_handler(CallbackQueryHandler(self.handle_callback))
        
        print("🤖 Бот запущен!")
        app.run_polling()

if __name__ == '__main__':
    bot = DocumentComparisonBot()
    bot.run()