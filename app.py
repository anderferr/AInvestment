"""API Flask para o Agente B3 com RAG"""

from flask import Flask, render_template, request, jsonify, session
from flask_cors import CORS
import sys
from pathlib import Path
import secrets

# Adicionar src ao path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from rag_app import B3AnalystAgent

app = Flask(__name__)
app.secret_key = secrets.token_hex(16)
CORS(app)

# Dicionário para armazenar agentes por sessão
agents = {}


def get_agent():
    """Retorna o agente da sessão atual"""
    session_id = session.get('session_id')
    
    if not session_id:
        session_id = secrets.token_hex(16)
        session['session_id'] = session_id
    
    if session_id not in agents:
        agents[session_id] = B3AnalystAgent()
    
    return agents[session_id]


@app.route('/')
def index():
    """Página principal"""
    return render_template('index.html')


@app.route('/api/chat', methods=['POST'])
def chat():
    """Endpoint para conversar com o agente"""
    try:
        data = request.get_json()
        mensagem = data.get('message', '').strip()
        
        if not mensagem:
            return jsonify({'error': 'Mensagem vazia'}), 400
        
        # Obter agente da sessão
        agent = get_agent()
        
        # Processar mensagem
        resposta = agent.conversar(mensagem)
        
        return jsonify({
            'response': resposta,
            'success': True
        })
        
    except Exception as e:
        return jsonify({
            'error': str(e),
            'success': False
        }), 500


@app.route('/api/clear', methods=['POST'])
def clear_history():
    """Limpa o histórico de conversa"""
    try:
        agent = get_agent()
        agent.limpar_historico()
        
        return jsonify({
            'message': 'Histórico limpo com sucesso!',
            'success': True
        })
        
    except Exception as e:
        return jsonify({
            'error': str(e),
            'success': False
        }), 500


@app.route('/api/status', methods=['GET'])
def status():
    """Verifica status do sistema"""
    try:
        agent = get_agent()
        historico_size = len(agent.chat_history)
        
        return jsonify({
            'status': 'online',
            'historico_mensagens': historico_size,
            'max_historico': agent.max_history,
            'temperature': agent.llm.temperature,
            'success': True
        })
        
    except Exception as e:
        return jsonify({
            'error': str(e),
            'success': False
        }), 500


if __name__ == '__main__':
    print("="*70)
    print("🚀 INICIANDO API FLASK - AGENTE B3")
    print("="*70)
    print("\n📊 Acesse: http://localhost:5000")
    print("🤖 Chat interativo com o Analista B3")
    print("\n" + "="*70 + "\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
