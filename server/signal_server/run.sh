set -e

VENV_DIR="venv"

# 1. Cria o Venv se não existir
if [ ! -d "$VENV_DIR" ]; then
    echo "--- Criando ambiente virtual... ---"
    python3 -m venv $VENV_DIR
fi

# 2. Instala dependências
echo "--- Verificando dependências... ---"
./$VENV_DIR/bin/pip install -r requirements.txt

# 3. Inicia o servidor 
echo "--- Iniciando Servidor VoIP FastAPI... ---"
echo "API Docs disponíveis em: http://127.0.0.1:8888/docs"
./$VENV_DIR/bin/python main.py