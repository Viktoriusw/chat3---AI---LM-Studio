# ChatAi3 - Aplicación de Chat con IA Local

ChatAi3 es una aplicación web moderna de chat con inteligencia artificial que utiliza modelos locales a través de LM Studio. Permite a los usuarios mantener conversaciones con IA, subir documentos para análisis y gestionar múltiples conversaciones.

## 🚀 Características

- **Chat con IA Local**: Integración con LM Studio para usar modelos de lenguaje locales
- **Gestión de Conversaciones**: Crea, edita y elimina múltiples conversaciones
- **Subida de Documentos**: Soporte para PDF, DOCX, TXT y ODT
- **Exportación**: Exporta conversaciones en formato TXT o PDF
- **Interfaz Moderna**: Diseño responsive con soporte para modo claro/oscuro
- **Sistema de Usuarios**: Autenticación y gestión de usuarios con panel de administración
- **Seguridad**: Contraseñas hasheadas y protección de rutas

## 📋 Requisitos Previos

- Python 3.8 o superior
- LM Studio instalado y configurado
- Un modelo de lenguaje cargado en LM Studio

## 🔧 Instalación

1. **Clonar el repositorio**:
```bash
git clone <url-del-repositorio>
cd ChatAi3
```

2. **Crear un entorno virtual** (recomendado):
```bash
python3 -m venv venv
source venv/bin/activate  # En Windows: venv\Scripts\activate
```

3. **Instalar dependencias**:
```bash
pip install -r requirements.txt
```

4. **Configurar variables de entorno**:
```bash
cp .env.example .env
```

Edita el archivo `.env` con tus configuraciones:
```env
SECRET_KEY=tu-clave-secreta-muy-segura-aqui
FLASK_HOST=0.0.0.0
FLASK_PORT=5000
FLASK_DEBUG=False
LM_STUDIO_URL=http://localhost:1234/v1/chat/completions
LM_STUDIO_MODEL=google/gemma-3-4b
ADMIN_USERNAME=admin
ADMIN_PASSWORD=tu-contraseña-segura
```

5. **Inicializar la base de datos**:
La base de datos se creará automáticamente al ejecutar la aplicación por primera vez.

## 🎯 Uso

1. **Iniciar LM Studio**:
   - Abre LM Studio
   - Ve a la pestaña "Local Server"
   - Carga un modelo de lenguaje
   - Inicia el servidor en el puerto 1234

2. **Ejecutar la aplicación**:
```bash
python app.py
```

3. **Acceder a la aplicación**:
   - Abre tu navegador en `http://localhost:5000`
   - Inicia sesión con las credenciales de administrador configuradas

## 📁 Estructura del Proyecto

```
ChatAi3/
├── app.py                 # Aplicación principal Flask
├── database.py            # Gestión de base de datos
├── requirements.txt       # Dependencias Python
├── .env.example          # Ejemplo de variables de entorno
├── .gitignore            # Archivos ignorados por Git
├── templates/            # Plantillas HTML
│   ├── base.html
│   ├── login.html
│   ├── chat.html
│   └── admin.html
├── static/               # Archivos estáticos
│   ├── style.css
│   └── script.js
└── uploads/              # Directorio para archivos subidos
```

## 🔐 Seguridad

- **Nunca subas el archivo `.env` a Git**: Contiene información sensible
- **Cambia la SECRET_KEY**: Usa una clave segura y única en producción
- **Configura contraseñas fuertes**: Especialmente para el usuario administrador
- **Revisa el .gitignore**: Asegúrate de que archivos sensibles no se suban

## 🛠️ Configuración Avanzada

### Variables de Entorno

- `SECRET_KEY`: Clave secreta para sesiones Flask (obligatorio)
- `FLASK_HOST`: Host donde escuchar (default: 0.0.0.0)
- `FLASK_PORT`: Puerto donde escuchar (default: 5000)
- `FLASK_DEBUG`: Modo debug (default: False)
- `LM_STUDIO_URL`: URL del servidor LM Studio
- `LM_STUDIO_MODEL`: Modelo a usar en LM Studio
- `ADMIN_USERNAME`: Usuario administrador (default: admin)
- `ADMIN_PASSWORD`: Contraseña administrador (se genera automáticamente si está vacío)

### Panel de Administración

Accede a `/admin` con una cuenta de administrador para:
- Ver todos los usuarios
- Crear nuevos usuarios
- Cambiar contraseñas
- Eliminar usuarios
- Ver estadísticas de conversaciones

## 📝 Formatos de Archivo Soportados

- **PDF**: Archivos PDF estándar
- **DOCX**: Documentos de Microsoft Word
- **TXT**: Archivos de texto plano
- **ODT**: Documentos OpenDocument Text

## 🐛 Solución de Problemas

### Error: "No se pudo conectar con LM Studio"
- Verifica que LM Studio esté corriendo
- Comprueba que el servidor esté escuchando en el puerto correcto
- Revisa la URL en la variable `LM_STUDIO_URL`

### Error: "No model loaded"
- Asegúrate de tener un modelo cargado en LM Studio
- Verifica que el nombre del modelo coincida con `LM_STUDIO_MODEL`

### La aplicación no inicia
- Verifica que todas las dependencias estén instaladas
- Comprueba que el puerto 5000 esté disponible
- Revisa los logs para más detalles

## 🤝 Contribuir

Las contribuciones son bienvenidas. Por favor:
1. Haz fork del proyecto
2. Crea una rama para tu feature (`git checkout -b feature/AmazingFeature`)
3. Commit tus cambios (`git commit -m 'Add some AmazingFeature'`)
4. Push a la rama (`git push origin feature/AmazingFeature`)
5. Abre un Pull Request

## 📄 Licencia

Este proyecto está bajo la Licencia MIT. Ver el archivo `LICENSE` para más detalles.

## 🙏 Agradecimientos

- [LM Studio](https://lmstudio.ai/) por proporcionar la plataforma para modelos locales
- [Flask](https://flask.palletsprojects.com/) por el framework web
- Todos los contribuyentes y usuarios de este proyecto

## 📞 Soporte

Si encuentras algún problema o tienes preguntas, por favor abre un issue en el repositorio de GitHub.

---

**Nota**: Esta aplicación está diseñada para uso local. Para producción, considera usar un servidor WSGI como Gunicorn y configurar HTTPS.
