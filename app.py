import os
import math
import hashlib
import traceback
from datetime import datetime
from collections import defaultdict, deque
import requests
from flask import Flask, render_template_string, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

API_URL_MD5 = "https://wtxmd52.tele68.com/v1/txmd5/lite-sessions?cp=R&cl=R&pf=web&at=d35795e07a393f91815436933a4852df"

HISTORY_CACHE = {}
MAX_CONFIDENCE = 92
RESET_ID = 0

# Bộ nhớ học tập của AI
AI_MEMORY = {
    "pattern_5p_exact": defaultdict(lambda: {"Tài": 0, "Xỉu": 0}),
    "pattern_7p_exact": defaultdict(lambda: {"Tài": 0, "Xỉu": 0}),
    "pattern_9p_exact": defaultdict(lambda: {"Tài": 0, "Xỉu": 0}),
    "markov3": defaultdict(lambda: {"Tài": 0, "Xỉu": 0}),
    "markov4": defaultdict(lambda: {"Tài": 0, "Xỉu": 0}),
    "streak_outcome": defaultdict(lambda: {"break": 0, "continue": 0}),
    "pattern_weights": defaultdict(lambda: {"Tài": 0, "Xỉu": 0}),
    "last_learn_id": 0,
    "total_learned": 0,
}

