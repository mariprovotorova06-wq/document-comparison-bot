from flask import Flask, render_template, request, jsonify, send_file
import os
from config import Config
from document_processor import DocumentProcessor
from comparator import DocumentComparator
from protocol_parser import ProtocolParser

app = Flask(__name__)
app.config['SECRET_KEY'] = Config.SECRET_KEY
app.config['MAX_CONTENT_LENGTH'] = Config.MAX_FILE_SIZE

doc_processor = DocumentProcessor()
comparator = DocumentComparator()
protocol_parser = ProtocolParser()

sessions = {}

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return jsonify({'error': 'Файл не найден'}), 400
    
    file = request.files['file']
    session_id = request.form.get('session_id', 'default')
    
    if file.filename == '':
        return jsonify({'error': 'Файл не выбран'}), 400
    
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in Config.ALLOWED_EXTENSIONS:
        return jsonify({'error': f'Неподдерживаемый формат: {ext}'}), 400
    
    try:
        content = file.read()
        doc_type = request.form.get('doc_type', 'doc1')
        
        text = doc_processor.process_document(content, file.filename)
        
        if session_id not in sessions:
            sessions[session_id] = {}
        sessions[session_id][doc_type] = text
        
        return jsonify({
            'success': True,
            'message': f'Документ {doc_type} загружен',
            'preview': text[:500] + '...' if len(text) > 500 else text
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/compare', methods=['POST'])
def compare_documents():
    data = request.json
    session_id = data.get('session_id', 'default')
    
    if session_id not in sessions:
        return jsonify({'error': 'Сессия не найдена'}), 400
    
    session = sessions[session_id]
    
    if 'doc1' not in session or 'doc2' not in session:
        return jsonify({'error': 'Загрузите обе версии документов'}), 400
    
    try:
        differences = comparator.compare_documents(
            session['doc1'],
            session['doc2']
        )
        
        report = comparator.generate_diff_report(differences)
        
        return jsonify({
            'success': True,
            'differences': differences,
            'report': report
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/apply_protocol', methods=['POST'])
def apply_protocol():
    data = request.json
    session_id = data.get('session_id', 'default')
    version = data.get('version', 'doc2')
    
    if session_id not in sessions:
        return jsonify({'error': 'Сессия не найдена'}), 400
    
    session = sessions[session_id]
    
    if 'protocol' not in session:
        return jsonify({'error': 'Загрузите протокол'}), 400
    
    if version not in session:
        version_name = "первая" if version == 'doc1' else "вторая"
        return jsonify({'error': f'{version_name.capitalize()} версия не загружена'}), 400
    
    try:
        changes = protocol_parser.parse_protocol(
            session['protocol'],
            session.get(version)
        )
        
        final_doc = protocol_parser.apply_changes(session[version], changes)
        docx_path = doc_processor.save_document(final_doc, 'docx')
        
        version_name = "первой" if version == 'doc1' else "второй"
        
        return jsonify({
            'success': True,
            'message': f'Изменения применены к {version_name} версии',
            'preview': final_doc[:2000] + '...' if len(final_doc) > 2000 else final_doc,
            'download_url': f'/download/{os.path.basename(docx_path)}',
            'changes_count': len(changes),
            'version': version_name
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/download/<filename>')
def download_file(filename):
    filepath = os.path.join(Config.TEMP_DIR, filename)
    if not os.path.exists(filepath):
        return jsonify({'error': 'Файл не найден'}), 404
    
    return send_file(filepath, as_attachment=True)

if __name__ == '__main__':
    app.run(debug=True, host='127.0.0.1', port=5000)