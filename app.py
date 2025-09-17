from flask import Flask, request, jsonify, send_file, render_template
from threading import Thread
import subprocess
import time
import os
import json
from datetime import datetime

app = Flask(__name__)

# Variáveis globais
processes = {}  # Dicionário para múltiplos processos
BASE_SCRIPTS_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), 'scripts'))
log_folder = os.path.abspath('logs')

# Criar pasta de logs se não existir
if not os.path.exists(log_folder):
    os.makedirs(log_folder)

def run_script(script_id, script_path):
    """Executa um script e grava logs"""
    log_file = os.path.join(log_folder, f'{script_id}.log')
    try:
        with open(log_file, 'w', encoding='utf-8') as log:
            log.write(f"[{datetime.now()}] Iniciando execução: {script_path}\n")
            process = subprocess.Popen(
                ['python', script_path], 
                stdout=log, 
                stderr=subprocess.STDOUT,
                universal_newlines=True,
                cwd=os.path.dirname(script_path)  # Define diretório de trabalho
            )
            processes[script_id] = process
            process.wait()
            
            # Quando terminar, remover do dicionário
            if script_id in processes:
                del processes[script_id]
                
    except Exception as e:
        with open(log_file, 'a', encoding='utf-8') as log:
            log.write(f"[{datetime.now()}] Erro: {str(e)}\n")

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/listar_automacoes')
def listar_automacoes():
    """Lista todas as automações disponíveis por área"""
    areas = ['financeiro', 'cartoes', 'relatorios']
    automacoes = {}
    
    print(f"Procurando scripts em: {BASE_SCRIPTS_PATH}")
    
    for area in areas:
        path_area = os.path.join(BASE_SCRIPTS_PATH, area)
        print(f"Verificando área: {area} - Caminho: {path_area}")
        
        if os.path.isdir(path_area):
            scripts = []
            for file in os.listdir(path_area):
                if file.endswith('.py'):
                    script_path = os.path.abspath(os.path.join(path_area, file))
                    print(f"Script encontrado: {script_path}")
                    print(f"File exists: {os.path.isfile(script_path)}")
                    scripts.append({
                        'nome': file.replace('.py', ''),
                        'arquivo': file,
                        'caminho': script_path.replace('\\', '/')  # Usar barras normais para JSON
                    })
            automacoes[area] = scripts
        else:
            print(f"Pasta não encontrada: {path_area}")
            automacoes[area] = []
    
    print(f"Automações encontradas: {automacoes}")
    return jsonify(automacoes)

@app.route('/start_automacao', methods=['POST'])
def start_automacao():
    """Inicia uma automação específica"""
    data = request.json
    script_path = data.get('script_path')
    script_id = data.get('script_id')
    
    # Converter barras para o sistema atual
    script_path = script_path.replace('/', os.sep)
    script_path = os.path.abspath(script_path)
    
    print(f"Tentando iniciar script: {script_id}")
    print(f"Caminho normalizado: {script_path}")
    print(f"Arquivo existe: {os.path.isfile(script_path)}")
    
    if not script_path or not os.path.isfile(script_path):
        return jsonify({'status': 'error', 'message': f'Script não encontrado: {script_path}'}), 400
    
    if script_id in processes and processes[script_id].poll() is None:
        return jsonify({'status': 'error', 'message': 'Script já está executando'})
    
    # Iniciar em thread separada
    thread = Thread(target=run_script, args=(script_id, script_path))
    thread.start()
    
    return jsonify({'status': 'started', 'script_id': script_id})

@app.route('/stop_automacao', methods=['POST'])
def stop_automacao():
    """Para uma automação específica"""
    data = request.json
    script_id = data.get('script_id')
    
    if script_id in processes and processes[script_id].poll() is None:
        processes[script_id].terminate()
        del processes[script_id]
        return jsonify({'status': 'stopped'})
    else:
        return jsonify({'status': 'not running'})

@app.route('/status_automacao', methods=['POST'])
def status_automacao():
    """Verifica status de uma automação"""
    data = request.json
    script_id = data.get('script_id')
    
    if script_id in processes and processes[script_id].poll() is None:
        return jsonify({'status': 'running'})
    else:
        return jsonify({'status': 'stopped'})

@app.route('/logs/<script_id>')
def get_logs(script_id):
    """Retorna logs de um script específico"""
    log_file = os.path.join(log_folder, f'{script_id}.log')
    if os.path.isfile(log_file):
        return send_file(log_file, mimetype='text/plain')
    else:
        return jsonify({'status': 'no logs'})

if __name__ == '__main__':
    # Criar pastas se não existirem
    for area in ['financeiro', 'cartoes', 'relatorios']:
        pasta = os.path.join(BASE_SCRIPTS_PATH, area)
        if not os.path.exists(pasta):
            os.makedirs(pasta)
            print(f"Pasta criada: {pasta}")
    
    print(f"Pasta de scripts: {BASE_SCRIPTS_PATH}")
    print("Servidor iniciado em http://localhost:5000")
    print("Acessível na rede local")
    app.run(host='0.0.0.0', port=5000, debug=True)
