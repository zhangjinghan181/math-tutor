// ════════════════════════════════════════════════════════════════════
// 跨设备同步 API（服务端数据 + localStorage 回退）
// 所有页面通过 <script src="api.js"></script> 引入
// ════════════════════════════════════════════════════════════════════

var API_BASE = window.location.origin;

// ── 通用 fetch ──
async function apiFetch(url, opts) {
  try {
    var r = await fetch(API_BASE + url, opts || {});
    return await r.json();
  } catch(e) {
    return null;
  }
}

// ── 考试推送 ──
async function apiPushExam(name, exam) {
  localStorage.setItem('exam_' + name, JSON.stringify(exam));
  await apiFetch('/api/exam/push', {
    method:'POST', headers:{'Content-Type':'application/json'},
    body:JSON.stringify({name:name, exam:exam})
  });
}

// ── 批量推送 ──
async function apiPushExamBatch(names, exam) {
  names.forEach(function(n){localStorage.setItem('exam_'+n, JSON.stringify(exam))});
  for (var i=0;i<names.length;i++) {
    await apiFetch('/api/exam/push', {
      method:'POST', headers:{'Content-Type':'application/json'},
      body:JSON.stringify({name:names[i], exam:exam})
    });
  }
}

// ── 获取试卷（服务端优先，localStorage 回退）──
async function apiGetExam(name) {
  var d = await apiFetch('/api/exam/' + encodeURIComponent(name));
  if (d && d.exam) return d.exam;
  try {
    var raw = localStorage.getItem('exam_' + name);
    return raw ? JSON.parse(raw) : null;
  } catch(e) { return null; }
}

// ── 保存考试记录（追加）──
async function apiAppendRecords(name, items) {
  var key = 'records_' + name;
  var old = [];
  try { old = JSON.parse(localStorage.getItem(key) || '[]'); } catch(e) {}
  old = old.concat(items);
  localStorage.setItem(key, JSON.stringify(old));
  await apiFetch('/api/records/append', {
    method:'POST', headers:{'Content-Type':'application/json'},
    body:JSON.stringify({name:name, items:items})
  });
  var master = [];
  try { master = JSON.parse(localStorage.getItem('mathRecords') || '[]'); } catch(e) {}
  master = master.concat(items);
  localStorage.setItem('mathRecords', JSON.stringify(master));
}

// ── 获取记录（服务端优先，localStorage 回退）──
async function apiGetRecords(name) {
  var d = await apiFetch('/api/records/' + encodeURIComponent(name));
  if (d && d.records) return d.records;
  try { return JSON.parse(localStorage.getItem('records_' + name) || '[]'); } catch(e) { return []; }
}

// ── 获取全部记录（老师用）──
async function apiGetAllRecords() {
  var d = await apiFetch('/api/records');
  if (d && d.records) return d.records;
  try { return JSON.parse(localStorage.getItem('mathRecords') || '[]'); } catch(e) { return []; }
}

// ── 清空全部记录 ──
async function apiClearAllRecords() {
  localStorage.removeItem('mathRecords');
  Object.keys(localStorage).filter(function(k){return k.startsWith('records_')}).forEach(function(k){localStorage.removeItem(k)});
  await apiFetch('/api/records/clear', {method:'POST'});
}

// ── 注册用户 ──
async function apiRegisterUser(name) {
  var d = await apiFetch('/api/user/register', {
    method:'POST', headers:{'Content-Type':'application/json'},
    body:JSON.stringify({name:name})
  });
  if (d && d.ok) return true;
  return false;
}

// ── 发送聊天消息（学生→老师）──
async function apiSendMessage(name, text) {
  var key = 'chat_' + name;
  var msgs = [];
  try { msgs = JSON.parse(localStorage.getItem(key) || '[]'); } catch(e) {}
  msgs.push({role:'student', text:text, time:Date.now()/1000});
  localStorage.setItem(key, JSON.stringify(msgs));
  await apiFetch('/api/chat/send', {
    method:'POST', headers:{'Content-Type':'application/json'},
    body:JSON.stringify({name:name, text:text})
  });
}

// ── 回复消息（老师→学生）──
async function apiReplyMessage(name, text) {
  var key = 'chat_' + name;
  var msgs = [];
  try { msgs = JSON.parse(localStorage.getItem(key) || '[]'); } catch(e) {}
  msgs.push({role:'teacher', text:text, time:Date.now()/1000});
  localStorage.setItem(key, JSON.stringify(msgs));
  await apiFetch('/api/chat/reply', {
    method:'POST', headers:{'Content-Type':'application/json'},
    body:JSON.stringify({name:name, text:text})
  });
}

// ── 获取某个学生的聊天记录（服务端优先，localStorage 回退）──
async function apiGetChat(name) {
  var d = await apiFetch('/api/chat/' + encodeURIComponent(name));
  if (d && d.messages) {
    localStorage.setItem('chat_' + name, JSON.stringify(d.messages));
    return d.messages;
  }
  try { return JSON.parse(localStorage.getItem('chat_' + name) || '[]'); } catch(e) { return []; }
}

// ── 获取全部聊天记录（老师用）──
async function apiGetAllChats() {
  var d = await apiFetch('/api/chat/all');
  if (d && d.chats) {
    for (var name in d.chats) {
      localStorage.setItem('chat_' + name, JSON.stringify(d.chats[name]));
    }
    return d.chats;
  }
  // fallback: scan localStorage
  var all = {};
  for (var k in localStorage) {
    if (k.startsWith('chat_')) {
      try { all[k.slice(5)] = JSON.parse(localStorage.getItem(k) || '[]'); } catch(e) {}
    }
  }
  return all;
}

// ── 清空某个学生的聊天记录 ──
async function apiClearChat(name) {
  localStorage.removeItem('chat_' + name);
  await apiFetch('/api/chat/clear/' + encodeURIComponent(name), {method:'POST'});
}

// ── 清空全部聊天记录 ──
async function apiClearAllChats() {
  Object.keys(localStorage).filter(function(k){return k.startsWith('chat_')}).forEach(function(k){localStorage.removeItem(k)});
  await apiFetch('/api/chat/clear', {method:'POST'});
}

// ── 获取用户列表 ──
async function apiGetUsers() {
  var d = await apiFetch('/api/users');
  if (d && d.users) return d.users;
  try {
    var u = JSON.parse(localStorage.getItem('math_users') || '{}');
    return Object.keys(u);
  } catch(e) { return []; }
}
