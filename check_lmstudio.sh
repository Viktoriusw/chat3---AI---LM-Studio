#!/bin/bash
# Script para verificar el estado de LM Studio

echo "=== Verificación de LM Studio ==="
echo ""

# Verificar si el puerto 1234 está abierto
echo "1. Verificando puerto 1234..."
if ss -tulpn | grep -q ":1234"; then
    echo "   ✓ Puerto 1234 está en uso"
    ss -tulpn | grep ":1234"
else
    echo "   ✗ Puerto 1234 NO está en uso"
    echo "   LM Studio no está corriendo"
fi

echo ""
echo "2. Intentando conectar a la API..."
response=$(curl -s -w "\n%{http_code}" http://localhost:1234/v1/models 2>/dev/null)
http_code=$(echo "$response" | tail -n 1)

if [ "$http_code" = "200" ]; then
    echo "   ✓ LM Studio responde correctamente"
    echo "$response" | head -n -1 | python3 -m json.tool 2>/dev/null || echo "$response"
elif [ -z "$http_code" ]; then
    echo "   ✗ No se pudo conectar a LM Studio"
    echo ""
    echo "Para iniciar LM Studio:"
    echo "   1. Abre LM Studio desde tu menú de aplicaciones"
    echo "   2. Ve a la pestaña 'Local Server'"
    echo "   3. Asegúrate de que un modelo esté cargado"
    echo "   4. Haz clic en 'Start Server'"
    echo "   5. Verifica que el puerto sea 1234"
else
    echo "   ⚠ LM Studio respondió con código: $http_code"
fi

echo ""
echo "3. Estado de la aplicación ChatAi3..."
if ps aux | grep -q '[p]ython.*app.py'; then
    echo "   ✓ ChatAi3 está corriendo"
    ps aux | grep '[p]ython.*app.py'
else
    echo "   ✗ ChatAi3 NO está corriendo"
    echo "   Para iniciar: python3 app.py"
fi
