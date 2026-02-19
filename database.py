import sqlite3
from werkzeug.security import generate_password_hash

def init_db():
    conn = sqlite3.connect('chat.db')
    c = conn.cursor()
    
    # Crear tabla de usuarios con campo is_admin
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  username TEXT UNIQUE NOT NULL,
                  password TEXT NOT NULL,
                  is_admin INTEGER DEFAULT 0,
                  last_login TIMESTAMP)
              ''')
    
    # Crear tabla de conversaciones
    c.execute('''CREATE TABLE IF NOT EXISTS conversations
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  user_id INTEGER NOT NULL,
                  title TEXT NOT NULL,
                  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                  FOREIGN KEY(user_id) REFERENCES users(id))''')
    
    # Crear tabla de mensajes
    c.execute('''CREATE TABLE IF NOT EXISTS messages
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  conversation_id INTEGER NOT NULL,
                  role TEXT NOT NULL,
                  content TEXT NOT NULL,
                  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                  FOREIGN KEY(conversation_id) REFERENCES conversations(id))''')
    
    # Crear tabla de archivos
    c.execute('''CREATE TABLE IF NOT EXISTS files
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  user_id INTEGER NOT NULL,
                  conversation_id INTEGER,
                  filename TEXT NOT NULL,
                  filepath TEXT NOT NULL,
                  content TEXT,
                  uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                  FOREIGN KEY(user_id) REFERENCES users(id),
                  FOREIGN KEY(conversation_id) REFERENCES conversations(id))''')
    
    conn.commit()
    conn.close()

def create_admin_if_not_exists():
    import os
    import secrets
    conn = sqlite3.connect('chat.db')
    c = conn.cursor()
    c.execute('SELECT * FROM users WHERE is_admin = 1')
    admin = c.fetchone()
    if not admin:
        username = os.getenv('ADMIN_USERNAME', 'admin')
        password = os.getenv('ADMIN_PASSWORD', secrets.token_urlsafe(12))
        hashed = generate_password_hash(password)
        c.execute('INSERT INTO users (username, password, is_admin) VALUES (?, ?, 1)', (username, hashed))
        conn.commit()
        # Las credenciales deben configurarse mediante variables de entorno
        # No se guardan en archivos por seguridad
        print(f'Usuario administrador creado: {username}')
        print('IMPORTANTE: Cambia la contraseña por defecto después del primer inicio de sesión')
    conn.close()

def get_db_connection():
    conn = sqlite3.connect('chat.db')
    conn.row_factory = sqlite3.Row
    return conn