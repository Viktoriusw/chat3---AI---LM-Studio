import os
from flask import Flask, render_template, request, redirect, url_for, session, jsonify, send_from_directory
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename
import sqlite3
import json
from datetime import datetime
import requests  # Para interactuar con la API de LM Studio
from database import get_db_connection, init_db, create_admin_if_not_exists
import uuid
from functools import wraps
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'cambiar-en-produccion-usar-variable-entorno')
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['ALLOWED_EXTENSIONS'] = {'pdf', 'docx', 'txt', 'odt'}

# Configuración de LM Studio desde variables de entorno
LM_STUDIO_URL = os.getenv('LM_STUDIO_URL', 'http://localhost:1234/v1/chat/completions')
LM_STUDIO_HEADERS = {
    "Content-Type": "application/json"
}

# Crear directorios necesarios
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Inicializar la base de datos y crear admin si no existe
init_db()
create_admin_if_not_exists()

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

# Decorador para requerir login y admin
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],)).fetchone()
        conn.close()
        if not user or not user['is_admin']:
            return 'Acceso denegado', 403
        return f(*args, **kwargs)
    return decorated

@app.route('/')
def home():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return redirect(url_for('chat'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            conn.execute('UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE id = ?', (user['id'],))
            conn.commit()
            conn.close()
            return redirect(url_for('chat'))
        else:
            conn.close()
            return render_template('login.html', error='Usuario o contraseña incorrectos')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/chat', methods=['GET', 'POST'])
def chat():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user_id = session['user_id']
    conn = get_db_connection()
    

    if request.method == 'POST':
        data = request.get_json()
        message = data.get('message')
        conversation_id = data.get('conversation_id')
        files = data.get('files', [])  # Lista de archivos adjuntos (cada uno con filename y content)

        # Concatenar el contenido de los archivos al mensaje del usuario
        files_context = ''
        for f in files:
            files_context += f"\n[Archivo: {f['filename']}]:\n{f['content']}\n"
        if files_context:
            message = files_context + '\n' + message

        # Guardar mensaje del usuario
        if not conversation_id:
            # Crear nueva conversación
            cursor = conn.cursor()
            cursor.execute('INSERT INTO conversations (user_id, title) VALUES (?, ?)', 
                         (user_id, f"Conversación {datetime.now().strftime('%Y-%m-%d %H:%M')}"))
            conversation_id = cursor.lastrowid
            conn.execute('INSERT INTO messages (conversation_id, role, content) VALUES (?, ?, ?)',
                        (conversation_id, 'user', message))
            conn.commit()
        else:
            conn.execute('INSERT INTO messages (conversation_id, role, content) VALUES (?, ?, ?)',
                        (conversation_id, 'user', message))
            conn.commit()
        
        # Obtener respuesta de LM Studio
        try:
            response = requests.post(
                LM_STUDIO_URL,
                headers=LM_STUDIO_HEADERS,
                json={
                    "model": os.getenv('LM_STUDIO_MODEL', 'google/gemma-3-4b'),
                    "messages": [{"role": "user", "content": message}],
                    "temperature": 0.7,
                    "max_tokens": -1,
                    "stream": False
                }
)

            lm_response = response.json()
            print('LM Studio response:', lm_response)  # Log para depuración
            ai_response = lm_response.get('choices', [{}])[0].get('message', {}).get('content', '')
            if not ai_response:
                ai_response = str(lm_response)  # Devuelve todo el JSON si no hay respuesta clara
        except requests.exceptions.ConnectionError as e:
            print('[ERROR] No se pudo conectar con LM Studio en localhost:1234 - Asegúrate de que LM Studio esté corriendo')
            ai_response = "⚠️ No se pudo conectar con LM Studio. Por favor verifica que:\n1. LM Studio esté corriendo\n2. El servidor esté escuchando en http://localhost:1234\n3. Tengas un modelo cargado en LM Studio"
        except requests.exceptions.RequestException as e:
            print(f'[ERROR] Error de comunicación con LM Studio: {str(e)}')
            ai_response = f"⚠️ Error de comunicación con LM Studio: {str(e)}"
        except Exception as e:
            print(f'[ERROR] Error inesperado al procesar respuesta de LM Studio: {str(e)}')
            ai_response = f"Error al procesar la respuesta de LM Studio: {str(e)}"
        
        # Guardar respuesta de la IA
        conn.execute('INSERT INTO messages (conversation_id, role, content) VALUES (?, ?, ?)',
                    (conversation_id, 'assistant', ai_response))
        conn.commit()
        
        # Obtener toda la conversación
        messages = conn.execute(
            'SELECT role, content FROM messages WHERE conversation_id = ? ORDER BY created_at',
            (conversation_id,)
        ).fetchall()
        
        conn.close()
        
        return jsonify({
            'conversation_id': conversation_id,
            'messages': [dict(msg) for msg in messages],
            'ai_response': ai_response
        })
    
    # Obtener conversaciones del usuario (GET request)
    conversations = conn.execute(
        'SELECT id, title FROM conversations WHERE user_id = ? ORDER BY created_at DESC',
        (user_id,)
    ).fetchall()
    
    conn.close()
    
    return render_template('chat.html', username=session['username'], conversations=conversations)

@app.route('/conversation/<int:conversation_id>')
def get_conversation(conversation_id):
    if 'user_id' not in session:
        return jsonify({'error': 'No autorizado'}), 401
    
    conn = get_db_connection()
    messages = conn.execute(
        'SELECT role, content FROM messages WHERE conversation_id = ? ORDER BY created_at',
        (conversation_id,)
    ).fetchall()
    
    conversation_title = conn.execute(
        'SELECT title FROM conversations WHERE id = ? AND user_id = ?',
        (conversation_id, session['user_id'])
    ).fetchone()
    
    conn.close()
    
    if not conversation_title:
        return jsonify({'error': 'Conversación no encontrada'}), 404
    
    return jsonify({
        'title': conversation_title['title'],
        'messages': [dict(msg) for msg in messages]
    })

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'user_id' not in session:
        return jsonify({'error': 'No autorizado'}), 401
    
    if 'files' not in request.files:
        return jsonify({'error': 'No se han subido archivos'}), 400
    
    files = request.files.getlist('files')
    conversation_id = request.form.get('conversation_id')
    
    if not files or files[0].filename == '':
        return jsonify({'error': 'No se han seleccionado archivos'}), 400
    
    uploaded_files = []
    
    for file in files:
        if file and allowed_file(file.filename):
            # Hacer el nombre de archivo único para evitar sobrescribir
            ext = file.filename.rsplit('.', 1)[1].lower()
            unique_filename = f"{uuid.uuid4().hex}.{ext}"
            filename = secure_filename(unique_filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            
            # Procesamiento mejorado del archivo
            file_content = ""
            try:
                if filename.lower().endswith('.txt'):
                    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                        file_content = f.read()
                elif filename.lower().endswith('.pdf'):
                    import PyPDF2
                    with open(filepath, 'rb') as f:
                        reader = PyPDF2.PdfReader(f)
                        file_content = "\n".join([page.extract_text() for page in reader.pages if page.extract_text()])
                elif filename.lower().endswith('.docx') or filename.lower().endswith('.doc'):
                    from docx import Document
                    doc = Document(filepath)
                    file_content = "\n".join([para.text for para in doc.paragraphs if para.text])
                elif filename.lower().endswith('.csv'):
                    import pandas as pd
                    df = pd.read_csv(filepath)
                    file_content = df.to_csv(index=False)
                elif filename.lower().endswith('.odt'):
                    from odf.opendocument import load
                    from odf.text import P
                    odt_doc = load(filepath)
                    paragraphs = odt_doc.getElementsByType(P)
                    file_content = "\n".join([str(p) for p in paragraphs if str(p)])
                else:
                    # Intentar leer como texto plano
                    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                        file_content = f.read()
            except Exception as e:
                print(f"Error procesando archivo {filename}: {str(e)}")
                continue
            
            conn = get_db_connection()
            conn.execute(
                'INSERT INTO files (user_id, conversation_id, filename, filepath, content) VALUES (?, ?, ?, ?, ?)',
                (session['user_id'], conversation_id, filename, filepath, file_content)
            )
            conn.commit()
            conn.close()
            
            uploaded_files.append({
                'filename': filename,
                'filepath': filepath,
                'content': file_content
            })
    
    if not uploaded_files:
        return jsonify({'error': 'No se pudo procesar ningún archivo'}), 400
    
    return jsonify({
        'success': True,
        'files': uploaded_files
    })

@app.route('/download/<int:conversation_id>')
def download_conversation(conversation_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    messages = conn.execute(
        'SELECT role, content FROM messages WHERE conversation_id = ? ORDER BY created_at',
        (conversation_id,)
    ).fetchall()
    
    conversation_title = conn.execute(
        'SELECT title FROM conversations WHERE id = ? AND user_id = ?',
        (conversation_id, session['user_id'])
    ).fetchone()
    
    conn.close()
    
    if not conversation_title:
        return "Conversación no encontrada", 404
    
    # Mejorar formato TXT
    content = f"=== Conversación: {conversation_title['title']} ===\n\n"
    for msg in messages:
        role = 'Usuario' if msg['role'] == 'user' else 'IA'
        content += f"[{role}]\n{msg['content'].strip()}\n\n"
    
    from io import StringIO
    mem = StringIO()
    mem.write(content)
    mem.seek(0)
    
    from flask import Response
    return Response(
        mem,
        mimetype="text/plain",
        headers={"Content-Disposition": f"attachment;filename={conversation_title['title']}.txt"}
    )

# Exportar conversación como PDF
@app.route('/download_pdf/<int:conversation_id>')
def download_conversation_pdf(conversation_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    messages = conn.execute(
        'SELECT role, content FROM messages WHERE conversation_id = ? ORDER BY created_at',
        (conversation_id,)
    ).fetchall()
    
    conversation_title = conn.execute(
        'SELECT title FROM conversations WHERE id = ? AND user_id = ?',
        (conversation_id, session['user_id'])
    ).fetchone()
    
    conn.close()
    
    if not conversation_title:
        return "Conversación no encontrada", 404
    
    # Crear PDF
    from io import BytesIO
    buffer = BytesIO()
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas
    from reportlab.lib.units import inch
    c = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter
    y = height - 1 * inch
    c.setFont("Helvetica-Bold", 14)
    c.drawString(1 * inch, y, f"Conversación: {conversation_title['title']}")
    y -= 0.5 * inch
    c.setFont("Helvetica", 11)
    for msg in messages:
        role = 'Usuario' if msg['role'] == 'user' else 'IA'
        lines = [f"[{role}]", *msg['content'].strip().split('\n')]
        for line in lines:
            if y < 1 * inch:
                c.showPage()
                y = height - 1 * inch
                c.setFont("Helvetica", 11)
            c.drawString(1 * inch, y, line[:100])  # Limitar largo de línea
            y -= 0.22 * inch
        y -= 0.15 * inch
    c.save()
    buffer.seek(0)
    from flask import send_file
    return send_file(buffer, as_attachment=True, download_name=f"{conversation_title['title']}.pdf", mimetype='application/pdf')

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

# Mover esta ruta ANTES del if __name__ == '__main__':
@app.route('/conversation/<int:conversation_id>/rename', methods=['POST'])
def rename_conversation(conversation_id):
    if 'user_id' not in session:
        return jsonify({'error': 'No autorizado'}), 401
    
    data = request.get_json()
    new_title = data.get('title')
    
    if not new_title:
        return jsonify({'error': 'Título no proporcionado'}), 400
    
    conn = get_db_connection()
    conn.execute(
        'UPDATE conversations SET title = ? WHERE id = ? AND user_id = ?',
        (new_title, conversation_id, session['user_id'])
    )
    conn.commit()
    conn.close()
    
    return jsonify({'success': True})

@app.route('/conversation/<int:conversation_id>', methods=['DELETE'])
def delete_conversation(conversation_id):
    if 'user_id' not in session:
        return jsonify({'error': 'No autorizado'}), 401
    
    conn = get_db_connection()
    
    try:
        # Verificar que la conversación pertenece al usuario
        conv = conn.execute(
            'SELECT id FROM conversations WHERE id = ? AND user_id = ?',
            (conversation_id, session['user_id'])
        ).fetchone()
        
        if not conv:
            return jsonify({'error': 'Conversación no encontrada'}), 404
        
        # Eliminar mensajes asociados
        conn.execute('DELETE FROM messages WHERE conversation_id = ?', (conversation_id,))
        
        # Eliminar archivos asociados
        files = conn.execute(
            'SELECT filepath FROM files WHERE conversation_id = ?',
            (conversation_id,)
        ).fetchall()
        
        for file in files:
            try:
                os.remove(file['filepath'])
            except OSError:
                pass
        
        # Eliminar registros de archivos
        conn.execute('DELETE FROM files WHERE conversation_id = ?', (conversation_id,))
        
        # Finalmente eliminar la conversación
        conn.execute('DELETE FROM conversations WHERE id = ?', (conversation_id,))
        
        conn.commit()
        return jsonify({'success': True})
    
    except Exception as e:
        conn.rollback()
        return jsonify({'error': str(e)}), 500
    
    finally:
        conn.close()

@app.route('/admin')
@admin_required
def admin_panel():
    conn = get_db_connection()
    users = conn.execute('SELECT id, username, is_admin, last_login FROM users').fetchall()
    user_stats = []
    for user in users:
        n_convs = conn.execute('SELECT COUNT(*) FROM conversations WHERE user_id = ?', (user['id'],)).fetchone()[0]
        user_stats.append({
            'id': user['id'],
            'username': user['username'],
            'is_admin': user['is_admin'],
            'last_login': user['last_login'],
            'conversations': n_convs
        })
    conn.close()
    return render_template('admin.html', users=user_stats, admin=session['username'])

@app.route('/admin/create_user', methods=['POST'])
@admin_required
def admin_create_user():
    data = request.form
    username = data.get('username')
    password = data.get('password')
    is_admin = int(data.get('is_admin', 0))
    if not username or not password:
        return 'Faltan datos', 400
    conn = get_db_connection()
    try:
        hashed = generate_password_hash(password)
        conn.execute('INSERT INTO users (username, password, is_admin) VALUES (?, ?, ?)', (username, hashed, is_admin))
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        return 'Usuario ya existe', 400
    conn.close()
    return redirect(url_for('admin_panel'))

@app.route('/admin/delete_user/<int:user_id>', methods=['POST'])
@admin_required
def admin_delete_user(user_id):
    if user_id == session['user_id']:
        return 'No puedes eliminar tu propia cuenta', 400
    conn = get_db_connection()
    conn.execute('DELETE FROM users WHERE id = ?', (user_id,))
    conn.commit()
    conn.close()
    return redirect(url_for('admin_panel'))

@app.route('/admin/change_password/<int:user_id>', methods=['POST'])
@admin_required
def admin_change_password(user_id):
    new_password = request.form.get('new_password')
    if not new_password:
        return 'Falta la nueva contraseña', 400
    hashed = generate_password_hash(new_password)
    conn = get_db_connection()
    conn.execute('UPDATE users SET password = ? WHERE id = ?', (hashed, user_id))
    conn.commit()
    conn.close()
    return redirect(url_for('admin_panel'))

if __name__ == '__main__':
    debug_mode = os.getenv('FLASK_DEBUG', 'False').lower() == 'true'
    port = int(os.getenv('FLASK_PORT', 5000))
    host = os.getenv('FLASK_HOST', '0.0.0.0')
    app.run(host=host, port=port, debug=debug_mode)
    
    
