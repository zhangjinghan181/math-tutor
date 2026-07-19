#!/usr/bin/env python3
"""高一数学智能练习系统 - 带 API 的服务器（跨设备同步）"""
import os, sys, socket, json, threading, time, urllib.request, urllib.error

if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

from flask import Flask, send_from_directory, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'server_data.json')
_lock = threading.Lock()

def load():
    with _lock:
        if not os.path.exists(DATA_FILE):
            return {'exams':{}, 'records':{}, 'users':{}}
        try:
            with open(DATA_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return {'exams':{}, 'records':{}, 'users':{}}

def save(data):
    with _lock:
        with open(DATA_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

# ── Static routes ──
@app.route('/')
def index():
    return send_from_directory('.', 'math_tutor.html')

@app.route('/<path:path>')
def static_files(path):
    return send_from_directory('.', path)

# ── API: 推卷 ──
@app.route('/api/exam/push', methods=['POST'])
def api_exam_push():
    d = request.get_json(force=True)
    name = d.get('name', '')
    exam = d.get('exam')
    if not name or not exam:
        return jsonify({'ok':False, 'error':'缺少参数'}), 400
    data = load()
    if 'exams' not in data: data['exams'] = {}
    data['exams'][name] = exam
    save(data)
    return jsonify({'ok':True})

# ── API: 获取试卷 ──
@app.route('/api/exam/<name>')
def api_exam_get(name):
    data = load()
    exam = data.get('exams', {}).get(name)
    return jsonify({'exam': exam})

# ── API: 保存记录 ──
@app.route('/api/records/save', methods=['POST'])
def api_records_save():
    d = request.get_json(force=True)
    name = d.get('name', '')
    records = d.get('records', [])
    if not name:
        return jsonify({'ok':False, 'error':'缺少参数'}), 400
    data = load()
    if 'records' not in data: data['records'] = {}
    data['records'][name] = records
    save(data)
    return jsonify({'ok':True})

# ── API: 追加记录 ──
@app.route('/api/records/append', methods=['POST'])
def api_records_append():
    d = request.get_json(force=True)
    name = d.get('name', '')
    items = d.get('items', [])
    if not name or not items:
        return jsonify({'ok':False, 'error':'缺少参数'}), 400
    data = load()
    if 'records' not in data: data['records'] = {}
    old = data['records'].get(name, [])
    old.extend(items)
    data['records'][name] = old
    save(data)
    return jsonify({'ok':True})

# ── API: 获取单个学生记录 ──
@app.route('/api/records/<name>')
def api_records_get(name):
    data = load()
    records = data.get('records', {}).get(name, [])
    return jsonify({'records': records})

# ── API: 获取全部记录（老师用） ──
@app.route('/api/records')
def api_records_all():
    data = load()
    return jsonify({'records': data.get('records', {})})

# ── API: 清空全部记录 ──
@app.route('/api/records/clear', methods=['POST'])
def api_records_clear():
    data = load()
    data['records'] = {}
    save(data)
    return jsonify({'ok':True})

# ── API: 注册用户 ──
@app.route('/api/user/register', methods=['POST'])
def api_user_register():
    d = request.get_json(force=True)
    name = d.get('name', '')
    if not name:
        return jsonify({'ok':False, 'error':'缺少用户名'}), 400
    data = load()
    if 'users' not in data: data['users'] = {}
    if name in data['users']:
        return jsonify({'ok':False, 'error':'用户已存在'}), 409
    data['users'][name] = ''
    save(data)
    return jsonify({'ok':True})

# ── API: 获取用户列表 ──
@app.route('/api/users')
def api_users():
    data = load()
    users = list(data.get('users', {}).keys())
    return jsonify({'users': users})

# ── API: 发送消息（学生→老师）──
@app.route('/api/chat/send', methods=['POST'])
def api_chat_send():
    d = request.get_json(force=True)
    name = d.get('name', '')
    text = d.get('text', '')
    if not name or not text:
        return jsonify({'ok':False, 'error':'缺少参数'}), 400
    data = load()
    if 'chats' not in data: data['chats'] = {}
    if name not in data['chats']: data['chats'][name] = []
    data['chats'][name].append({'role':'student', 'text':text, 'time':time.time()})
    save(data)
    return jsonify({'ok':True})

# ── API: 回复消息（老师→学生）──
@app.route('/api/chat/reply', methods=['POST'])
def api_chat_reply():
    d = request.get_json(force=True)
    name = d.get('name', '')
    text = d.get('text', '')
    if not name or not text:
        return jsonify({'ok':False, 'error':'缺少参数'}), 400
    data = load()
    if 'chats' not in data: data['chats'] = {}
    if name not in data['chats']: data['chats'][name] = []
    data['chats'][name].append({'role':'teacher', 'text':text, 'time':time.time()})
    save(data)
    return jsonify({'ok':True})

# ── API: 获取某个学生的聊天记录 ──
@app.route('/api/chat/<name>')
def api_chat_get(name):
    data = load()
    msgs = data.get('chats', {}).get(name, [])
    return jsonify({'messages': msgs})

# ── API: 获取全部聊天记录（老师用）──
@app.route('/api/chat/all')
def api_chat_all():
    data = load()
    return jsonify({'chats': data.get('chats', {})})

# ── API: 清空某个学生的聊天记录 ──
@app.route('/api/chat/clear/<name>', methods=['POST'])
def api_chat_clear(name):
    data = load()
    if 'chats' in data and name in data['chats']:
        del data['chats'][name]
        save(data)
    return jsonify({'ok':True})

# ── API: 清空全部聊天记录（老师用）──
@app.route('/api/chat/clear', methods=['POST'])
def api_chat_clear_all():
    data = load()
    data['chats'] = {}
    save(data)
    return jsonify({'ok':True})

# ── API: AI 聊天代理（解决浏览器 CORS）──
@app.route('/api/ai/chat', methods=['POST', 'OPTIONS'])
def api_ai_chat():
    if request.method == 'OPTIONS':
        return '', 204
    d = request.get_json(force=True)
    api_key = d.get('api_key', '')
    messages = d.get('messages', [])
    temperature = d.get('temperature', 0.3)
    model = d.get('model', 'ernie-4.5-turbo-32k')
    if not api_key:
        return jsonify({'error': {'message': '缺少 API Key'}}), 400
    body = json.dumps({
        'model': model,
        'messages': messages,
        'temperature': temperature
    }).encode('utf-8')
    req = urllib.request.Request(
        'https://qianfan.baidubce.com/v2/chat/completions',
        data=body,
        headers={
            'Authorization': 'Bearer ' + api_key,
            'Content-Type': 'application/json'
        },
        method='POST'
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return jsonify(json.loads(resp.read().decode('utf-8')))
    except urllib.error.HTTPError as e:
        return jsonify({'error': {'message': 'API 请求失败 (HTTP %d)' % e.code}}), e.code
    except urllib.error.URLError as e:
        return jsonify({'error': {'message': '网络错误: %s' % str(e.reason)}}), 502

# ── API: 健康检查 ──
@app.route('/api/ping')
def api_ping():
    return jsonify({'ok':True, 'time':time.time()})

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8080))
    print('='*50)
    print('  高一数学智能练习系统')
    print('  API 已启用，支持跨设备同步')
    print('='*50)
    print('本地: http://localhost:%d' % port)
    try:
        ip = socket.gethostbyname(socket.gethostname())
        print('局域网: http://%s:%d' % (ip, port))
    except:
        pass
    print()
    app.run(host='0.0.0.0', port=port)
