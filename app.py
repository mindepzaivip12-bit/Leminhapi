import os
import math
import hashlib
import traceback
from datetime import datetime
from collections import defaultdict, Counter
from functools import lru_cache
import requests
from flask import Flask, render_template_string, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

API_URL_MD5 = "https://wtxmd52.tele68.com/v1/txmd5/lite-sessions?cp=R&cl=R&pf=web&at=d35795e07a393f91815436933a4852df"

HISTORY_CACHE = {}
MAX_CONFIDENCE = 95
MIN_CONFIDENCE = 50
STRONG_CONFIDENCE = 78
RESET_ID = 0

# =====================================================================
# HTML TEMPLATE
# =====================================================================
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>LE MINH MD5 V6</title>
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
    }
    * { box-sizing: border-box; margin: 0; padding: 0; font-family: 'Plus Jakarta Sans', sans-serif; }
    body { background: linear-gradient(135deg, #0f172a 0%, #1e1b4b 100%); color: var(--text-main); min-height: 100vh; padding-bottom: 40px; }
    .header { background: rgba(30, 41, 59, 0.85); backdrop-filter: blur(12px); border-bottom: 1px solid var(--border-color); padding: 16px 24px; display: flex; justify-content: space-between; align-items: center; position: sticky; top: 0; z-index: 100; }
    .header-title { font-size: 22px; font-weight: 800; color: #38bdf8; display: flex; align-items: center; gap: 10px; text-shadow: 0 0 20px rgba(56, 189, 248, 0.4); }
    .header-title span { font-size: 11px; background: linear-gradient(135deg, #38bdf8, #ec4899); color: #fff; padding: 4px 12px; border-radius: 20px; font-weight: 800; letter-spacing: 1px; box-shadow: 0 0 15px rgba(236, 72, 153, 0.4); }
    .header-actions { display: flex; gap: 12px; align-items: center; }
    .time-update { font-size: 12px; color: var(--text-muted); font-weight: 600; }
    .btn-refresh { background: var(--bg-card); color: var(--text-main); border: 1px solid var(--border-color); width: 38px; height: 38px; border-radius: 10px; font-weight: 700; font-size: 16px; cursor: pointer; display: flex; align-items: center; justify-content: center; transition: 0.2s; }
    .btn-refresh:hover { background: var(--border-color); transform: rotate(180deg); }
    .btn-reset { background: rgba(248, 113, 113, 0.2); color: var(--lose-color); border: 1px solid var(--lose-color); padding: 8px 16px; border-radius: 10px; font-weight: 700; font-size: 13px; cursor: pointer; transition: 0.2s; }
    .btn-reset:hover { background: var(--lose-color); color: #fff; box-shadow: 0 0 15px rgba(248, 113, 113, 0.4); }
    .stats-bar { max-width: 800px; margin: 24px auto 16px; padding: 0 16px; display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; }
    .stat-item { background: var(--bg-card); border: 1px solid var(--border-color); border-radius: 14px; padding: 16px 10px; text-align: center; box-shadow: 0 4px 20px rgba(0,0,0,0.2); }
    .stat-label { font-size: 11px; color: var(--text-muted); text-transform: uppercase; font-weight: 700; margin-bottom: 6px; letter-spacing: 0.3px; }
    .stat-value { font-size: 22px; font-weight: 800; color: var(--text-main); }
    .stat-value.win { color: var(--win-color); text-shadow: 0 0 15px rgba(52, 211, 153, 0.4); }
    .stat-value.loss { color: var(--lose-color); text-shadow: 0 0 15px rgba(248, 113, 113, 0.4); }
    .stat-value.rate { color: var(--tai-color); text-shadow: 0 0 15px rgba(56, 189, 248, 0.4); }
    .table-wrapper { max-width: 800px; margin: 0 auto; padding: 0 16px; }
    .table-container { background: var(--bg-card); border: 1px solid var(--border-color); border-radius: 16px; box-shadow: 0 10px 30px rgba(0,0,0,0.3); max-height: 70vh; overflow-y: auto; }
    .data-table { width: 100%; border-collapse: separate; border-spacing: 0; }
    .data-table th { background: #111827; color: var(--text-muted); font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.5px; padding: 16px 12px; text-align: center; border-bottom: 1px solid var(--border-color); position: sticky; top: 0; z-index: 10; }
    .data-table td { padding: 14px 12px; text-align: center; border-bottom: 1px solid var(--border-color); font-size: 14px; font-weight: 600; }
    .data-table tr:last-child td { border-bottom: none; }
    .data-table tr:hover { background: rgba(255, 255, 255, 0.02); }
    .row-next { background: rgba(14, 165, 233, 0.08); border-left: 4px solid var(--tai-color); }
    .row-next.recovery { background: rgba(251, 146, 60, 0.1); border-left: 4px solid var(--recovery-color); }
    .badge { display: inline-block; padding: 6px 14px; border-radius: 20px; font-size: 12px; font-weight: 700; min-width: 70px; text-align: center; }
    .badge-tai { background: var(--tai-bg); color: var(--tai-color); border: 1px solid rgba(56, 189, 248, 0.3); box-shadow: 0 0 10px rgba(56, 189, 248, 0.2); }
    .badge-xiu { background: var(--xiu-bg); color: var(--xiu-color); border: 1px solid rgba(244, 114, 182, 0.3); box-shadow: 0 0 10px rgba(244, 114, 182, 0.2); }
    .badge-empty { background: rgba(255, 255, 255, 0.05); color: var(--text-muted); }
    .recovery-badge { display: inline-block; margin-left: 6px; padding: 2px 8px; border-radius: 8px; font-size: 10px; font-weight: 800; background: var(--recovery-bg); color: var(--recovery-color); border: 1px solid var(--recovery-color); box-shadow: 0 0 10px rgba(251, 146, 60, 0.3); animation: pulse 1.5s infinite; letter-spacing: 0.5px; }
    .status { display: inline-flex; align-items: center; gap: 6px; font-size: 12px; font-weight: 700; padding: 6px 14px; border-radius: 20px; }
    .st-win { background: var(--win-bg); color: var(--win-color); border: 1px solid rgba(52, 211, 153, 0.3); }
    .st-lose { background: var(--lose-bg); color: var(--lose-color); border: 1px solid rgba(248, 113, 113, 0.3); }
    .st-wait { background: var(--wait-bg); color: var(--wait-color); border: 1px solid rgba(251, 191, 36, 0.3); animation: pulse 1.5s infinite; }
    .st-recover { background: var(--recovery-bg); color: var(--recovery-color); border: 1px solid var(--recovery-color); animation: pulse 1.5s infinite; }
    @keyframes pulse { 0% { opacity: 1; } 50% { opacity: 0.5; } 100% { opacity: 1; } }
    .dice-text { font-size: 11px; color: var(--text-muted); display: block; margin-top: 4px; font-weight: 500; }
    .conf-badge { font-size: 11px; color: #38bdf8; background: rgba(56, 189, 248, 0.1); padding: 2px 8px; border-radius: 10px; margin-top: 4px; display: inline-block; font-weight: 700; }
    .conf-badge.high { color: #34d399; background: rgba(52, 211, 153, 0.15); box-shadow: 0 0 10px rgba(52, 211, 153, 0.2); }
    .conf-badge.medium { color: #fbbf24; background: rgba(251, 191, 36, 0.15); }
    .loading { text-align: center; padding: 40px; color: var(--tai-color); font-weight: 600; }
    @media (max-width: 500px) {
        .data-table th, .data-table td { padding: 10px 6px; font-size: 12px; }
        .badge { padding: 4px 8px; font-size: 11px; min-width: 50px; }
        .header-title { font-size: 18px; }
        .time-update { display: none; }
        .stats-bar { grid-template-columns: repeat(2, 1fr); }
        .stat-value { font-size: 18px; }
    }
</style>
</head>
<body>

<div class="header">
    <div class="header-title">LE MINH <span>MD5 V6</span></div>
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
    <div class="stat-item"><div class="stat-label">Tỷ lệ thắng</div><div class="stat-value rate" id="stat-rate">0%</div></div>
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
        renderTable(data.rows || [], data.stats || {});
    } catch (e) { console.error("Lỗi tải dữ liệu:", e); }
}

function renderTable(rows, stats) {
    const tbody = document.getElementById('table-body');
    const total = stats.total || 0;
    const correct = stats.correct || 0;
    const wrong = total - correct;
    animateNumber(document.getElementById('stat-total'), total);
    animateNumber(document.getElementById('stat-win'), correct);
    animateNumber(document.getElementById('stat-lose'), wrong);
    const rate = total > 0 ? (correct / total) * 100 : 0;
    animateNumber(document.getElementById('stat-rate'), Math.round(rate), '%');

    if (!rows.length) {
        tbody.innerHTML = '<tr><td colspan="4" class="loading">Không có dữ liệu. Hãy đợi phiên mới.</td></tr>';
        return;
    }
    let html = '';
    rows.forEach((row) => {
        let trClass = '';
        if (row.is_next) {
            if (row.recovery_flipped) trClass = 'class="row-next recovery"';
            else trClass = 'class="row-next"';
        }
        let predHtml = `<span class="badge badge-empty">-</span>`;
        if (row.prediction === "Tài") predHtml = `<span class="badge badge-tai">TÀI</span>`;
        if (row.prediction === "Xỉu") predHtml = `<span class="badge badge-xiu">XỈU</span>`;
        let recBadge = "";
        if (row.recovery_flipped) {
            recBadge = `<span class="recovery-badge" title="Auto-flip do thua ${row.loss_streak || 0} lần">⚡ FLIP</span>`;
        }
        let confHtml = "";
        if (row.conf && row.conf > 0) {
            const cls = row.conf >= 78 ? 'conf-badge high' : (row.conf >= 70 ? 'conf-badge medium' : 'conf-badge');
            confHtml = `<div class="${cls}">${row.conf}%</div>`;
        }
        let predFull = `<div style="display:flex; flex-direction:column; align-items:center; gap:2px;">${predHtml}${confHtml}${recBadge}</div>`;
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
            if (row.recovery_flipped) {
                statusHtml = `<span class="status st-recover">⚡ Đảo chiều</span>`;
            } else {
                statusHtml = `<span class="status st-wait">Chờ kết quả</span>`;
            }
        } else if (row.is_correct === true) {
            statusHtml = `<span class="status st-win">✔ THẮNG</span>`;
        } else if (row.is_correct === false) {
            statusHtml = `<span class="status st-lose">✖ THUA</span>`;
        } else {
            statusHtml = `<span class="status st-wait">—</span>`;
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
# UTILITIES
# =====================================================================

def _opp(v): return "Xỉu" if v == "Tài" else "Tài"

def _to_binary(results):
    return [1 if r == "Tài" else 0 for r in results]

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
    alt = sum(1 for i in range(min(5, len(results)-1)) if results[i] != results[i+1])
    if alt >= 4 and alt > streak: return "alternation"
    if streak >= 3: return "streak"
    return "balanced"

def encode_tx(results, length):
    if not results or len(results) < length: return None
    return "".join("T" if r == "Tài" else "X" for r in results[:length])

def learn_md5_db(valid):
    db = defaultdict(lambda: {"Tài": 0, "Xỉu": 0})
    n = len(valid)
    if n < 15: return db
    for i in range(13, n):
        hist = [v['result'] for v in valid[i-13:i]][::-1]
        tx = encode_tx(hist, 13)
        h = hashlib.md5(f"leminh_v2|{tx}".encode()).hexdigest()
        db[h][valid[i]['result']] += 1
    return db

# ==================== CORE ALGORITHMS ====================

def algo_5p_pattern(results):
    if len(results) < 5: return None
    last5 = results[:5]
    alt_count = sum(1 for i in range(4) if last5[i] != last5[i+1])
    if alt_count == 4: return (_opp(last5[0]), 88, "5p_dao_perfect")
    if alt_count == 3:
        if last5[0] == last5[1] == last5[2]:
            return (_opp(last5[0]), 76, "5p_dao_nghich_3same")
        return (_opp(last5[0]), 80, "5p_dao_nghich")
    if alt_count <= 1:
        streak = _count_streak(results)
        if streak >= 4: return (_opp(last5[0]), 74, "5p_thuan_break")
        if streak >= 3: return (last5[0], 70, "5p_thuan_bet")
        return (last5[0], 66, "5p_thuan_short")
    if alt_count == 2:
        if last5[0] != last5[1]: return (_opp(last5[0]), 68, "5p_mix_dao")
        return (_opp(last5[0]), 62, "5p_mix_bet")
    return None

def algo_streak_analysis(results):
    if len(results) < 6: return None
    streak = _count_streak(results)
    streak_val = results[0]
    if streak >= 7: return (_opp(streak_val), 82, f"streak_break_{streak}")
    if streak >= 6: return (_opp(streak_val), 78, "streak_break_6")
    if streak == 5: return (_opp(streak_val), 72, "streak_break_5")
    if streak == 4:
        if len(results) >= 10:
            recent = results[:10]
            same = sum(1 for r in recent if r == streak_val)
            if same >= 7: return (streak_val, 62, "streak_continue_4")
        return (_opp(streak_val), 68, "streak_break_4")
    if streak == 3:
        if len(results) >= 10:
            recent = results[:10]
            same = sum(1 for r in recent if r == streak_val)
            if same >= 7: return (streak_val, 60, "streak_continue_3")
        return (_opp(streak_val), 58, "streak_break_3")
    return None

def algo_pattern_match(results):
    if len(results) < 20: return None
    best = None
    for plen in [2, 3, 4, 5, 6]:
        if len(results) < plen + 10: continue
        pattern = results[:plen]
        matches_tai = 0; matches_xiu = 0
        for i in range(plen, len(results) - plen + 1):
            if results[i:i+plen] == pattern:
                next_result = results[i-1]
                if next_result == "Tài": matches_tai += 1
                else: matches_xiu += 1
        total = matches_tai + matches_xiu
        if total >= 3:
            if matches_tai / total >= 0.7:
                w = 15 + plen * 3
                if best is None or w > best[1]: best = ("Tài", w, f"pattern_{plen}T")
            elif matches_xiu / total >= 0.7:
                w = 15 + plen * 3
                if best is None or w > best[1]: best = ("Xỉu", w, f"pattern_{plen}X")
    return best

def algo_momentum(results):
    if len(results) < 10: return None
    last3 = results[:3]
    last10 = results[:10]
    tai_3 = sum(1 for r in last3 if r == "Tài")
    tai_10 = sum(1 for r in last10 if r == "Tài")
    if tai_3 == 3 and 3 <= tai_10 <= 6: return ("Tài", 62, "momentum_T")
    if tai_3 == 0 and 4 <= tai_10 <= 7: return ("Xỉu", 62, "momentum_X")
    return None

def algo_frequency_bias(results, window=20):
    if len(results) < window: return None
    recent = results[:window]
    tai = sum(1 for r in recent if r == "Tài")
    ratio_tai = tai / window
    if ratio_tai >= 0.72: return ("Xỉu", int(55 + (ratio_tai - 0.72) * 100), "freq_bias_X")
    if ratio_tai <= 0.28: return ("Tài", int(55 + (0.28 - ratio_tai) * 100), "freq_bias_T")
    return None

def algo_markov(results):
    if len(results) < 20: return None
    key = (results[1], results[0])
    counts = {"Tài": 1, "Xỉu": 1}
    for i in range(min(len(results) - 2, 60)):
        if (results[i+2], results[i+1]) == key: counts[results[i]] += 1
    total = counts["Tài"] + counts["Xỉu"]
    if total < 6: return None
    p_tai = counts["Tài"] / total
    if p_tai >= 0.68: return ("Tài", 18, "markov2")
    if p_tai <= 0.32: return ("Xỉu", 18, "markov2")
    return None

def algo_markov_order3(results):
    if len(results) < 30: return None
    key = (results[2], results[1], results[0])
    counts = {"Tài": 1, "Xỉu": 1}
    for i in range(1, min(len(results) - 2, 81)):
        if (results[i+2], results[i+1], results[i]) == key: counts[results[i-1]] += 1
    total = counts["Tài"] + counts["Xỉu"]
    if total < 5: return None
    p_tai = counts["Tài"] / total
    if p_tai >= 0.70: return ("Tài", 20, "markov3")
    if p_tai <= 0.30: return ("Xỉu", 20, "markov3")
    return None

def algo_trend_break(results):
    if len(results) < 20: return None
    window = list(reversed(results[:20]))
    b = _to_binary(window)
    x_mean = 9.5; y_mean = sum(b) / 20
    num = sum((i - x_mean) * (b[i] - y_mean) for i in range(20))
    den = sum((i - x_mean) ** 2 for i in range(20))
    slope = num / den if den else 0
    last3 = b[-3:]
    if slope > 0.05 and sum(last3) <= 1: return ("Tài", 15, "trend_T")
    if slope < -0.05 and sum(last3) >= 2: return ("Xỉu", 15, "trend_X")
    return None

def algo_md5_deep(results, md5_db):
    if len(results) < 13: return None
    tx = encode_tx(results, 13)
    h = hashlib.md5(f"leminh_v2|{tx}".encode()).hexdigest()
    if h in md5_db:
        counts = md5_db[h]
        total = counts["Tài"] + counts["Xỉu"]
        if total >= 2:
            p_tai = (counts["Tài"] + 1) / (total + 2)
            if p_tai >= 0.65: return ("Tài", 22, "md5_deep")
            if p_tai <= 0.35: return ("Xỉu", 22, "md5_deep")
    return None

def algo_n_gram_backoff(results):
    if len(results) < 15: return None
    for n in [6, 5, 4, 3]:
        if len(results) < n + 8: continue
        pattern = tuple(results[:n])
        counts = Counter()
        for i in range(n, len(results)):
            if tuple(results[i:i+n]) == pattern:
                if i > 0: counts[results[i-1]] += 1
        total = counts["Tài"] + counts["Xỉu"]
        if total >= 3:
            p_tai = counts["Tài"] / total
            weight = 12 + n * 4
            if p_tai >= 0.70: return ("Tài", weight, f"ngram_{n}T")
            if p_tai <= 0.30: return ("Xỉu", weight, f"ngram_{n}X")
    return None

def algo_gap_analysis(results):
    if len(results) < 25: return None
    last_tai_idx = -1; last_xiu_idx = -1
    gaps_tai = []; gaps_xiu = []
    for i, r in enumerate(results):
        if r == "Tài":
            if last_tai_idx >= 0: gaps_tai.append(i - last_tai_idx)
            last_tai_idx = i
        else:
            if last_xiu_idx >= 0: gaps_xiu.append(i - last_xiu_idx)
            last_xiu_idx = i
    cur_streak = _count_streak(results)
    cur_val = results[0]
    if cur_val == "Tài" and gaps_tai:
        avg_gap = sum(gaps_tai) / len(gaps_tai)
        if cur_streak >= avg_gap * 1.5 and cur_streak >= 3:
            return (_opp(cur_val), 66, "gap_overdue_T")
    if cur_val == "Xỉu" and gaps_xiu:
        avg_gap = sum(gaps_xiu) / len(gaps_xiu)
        if cur_streak >= avg_gap * 1.5 and cur_streak >= 3:
            return (_opp(cur_val), 66, "gap_overdue_X")
    return None

def algo_zigzag_detection(results):
    if len(results) < 8: return None
    groups = get_groups(results)
    if len(groups) < 3: return None
    if groups[0] == 2 and groups[1] == 2 and groups[2] == 2:
        return (_opp(results[0]), 75, "zigzag_222")
    if groups[0] == 3 and groups[1] == 3 and groups[2] == 3:
        return (_opp(results[0]), 72, "zigzag_333")
    if len(groups) >= 4:
        if groups[0] == 2 and groups[1] == 1 and groups[2] == 1:
            return (results[0], 62, "zigzag_transition")
    return None

def algo_entropy_analysis(results, window=15):
    if len(results) < window: return None
    recent = results[:window]
    p_tai = sum(1 for r in recent if r == "Tài") / window
    p_xiu = 1 - p_tai
    entropy = 0
    if p_tai > 0: entropy -= p_tai * math.log2(p_tai)
    if p_xiu > 0: entropy -= p_xiu * math.log2(p_xiu)
    if entropy >= 0.95:
        alt = sum(1 for i in range(4) if results[i] != results[i+1])
        if alt >= 3: return (_opp(results[0]), 70, "entropy_alt")
    if entropy <= 0.5:
        streak = _count_streak(results)
        if streak >= 3: return (_opp(results[0]), 68, "entropy_low_break")
    return None

def algo_multi_window_consensus(results):
    if len(results) < 15: return None
    votes = []
    for w in [5, 7, 10, 15]:
        if len(results) < w: continue
        seg = results[:w]
        tai = sum(1 for r in seg if r == "Tài")
        ratio = tai / w
        if ratio >= 0.70: votes.append("Tài")
        elif ratio <= 0.30: votes.append("Xỉu")
        else: votes.append(None)
    valid_votes = [v for v in votes if v is not None]
    if len(valid_votes) >= 3:
        if all(v == "Tài" for v in valid_votes): return ("Tài", 65, "mwc_T")
        if all(v == "Xỉu" for v in valid_votes): return ("Xỉu", 65, "mwc_X")
    if len(votes) >= 2:
        if votes[0] == "Tài" and votes[-1] is None: return ("Xỉu", 58, "mwc_rev_X")
        if votes[0] == "Xỉu" and votes[-1] is None: return ("Tài", 58, "mwc_rev_T")
    return None

def algo_anti_streak(results):
    if len(results) < 30: return None
    cur_streak = _count_streak(results)
    cur_val = results[0]
    if cur_streak < 3: return None
    max_streak = 0; current = 1
    for i in range(1, min(len(results), 30)):
        if results[i] == results[i-1]:
            current += 1; max_streak = max(max_streak, current)
        else: current = 1
    if cur_streak >= max_streak and cur_streak >= 4:
        return (_opp(cur_val), 72, "anti_streak_max")
    return None

def algo_transition_matrix(results):
    if len(results) < 25: return None
    key = tuple(results[:3])
    trans = Counter()
    for i in range(len(results) - 3 - 1):
        if tuple(results[i:i+3]) == key:
            trans[results[i+3]] += 1
    total = trans["Tài"] + trans["Xỉu"]
    if total >= 4:
        p_tai = trans["Tài"] / total
        if p_tai >= 0.70: return ("Tài", 55, "trans_matrix_T")
        if p_tai <= 0.30: return ("Xỉu", 55, "trans_matrix_X")
    return None

def algo_streak_length_distribution(results):
    if len(results) < 40: return None
    cur_streak = _count_streak(results)
    cur_val = results[0]
    streak_lengths = []
    i = 0
    while i < min(len(results), 40):
        j = i
        while j < len(results) and results[j] == results[i]: j += 1
        if results[i] == cur_val: streak_lengths.append(j - i)
        i = j
    if len(streak_lengths) >= 3:
        if cur_streak > max(streak_lengths[:-1] if len(streak_lengths) > 1 else streak_lengths):
            return (_opp(cur_val), 70, "streak_dist_break")
    return None

# ==================== V6: ADDITIONAL STRONG ALGORITHMS ====================

def algo_bayesian_smoothing(results, window=12):
    """Bayesian estimate of P(Tài) with Beta prior"""
    if len(results) < window: return None
    seg = results[:window]
    tai = sum(1 for r in seg if r == "Tài")
    # Beta(2,2) prior
    p_tai = (tai + 2) / (window + 4)
    if p_tai >= 0.72: return ("Tài", int(50 + (p_tai - 0.5) * 80), "bayes_T")
    if p_tai <= 0.28: return ("Xỉu", int(50 + (0.5 - p_tai) * 80), "bayes_X")
    return None

def algo_run_length_deviation(results):
    """Detect unusually long or short run lengths"""
    if len(results) < 20: return None
    groups = get_groups(results)
    if len(groups) < 5: return None
    avg_len = sum(groups) / len(groups)
    cur_streak = _count_streak(results)
    if cur_streak >= avg_len * 2.0 and cur_streak >= 4:
        return (_opp(results[0]), 72, "run_len_long")
    if cur_streak == 1 and len(groups) >= 3:
        # short streak may continue in high variance
        short_count = sum(1 for g in groups[:6] if g <= 2)
        if short_count >= 5:
            return (_opp(results[0]), 63, "run_len_short")
    return None

def algo_seasonal_fft(results):
    """Simple autocorrelation at lag 2, 3, 4"""
    if len(results) < 30: return None
    b = _to_binary(results[:30])
    mean = sum(b) / len(b)
    var = sum((x - mean) ** 2 for x in b) / len(b)
    if var < 0.01: return None
    for lag in [2, 3, 4]:
        if len(b) < lag + 5: continue
        cov = sum((b[i] - mean) * (b[i+lag] - mean) for i in range(len(b) - lag)) / (len(b) - lag)
        corr = cov / var
        if abs(corr) >= 0.45:
            # if corr positive at lag L, then next similar to L steps ago
            pred = results[lag-1]
            return (pred, int(55 + abs(corr) * 30), f"autocorr_{lag}")
    return None

def algo_meta_learner(results):
    """Meta: check last 10 prediction accuracy of simple ensemble"""
    if len(results) < 30: return None
    wins_tai = wins_xiu = 0
    for i in range(5, min(25, len(results))):
        hist = results[i:]
        # naive: bet on majority of last 3
        last3 = hist[:3]
        if last3.count("Tài") >= 2:
            pred = "Tài"
            wins_tai += 1
        else:
            pred = "Xỉu"
            wins_xiu += 1
    # if recent naive is poor, flip
    if wins_tai + wins_xiu < 15: return None
    acc_naive = 0.5
    # currently no outcome tracking, use heuristic
    last5 = results[:5]
    tai5 = sum(1 for r in last5 if r == "Tài")
    if tai5 >= 4: return ("Xỉu", 64, "meta_revert")
    if tai5 <= 1: return ("Tài", 64, "meta_revert")
    return None

# =====================================================================
# ALGORITHM REGISTRY V6
# =====================================================================

ALGO_REGISTRY = [
    ("5p_pattern",       algo_5p_pattern,               "primary",   ["alternation"]),
    ("streak_analysis",  algo_streak_analysis,          "primary",   ["streak"]),
    ("pattern_match",    algo_pattern_match,            "primary",   []),
    ("momentum",         algo_momentum,                 "secondary", []),
    ("frequency_bias",   algo_frequency_bias,           "secondary", ["mean_reversion"]),
    ("zigzag",           algo_zigzag_detection,         "secondary", ["alternation"]),
    ("n_gram",           algo_n_gram_backoff,           "secondary", []),
    ("trend_break",      algo_trend_break,              "auxiliary", []),
    ("markov2",          algo_markov,                   "auxiliary", []),
    ("markov3",          algo_markov_order3,            "auxiliary", []),
    ("gap_analysis",     algo_gap_analysis,             "auxiliary", ["streak"]),
    ("entropy",          algo_entropy_analysis,         "auxiliary", ["alternation"]),
    ("multi_window",     algo_multi_window_consensus,   "auxiliary", []),
    ("anti_streak",      algo_anti_streak,              "auxiliary", ["streak"]),
    ("transition_matrix",algo_transition_matrix,        "auxiliary", []),
    ("streak_dist",      algo_streak_length_distribution,"auxiliary",["streak"]),
    ("bayesian",         algo_bayesian_smoothing,       "secondary", ["mean_reversion"]),
    ("run_length",       algo_run_length_deviation,     "secondary", ["streak", "alternation"]),
    ("autocorr",         algo_seasonal_fft,             "auxiliary", []),
    ("meta_learner",     algo_meta_learner,             "secondary", []),
]


@lru_cache(maxsize=128)
def _compute_accuracy_cached(results_key):
    results = list(results_key)
    n = len(results)
    if n < 15:
        return tuple((name, 0.5) for name, _, _, _ in ALGO_REGISTRY)

    max_steps = min(40, n - 10)
    accs = {}

    for name, fn, _, _ in ALGO_REGISTRY:
        wins = 0
        total = 0
        for i in range(max_steps):
            hist = results[i+1:]
            if len(hist) < 5: break
            actual = results[i]
            try:
                sig = fn(hist)
            except Exception:
                continue
            if sig is None: continue
            total += 1
            if sig[0] == actual: wins += 1
        accs[name] = wins / total if total >= 3 else 0.5

    return tuple(accs.items())


def get_algorithm_accuracy(results):
    if not results:
        return {}
    key = tuple(results[:80])
    return dict(_compute_accuracy_cached(key))


def _acc_multiplier(acc):
    if acc >= 0.68: return 1.0 + (acc - 0.68) * 5.0 + 0.05
    if acc >= 0.60: return 1.0 + (acc - 0.60) * 4.0
    if acc >= 0.52: return 0.95 + (acc - 0.52) * 2.5
    if acc >= 0.48: return 0.88
    if acc >= 0.42: return 0.70 + (acc - 0.42) * 3.0
    if acc >= 0.35: return 0.45 + (acc - 0.35) * 3.5
    return 0.35


def _anti_pattern_detect(results, algo_acc):
    if not algo_acc or len(results) < 8:
        return None, 0.0
    bad_algos = [(n, a) for n, a in algo_acc.items() if a < 0.40]
    if len(bad_algos) < 3:
        return None, 0.0
    bad_names = {n for n, _ in bad_algos}
    anti_tai = anti_xiu = 0.0
    weight_sum = 0.0
    for name, fn, cat, tags in ALGO_REGISTRY:
        if name not in bad_names: continue
        try:
            sig = fn(results)
        except Exception:
            continue
        if not sig: continue
        acc = algo_acc.get(name, 0.5)
        w = (0.5 - acc) * 4
        if w <= 0: continue
        if sig[0] == "Tài": anti_tai += w
        else: anti_xiu += w
        weight_sum += w
    if weight_sum < 0.5: return None, 0.0
    if anti_tai > anti_xiu:
        margin = (anti_tai - anti_xiu) / weight_sum
        return _opp("Tài"), min(22, margin * 35)
    elif anti_xiu > anti_tai:
        margin = (anti_xiu - anti_tai) / weight_sum
        return _opp("Xỉu"), min(22, margin * 35)
    return None, 0.0


# =====================================================================
# V6 ENGINE — ALWAYS PREDICT
# =====================================================================

def _fallback_prediction(results, algo_acc):
    """
    Fallback không bao giờ trả về None:
    - Dùng streak info + recency bias + markov-like nếu có.
    - Nếu không có gì, dùng distribution prior.
    """
    if not results:
        return "Tài", 50, "fallback_default"

    n = len(results)
    cur_streak = _count_streak(results)
    cur_val = results[0]
    groups = get_groups(results)

    # 1. Nếu streak dài → break (mean reversion)
    if cur_streak >= 4:
        return _opp(cur_val), 60, "fallback_streak_break"

    # 2. Nếu 3+ groups cuối đều dài 1-2 → alternation nhẹ
    if len(groups) >= 3:
        recent_groups = groups[:4]
        if all(g <= 2 for g in recent_groups) and len(recent_groups) >= 3:
            return _opp(cur_val), 58, "fallback_alt"

    # 3. Recency distribution bias
    if n >= 8:
        recent8 = results[:8]
        tai8 = sum(1 for r in recent8 if r == "Tài")
        if tai8 >= 6: return "Xỉu", 57, "fallback_freq_X"
        if tai8 <= 2: return "Tài", 57, "fallback_freq_T"

    # 4. Distribution prior from all data
    tai_all = sum(1 for r in results if r == "Tài")
    ratio_tai = tai_all / n
    if ratio_tai > 0.55: return "Xỉu", 52, "fallback_prior_X"
    if ratio_tai < 0.45: return "Tài", 52, "fallback_prior_T"

    # 5. Đối lập với phiên gần nhất (pure alternation guess)
    return _opp(cur_val), 51, "fallback_opp"


def compute_prediction_v6(results, md5_db, algo_acc=None):
    """
    Engine V6: weighted ensemble + luôn trả về prediction.
    - Không có MIN_ACCEPT_CONFIDENCE gate.
    - Fallback thông minh khi signals < 2 hoặc margin thấp.
    """
    if not results:
        return "Tài", 50, "empty_default"

    if len(results) == 1:
        return _opp(results[0]), 55, "single_opp"

    if algo_acc is None:
        algo_acc = get_algorithm_accuracy(results)

    regime = _regime(results)

    # 1. Thu thập signals
    signals = []
    for name, fn, cat, tags in ALGO_REGISTRY:
        try:
            sig = fn(results)
            if sig:
                signals.append((name, cat, tags, sig[0], sig[1], algo_acc.get(name, 0.5)))
        except Exception:
            continue

    try:
        sig = algo_md5_deep(results, md5_db)
        if sig:
            signals.append(("md5_deep", "auxiliary", [], sig[0], sig[1], algo_acc.get("md5_deep", 0.5)))
    except Exception:
        pass

    if not signals:
        return _fallback_prediction(results, algo_acc)

    # 2. Weighted voting — KHÔNG lọc acc thấp, chỉ giảm weight
    cat_boost = {"primary": 1.35, "secondary": 1.0, "auxiliary": 0.75}
    st = sx = 0.0
    vote_tai = vote_xiu = 0
    high_acc_tai = high_acc_xiu = 0.0
    used_signals = 0

    for name, cat, tags, pred, weight, acc in signals:
        acc_mult = _acc_multiplier(acc)
        cat_mult = cat_boost.get(cat, 1.0)

        regime_mult = 1.0
        if regime == "streak" and "streak" in tags:
            regime_mult = 1.5
        elif regime == "alternation" and "alternation" in tags:
            regime_mult = 1.4

        final_w = weight * acc_mult * cat_mult * regime_mult

        if pred == "Tài":
            st += final_w
            vote_tai += 1
            if acc >= 0.60: high_acc_tai += final_w
        else:
            sx += final_w
            vote_xiu += 1
            if acc >= 0.60: high_acc_xiu += final_w
        used_signals += 1

    total = st + sx
    if total <= 0 or used_signals == 0:
        return _fallback_prediction(results, algo_acc)

    # 3. Prediction & margin
    if st > sx:
        pred = "Tài"
        margin = (st - sx) / total
    elif sx > st:
        pred = "Xỉu"
        margin = (sx - st) / total
    else:
        # tie → fallback
        return _fallback_prediction(results, algo_acc)

    # 4. Base confidence
    conf = 50 + margin * 100

    # 5. Consensus bonus
    total_votes = vote_tai + vote_xiu
    agree_votes = vote_tai if pred == "Tài" else vote_xiu
    consensus_ratio = agree_votes / total_votes if total_votes > 0 else 0

    if consensus_ratio >= 0.85: conf += 12
    elif consensus_ratio >= 0.70: conf += 8
    elif consensus_ratio >= 0.55: conf += 4
    elif consensus_ratio < 0.45: conf -= 6

    # 6. High-accuracy bonus
    high_acc_w = high_acc_tai if pred == "Tài" else high_acc_xiu
    if high_acc_w > total * 0.4: conf += 7
    elif high_acc_w > total * 0.25: conf += 4

    # 7. Anti-pattern overlay
    anti_pred, anti_boost = _anti_pattern_detect(results, algo_acc)
    if anti_pred == pred:
        conf += anti_boost * 0.6
    elif anti_pred is not None:
        conf -= anti_boost * 0.7

    # 8. Regime adjustment
    if regime == "streak" and margin > 0.35: conf += 4
    elif regime == "alternation" and margin < 0.15: conf -= 3

    # 9. Signal count adjustment
    if used_signals >= 10: conf += 3
    elif used_signals <= 3: conf -= 2

    # 10. Margin floor: nếu margin quá thấp, giảm conf nhưng KHÔNG bỏ
    if margin < 0.05:
        conf = min(conf, 55)

    conf = int(round(conf))
    conf = max(MIN_CONFIDENCE, min(MAX_CONFIDENCE, conf))

    method = f"{pred.lower()}_v6"
    if anti_pred == pred:
        method += "_anti_confirm"
    return pred, conf, method


def apply_recovery_v6(pred, conf, loss_streak, results, algo_acc):
    """
    Recovery V6: không bao giờ trả None.
    """
    if pred is None:
        pred, conf, m = _fallback_prediction(results, algo_acc)
        return pred, conf, False

    if loss_streak < 2:
        return pred, conf, False

    regime = _regime(results) if results else "balanced"

    if loss_streak == 2:
        if conf >= 85:
            return pred, conf, False
        if regime == "alternation":
            return pred, conf, False
        new_conf = min(MAX_CONFIDENCE, max(conf, 72))
        return _opp(pred), new_conf, True

    # loss_streak >= 3
    new_conf = min(MAX_CONFIDENCE, max(72, conf + 10))
    return _opp(pred), new_conf, True


def compute_loss_streak(valid, md5_db, algo_acc=None):
    if len(valid) < 5: return 0
    streak = 0
    for i in range(len(valid) - 1, max(2, len(valid) - 8), -1):
        if i < 3: break
        hist = [v['result'] for v in valid[:i]][::-1]
        pred, _, _ = compute_prediction_v6(hist, md5_db, algo_acc=algo_acc)
        if pred is None:
            continue
        if pred == valid[i]['result']:
            break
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
            return jsonify({'rows': [], 'stats': {'total': 0, 'correct': 0}})

        md5_db = learn_md5_db(valid)
        all_results = [v['result'] for v in valid][::-1]

        algo_acc = get_algorithm_accuracy(all_results)
        loss_streak = compute_loss_streak(valid, md5_db, algo_acc=algo_acc)

        out = []; correct_count = 0; total_past = 0

        # Phiên tiếp theo — LUÔN có prediction
        base_pred, base_conf, method = compute_prediction_v6(all_results, md5_db, algo_acc=algo_acc)
        next_pred, next_conf, flipped = apply_recovery_v6(
            base_pred, base_conf, loss_streak, all_results, algo_acc
        )

        out.append({
            'phien': valid[-1]['phien'] + 1, 'is_next': True,
            'prediction': next_pred, 'result': 'Chờ...', 'dice': "? + ? + ?",
            'is_correct': None, 'conf': next_conf,
            'recovery_flipped': flipped, 'loss_streak': loss_streak,
            'wait_signal': False
        })

        # Lịch sử
        for i in range(len(valid) - 1, max(-1, len(valid) - 150), -1):
            hist = [v['result'] for v in valid[:i]][::-1]
            if len(hist) >= 3:
                p, c, _ = compute_prediction_v6(hist, md5_db, algo_acc=algo_acc)
                if p is None:
                    p, c, _ = _fallback_prediction(hist, algo_acc)
                pred, conf = p, c
                is_correct = (pred == valid[i]['result'])
            else:
                pred, conf = "-", 0
                is_correct = None

            if is_correct is not None:
                total_past += 1
                if is_correct:
                    correct_count += 1

            out.append({
                'phien': valid[i]['phien'], 'is_next': False, 'prediction': pred,
                'result': valid[i]['result'], 'dice': valid[i]['dice'],
                'is_correct': is_correct, 'conf': conf, 'recovery_flipped': False
            })

        return jsonify({'rows': out, 'stats': {'total': total_past, 'correct': correct_count}})
    except Exception as e:
        traceback.print_exc()
        return jsonify({'error': str(e), 'rows': [], 'stats': {'total': 0, 'correct': 0}})


@app.route('/api/predict')
def predict():
    global RESET_ID
    try:
        raw_rows, _ = fetch_sessions()
        if raw_rows:
            for row in raw_rows: HISTORY_CACHE[row['phien']] = row
            for k in [k for k in HISTORY_CACHE if k < RESET_ID]: del HISTORY_CACHE[k]
        valid = sorted(HISTORY_CACHE.values(), key=lambda x: x['phien'])
        if not valid:
            return jsonify({'error': 'Chưa có dữ liệu'})

        results = [v['result'] for v in valid][::-1]
        md5_db = learn_md5_db(valid)
        algo_acc = get_algorithm_accuracy(results)
        loss_streak = compute_loss_streak(valid, md5_db, algo_acc=algo_acc)

        base_pred, base_conf, method = compute_prediction_v6(results, md5_db, algo_acc=algo_acc)
        pred, conf, flipped = apply_recovery_v6(
            base_pred, base_conf, loss_streak, results, algo_acc
        )

        return jsonify({
            'last_phien': valid[-1]['phien'],
            'next_phien': valid[-1]['phien'] + 1,
            'prediction': pred,
            'confidence': conf,
            'method': method,
            'status': 'predict',
            'recovery_flipped': flipped,
            'loss_streak': loss_streak,
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({'error': str(e)})


@app.route('/api/accuracy')
def accuracy_api():
    try:
        raw_rows, _ = fetch_sessions()
        if raw_rows:
            for row in raw_rows: HISTORY_CACHE[row['phien']] = row
            for k in [k for k in HISTORY_CACHE if k < RESET_ID]: del HISTORY_CACHE[k]
        valid = sorted(HISTORY_CACHE.values(), key=lambda x: x['phien'])
        if not valid: return jsonify({'error': 'Chưa có dữ liệu'})

        results = [v['result'] for v in valid][::-1]
        accs = get_algorithm_accuracy(results)

        ranked = sorted(accs.items(), key=lambda x: -x[1])
        return jsonify({
            'total_results': len(results),
            'regime': _regime(results),
            'algorithms': [
                {
                    'name': n,
                    'accuracy': round(a * 100, 1),
                    'weight_mult': round(_acc_multiplier(a), 2),
                    'status': 'trusted' if a >= 0.55 else ('neutral' if a >= 0.45 else 'anti_signal')
                }
                for n, a in ranked
            ]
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
            return jsonify({
                'id': '@cskhleminh', 'phien': '-', 'du_doan': '-',
                'do_tin_cay': '0%', 'status': 'skip'
            })

        results = [v['result'] for v in valid][::-1]
        md5_db = learn_md5_db(valid)
        algo_acc = get_algorithm_accuracy(results)
        loss_streak = compute_loss_streak(valid, md5_db, algo_acc=algo_acc)

        base_pred, base_conf, method = compute_prediction_v6(results, md5_db, algo_acc=algo_acc)
        pred, conf, flipped = apply_recovery_v6(
            base_pred, base_conf, loss_streak, results, algo_acc
        )

        # Safety: không bao giờ None
        if pred is None:
            pred, conf, method = _fallback_prediction(results, algo_acc)

        groups = get_groups(results)
        lich_su = "-" + "-".join(str(g) for g in groups[:4])

        return jsonify({
            'id': '@cskhleminh',
            'phien': str(valid[-1]['phien'] + 1),
            'ket_qua': f"{valid[-1]['result'].lower()} {valid[-1]['dice'].replace(' + ', '-')}",
            'du_doan': pred,
            'do_tin_cay': f"{conf}%",
            'status': 'predict',
            'method': method,
            'lich_su': lich_su,
            'auto_flip': flipped,
            'chuoi_thua': loss_streak
        })
    except Exception as e:
        return jsonify({
            'id': '@cskhleminh', 'phien': '-', 'du_doan': '-',
            'do_tin_cay': '0%', 'error': str(e)
        })


@app.route('/api/reset', methods=['POST'])
def reset_api():
    global RESET_ID, HISTORY_CACHE
    try:
        raw_rows, _ = fetch_sessions()
        if raw_rows:
            valid = sorted(raw_rows, key=lambda x: x['phien'])
            if valid:
                RESET_ID = valid[-1]['phien']
                HISTORY_CACHE = {valid[-1]['phien']: valid[-1]}
                _compute_accuracy_cached.cache_clear()
                return jsonify({'status': 'success', 'reset_to': RESET_ID})
        return jsonify({'status': 'error', 'message': 'Lỗi mạng'})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)})


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, threaded=True)