# =====================================================================
# HTML TEMPLATE
# =====================================================================
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>LE MINH MD5 PRO</title>
<link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<script src="https://cdn.jsdelivr.net/npm/sweetalert2@11"></script>
<style>
    :root {
        --bg-page: #0f172a; --bg-card: #1e293b; --text-main: #f8fafc;
        --text-muted: #94a3b8; --border-color: #334155;
        --tai-color: #38bdf8; --tai-bg: rgba(56, 189, 248, 0.15);
        --xiu-color: #f472b6; --xiu-bg: rgba(244, 114, 182, 0.15);
        --win-color: #34d399; --win-bg: rgba(52, 211, 153, 0.15);
        --lose-color: #f87171; --lose-bg: rgba(248, 113, 113, 0.15);
        --wait-color: #fbbf24; --wait-bg: rgba(251, 191, 36, 0.15);
        --recovery-color: #fb923c; --recovery-bg: rgba(251, 146, 60, 0.15);
        --ai-color: #a78bfa; --ai-bg: rgba(167, 139, 250, 0.15);
        --danger-color: #ef4444; --danger-bg: rgba(239, 68, 68, 0.2);
    }
    * { box-sizing: border-box; margin: 0; padding: 0; font-family: 'Plus Jakarta Sans', sans-serif; }
    body { background: linear-gradient(135deg, #0f172a 0%, #1e1b4b 100%); color: var(--text-main); min-height: 100vh; padding-bottom: 40px; }
    .header { background: rgba(30, 41, 59, 0.85); backdrop-filter: blur(12px); border-bottom: 1px solid var(--border-color); padding: 16px 24px; display: flex; justify-content: space-between; align-items: center; position: sticky; top: 0; z-index: 100; }
    .header-title { font-size: 22px; font-weight: 800; color: #38bdf8; display: flex; align-items: center; gap: 10px; text-shadow: 0 0 20px rgba(56, 189, 248, 0.4); }
    .header-title span { font-size: 11px; background: linear-gradient(135deg, #38bdf8, #ec4899); color: #fff; padding: 4px 12px; border-radius: 20px; font-weight: 800; letter-spacing: 1px; box-shadow: 0 0 15px rgba(236, 72, 153, 0.4); }
    .ai-badge { font-size: 10px; background: linear-gradient(135deg, #a78bfa, #38bdf8); color: #fff; padding: 3px 10px; border-radius: 20px; font-weight: 800; box-shadow: 0 0 12px rgba(167, 139, 250, 0.5); animation: glow 2s infinite; }
    @keyframes glow { 0%,100% { box-shadow: 0 0 12px rgba(167, 139, 250, 0.5); } 50% { box-shadow: 0 0 20px rgba(167, 139, 250, 0.9); } }
    .header-actions { display: flex; gap: 12px; align-items: center; }
    .time-update { font-size: 12px; color: var(--text-muted); font-weight: 600; }
    .btn-refresh { background: var(--bg-card); color: var(--text-main); border: 1px solid var(--border-color); width: 38px; height: 38px; border-radius: 10px; font-weight: 700; font-size: 16px; cursor: pointer; display: flex; align-items: center; justify-content: center; transition: 0.2s; }
    .btn-refresh:hover { background: var(--border-color); transform: rotate(180deg); }
    .btn-reset { background: rgba(248, 113, 113, 0.2); color: var(--lose-color); border: 1px solid var(--lose-color); padding: 8px 16px; border-radius: 10px; font-weight: 700; font-size: 13px; cursor: pointer; transition: 0.2s; }
    .btn-reset:hover { background: var(--lose-color); color: #fff; box-shadow: 0 0 15px rgba(248, 113, 113, 0.4); }
    .stats-bar { max-width: 800px; margin: 24px auto 16px; padding: 0 16px; display: grid; grid-template-columns: repeat(5, 1fr); gap: 10px; }
    .stat-item { background: var(--bg-card); border: 1px solid var(--border-color); border-radius: 14px; padding: 14px 8px; text-align: center; box-shadow: 0 4px 20px rgba(0,0,0,0.2); }
    .stat-label { font-size: 10px; color: var(--text-muted); text-transform: uppercase; font-weight: 700; margin-bottom: 6px; letter-spacing: 0.3px; }
    .stat-value { font-size: 20px; font-weight: 800; color: var(--text-main); }
    .stat-value.win { color: var(--win-color); text-shadow: 0 0 15px rgba(52, 211, 153, 0.4); }
    .stat-value.loss { color: var(--lose-color); text-shadow: 0 0 15px rgba(248, 113, 113, 0.4); }
    .stat-value.rate { color: var(--tai-color); text-shadow: 0 0 15px rgba(56, 189, 248, 0.4); }
    .stat-value.ai { color: var(--ai-color); text-shadow: 0 0 15px rgba(167, 139, 250, 0.4); }
    .ai-panel { max-width: 800px; margin: 0 auto 16px; padding: 0 16px; }
    .ai-info { background: linear-gradient(135deg, rgba(167, 139, 250, 0.15), rgba(56, 189, 248, 0.15)); border: 1px solid rgba(167, 139, 250, 0.4); border-radius: 14px; padding: 14px 18px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; }
    .ai-info-text { font-size: 12px; font-weight: 700; color: var(--ai-color); }
    .ai-info-val { font-size: 13px; font-weight: 800; color: #fff; }
    .ai-info.danger { background: linear-gradient(135deg, rgba(239, 68, 68, 0.25), rgba(251, 146, 60, 0.25)); border-color: #ef4444; animation: dangerPulse 1s infinite; }
    @keyframes dangerPulse { 0%,100% { box-shadow: 0 0 15px rgba(239, 68, 68, 0.5); } 50% { box-shadow: 0 0 25px rgba(239, 68, 68, 0.9); } }
    .table-wrapper { max-width: 800px; margin: 0 auto; padding: 0 16px; }
    .table-container { background: var(--bg-card); border: 1px solid var(--border-color); border-radius: 16px; box-shadow: 0 10px 30px rgba(0,0,0,0.3); max-height: 70vh; overflow-y: auto; }
    .data-table { width: 100%; border-collapse: separate; border-spacing: 0; }
    .data-table th { background: #111827; color: var(--text-muted); font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.5px; padding: 16px 12px; text-align: center; border-bottom: 1px solid var(--border-color); position: sticky; top: 0; z-index: 10; }
    .data-table td { padding: 14px 12px; text-align: center; border-bottom: 1px solid var(--border-color); font-size: 14px; font-weight: 600; }
    .data-table tr:last-child td { border-bottom: none; }
    .data-table tr:hover { background: rgba(255, 255, 255, 0.02); }
    .row-next { background: rgba(14, 165, 233, 0.08); border-left: 4px solid var(--tai-color); }
    .row-next.recovery { background: rgba(251, 146, 60, 0.12); border-left: 4px solid var(--recovery-color); }
    .row-next.danger { background: rgba(239, 68, 68, 0.15); border-left: 4px solid var(--danger-color); animation: dangerRow 1.5s infinite; }
    @keyframes dangerRow { 0%,100% { background: rgba(239, 68, 68, 0.15); } 50% { background: rgba(239, 68, 68, 0.25); } }
    .badge { display: inline-block; padding: 6px 14px; border-radius: 20px; font-size: 12px; font-weight: 700; min-width: 70px; text-align: center; }
    .badge-tai { background: var(--tai-bg); color: var(--tai-color); border: 1px solid rgba(56, 189, 248, 0.3); box-shadow: 0 0 10px rgba(56, 189, 248, 0.2); }
    .badge-xiu { background: var(--xiu-bg); color: var(--xiu-color); border: 1px solid rgba(244, 114, 182, 0.3); box-shadow: 0 0 10px rgba(244, 114, 182, 0.2); }
    .badge-empty { background: rgba(255, 255, 255, 0.05); color: var(--text-muted); }
    .recovery-badge { display: inline-block; margin-left: 6px; padding: 2px 8px; border-radius: 8px; font-size: 10px; font-weight: 800; background: var(--recovery-bg); color: var(--recovery-color); border: 1px solid var(--recovery-color); box-shadow: 0 0 10px rgba(251, 146, 60, 0.3); animation: pulse 1.5s infinite; letter-spacing: 0.5px; }
    .danger-badge { display: inline-block; margin-left: 6px; padding: 2px 10px; border-radius: 8px; font-size: 10px; font-weight: 800; background: var(--danger-bg); color: #fff; border: 1px solid var(--danger-color); box-shadow: 0 0 15px rgba(239, 68, 68, 0.5); animation: pulse 0.8s infinite; letter-spacing: 0.5px; }
    .status { display: inline-flex; align-items: center; gap: 6px; font-size: 12px; font-weight: 700; padding: 6px 14px; border-radius: 20px; }
    .st-win { background: var(--win-bg); color: var(--win-color); border: 1px solid rgba(52, 211, 153, 0.3); }
    .st-lose { background: var(--lose-bg); color: var(--lose-color); border: 1px solid rgba(248, 113, 113, 0.3); }
    .st-wait { background: var(--wait-bg); color: var(--wait-color); border: 1px solid rgba(251, 191, 36, 0.3); animation: pulse 1.5s infinite; }
    .st-recover { background: var(--recovery-bg); color: var(--recovery-color); border: 1px solid var(--recovery-color); animation: pulse 1.5s infinite; }
    .st-danger { background: var(--danger-bg); color: #fff; border: 1px solid var(--danger-color); animation: pulse 0.8s infinite; box-shadow: 0 0 15px rgba(239, 68, 68, 0.5); }
    @keyframes pulse { 0% { opacity: 1; } 50% { opacity: 0.5; } 100% { opacity: 1; } }
    .dice-text { font-size: 11px; color: var(--text-muted); display: block; margin-top: 4px; font-weight: 500; }
    .conf-badge { font-size: 11px; color: #38bdf8; background: rgba(56, 189, 248, 0.1); padding: 2px 8px; border-radius: 10px; margin-top: 4px; display: inline-block; font-weight: 700; }
    .conf-badge.high { color: #34d399; background: rgba(52, 211, 153, 0.15); box-shadow: 0 0 10px rgba(52, 211, 153, 0.2); }
    .conf-badge.mega { color: #a78bfa; background: rgba(167, 139, 250, 0.2); box-shadow: 0 0 15px rgba(167, 139, 250, 0.4); }
    .algo-tags { font-size: 9px; color: var(--text-muted); margin-top: 2px; }
    .loading { text-align: center; padding: 40px; color: var(--tai-color); font-weight: 600; }
    @media (max-width: 500px) {
        .data-table th, .data-table td { padding: 10px 6px; font-size: 12px; }
        .badge { padding: 4px 8px; font-size: 11px; min-width: 50px; }
        .header-title { font-size: 18px; }
        .time-update { display: none; }
        .stats-bar { grid-template-columns: repeat(3, 1fr); }
        .stat-value { font-size: 16px; }
    }
</style>
</head>
<body>

<div class="header">
    <div class="header-title">LE MINH <span>MD5</span> <div class="ai-badge">🤖 AI</div></div>
    <div class="header-actions">
        <div class="time-update" id="time-update">--:--:--</div>
        <button class="btn-refresh" onclick="fetchData()">↻</button>
        <button class="btn-reset" onclick="confirmReset()">Reset</button>
    </div>
</div>

<div class="stats-bar">
    <div class="stat-item"><div class="stat-label">Tổng</div><div class="stat-value" id="stat-total">0</div></div>
    <div class="stat-item"><div class="stat-label">Thắng</div><div class="stat-value win" id="stat-win">0</div></div>
    <div class="stat-item"><div class="stat-label">Thua</div><div class="stat-value loss" id="stat-lose">0</div></div>
    <div class="stat-item"><div class="stat-label">Tỷ lệ</div><div class="stat-value rate" id="stat-rate">0%</div></div>
    <div class="stat-item"><div class="stat-label">AI Học</div><div class="stat-value ai" id="stat-ai">0</div></div>
</div>

<div class="ai-panel">
    <div class="ai-info" id="ai-info-box">
        <div class="ai-info-text">🧠 TRẠNG THÁI AI</div>
        <div class="ai-info-val" id="ai-regime">Đang phân tích...</div>
    </div>
</div>

<div class="table-wrapper">
    <div class="table-container">
        <table class="data-table">
            <thead>
                <tr>
                    <th>Phiên</th>
                    <th>Dự đoán</th>
                    <th>Kết quả</th>
                    <th>Trạng thái</th>
                </tr>
            </thead>
            <tbody id="table-body">
                <tr><td colspan="4" class="loading">Đang kết nối Server...</td></tr>
            </tbody>
        </table>
    </div>
</div>

<script>
let isResetting = false;

function animateNumber(el, target, suffix = '') {
    const start = parseInt(el.innerText.replace(/[^0-9]/g, '')) || 0;
    if (start === target) { el.innerText = target + suffix; return; }
    const duration = 500;
    const startTime = performance.now();
    function update(t) {
        const p = Math.min((t - startTime) / duration, 1);
        const ease = 1 - Math.pow(1 - p, 3);
        el.innerText = Math.floor(start + (target - start) * ease) + suffix;
        if (p < 1) requestAnimationFrame(update);
    }
    requestAnimationFrame(update);
}

async function fetchData() {
    if (isResetting) return;
    try {
        const r = await fetch('/api/history', { cache: 'no-store' });
        const data = await r.json();
        const now = new Date();
        document.getElementById('time-update').innerText = now.toLocaleTimeString('vi-VN');
        renderTable(data.rows || [], data.stats || {}, data.ai || {});
    } catch (e) { console.error("Lỗi tải dữ liệu:", e); }
}

function renderTable(rows, stats, ai) {
    const tbody = document.getElementById('table-body');
    const total = stats.total || 0;
    const correct = stats.correct || 0;
    const wrong = total - correct;
    animateNumber(document.getElementById('stat-total'), total);
    animateNumber(document.getElementById('stat-win'), correct);
    animateNumber(document.getElementById('stat-lose'), wrong);
    const rate = total > 0 ? (correct / total) * 100 : 0;
    animateNumber(document.getElementById('stat-rate'), Math.round(rate), '%');
    animateNumber(document.getElementById('stat-ai'), ai.learned || 0);

    // Cập nhật AI panel
    const regimeEl = document.getElementById('ai-regime');
    const aiBox = document.getElementById('ai-info-box');
    if (ai.regime) {
        const regimeText = {
            'streak': '🔥 ĐANG BỆT',
            'alternation': '⚡ ĐANG ĐẢO',
            'balanced': '⚖️ CÂN BẰNG'
        }[ai.regime] || ai.regime;
        let extra = '';
        if (ai.loss_streak >= 3) {
            extra = ` | 🚨 THUA ${ai.loss_streak} TAY - AUTO FLIP!`;
            aiBox.classList.add('danger');
        } else {
            aiBox.classList.remove('danger');
        }
        regimeEl.innerText = `${regimeText} | Tin cậy: ${ai.avg_conf || 0}% | Chính xác: ${ai.accuracy || 0}%${extra}`;
    }

    if (!rows.length) {
        tbody.innerHTML = '<tr><td colspan="4" class="loading">Không có dữ liệu. Hãy đợi phiên mới.</td></tr>';
        return;
    }
    let html = '';
    rows.forEach((row) => {
        let trClass = '';
        if (row.is_next) {
            if (row.danger_level === 'danger') {
                trClass = 'class="row-next danger"';
            } else if (row.recovery_flipped) {
                trClass = 'class="row-next recovery"';
            } else {
                trClass = 'class="row-next"';
            }
        }
        let predHtml = `<span class="badge badge-empty">-</span>`;
        if (row.prediction === "Tài") predHtml = `<span class="badge badge-tai">TÀI</span>`;
        if (row.prediction === "Xỉu") predHtml = `<span class="badge badge-xiu">XỈU</span>`;
        
        let recBadge = "";
        if (row.danger_level === 'danger') {
            recBadge = `<span class="danger-badge" title="Thua ${row.loss_streak} tay - Đảo bắt buộc!">🚨 FLIP</span>`;
        } else if (row.recovery_flipped) {
            recBadge = `<span class="recovery-badge" title="Auto-flip do thua ${row.loss_streak || 0} lần">⚡</span>`;
        }
        
        let confHtml = "";
        if (row.conf && row.prediction !== "-") {
            const cls = row.conf >= 80 ? 'conf-badge mega' : (row.conf >= 65 ? 'conf-badge high' : 'conf-badge');
            confHtml = `<div class="${cls}">${row.conf}%</div>`;
        }
        let algoTags = "";
        if (row.algos && row.algos.length) {
            algoTags = `<div class="algo-tags">${row.algos.slice(0, 3).join('·')}</div>`;
        }
        let predFull = `<div style="display:flex; flex-direction:column; align-items:center; gap:2px;">${predHtml}${confHtml}${recBadge}${algoTags}</div>`;
        
        let resultHtml = `<span class="badge badge-empty">-</span>`;
        if (row.result === "Tài") resultHtml = `<span class="badge badge-tai">TÀI</span>`;
        if (row.result === "Xỉu") resultHtml = `<span class="badge badge-xiu">XỈU</span>`;
        
        let diceDisplay = "";
        if (row.dice !== "? + ? + ?") {
            const p = row.dice.split(" + ");
            const sum = parseInt(p[0]) + parseInt(p[1]) + parseInt(p[2]);
            diceDisplay = `<span class="dice-text">${row.dice} (${sum})</span>`;
        }
        let resultFull = `<div style="display:flex; flex-direction:column; align-items:center;">${resultHtml}${diceDisplay}</div>`;
        
        let statusHtml = '';
        if (row.is_next) {
            if (row.danger_level === 'danger') {
                statusHtml = `<span class="status st-danger">🚨 Đảo khẩn</span>`;
            } else if (row.recovery_flipped) {
                statusHtml = `<span class="status st-recover">⚡ Đảo chiều</span>`;
            } else {
                statusHtml = `<span class="status st-wait">Chờ kết quả</span>`;
            }
        } else if (row.is_correct === true) {
            statusHtml = `<span class="status st-win">✔ THẮNG</span>`;
        } else if (row.is_correct === false) {
            statusHtml = `<span class="status st-lose">✖ THUA</span>`;
        } else {
            statusHtml = `<span class="status" style="color:var(--text-muted)">-</span>`;
        }
        html += `<tr ${trClass}><td>#${row.phien}</td><td>${predFull}</td><td>${resultFull}</td><td>${statusHtml}</td></tr>`;
    });
    tbody.innerHTML = html;
}

async function confirmReset() {
    Swal.fire({
        title: 'Xác nhận Reset?', text: "Toàn bộ lịch sử hiển thị sẽ bị xoá và bắt đầu lại từ đầu!",
        icon: 'warning', background: '#1e293b', color: '#f8fafc',
        showCancelButton: true, confirmButtonColor: '#0ea5e9', cancelButtonColor: '#64748b',
        confirmButtonText: 'Đồng ý', cancelButtonText: 'Hủy'
    }).then(async (result) => {
        if (result.isConfirmed) {
            isResetting = true;
            Swal.fire({ title: 'Đang Reset...', allowOutsideClick: false, background: '#1e293b', color: '#f8fafc', didOpen: () => { Swal.showLoading() } });
            try {
                const res = await fetch('/api/reset', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({}) });
                const data = await res.json();
                if (data.status === 'success') {
                    Swal.fire({ title: 'Thành công!', text: 'Đã xoá lịch sử và bắt đầu lại.', icon: 'success', background: '#1e293b', color: '#f8fafc', confirmButtonColor: '#0ea5e9' });
                    isResetting = false; fetchData();
                } else { throw new Error(data.message); }
            } catch (error) {
                Swal.fire({title: 'Lỗi!', text: 'Không thể reset: ' + error.message, icon: 'error', background: '#1e293b', color: '#f8fafc'});
                isResetting = false;
            }
        }
    });
}

fetchData();
setInterval(fetchData, 5000);
</script>
</body>
</html>
"""

# =====================================================================
# AI ENGINE
# =====================================================================

def _opp(v): return "Xỉu" if v == "Tài" else "Tài"

def _count_streak(results):
    if not results: return 0
    r0 = results[0]; c = 1
    for r in results[1:]:
        if r == r0: c += 1
        else: break
    return c

def get_groups(results):
    if not results: return []
    groups = []
    current_val = results[0]; count = 1
    for r in results[1:]:
        if r == current_val: count += 1
        else:
            groups.append(count); current_val = r; count = 1
    groups.append(count)
    return groups

def _regime(results):
    if len(results) < 5: return "balanced"
    streak = _count_streak(results)
    alt = sum(1 for i in range(min(4, len(results)-1)) if results[i] != results[i+1])
    if alt >= 3 and alt > streak: return "alternation"
    if streak >= 3: return "streak"
    return "balanced"

def encode_tx(results, length):
    if not results or len(results) < length: return None
    return "".join("T" if r == "Tài" else "X" for r in results[:length])

def ai_learn(valid):
    """AI học từ lịch sử mỗi khi có phiên mới"""
    global AI_MEMORY
    n = len(valid)
    if n < 15: return
    
    last_id = AI_MEMORY["last_learn_id"]
    new_indices = [i for i in range(15, n) if valid[i]['phien'] > last_id]
    if not new_indices: return
    
    for i in new_indices:
        actual = valid[i]['result']
        hist = [v['result'] for v in valid[:i]][::-1]
        if len(hist) < 9: continue
        
        s5 = encode_tx(hist, 5)
        AI_MEMORY["pattern_5p_exact"][s5][actual] += 1
        
        s7 = encode_tx(hist, 7)
        AI_MEMORY["pattern_7p_exact"][s7][actual] += 1
        
        s9 = encode_tx(hist, 9)
        AI_MEMORY["pattern_9p_exact"][s9][actual] += 1
        
        if len(hist) >= 3:
            k3 = tuple(hist[:3])
            AI_MEMORY["markov3"][k3][actual] += 1
        
        if len(hist) >= 4:
            k4 = tuple(hist[:4])
            AI_MEMORY["markov4"][k4][actual] += 1
        
        streak_before = _count_streak(hist)
        if streak_before >= 1:
            last_val = hist[0]
            if actual == last_val:
                AI_MEMORY["streak_outcome"][streak_before]["continue"] += 1
            else:
                AI_MEMORY["streak_outcome"][streak_before]["break"] += 1
        
        AI_MEMORY["pattern_weights"][s5][actual] += 1
    
    AI_MEMORY["last_learn_id"] = valid[-1]['phien']
    AI_MEMORY["total_learned"] = n

# =====================================================================
# CÁC THUẬT TOÁN
# =====================================================================

def algo_5p_pattern(results):
    if len(results) < 5: return None
    seq = results[:5][::-1]
    alt_count = sum(1 for i in range(4) if seq[i] != seq[i+1])
    last = seq[-1]
    if alt_count == 4:
        return (_opp(last), 32, "5p_dao_thuan")
    if alt_count == 3 and seq[3] != seq[4]:
        return (_opp(last), 28, "5p_dao_nghich")
    if alt_count == 2:
        if seq[0] == seq[1] and seq[2] == seq[3] and seq[3] != seq[4]:
            return (last, 26, "5p_thuan_221")
        if seq[0] != seq[1] and seq[1] == seq[2] and seq[3] == seq[4]:
            return (last, 24, "5p_thuan_122")
        if seq[0] == seq[1] and seq[1] != seq[2] and seq[2] != seq[3] and seq[3] == seq[4]:
            return (_opp(last), 30, "5p_nghich_212")
    if alt_count <= 1:
        return (last, 25, "5p_bet")
    if alt_count == 2:
        return (last, 20, "5p_hon_hop")
    return None

def algo_ai_pattern_exact(results):
    if len(results) < 9: return None
    signals = []
    s5 = encode_tx(results, 5)
    if s5 in AI_MEMORY["pattern_5p_exact"]:
        c = AI_MEMORY["pattern_5p_exact"][s5]
        t = c["Tài"] + c["Xỉu"]
        if t >= 3:
            p = (c["Tài"] + 0.5) / (t + 1)
            if p >= 0.65: signals.append(("Tài", 26, "ai_5p"))
            elif p <= 0.35: signals.append(("Xỉu", 26, "ai_5p"))
    
    s7 = encode_tx(results, 7)
    if s7 in AI_MEMORY["pattern_7p_exact"]:
        c = AI_MEMORY["pattern_7p_exact"][s7]
        t = c["Tài"] + c["Xỉu"]
        if t >= 3:
            p = (c["Tài"] + 0.5) / (t + 1)
            if p >= 0.68: signals.append(("Tài", 30, "ai_7p"))
            elif p <= 0.32: signals.append(("Xỉu", 30, "ai_7p"))
    
    s9 = encode_tx(results, 9)
    if s9 in AI_MEMORY["pattern_9p_exact"]:
        c = AI_MEMORY["pattern_9p_exact"][s9]
        t = c["Tài"] + c["Xỉu"]
        if t >= 2:
            p = (c["Tài"] + 0.5) / (t + 1)
            if p >= 0.70: signals.append(("Tài", 35, "ai_9p"))
            elif p <= 0.30: signals.append(("Xỉu", 35, "ai_9p"))
    
    if not signals: return None
    st = sum(w for p, w, _ in signals if p == "Tài")
    sx = sum(w for p, w, _ in signals if p == "Xỉu")
    if st > sx: return ("Tài", min(35, st), signals[0][2])
    if sx > st: return ("Xỉu", min(35, sx), signals[0][2])
    return None

def algo_ai_markov3(results):
    if len(results) < 4: return None
    k = tuple(results[:3])
    if k not in AI_MEMORY["markov3"]: return None
    c = AI_MEMORY["markov3"][k]
    t = c["Tài"] + c["Xỉu"]
    if t < 5: return None
    p = (c["Tài"] + 0.5) / (t + 1)
    if p >= 0.68: return ("Tài", 24, "ai_mk3")
    if p <= 0.32: return ("Xỉu", 24, "ai_mk3")
    return None

def algo_ai_markov4(results):
    if len(results) < 5: return None
    k = tuple(results[:4])
    if k not in AI_MEMORY["markov4"]: return None
    c = AI_MEMORY["markov4"][k]
    t = c["Tài"] + c["Xỉu"]
    if t < 4: return None
    p = (c["Tài"] + 0.5) / (t + 1)
    if p >= 0.70: return ("Tài", 28, "ai_mk4")
    if p <= 0.30: return ("Xỉu", 28, "ai_mk4")
    return None

def algo_ai_streak_learning(results):
    if len(results) < 2: return None
    streak = _count_streak(results)
    if streak not in AI_MEMORY["streak_outcome"]: return None
    c = AI_MEMORY["streak_outcome"][streak]
    total = c["break"] + c["continue"]
    if total < 5: return None
    p_continue = c["continue"] / total
    last = results[0]
    if p_continue >= 0.65: return (last, 22, "ai_streak")
    if p_continue <= 0.35: return (_opp(last), 26, "ai_streak")
    return None

def algo_md5_deep(results, md5_db):
    if len(results) < 13: return None
    tx = encode_tx(results, 13)
    h = hashlib.md5(f"leminh_stable|{tx}".encode()).hexdigest()
    if h in md5_db:
        counts = md5_db[h]
        total = counts["Tài"] + counts["Xỉu"]
        if total >= 2:
            p_tai = (counts["Tài"] + 1) / (total + 2)
            if p_tai >= 0.6: return ("Tài", 24, "md5")
            if p_tai <= 0.4: return ("Xỉu", 24, "md5")
    return None

def algo_trend_break(results):
    if len(results) < 20: return None
    window = list(reversed(results[:20]))
    b = [1 if r == "Tài" else 0 for r in window]
    x_mean = 9.5; y_mean = sum(b) / 20
    num = sum((i - x_mean) * (b[i] - y_mean) for i in range(20))
    den = sum((i - x_mean) ** 2 for i in range(20))
    slope = num / den if den else 0
    last3 = b[-3:]
    if slope > 0.04 and sum(last3) <= 1: return ("Tài", 18, "trend_T")
    if slope < -0.04 and sum(last3) >= 2: return ("Xỉu", 18, "trend_X")
    if abs(slope) > 0.08:
        last_dir = "Tài" if sum(last3) >= 2 else "Xỉu"
        if (slope > 0 and last_dir == "Tài") or (slope < 0 and last_dir == "Xỉu"):
            return (last_dir, 15, "trend_c")
    return None

def learn_md5_db(valid):
    db = defaultdict(lambda: {"Tài": 0, "Xỉu": 0})
    n = len(valid)
    if n < 15: return db
    for i in range(13, n):
        hist = [v['result'] for v in valid[i-13:i]][::-1]
        tx = encode_tx(hist, 13)
        h = hashlib.md5(f"leminh_stable|{tx}".encode()).hexdigest()
        db[h][valid[i]['result']] += 1
    return db

# =====================================================================
# TỔNG HỢP & AUTO-FLIP
# =====================================================================

def compute_prediction(results, md5_db):
    if not results: return "Tài", 50, []
    if len(results) == 1: return _opp(results[0]), 52, ["init"]
    
    signals = []
    for fn in [algo_5p_pattern, algo_trend_break]:
        s = fn(results)
        if s: signals.append(s)
    
    for fn in [algo_ai_pattern_exact, algo_ai_markov3, algo_ai_markov4, algo_ai_streak_learning]:
        s = fn(results)
        if s: signals.append(s)
    
    s = algo_md5_deep(results, md5_db)
    if s: signals.append(s)

    if not signals:
        return results[0], 52, ["fallback"]

    st = sum(w for p, w, _ in signals if p == "Tài")
    sx = sum(w for p, w, _ in signals if p == "Xỉu")
    total = st + sx
    
    if total == 0: return results[0], 50, ["zero"]
    
    if st > sx: pred = "Tài"
    elif sx > st: pred = "Xỉu"
    else: return _opp(results[0]), 50, ["tie"]

    ratio = max(st, sx) / total
    base_conf = 50 + (ratio - 0.5) * 100
    
    agreement_bonus = min(15, len(signals) * 2)
    ai_weight = sum(w for _, w, n in signals if n.startswith("ai_"))
    if ai_weight >= 50: agreement_bonus += 5
    
    conf = base_conf + agreement_bonus
    conf = int(max(50, min(MAX_CONFIDENCE, conf)))
    
    algos = [name for _, _, name in signals[:3]]
    return pred, conf, algos

def apply_recovery(base_pred, conf, loss_streak, results):
    """
    🔥 AUTO-FLIP THÔNG MINH KHI THUA
    
    Quy tắc:
    - Thua 0-1 tay: Giữ nguyên
    - Thua 2 tay: Đảo nhẹ (trừ cầu đảo)
    - Thua 3 tay: 🚨 BẮT BUỘC ĐẢO MẠNH
    - Thua 4+ tay: 🚨 ĐẢO TỐI ĐA
    """
    if loss_streak < 2:
        return base_pred, conf, False, "normal"
    
    regime = _regime(results) if results else "balanced"
    
    # === THUA 2 TAY ===
    if loss_streak == 2:
        if regime == "alternation":
            return base_pred, max(55, conf - 5), False, "warn2"
        return _opp(base_pred), min(MAX_CONFIDENCE, max(conf, 78)), True, "flip2"
    
    # === THUA 3 TAY - BẮT BUỘC ĐẢO ===
    if loss_streak == 3:
        new_conf = min(MAX_CONFIDENCE, conf + 15)
        return _opp(base_pred), new_conf, True, "danger"
    
    # === THUA 4+ TAY - ĐẢO TỐI ĐA ===
    if loss_streak >= 4:
        new_conf = min(MAX_CONFIDENCE, conf + 20)
        return _opp(base_pred), new_conf, True, "danger"
    
    return base_pred, conf, False, "normal"

def compute_loss_streak(valid, md5_db):
    """Tính chuỗi thua liên tiếp (dùng dự đoán gốc)"""
    if len(valid) < 5: return 0
    streak = 0
    for i in range(len(valid) - 1, len(valid) - 15, -1):
        if i < 3: break
        hist = [v['result'] for v in valid[:i]][::-1]
        pred, _, _ = compute_prediction(hist, md5_db)
        if pred == valid[i]['result']: break
        streak += 1
    return streak

# =====================================================================
# API & ROUTES
# =====================================================================
def fetch_sessions():
    try:
        headers = {'User-Agent': 'Mozilla/5.0', 'Accept': 'application/json'}
        r = requests.get(API_URL_MD5, timeout=8, headers=headers)
        if r.status_code == 200:
            data = r.json()
            if 'list' in data and data['list']:
                rows = []
                for item in data['list']:
                    res = "Tài" if item['resultTruyenThong'] == "TAI" else "Xỉu"
                    dices = item.get('dices', [0, 0, 0])
                    dice_str = f"{dices[0]} + {dices[1]} + {dices[2]}"
                    total = item.get('point', sum(dices))
                    rows.append({'phien': int(item['id']), 'result': res, 'dice': dice_str, 'total': total})
                return rows, True
    except Exception as e:
        print(f"[API ERROR]: {e}")
    return [], False

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route('/api/history')
def history():
    global RESET_ID
    try:
        raw_rows, success = fetch_sessions()
        if raw_rows:
            for row in raw_rows: HISTORY_CACHE[row['phien']] = row
            for k in [k for k in HISTORY_CACHE if k < RESET_ID]: del HISTORY_CACHE[k]
        
        valid = sorted(HISTORY_CACHE.values(), key=lambda x: x['phien'])
        if not valid:
            return jsonify({'rows': [], 'stats': {'total': 0, 'correct': 0}, 'ai': {}})
        
        ai_learn(valid)
        
        md5_db = learn_md5_db(valid)
        loss_streak = compute_loss_streak(valid, md5_db)
        
        out = []; correct_count = 0; total_past = 0
        history_for_next = [v['result'] for v in valid][::-1]
        
        base_pred, base_conf, base_algos = compute_prediction(history_for_next, md5_db)
        next_pred, next_conf, flipped, danger_level = apply_recovery(base_pred, base_conf, loss_streak, history_for_next)
        
        out.append({
            'phien': valid[-1]['phien'] + 1, 'is_next': True,
            'prediction': next_pred, 'result': 'Chờ...', 'dice': "? + ? + ?",
            'is_correct': None, 'conf': next_conf,
            'recovery_flipped': flipped, 'loss_streak': loss_streak,
            'danger_level': danger_level,
            'algos': base_algos if not flipped else base_algos + ['flip']
        })
        
        for i in range(len(valid) - 1, max(-1, len(valid) - 150), -1):
            hist = [v['result'] for v in valid[:i]][::-1]
            if len(hist) >= 3:
                pred, conf, algos = compute_prediction(hist, md5_db)
            else:
                pred, conf, algos = "-", 50, []
            is_correct = (pred == valid[i]['result']) if pred != "-" else None
            
            if is_correct is not None: total_past += 1
            if is_correct: correct_count += 1
            
            out.append({
                'phien': valid[i]['phien'], 'is_next': False, 'prediction': pred,
                'result': valid[i]['result'], 'dice': valid[i]['dice'],
                'is_correct': is_correct, 'conf': conf, 'recovery_flipped': False,
                'danger_level': 'normal', 'algos': algos
            })
        
        ai_info = {
            'learned': AI_MEMORY['total_learned'],
            'regime': _regime(history_for_next),
            'avg_conf': next_conf,
            'accuracy': round((correct_count / total_past * 100) if total_past > 0 else 0, 1),
            'loss_streak': loss_streak,
        }
        
        return jsonify({'rows': out, 'stats': {'total': total_past, 'correct': correct_count}, 'ai': ai_info})
    except Exception as e:
        return jsonify({'error': str(e), 'rows': [], 'stats': {'total': 0, 'correct': 0}, 'ai': {}})

@app.route('/api/predict')
def predict():
    global RESET_ID
    try:
        raw_rows, _ = fetch_sessions()
        if raw_rows:
            for row in raw_rows: HISTORY_CACHE[row['phien']] = row
            for k in [k for k in HISTORY_CACHE if k < RESET_ID]: del HISTORY_CACHE[k]
        
        valid = sorted(HISTORY_CACHE.values(), key=lambda x: x['phien'])
        if not valid: return jsonify({'error': 'Chưa có dữ liệu'})
        
        ai_learn(valid)
        
        results = [v['result'] for v in valid][::-1]
        md5_db = learn_md5_db(valid)
        loss_streak = compute_loss_streak(valid, md5_db)
        
        base_pred, base_conf, base_algos = compute_prediction(results, md5_db)
        pred, conf, flipped, danger_level = apply_recovery(base_pred, base_conf, loss_streak, results)
        
        return jsonify({
            'last_phien': valid[-1]['phien'], 'next_phien': valid[-1]['phien'] + 1,
            'prediction': pred, 'confidence': conf, 'recovery_flipped': flipped,
            'danger_level': danger_level, 'loss_streak': loss_streak,
            'algos': base_algos,
            'regime': _regime(results), 'ai_learned': AI_MEMORY['total_learned'],
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({'error': str(e)})

@app.route('/lc79')
@app.route('/lc79md5')
def lc79_api():
    global RESET_ID
    try:
        raw_rows, _ = fetch_sessions()
        if raw_rows:
            for row in raw_rows: HISTORY_CACHE[row['phien']] = row
            for k in [k for k in HISTORY_CACHE if k < RESET_ID]: del HISTORY_CACHE[k]
        
        valid = sorted(HISTORY_CACHE.values(), key=lambda x: x['phien'])
        if not valid:
            return jsonify({'id': '@cskhleminh', 'phien': '-', 'du_doan': '-', 'do_tin_cay': '50%'})
        
        ai_learn(valid)
        
        results = [v['result'] for v in valid][::-1]
        md5_db = learn_md5_db(valid)
        loss_streak = compute_loss_streak(valid, md5_db)
        
        base_pred, base_conf, base_algos = compute_prediction(results, md5_db)
        pred, conf, flipped, danger_level = apply_recovery(base_pred, base_conf, loss_streak, results)
        
        groups = get_groups(results)
        lich_su = "-" + "-".join(str(g) for g in groups[:4])
        
        return jsonify({
            'id': '@cskhleminh',
            'phien': str(valid[-1]['phien'] + 1),
            'ket_qua': f"{valid[-1]['result'].lower()} {valid[-1]['dice'].replace(' + ', '-')}",
            'du_doan': pred,
            'do_tin_cay': f"{conf}%",
            'lich_su': lich_su,
            'auto_flip': flipped,
            'danger_level': danger_level,
            'chuoi_thua': loss_streak,
            'algos': base_algos,
            'regime': _regime(results)
        })
    except Exception as e:
        return jsonify({'id': '@cskhleminh', 'phien': '-', 'du_doan': '-', 'do_tin_cay': '50%', 'error': str(e)})

@app.route('/api/reset', methods=['POST'])
def reset_api():
    global RESET_ID, HISTORY_CACHE, AI_MEMORY
    try:
        raw_rows, _ = fetch_sessions()
        if raw_rows:
            valid = sorted(raw_rows, key=lambda x: x['phien'])
            if valid:
                RESET_ID = valid[-1]['phien']
                HISTORY_CACHE = {valid[-1]['phien']: valid[-1]}
                AI_MEMORY['pattern_5p_exact'] = defaultdict(lambda: {"Tài": 0, "Xỉu": 0})
                AI_MEMORY['pattern_7p_exact'] = defaultdict(lambda: {"Tài": 0, "Xỉu": 0})
                AI_MEMORY['pattern_9p_exact'] = defaultdict(lambda: {"Tài": 0, "Xỉu": 0})
                AI_MEMORY['markov3'] = defaultdict(lambda: {"Tài": 0, "Xỉu": 0})
                AI_MEMORY['markov4'] = defaultdict(lambda: {"Tài": 0, "Xỉu": 0})
                AI_MEMORY['streak_outcome'] = defaultdict(lambda: {"break": 0, "continue": 0})
                AI_MEMORY['pattern_weights'] = defaultdict(lambda: {"Tài": 0, "Xỉu": 0})
                AI_MEMORY['last_learn_id'] = RESET_ID
                AI_MEMORY['total_learned'] = 0
                return jsonify({'status': 'success', 'reset_to': RESET_ID})
        return jsonify({'status': 'error', 'message': 'Lỗi mạng'})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)})

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, threaded=True)
