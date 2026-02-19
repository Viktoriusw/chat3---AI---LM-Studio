document.addEventListener('DOMContentLoaded', function() {
    // Elementos del DOM
    const chatContainer = document.getElementById('chat-container');
    const userInput = document.getElementById('user-input');
    const sendBtn = document.getElementById('send-btn');
    const newChatBtn = document.getElementById('new-chat');
    const fileInput = document.getElementById('file-input');
    const filePreview = document.getElementById('file-preview');
    const conversationItems = document.querySelectorAll('.conversation-item');
    const exportModal = document.getElementById('export-modal');
    const closeModal = document.querySelector('.close-modal');
    const exportTxtBtn = document.getElementById('export-txt');
    const exportJsonBtn = document.getElementById('export-json');
    
    let currentConversationId = null;
    let filesToUpload = [];
    let uploadedFiles = [];
    
    // Autoajustar altura del textarea
    userInput.addEventListener('input', function() {
        this.style.height = 'auto';
        this.style.height = (this.scrollHeight) + 'px';
    });
    
    // Enviar mensaje al presionar Enter
    userInput.addEventListener('keydown', function(e) {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });
    
    // Botón de enviar
    sendBtn.addEventListener('click', sendMessage);
    
    // Nueva conversación
    newChatBtn.addEventListener('click', startNewConversation);
    
    // Manejar subida de archivos
    fileInput.addEventListener('change', handleFileUpload);
    
    // Cargar conversación al hacer clic
    conversationItems.forEach(item => {
        item.addEventListener('click', function() {
            const convId = this.getAttribute('data-id');
            loadConversation(convId);
        });
    });
    
    // Modal de exportación
    closeModal.addEventListener('click', () => {
        exportModal.style.display = 'none';
    });
    
    exportTxtBtn.addEventListener('click', exportConversationTxt);
    exportJsonBtn.addEventListener('click', exportConversationJson);
    
    // Iniciar una nueva conversación al cargar la página
    startNewConversation();
    
    // Funciones
    // En script.js, modificar la función sendMessage
    document.addEventListener('click', function(e) {
        if (e.target.closest('.delete-conv')) {
            e.stopPropagation();
            const conversationItem = e.target.closest('.conversation-item');
            const conversationId = conversationItem.getAttribute('data-id');
            deleteConversation(conversationId, conversationItem);
        }
    });
    
    // Función para eliminar conversación
    function deleteConversation(conversationId, element) {
        if (!confirm('¿Estás seguro de que quieres eliminar esta conversación?')) {
            return;
        }
    
        fetch(`/conversation/${conversationId}`, {
            method: 'DELETE',
            headers: {
                'Content-Type': 'application/json',
            }
        })
        .then(response => {
            if (!response.ok) {
                throw new Error('Error al eliminar');
            }
            return response.json();
        })
        .then(data => {
            if (data.success) {
                element.remove();
                showToast('Conversación eliminada');
                
                // Si era la conversación actual, inicia una nueva
                if (currentConversationId === parseInt(conversationId)) {
                    startNewConversation();
                }
            }
        })
        .catch(error => {
            console.error('Error:', error);
            showToast('Error al eliminar la conversación');
        });
    }

    function sendMessage() {
        const message = userInput.value.trim();
        if (message === '' && uploadedFiles.length === 0) return;
        
        // Mostrar mensaje del usuario
        displayMessage('user', message);
        userInput.value = '';
        userInput.style.height = 'auto';
        
        // Mostrar indicador de carga
        const loadingDiv = document.createElement('div');
        loadingDiv.className = 'message assistant-message loading-message';
        loadingDiv.innerHTML = '<div class="loading-dots">Generando respuesta<span>.</span><span>.</span><span>.</span></div>';
        chatContainer.appendChild(loadingDiv);
        chatContainer.scrollTop = chatContainer.scrollHeight;
        
        // Preparar los archivos para el envío
        const filesToSend = uploadedFiles.map(f => ({
            filename: f.filename,
            content: f.content
        }));
        
        // Enviar al servidor el mensaje y la lista de archivos adjuntos
        fetch('/chat', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                message: message,
                conversation_id: currentConversationId,
                files: filesToSend
            })
        })
        .then(response => response.json())
        .then(data => {
            loadingDiv.remove();
            if (data.conversation_id) {
                currentConversationId = data.conversation_id;
                updateConversationList();
            }
            displayMessage('assistant', data.ai_response);
            chatContainer.scrollTop = chatContainer.scrollHeight;
        })
        .catch(error => {
            loadingDiv.remove();
            console.error('Error:', error);
            displayMessage('assistant', 'Error al comunicarse con el servidor.');
        });
    }
    
    function displayMessage(role, content) {
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${role}-message`;

        const contentDiv = document.createElement('div');
        // Mejora visual: estructura de la respuesta IA
        if (role === 'assistant') {
            contentDiv.className = 'ai-content-structured';
            // Procesar líneas
            const lines = content.split(/\r?\n/).map(l => l.trim());
            let i = 0;
            let inList = false;
            let ul, ol;
            while (i < lines.length) {
                const line = lines[i];
                // Título: línea en mayúsculas o que termina en : y no es una lista
                if (line && ((line === line.toUpperCase() && line.length > 3) || (/[^\w]?:$/.test(line) && !/^[-*•\d]/.test(line)))) {
                    const h4 = document.createElement('h4');
                    h4.textContent = line.replace(/:$/, '');
                    contentDiv.appendChild(h4);
                    i++;
                    continue;
                }
                // Lista numerada
                if (/^\d+\./.test(line)) {
                    if (!ol) {
                        ol = document.createElement('ol');
                        contentDiv.appendChild(ol);
                    }
                    const li = document.createElement('li');
                    li.textContent = line.replace(/^\d+\.\s*/, '');
                    ol.appendChild(li);
                    i++;
                    // Si la siguiente línea no es lista, cerrar ol
                    if (!lines[i] || !/^\d+\./.test(lines[i])) {
                        ol = null;
                    }
                    continue;
                }
                // Lista con guion, asterisco o viñeta
                if (/^[-*•]\s+/.test(line)) {
                    if (!ul) {
                        ul = document.createElement('ul');
                        contentDiv.appendChild(ul);
                    }
                    const li = document.createElement('li');
                    li.textContent = line.replace(/^[-*•]\s+/, '');
                    ul.appendChild(li);
                    i++;
                    // Si la siguiente línea no es lista, cerrar ul
                    if (!lines[i] || !/^[-*•]\s+/.test(lines[i])) {
                        ul = null;
                    }
                    continue;
                }
                // Párrafo (no vacío, no lista, no título)
                if (line) {
                    const p = document.createElement('p');
                    p.textContent = line;
                    contentDiv.appendChild(p);
                }
                i++;
            }
        } else {
            // Usuario: solo párrafos
            contentDiv.innerHTML = content
                .split(/\n{2,}/)
                .map(para => `<p>${para.replace(/\n/g, '<br>')}</p>`)
                .join('');
        }

        const actionsDiv = document.createElement('div');
        actionsDiv.className = 'message-actions';

        // Botón de copiar mejorado
        const copyBtn = document.createElement('button');
        copyBtn.className = 'message-action copy-action';
        copyBtn.innerHTML = '<i class="fas fa-copy"></i>';
        copyBtn.title = 'Copiar al portapapeles';
        copyBtn.onclick = () => {
            if (navigator.clipboard) {
                navigator.clipboard.writeText(content);
            } else {
                // Fallback para navegadores antiguos
                const temp = document.createElement('textarea');
                temp.value = content;
                document.body.appendChild(temp);
                temp.select();
                document.execCommand('copy');
                document.body.removeChild(temp);
            }
            showToast('Respuesta copiada');
        };
        actionsDiv.appendChild(copyBtn);

        // Botón de exportar (solo para IA)
        if (role === 'assistant') {
            const exportBtn = document.createElement('button');
            exportBtn.className = 'message-action';
            exportBtn.innerHTML = '<i class="fas fa-download"></i>';
            exportBtn.title = 'Exportar conversación';
            exportBtn.addEventListener('click', () => {
                exportModal.style.display = 'flex';
            });
            actionsDiv.appendChild(exportBtn);
        }

        messageDiv.appendChild(contentDiv);
        messageDiv.appendChild(actionsDiv);
        chatContainer.appendChild(messageDiv);
        // Scroll al final del chat
        chatContainer.scrollTop = chatContainer.scrollHeight;
    }
    
    function startNewConversation() {
        currentConversationId = null;
        chatContainer.innerHTML = '';
        filePreview.innerHTML = '';
        filePreview.style.display = 'none';
        filesToUpload = [];
    }
    
    function loadConversation(convId) {
        fetch(`/conversation/${convId}`)
            .then(response => response.json())
            .then(data => {
                currentConversationId = convId;
                chatContainer.innerHTML = '';
                
                data.messages.forEach(msg => {
                    displayMessage(msg.role, msg.content);
                });
                
                // Marcar como activa la conversación seleccionada
                document.querySelectorAll('.conversation-item').forEach(item => {
                    item.classList.remove('active');
                    if (item.getAttribute('data-id') === convId) {
                        item.classList.add('active');
                    }
                });
                
                // Desplazarse al final del chat
                chatContainer.scrollTop = chatContainer.scrollHeight;
            })
            .catch(error => {
                console.error('Error:', error);
                displayMessage('assistant', 'Error al cargar la conversación.');
            });
    }
    
    function updateConversationList() {
        fetch('/chat')
            .then(response => response.text())
            .then(html => {
                const parser = new DOMParser();
                const doc = parser.parseFromString(html, 'text/html');
                const newList = doc.querySelector('.conversation-list').innerHTML;
                
                document.querySelector('.conversation-list').innerHTML = newList;
                
                document.querySelectorAll('.conversation-item').forEach(item => {
                    item.addEventListener('click', function() {
                        const convId = this.getAttribute('data-id');
                        loadConversation(convId);
                    });
                });
                
                // Añadir esta línea para inicializar la edición de títulos
                setupConversationTitleEditing();
            });
    }
    
    // Modificar la función startNewConversation
    function startNewConversation() {
        currentConversationId = null;
        chatContainer.innerHTML = '';
        filePreview.innerHTML = '';
        filePreview.style.display = 'none';
        filesToUpload = [];
        updateConversationList(); // Añadir esta línea
    }
    
    function handleFileUpload(e) {
        const files = e.target.files;
        if (files.length > 0) {
            const formData = new FormData();
            for (let file of files) {
                formData.append('files', file);
            }
            formData.append('conversation_id', currentConversationId);

            // Mostrar el panel de archivos inmediatamente
            const filePreview = document.getElementById('file-preview');
            filePreview.style.display = 'block';
            
            // Mostrar mensaje de carga
            const loadingMessage = document.createElement('div');
            loadingMessage.className = 'message system-message loading-message';
            loadingMessage.innerHTML = '<div class="loading-dots">Leyendo documentos<span>.</span><span>.</span><span>.</span></div>';
            chatContainer.appendChild(loadingMessage);
            chatContainer.scrollTop = chatContainer.scrollHeight;

            fetch('/upload', {
                method: 'POST',
                body: formData
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    // Remover mensaje de carga
                    loadingMessage.remove();
                    
                    // Actualizar el panel de archivos
                    filePreview.innerHTML = '';
                    
                    // Guardar los archivos subidos para uso posterior
                    uploadedFiles = data.files.map(file => ({
                        filename: file.filename,
                        content: file.content
                    }));

                    // Mostrar los archivos en el panel
                    uploadedFiles.forEach(file => {
                        const fileElement = document.createElement('div');
                        fileElement.className = 'file-item';
                        fileElement.innerHTML = `
                            <i class="fas fa-file"></i>
                            <span>${file.filename}</span>
                            <button class="remove-file" title="Eliminar archivo">
                                <i class="fas fa-times"></i>
                            </button>
                        `;
                        
                        // Añadir evento para eliminar archivo
                        const removeBtn = fileElement.querySelector('.remove-file');
                        removeBtn.addEventListener('click', () => {
                            uploadedFiles = uploadedFiles.filter(f => f.filename !== file.filename);
                            fileElement.remove();
                            if (uploadedFiles.length === 0) {
                                filePreview.style.display = 'none';
                            }
                        });
                        
                        filePreview.appendChild(fileElement);
                    });

                    // Asegurar que el panel de archivos sea visible
                    filePreview.style.display = 'block';
                } else {
                    throw new Error(data.error || 'Error al subir los archivos');
                }
            })
            .catch(error => {
                console.error('Error:', error);
                loadingMessage.remove();
                const errorMessage = document.createElement('div');
                errorMessage.className = 'message system-message error';
                errorMessage.textContent = error.message;
                chatContainer.appendChild(errorMessage);
                chatContainer.scrollTop = chatContainer.scrollHeight;
                
                // Ocultar el panel de archivos en caso de error
                filePreview.style.display = 'none';
            });
        }
    }
    
    function processFileContent(file) {
        const reader = new FileReader();
        
        reader.onload = function(e) {
            const content = e.target.result;
            console.log("Contenido del archivo:", content); // Verifica el contenido leído
            
            // Envía el contenido a la IA
            sendFileContentToAI(content, file.name);
        };
        
        if (file.type.match('text/plain') || file.type.match('application/pdf')) {
            reader.readAsText(file);
        } else if (file.type.match('application/vnd.openxmlformats-officedocument.wordprocessingml.document')) {
            // Necesitarás una librería para DOCX como mammoth.js
            console.warn("Procesamiento de DOCX requiere librería adicional");
        }
    }
    
    function sendFileContentToAI(content, filename) {
        console.log("Enviando a IA:", { content: content.substring(0, 100) + "...", filename });
        // Aquí implementarías el envío real a tu endpoint de IA
    }
    
    function exportConversationTxt() {
        if (!currentConversationId) return;
        
        window.location.href = `/download/${currentConversationId}`;
        exportModal.style.display = 'none';
    }
    
    function exportConversationJson() {
        if (!currentConversationId) return;
        
        fetch(`/conversation/${currentConversationId}`)
            .then(response => response.json())
            .then(data => {
                const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
                const url = URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = `conversacion_${currentConversationId}.json`;
                document.body.appendChild(a);
                a.click();
                document.body.removeChild(a);
                URL.revokeObjectURL(url);
                exportModal.style.display = 'none';
            });
    }
    
    function showToast(message) {
        const toast = document.createElement('div');
        toast.className = 'toast';
        toast.textContent = message;
        document.body.appendChild(toast);
        
        setTimeout(() => {
            toast.classList.add('show');
        }, 10);
        
        setTimeout(() => {
            toast.classList.remove('show');
            setTimeout(() => {
                document.body.removeChild(toast);
            }, 300);
        }, 3000);
    }

    function initTheme() {
        const savedTheme = localStorage.getItem('theme') || 'light';
        document.documentElement.setAttribute('data-theme', savedTheme);
        
        const themeToggle = document.querySelector('.theme-toggle');
        if (themeToggle) {
            const icon = themeToggle.querySelector('i');
            icon.className = savedTheme === 'light' ? 'fas fa-moon' : 'fas fa-sun';
            themeToggle.addEventListener('click', toggleTheme);
        }
    }

    function toggleTheme() {
        const currentTheme = document.documentElement.getAttribute('data-theme') || 'light';
        const newTheme = currentTheme === 'light' ? 'dark' : 'light';
        
        document.documentElement.setAttribute('data-theme', newTheme);
        localStorage.setItem('theme', newTheme);
        
        const icon = document.querySelector('.theme-toggle i');
        if (icon) {
            icon.className = newTheme === 'light' ? 'fas fa-moon' : 'fas fa-sun';
        }
    }

    // Llamar al inicializador al cargar la página
    initTheme();

    function setupConversationTitleEditing() {
        document.querySelectorAll('.conversation-title').forEach(title => {
            title.addEventListener('dblclick', () => {
                const input = document.createElement('input');
                input.type = 'text';
                input.value = title.textContent;
                input.className = 'title-edit-input';
                
                title.innerHTML = '';
                title.appendChild(input);
                input.focus();
                
                input.addEventListener('blur', () => saveTitleChange(title, input));
                input.addEventListener('keypress', (e) => {
                    if (e.key === 'Enter') saveTitleChange(title, input);
                });
            });
        });
    }

    function saveTitleChange(titleElement, input) {
        const newTitle = input.value.trim();
        const conversationId = titleElement.closest('.conversation-item').getAttribute('data-id');
        
        if (newTitle && conversationId) {
            fetch(`/conversation/${conversationId}/rename`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ title: newTitle })
            })
            .then(response => {
                if (response.ok) {
                    titleElement.textContent = newTitle;
                }
            });
        } else {
            titleElement.textContent = input.value.trim() || titleElement.textContent;
        }
    }

    // Lógica para mostrar/ocultar sidebar en móvil y escritorio
    const menuBtn = document.querySelector('.header-menu-btn');
    const sidebar = document.querySelector('.sidebar');
    const chatApp = document.querySelector('.chat-app');

    if (menuBtn && sidebar) {
        menuBtn.addEventListener('click', () => {
            sidebar.classList.toggle('active');
        });
    }

    // Ajuste dinámico del padding inferior del chat según la altura del input-area
    function adjustChatPadding() {
        const inputArea = document.querySelector('.input-area');
        const chatContainer = document.querySelector('.chat-container');
        if (inputArea && chatContainer) {
            // Calcula la altura real del input-area
            const inputHeight = inputArea.offsetHeight;
            chatContainer.style.paddingBottom = (inputHeight + 10) + 'px';
        }
    }

    window.addEventListener('resize', adjustChatPadding);
    window.addEventListener('orientationchange', adjustChatPadding);
    document.addEventListener('DOMContentLoaded', adjustChatPadding);

    if (userInput) {
        userInput.addEventListener('input', adjustChatPadding);
    }

});

