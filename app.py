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
RESET_ID = 0

# =====================================================================
# HTML TEMPLATE — Giao diện tối giản, sạch, không màu mè
# =====================================================================
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>LE MINH MD5 V7</title>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<script src="https://cdn.jsdelivr.net/npm/sweetalert2@11"></script>
<style>
    :root {
        --bg: #0b1220;
        --panel: #131c2e;
        --panel-2: #182238;
        --line: #243049;
        --txt: #e6edf7;
        --muted: #7d8aa3;
        --tai: #4ea8ff;
        --xiu: #ff6b9d;
        --win: #35d07f;
        --lose: #ff5c5c;
        --wait: #f0b429;
        --flip: #ff9640;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; font-family: 'Inter', sans-serif; }
    body {
        background: var(--bg);
        color: var(--txt);
        min-height: 100vh;
        padding-bottom: 40px;
        -webkit-font-smoothing: antialiased;
    }
    /* Header */
    .header {
        background: var(--panel);
        border-bottom: 1px solid var(--line);
        padding: 14px 20px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        position: sticky;
        top: 0;
        z-index: 100;
    }
    .brand {
        display: flex;
        align-items: center;
        gap: 10px;
        font-weight: 800;
        font-size: 18px;
        letter-spacing: 0.3px;
    }
    .brand .dot {
        width: 9px; height: 9px; border-radius: 50%;
        background: var(--win);
        box-shadow: 0 0 10px var(--win);
        animation: pulse 1.6s infinite;
    }
    .brand .tag {
        font-size: 10px;
        font-weight: 700;
        color: var(--muted);
        background: var(--panel-2);
        padding: 3px 8px;
        border-radius: 6px;
        border: 1px solid var(--line);
        letter-spacing: 0.6px;
    }
    .actions { display: flex; gap: 8px; align-items: center; }
    .clock { font-size: 12px; color: var(--muted); font-weight: 600; margin-right: 4px; }
    .btn {
        background: var(--panel-2);
        border: 1px solid var(--line);
        color: var(--txt);
        height: 34px;
        padding: 0 12px;
        border-radius: 8px;
        font-size: 12px;
        font-weight: 600;
        cursor: pointer;
        transition: 0.15s;
        display: inline-flex;
        align-items: center;
        gap: 6px;
    }
    .btn:hover { background: #1f2b45; border-color: #324263; }
    .btn-ghost { color: var(--muted); }
    .btn-danger { color: var(--lose); border-color: rgba(255,92,92,0.35); }
    .btn-danger:hover { background: rgba(255,92,92,0.1); }
    /* Stats */
    .stats {
        max-width: 860px;
        margin: 20px auto 14px;
        padding: 0 16px;
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        gap: 10px;
    }
    .stat {
        background: var(--panel);
        border: 1px solid var(--line);
        border-radius: 12px;
        padding: 14px 10px;
        text-align: center;
    }
    .stat .lbl {
        font-size: 10px;
        color: var(--muted);
        text-transform: uppercase;
        font-weight: 700;
        letter-spacing: 0.6px;
        margin-bottom: 6px;
    }
    .stat .val { font-size: 20px; font-weight: 800; }
    .val.win { color: var(--win); }
    .val.lose { color: var(--lose); }
    .val.rate { color: var(--tai); }
    /* Table */
    .wrap { max-width: 860px; margin: 0 auto; padding: 0 16px; }
    .card {
        background: var(--panel);
        border: 1px solid var(--line);
        border-radius: 14px;
        overflow: hidden;
    }
    .table-scroll { max-height: 68vh; overflow-y: auto; }
    table { width: 100%; border-collapse: separate; border-spacing: 0; }
    thead th {
        background: #0f1729;
        color: var(--muted);
        font-size: 10px;
        font-weight: 700;
        letter-spacing: 0.7px;
        text-transform: uppercase;
        padding: 12px 8px;
        text-align: center;
        border-bottom: 1px solid var(--line);
        position: sticky;
        top: 0;
        z-index: 5;
    }
    tbody td {
        padding: 12px 8px;
        text-align: center;
        border-bottom: 1px solid var(--line);
        font-size: 13px;
        font-weight: 600;
    }
    tbody tr:last-child td { border-bottom: none; }
    tbody tr:hover { background: rgba(255,255,255,0.015); }
    tr.next { background: rgba(78,168,255,0.06); }
    tr.next td:first-child { box-shadow: inset 3px 0 0 var(--tai); }
    tr.next.flip { background: rgba(255,150,64,0.07); }
    tr.next.flip td:first-child { box-shadow: inset 3px 0 0 var(--flip); }

    .pill {
        display: inline-block;
        padding: 5px 12px;
        border-radius: 14px;
        font-size: 11px;
        font-weight: 700;
        min-width: 56px;
        letter-spacing: 0.3px;
    }
    .p-tai { color: var(--tai); background: rgba(78,168,255,0.12); border: 1px solid rgba(78,168,255,0.25); }
    .p-xiu { color: var(--xiu); background: rgba(255,107,157,0.12); border: 1px solid rgba(255,107,157,0.25); }
    .p-none { color: var(--muted); background: rgba(255,255,255,0.04); border: 1px solid var(--line); }

    .meta { display: flex; flex-direction: column; align-items: center; gap: 3px; }
    .conf {
        font-size: 10px;
        color: var(--muted);
        font-weight: 700;
        background: var(--panel-2);
        padding: 2px 7px;
        border-radius: 8px;
    }
    .conf.high { color: var(--win); background: rgba(53,208,127,0.1); }
    .conf.mid { color: var(--wait); background: rgba(240,180,41,0.1); }
    .flip-tag {
        font-size: 9px;
        font-weight: 800;
        color: var(--flip);
        background: rgba(255,150,64,0.12);
        border: 1px solid rgba(255,150,64,0.35);
        padding: 1px 6px;
        border-radius: 6px;
        letter-spacing: 0.4px;
        margin-top: 2px;
        animation: pulse 1.6s infinite;
    }

    .status {
        font-size: 11px;
        font-weight: 700;
        padding: 5px 10px;
        border-radius: 12px;
        display: inline-flex;
        align-items: center;
        gap: 4px;
    }
    .s-win { color: var(--win); background: rgba(53,208,127,0.1); }
    .s-lose { color: var(--lose); background: rgba(255,92,92,0.1); }
    .s-wait { color: var(--wait); background: rgba(240,180,41,0.1); animation: pulse 1.6s infinite; }
    .s-flip { color: var(--flip); background: rgba(255,150,64,0.1); animation: pulse 1.6s infinite; }
    .s-none { color: var(--muted); }

    .dice { font-size: 10px; color: var(--muted); font-weight: 500; margin-top: 3px; }
    .empty { text-align: center; padding: 36px; color: var(--muted); font-size: 13px; }
    .loading { text-align: center; padding: 36px; color: var(--tai); font-size: 13px; font-weight: 600; }

    @keyframes pulse { 0%,100% { opacity: 1; } 50% { opacity: 0.45; } }

    @media (max-width: 520px) {
        thead th, tbody td { padding: 10px 5px; font-size: 12px; }
        .pill { padding: 4px 8px; font-size: 10px; min-width: 46px; }
        .stats { grid-template-columns: repeat(2, 1fr); }
        .stat .val { font-size: 17px; }
        .clock { display: none; }
        .brand { font-size: 16px; }
        .status { font-size: 10px; padding: 4px 7px; }
    }
</style>
</head>
<body>

<div class="header">
    <div class="brand">
        <span class="dot"></span>
        LE MINH <span class="tag">V7 · 5P</span>
    </div>
    <div class="actions">
        <span class="clock" id="clock">--:--:--</span>
        <button class="btn" onclick="fetchData()" title="Làm mới">↻</button>
        <button class="btn btn-danger" onclick="confirmReset()">Reset</button>
    </div>
</div>

<div class="stats">
    <div class="stat"><div class="lbl">Tổng</div><div class="val" id="st-total">0</div></div>
    <div class="stat"><div class="lbl">Thắng</div><div class="val win" id="st-win">0</div></div>
    <div class="stat"><div class="lbl">Thua</div><div class="val lose" id="st-lose">0</div></div>
    <div class="stat"><div class="lbl">Tỷ lệ</div><div class="val rate" id="st-rate">0%</div></div>
</div>

<div class="wrap">
    <div class="card">
        <div class="table-scroll">
            <table>
                <thead>
                    <tr>
                        <th>Phiên</th>
                        <th>Dự đoán</th>
                        <th>Kết quả</th>
                        <th>Trạng thái</th>
                    </tr>
                </thead>
                <tbody id="tbody">
                    <tr><td colspan="4" class="loading">Đang kết nối...</td></tr>
                </tbody>
            </table>
        </div>
    </div>
</div>

<script>
let busy = false;

function animate(el, target, suffix='') {
    const cur = parseInt(el.innerText.replace(/[^0-9]/g, '')) || 0;
    if (cur === target) { el.innerText = target + suffix; return; }
    const t0 = performance.now();
    function step(t) {
        const p = Math.min((t - t0) / 450, 1);
        const e = 1 - Math.pow(1 - p, 3);
        el.innerText = Math.round(cur + (target - cur) * e) + suffix;
        if (p < 1) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
}

async function fetchData() {
    if (busy) return;
    try {
        const r = await fetch('/api/history', { cache: 'no-store' });
        const data = await r.json();
        document.getElementById('clock').innerText = new Date().toLocaleTimeString('vi-VN');
        render(data.rows || [], data.stats || {});
    } catch (e) { console.error(e); }
}

function render(rows, stats) {
    const tbody = document.getElementById('tbody');
    const total = stats.total || 0;
    const correct = stats.correct || 0;
    const wrong = total - correct;
    animate(document.getElementById('st-total'), total);
    animate(document.getElementById('st-win'), correct);
    animate(document.getElementById('st-lose'), wrong);
    animate(document.getElementById('st-rate'), total > 0 ? Math.round(correct / total * 100) : 0, '%');

    if (!rows.length) {
        tbody.innerHTML = '<tr><td colspan="4" class="empty">Chưa có dữ liệu. Đợi phiên mới...</td></tr>';
        return;
    }

    let html = '';
    for (const row of rows) {
        let trCls = '';
        if (row.is_next) trCls = row.recovery_flipped ? 'class="next flip"' : 'class="next"';

        let predPill = '<span class="pill p-none">—</span>';
        if (row.prediction === 'Tài') predPill = '<span class="pill p-tai">TÀI</span>';
        else if (row.prediction === 'Xỉu') predPill = '<span class="pill p-xiu">XỈU</span>';

        let confHtml = '';
        if (row.conf && row.conf > 0) {
            const cls = row.conf >= 78 ? 'conf high' : (row.conf >= 68 ? 'conf mid' : 'conf');
            confHtml = `<span class="${cls}">${row.conf}%</span>`;
        }
        let flipHtml = row.recovery_flipped ? `<span class="flip-tag">⚡ FLIP</span>` : '';
        const predCell = `<div class="meta">${predPill}${confHtml}${flipHtml}</div>`;

        let resPill = '<span class="pill p-none">—</span>';
        if (row.result === 'Tài') resPill = '<span class="pill p-tai">TÀI</span>';
        else if (row.result === 'Xỉu') resPill = '<span class="pill p-xiu">XỈU</span>';

        let diceHtml = '';
        if (row.dice && row.dice !== '? + ? + ?') {
            const parts = row.dice.split(' + ');
            const sum = parts.reduce((a, b) => a + (parseInt(b) || 0), 0);
            diceHtml = `<div class="dice">${row.dice} = ${sum}</div>`;
        }
        const resCell = `<div class="meta">${resPill}${diceHtml}</div>`;

        let stHtml;
        if (row.is_next) {
            stHtml = row.recovery_flipped
                ? '<span class="status s-flip">⚡ Đảo</span>'
                : '<span class="status s-wait">Chờ</span>';
        } else if (row.is_correct === true) {
            stHtml = '<span class="status s-win">✔ Thắng</span>';
        } else if (row.is_correct === false) {
            stHtml = '<span class="status s-lose">✖ Thua</span>';
        } else {
            stHtml = '<span class="status s-none">—</span>';
        }

        html += `<tr ${trCls}><td>#${row.phien}</td><td>${predCell}</td><td>${resCell}</td><td>${stHtml}</td></tr>`;
    }
    tbody.innerHTML = html;
}

async function confirmReset() {
    const res = await Swal.fire({
        title: 'Reset lịch sử?',
        text: 'Toàn bộ hiển thị sẽ xoá và bắt đầu lại.',
        icon: 'warning',
        background: '#131c2e', color: '#e6edf7',
        showCancelButton: true,
        confirmButtonColor: '#4ea8ff', cancelButtonColor: '#7d8aa3',
        confirmButtonText: 'Đồng ý', cancelButtonText: 'Huỷ'
    });
    if (!res.isConfirmed) return;
    busy = true;
    Swal.fire({ title: 'Đang reset...', background: '#131c2e', color: '#e6edf7',
        allowOutsideClick: false, didOpen: () => Swal.showLoading() });
    try {
        const r = await fetch('/api/reset', { method: 'POST', headers: {'Content-Type':'application/json'}, body: '{}' });
        const data = await r.json();
        if (data.status === 'success') {
            Swal.fire({ title: 'Xong!', icon: 'success', background: '#131c2e', color: '#e6edf7',
                confirmButtonColor: '#4ea8ff' });
            busy = false;
            fetchData();
        } else throw new Error(data.message || 'Lỗi');
    } catch (e) {
        Swal.fire({ title: 'Lỗi!', text: e.message, icon: 'error',
            background: '#131c2e', color: '#e6edf7' });
        busy = false;
    }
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
    cur = results[0]; c = 1
    for r in results[1:]:
        if r == cur: c += 1
        else:
            groups.append(c); cur = r; c = 1
    groups.append(c)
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
        h = hashlib.md5(f"leminh_v7|{tx}".encode()).hexdigest()
        db[h][valid[i]['result']] += 1
    return db

# =====================================================================
# V7 CORE — 5-PHIÊN ĐẢO NGHỊCH / THUẬN
# =====================================================================

def analyze_5p(results):
    """
    Phân tích 5 phiên gần nhất — trả về dict chi tiết:
    - sequence: 5 kết quả
    - alt_count: số lần đảo giữa 5 phiên (0..4)
    - streak: chuỗi liên tiếp ở đầu
    - pattern_type: perfect_alt | strong_alt | balanced | short_streak | streak | long_streak
    - tail_pattern: pattern 3 phiên cuối
    """
    if not results or len(results) < 5:
        return None

    last5 = results[:5]
    alt = sum(1 for i in range(4) if last5[i] != last5[i+1])
    streak = _count_streak(results)
    groups = get_groups(results[:5])

    # Phân loại pattern 5 phiên
    if alt == 4:
        ptype = "perfect_alt"      # T-X-T-X-T hoặc X-T-X-T-X
    elif alt == 3:
        ptype = "strong_alt"
    elif alt == 2:
        ptype = "balanced"
    elif alt == 1:
        ptype = "short_streak"
    else:  # alt == 0
        ptype = "streak_5"

    # Tail 3
    tail3 = last5[:3]
    tail_alt = sum(1 for i in range(2) if tail3[i] != tail3[i+1])
    if tail_alt == 2:
        tail_type = "alt_3"
    elif tail_alt == 1:
        tail_type = "mixed_3"
    else:
        tail_type = "same_3"

    return {
        "seq": last5,
        "alt": alt,
        "streak": streak,
        "groups": groups,
        "ptype": ptype,
        "tail_type": tail_type,
    }

def algo_5p_primary(results):
    """
    THUẬT TOÁN CHÍNH V7 — Dựa trên 5 phiên gần nhất.
    Xử lý đảo nghịch (alternation) và thuận (streak).
    """
    info = analyze_5p(results)
    if not info:
        return None

    seq = info["seq"]
    alt = info["alt"]
    ptype = info["ptype"]
    tail_type = info["tail_type"]
    streak = info["streak"]
    last = seq[0]

    # ===== PERFECT ALTERNATION: T-X-T-X-T → đoán X (đảo) =====
    if ptype == "perfect_alt":
        # Kiểm tra xem pattern có đang bị "vỡ" không
        # Nếu phiên trước cũng là perfect_alt và tiếp tục đảo → tin tưởng cao
        if len(results) >= 7:
            prev5 = results[1:6]
            prev_alt = sum(1 for i in range(4) if prev5[i] != prev5[i+1])
            if prev_alt == 4:
                # Chuỗi 6 phiên đảo liên tục → rất mạnh
                return _opp(last), 90, "5p_perfect_alt_6"
        return _opp(last), 85, "5p_perfect_alt"

    # ===== STRONG ALT: alt == 3 =====
    if ptype == "strong_alt":
        # Kiểm tra 3 phiên đầu giống nhau kiểu T-T-T-X-Y
        if seq[0] == seq[1] == seq[2]:
            # 3 same + 2 khác → có thể chuẩn bị quay lại
            return _opp(seq[2]), 78, "5p_3same_break"
        # Pattern 3 phiên cuối
        if tail_type == "alt_3":
            return _opp(last), 82, "5p_tail_alt3"
        return _opp(last), 80, "5p_strong_alt"

    # ===== BALANCED: alt == 2 =====
    if ptype == "balanced":
        # Nhìn 3 phiên gần nhất
        if tail_type == "alt_3":
            return _opp(last), 72, "5p_balanced_tail_alt"
        if tail_type == "same_3":
            # 3 phiên cuối giống nhau → có thể break hoặc tiếp
            if streak >= 3:
                return _opp(last), 70, "5p_balanced_streak_break"
            return last, 64, "5p_balanced_cont"
        # mixed
        if seq[0] == seq[1]:
            return _opp(last), 66, "5p_balanced_mix_dao"
        return _opp(last), 62, "5p_balanced_mix"

    # ===== SHORT STREAK: alt == 1 =====
    if ptype == "short_streak":
        if streak >= 4:
            return _opp(last), 78, "5p_short_streak4_break"
        if streak >= 3:
            return _opp(last), 70, "5p_short_streak3_break"
        # streak 2
        if len(results) >= 8:
            # Nếu lịch sử gần đây có nhiều streak dài → có thể tiếp
            recent_groups = get_groups(results[:10])
            if recent_groups and max(recent_groups) >= 4:
                return last, 60, "5p_short_streak_cont"
        return _opp(last), 62, "5p_short_streak_break"

    # ===== STREAK 5: alt == 0 → 5 phiên giống nhau =====
    if ptype == "streak_5":
        if streak >= 6:
            return _opp(last), 86, "5p_streak6_break"
        if streak >= 5:
            return _opp(last), 82, "5p_streak5_break"
        return _opp(last), 76, "5p_streak5"

    return None

def algo_5p_reversal(results):
    """
    Chuyên biệt: phát hiện đảo nghịch mạnh.
    Tập trung vào 5 phiên có pattern xen kẽ.
    """
    info = analyze_5p(results)
    if not info: return None
    if info["alt"] < 3: return None

    seq = info["seq"]
    # Kiểm tra 3 phiên đầu so với 2 phiên cuối
    # Nếu 3 đầu đảo, 2 cuối đảo → rất mạnh
    if info["tail_type"] == "alt_3":
        return _opp(seq[0]), 84, "5p_rev_tail"

    # Nếu 4 phiên đảo hoàn hảo
    if info["alt"] == 4:
        return _opp(seq[0]), 88, "5p_rev_perfect"

    return _opp(seq[0]), 74, "5p_rev_strong"

def algo_5p_forward(results):
    """
    Chuyên biệt: phát hiện thuận (streak) mạnh.
    """
    info = analyze_5p(results)
    if not info: return None
    if info["alt"] > 1: return None  # chỉ khi 5 phiên gần như thuần

    seq = info["seq"]
    streak = info["streak"]

    # 5 phiên thuần túy (alt==0)
    if info["alt"] == 0:
        if streak >= 5:
            # Vẫn nghiêng về break nhưng nếu lịch sử ủng hộ continuation
            groups = get_groups(results)
            if len(groups) >= 3 and groups[0] < max(groups):
                return seq[0], 62, "5p_fwd_continue"
            return _opp(seq[0]), 76, "5p_fwd_break5"
        return _opp(seq[0]), 68, "5p_fwd_break"

    # alt == 1
    if streak >= 3:
        return _opp(seq[0]), 68, "5p_fwd_break3"
    return seq[0], 60, "5p_fwd_bet"

def algo_5p_mirror(results):
    """
    So sánh nửa đầu và nửa sau của 5 phiên gần nhất.
    Nếu nửa sau đối xứng nửa đầu → dự đoán tiếp tục pattern.
    """
    if len(results) < 5: return None
    seq = results[:5]
    # [0,1,2,3,4] → so [0,1] với [3,4]
    if seq[0] == seq[4] and seq[1] == seq[3]:
        # đối xứng
        if seq[2] != seq[0]:
            # T-X-T-X-T → next X
            return seq[2], 70, "5p_mirror_cont"
        else:
            # T-X-X-X-T → next ?
            return _opp(seq[0]), 62, "5p_mirror_rev"
    return None

# =====================================================================
# CÁC ALGO PHỤ TRỢ (giữ + tinh chỉnh)
# =====================================================================

def algo_streak_break(results):
    if len(results) < 6: return None
    streak = _count_streak(results)
    v = results[0]
    if streak >= 7: return _opp(v), 84, "streak7"
    if streak >= 6: return _opp(v), 80, "streak6"
    if streak >= 5: return _opp(v), 74, "streak5"
    if streak == 4:
        if len(results) >= 10:
            same = sum(1 for r in results[:10] if r == v)
            if same >= 8: return v, 64, "streak4_cont"
        return _opp(v), 70, "streak4"
    if streak == 3:
        if len(results) >= 10:
            same = sum(1 for r in results[:10] if r == v)
            if same >= 8: return v, 62, "streak3_cont"
        return _opp(v), 60, "streak3"
    return None

def algo_zigzag(results):
    if len(results) < 6: return None
    g = get_groups(results)
    if len(g) < 3: return None
    if g[0] == 2 and g[1] == 2 and g[2] == 2:
        return _opp(results[0]), 76, "zigzag_222"
    if g[0] == 3 and g[1] == 3 and g[2] == 3:
        return _opp(results[0]), 72, "zigzag_333"
    return None

def algo_pattern_match(results):
    if len(results) < 20: return None
    best = None
    for plen in [2, 3, 4, 5]:
        if len(results) < plen + 10: continue
        pattern = results[:plen]
        t = x = 0
        for i in range(plen, len(results) - plen + 1):
            if results[i:i+plen] == pattern:
                if results[i-1] == "Tài": t += 1
                else: x += 1
        total = t + x
        if total >= 3:
            if t / total >= 0.7:
                w = 14 + plen * 3
                if not best or w > best[1]: best = ("Tài", w, f"pm_{plen}T")
            elif x / total >= 0.7:
                w = 14 + plen * 3
                if not best or w > best[1]: best = ("Xỉu", w, f"pm_{plen}X")
    return best

def algo_markov2(results):
    if len(results) < 20: return None
    key = (results[1], results[0])
    c = {"Tài": 1, "Xỉu": 1}
    for i in range(min(len(results) - 2, 60)):
        if (results[i+2], results[i+1]) == key: c[results[i]] += 1
    total = c["Tài"] + c["Xỉu"]
    if total < 6: return None
    p = c["Tài"] / total
    if p >= 0.68: return "Tài", 20, "mk2"
    if p <= 0.32: return "Xỉu", 20, "mk2"
    return None

def algo_markov3(results):
    if len(results) < 30: return None
    key = (results[2], results[1], results[0])
    c = {"Tài": 1, "Xỉu": 1}
    for i in range(1, min(len(results) - 2, 81)):
        if (results[i+2], results[i+1], results[i]) == key: c[results[i-1]] += 1
    total = c["Tài"] + c["Xỉu"]
    if total < 5: return None
    p = c["Tài"] / total
    if p >= 0.70: return "Tài", 22, "mk3"
    if p <= 0.30: return "Xỉu", 22, "mk3"
    return None

def algo_ngram(results):
    if len(results) < 15: return None
    for n in [6, 5, 4, 3]:
        if len(results) < n + 8: continue
        pat = tuple(results[:n])
        c = Counter()
        for i in range(n, len(results)):
            if tuple(results[i:i+n]) == pat:
                if i > 0: c[results[i-1]] += 1
        total = c["Tài"] + c["Xỉu"]
        if total >= 3:
            p = c["Tài"] / total
            w = 12 + n * 4
            if p >= 0.70: return "Tài", w, f"ng{n}T"
            if p <= 0.30: return "Xỉu", w, f"ng{n}X"
    return None

def algo_bayes(results, window=12):
    if len(results) < window: return None
    seg = results[:window]
    tai = sum(1 for r in seg if r == "Tài")
    p = (tai + 2) / (window + 4)
    if p >= 0.70: return "Tài", int(50 + (p - 0.5) * 80), "bayes_T"
    if p <= 0.30: return "Xỉu", int(50 + (0.5 - p) * 80), "bayes_X"
    return None

def algo_run_length(results):
    if len(results) < 20: return None
    g = get_groups(results)
    if len(g) < 5: return None
    avg = sum(g) / len(g)
    cur = _count_streak(results)
    if cur >= avg * 2.0 and cur >= 4:
        return _opp(results[0]), 72, "runlen_long"
    return None

def algo_entropy(results, window=15):
    if len(results) < window: return None
    seg = results[:window]
    p = sum(1 for r in seg if r == "Tài") / window
    q = 1 - p
    ent = 0
    if p > 0: ent -= p * math.log2(p)
    if q > 0: ent -= q * math.log2(q)
    if ent <= 0.5:
        s = _count_streak(results)
        if s >= 3: return _opp(results[0]), 68, "ent_low"
    return None

def algo_md5_deep(results, md5_db):
    if len(results) < 13: return None
    tx = encode_tx(results, 13)
    h = hashlib.md5(f"leminh_v7|{tx}".encode()).hexdigest()
    if h in md5_db:
        c = md5_db[h]
        total = c["Tài"] + c["Xỉu"]
        if total >= 2:
            p = (c["Tài"] + 1) / (total + 2)
            if p >= 0.65: return "Tài", 24, "md5"
            if p <= 0.35: return "Xỉu", 24, "md5"
    return None

# =====================================================================
# ALGORITHM REGISTRY V7
# =====================================================================

ALGO_REGISTRY = [
    # Nhóm 5P — CORE
    ("5p_primary",   algo_5p_primary,    "core",    ["alternation", "streak"]),
    ("5p_reversal",  algo_5p_reversal,   "core",    ["alternation"]),
    ("5p_forward",   algo_5p_forward,    "core",    ["streak"]),
    ("5p_mirror",    algo_5p_mirror,     "core",    []),
    # Nhóm phụ trợ
    ("streak_break", algo_streak_break,  "primary", ["streak"]),
    ("zigzag",       algo_zigzag,        "primary", ["alternation"]),
    ("pattern",      algo_pattern_match, "primary", []),
    ("mk2",          algo_markov2,       "aux",     []),
    ("mk3",          algo_markov3,       "aux",     []),
    ("ngram",        algo_ngram,         "aux",     []),
    ("bayes",        algo_bayes,         "aux",     ["mean_reversion"]),
    ("runlen",       algo_run_length,    "aux",     ["streak"]),
    ("entropy",      algo_entropy,       "aux",     ["alternation"]),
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
        wins = total = 0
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
    if not results: return {}
    return dict(_compute_accuracy_cached(tuple(results[:80])))

def _acc_mult(acc):
    if acc >= 0.70: return 1.20 + (acc - 0.70) * 4
    if acc >= 0.62: return 1.05 + (acc - 0.62) * 3
    if acc >= 0.52: return 0.95 + (acc - 0.52) * 2
    if acc >= 0.45: return 0.82
    if acc >= 0.38: return 0.60
    return 0.40

def _fallback(results, algo_acc):
    if not results:
        return "Tài", 50, "fb_default"
    n = len(results)
    streak = _count_streak(results)
    last = results[0]
    g = get_groups(results)

    if streak >= 4:
        return _opp(last), 60, "fb_streak_break"
    if len(g) >= 3 and all(x <= 2 for x in g[:3]):
        return _opp(last), 58, "fb_alt"
    if n >= 8:
        t8 = sum(1 for r in results[:8] if r == "Tài")
        if t8 >= 6: return "Xỉu", 57, "fb_freq"
        if t8 <= 2: return "Tài", 57, "fb_freq"
    t_all = sum(1 for r in results if r == "Tài")
    p = t_all / n
    if p > 0.55: return "Xỉu", 52, "fb_prior"
    if p < 0.45: return "Tài", 52, "fb_prior"
    return _opp(last), 51, "fb_opp"

# =====================================================================
# V7 ENGINE
# =====================================================================

def compute_prediction_v7(results, md5_db, algo_acc=None):
    if not results:
        return "Tài", 50, "empty"
    if len(results) == 1:
        return _opp(results[0]), 55, "single"

    if algo_acc is None:
        algo_acc = get_algorithm_accuracy(results)

    regime = _regime(results)
    info5 = analyze_5p(results)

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
            signals.append(("md5", "aux", [], sig[0], sig[1], algo_acc.get("md5", 0.5)))
    except Exception:
        pass

    if not signals:
        return _fallback(results, algo_acc)

    # Category boost — 5p core mạnh nhất
    cat_boost = {"core": 1.8, "primary": 1.2, "aux": 0.75}

    st = sx = 0.0
    vote_t = vote_x = 0
    core_t = core_x = 0.0

    for name, cat, tags, pred, weight, acc in signals:
        acc_m = _acc_mult(acc)
        cat_m = cat_boost.get(cat, 1.0)
        reg_m = 1.0
        if regime == "streak" and "streak" in tags: reg_m = 1.5
        elif regime == "alternation" and "alternation" in tags: reg_m = 1.4

        fw = weight * acc_m * cat_m * reg_m

        if pred == "Tài":
            st += fw; vote_t += 1
            if cat == "core": core_t += fw
        else:
            sx += fw; vote_x += 1
            if cat == "core": core_x += fw

    total = st + sx
    if total <= 0:
        return _fallback(results, algo_acc)

    if st > sx:
        pred = "Tài"; margin = (st - sx) / total
    elif sx > st:
        pred = "Xỉu"; margin = (sx - st) / total
    else:
        return _fallback(results, algo_acc)

    conf = 50 + margin * 100

    # Consensus
    total_votes = vote_t + vote_x
    agree = vote_t if pred == "Tài" else vote_x
    ratio = agree / total_votes if total_votes else 0
    if ratio >= 0.85: conf += 12
    elif ratio >= 0.70: conf += 8
    elif ratio >= 0.55: conf += 4
    elif ratio < 0.45: conf -= 6

    # 5p info bonus
    if info5:
        core_w = core_t if pred == "Tài" else core_x
        if core_w > total * 0.35:
            conf += 6
            # Perfect/strong alt bonus
            if info5["ptype"] in ("perfect_alt", "streak_5"):
                conf += 4

    # Regime
    if regime == "streak" and margin > 0.35: conf += 4
    elif regime == "alternation" and margin < 0.15: conf -= 3

    if margin < 0.05: conf = min(conf, 55)

    conf = max(MIN_CONFIDENCE, min(MAX_CONFIDENCE, int(round(conf))))
    return pred, conf, f"{pred.lower()}_v7"

def apply_recovery_v7(pred, conf, loss_streak, results, algo_acc):
    if pred is None:
        pred, conf, _ = _fallback(results, algo_acc)
        return pred, conf, False
    if loss_streak < 2:
        return pred, conf, False
    regime = _regime(results) if results else "balanced"
    if loss_streak == 2:
        if conf >= 85 or regime == "alternation":
            return pred, conf, False
        return _opp(pred), min(MAX_CONFIDENCE, max(conf, 72)), True
    return _opp(pred), min(MAX_CONFIDENCE, max(72, conf + 10)), True

def compute_loss_streak(valid, md5_db, algo_acc=None):
    if len(valid) < 5: return 0
    streak = 0
    for i in range(len(valid) - 1, max(2, len(valid) - 8), -1):
        if i < 3: break
        hist = [v['result'] for v in valid[:i]][::-1]
        pred, _, _ = compute_prediction_v7(hist, md5_db, algo_acc=algo_acc)
        if pred is None: continue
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
                    d = item.get('dices', [0, 0, 0])
                    total = item.get('point', sum(d))
                    rows.append({
                        'phien': int(item['id']),
                        'result': res,
                        'dice': f"{d[0]} + {d[1]} + {d[2]}",
                        'total': total
                    })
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
        raw, _ = fetch_sessions()
        if raw:
            for row in raw: HISTORY_CACHE[row['phien']] = row
            for k in [k for k in HISTORY_CACHE if k < RESET_ID]:
                del HISTORY_CACHE[k]

        valid = sorted(HISTORY_CACHE.values(), key=lambda x: x['phien'])
        if not valid:
            return jsonify({'rows': [], 'stats': {'total': 0, 'correct': 0}})

        md5_db = learn_md5_db(valid)
        results = [v['result'] for v in valid][::-1]
        algo_acc = get_algorithm_accuracy(results)
        loss_streak = compute_loss_streak(valid, md5_db, algo_acc=algo_acc)

        out = []
        correct_count = total_past = 0

        bp, bc, _ = compute_prediction_v7(results, md5_db, algo_acc=algo_acc)
        np_, nc, flip = apply_recovery_v7(bp, bc, loss_streak, results, algo_acc)
        out.append({
            'phien': valid[-1]['phien'] + 1, 'is_next': True,
            'prediction': np_, 'result': 'Chờ...', 'dice': "? + ? + ?",
            'is_correct': None, 'conf': nc,
            'recovery_flipped': flip, 'loss_streak': loss_streak
        })

        for i in range(len(valid) - 1, max(-1, len(valid) - 150), -1):
            hist = [v['result'] for v in valid[:i]][::-1]
            if len(hist) >= 3:
                p, c, _ = compute_prediction_v7(hist, md5_db, algo_acc=algo_acc)
                if p is None:
                    p, c, _ = _fallback(hist, algo_acc)
                is_c = (p == valid[i]['result'])
            else:
                p, c, is_c = "-", 0, None

            if is_c is not None:
                total_past += 1
                if is_c: correct_count += 1

            out.append({
                'phien': valid[i]['phien'], 'is_next': False,
                'prediction': p, 'result': valid[i]['result'],
                'dice': valid[i]['dice'], 'is_correct': is_c,
                'conf': c, 'recovery_flipped': False
            })

        return jsonify({'rows': out, 'stats': {'total': total_past, 'correct': correct_count}})
    except Exception as e:
        traceback.print_exc()
        return jsonify({'error': str(e), 'rows': [], 'stats': {'total': 0, 'correct': 0}})

@app.route('/api/predict')
def predict():
    global RESET_ID
    try:
        raw, _ = fetch_sessions()
        if raw:
            for row in raw: HISTORY_CACHE[row['phien']] = row
            for k in [k for k in HISTORY_CACHE if k < RESET_ID]:
                del HISTORY_CACHE[k]
        valid = sorted(HISTORY_CACHE.values(), key=lambda x: x['phien'])
        if not valid: return jsonify({'error': 'Chưa có dữ liệu'})

        results = [v['result'] for v in valid][::-1]
        md5_db = learn_md5_db(valid)
        algo_acc = get_algorithm_accuracy(results)
        loss_streak = compute_loss_streak(valid, md5_db, algo_acc=algo_acc)

        bp, bc, method = compute_prediction_v7(results, md5_db, algo_acc=algo_acc)
        pred, conf, flip = apply_recovery_v7(bp, bc, loss_streak, results, algo_acc)

        info5 = analyze_5p(results)
        return jsonify({
            'last_phien': valid[-1]['phien'],
            'next_phien': valid[-1]['phien'] + 1,
            'prediction': pred,
            'confidence': conf,
            'method': method,
            'status': 'predict',
            'recovery_flipped': flip,
            'loss_streak': loss_streak,
            'pattern_5p': info5['ptype'] if info5 else None,
            'alt_5p': info5['alt'] if info5 else None,
            'streak_5p': info5['streak'] if info5 else None,
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({'error': str(e)})

@app.route('/api/accuracy')
def accuracy_api():
    try:
        raw, _ = fetch_sessions()
        if raw:
            for row in raw: HISTORY_CACHE[row['phien']] = row
            for k in [k for k in HISTORY_CACHE if k < RESET_ID]:
                del HISTORY_CACHE[k]
        valid = sorted(HISTORY_CACHE.values(), key=lambda x: x['phien'])
        if not valid: return jsonify({'error': 'Chưa có dữ liệu'})

        results = [v['result'] for v in valid][::-1]
        accs = get_algorithm_accuracy(results)
        info5 = analyze_5p(results)
        return jsonify({
            'total_results': len(results),
            'regime': _regime(results),
            'pattern_5p': info5['ptype'] if info5 else None,
            'algorithms': [
                {'name': n, 'accuracy': round(a * 100, 1),
                 'status': 'trusted' if a >= 0.55 else ('neutral' if a >= 0.45 else 'anti')}
                for n, a in sorted(accs.items(), key=lambda x: -x[1])
            ]
        })
    except Exception as e:
        return jsonify({'error': str(e)})

@app.route('/lc79')
@app.route('/lc79md5')
def lc79_api():
    global RESET_ID
    try:
        raw, _ = fetch_sessions()
        if raw:
            for row in raw: HISTORY_CACHE[row['phien']] = row
            for k in [k for k in HISTORY_CACHE if k < RESET_ID]:
                del HISTORY_CACHE[k]
        valid = sorted(HISTORY_CACHE.values(), key=lambda x: x['phien'])
        if not valid:
            return jsonify({'id': '@cskhleminh', 'phien': '-', 'du_doan': '-',
                            'do_tin_cay': '0%', 'status': 'skip'})

        results = [v['result'] for v in valid][::-1]
        md5_db = learn_md5_db(valid)
        algo_acc = get_algorithm_accuracy(results)
        loss_streak = compute_loss_streak(valid, md5_db, algo_acc=algo_acc)

        bp, bc, method = compute_prediction_v7(results, md5_db, algo_acc=algo_acc)
        pred, conf, flip = apply_recovery_v7(bp, bc, loss_streak, results, algo_acc)
        if pred is None:
            pred, conf, method = _fallback(results, algo_acc)

        info5 = analyze_5p(results)
        g = get_groups(results)
        lich_su = "-" + "-".join(str(x) for x in g[:4])

        return jsonify({
            'id': '@cskhleminh',
            'phien': str(valid[-1]['phien'] + 1),
            'ket_qua': f"{valid[-1]['result'].lower()} {valid[-1]['dice'].replace(' + ', '-')}",
            'du_doan': pred,
            'do_tin_cay': f"{conf}%",
            'status': 'predict',
            'method': method,
            'pattern_5p': info5['ptype'] if info5 else None,
            'alt_5p': info5['alt'] if info5 else None,
            'lich_su': lich_su,
            'auto_flip': flip,
            'chuoi_thua': loss_streak
        })
    except Exception as e:
        return jsonify({'id': '@cskhleminh', 'phien': '-', 'du_doan': '-',
                        'do_tin_cay': '0%', 'error': str(e)})

@app.route('/api/reset', methods=['POST'])
def reset_api():
    global RESET_ID, HISTORY_CACHE
    try:
        raw, _ = fetch_sessions()
        if raw:
            valid = sorted(raw, key=lambda x: x['phien'])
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
