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

API_URL_MD5 = "https://wtxmd52.macminim6.online/v1/txmd5/lite-sessions?cp=R&cl=R&pf=web&at=4c484fa46bb825b54ab729441109477a"

HISTORY_CACHE = {}
MAX_CONFIDENCE = 97
MIN_CONFIDENCE = 50
RESET_ID = 0

# =====================================================================
# HTML TEMPLATE — V10 (5P 1-1 focus, hiển thị rõ pattern)
# =====================================================================
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>LE MINH MD5 V10 · 5P 1-1</title>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<script src="https://cdn.jsdelivr.net/npm/sweetalert2@11"></script>
<style>
    :root {
        --bg:#0b1220; --panel:#131c2e; --panel-2:#182238;
        --line:#243049; --txt:#e6edf7; --muted:#7d8aa3;
        --tai:#4ea8ff; --xiu:#ff6b9d; --win:#35d07f;
        --lose:#ff5c5c; --wait:#f0b429; --flip:#ff9640;
        --dao:#a78bfa; --thuan:#22d3ee;
    }
    *{box-sizing:border-box;margin:0;padding:0;font-family:'Inter',sans-serif;}
    body{background:var(--bg);color:var(--txt);min-height:100vh;padding-bottom:40px;-webkit-font-smoothing:antialiased;}
    .header{background:var(--panel);border-bottom:1px solid var(--line);padding:14px 20px;display:flex;justify-content:space-between;align-items:center;position:sticky;top:0;z-index:100;}
    .brand{display:flex;align-items:center;gap:10px;font-weight:800;font-size:18px;letter-spacing:0.3px;}
    .brand .dot{width:9px;height:9px;border-radius:50%;background:var(--win);box-shadow:0 0 10px var(--win);animation:pulse 1.6s infinite;}
    .brand .tag{font-size:10px;font-weight:700;color:var(--muted);background:var(--panel-2);padding:3px 8px;border-radius:6px;border:1px solid var(--line);letter-spacing:0.6px;}
    .brand .pat{font-size:10px;font-weight:800;padding:3px 10px;border-radius:6px;letter-spacing:0.5px;border:1px solid;}
    .pat.dao{color:var(--dao);background:rgba(167,139,250,0.12);border-color:rgba(167,139,250,0.4);}
    .pat.thuan{color:var(--thuan);background:rgba(34,211,238,0.12);border-color:rgba(34,211,238,0.4);}
    .pat.honhop{color:var(--wait);background:rgba(240,180,41,0.12);border-color:rgba(240,180,41,0.4);}
    .pat.none{color:var(--muted);background:var(--panel-2);border-color:var(--line);}
    .actions{display:flex;gap:8px;align-items:center;}
    .clock{font-size:12px;color:var(--muted);font-weight:600;margin-right:4px;}
    .btn{background:var(--panel-2);border:1px solid var(--line);color:var(--txt);height:34px;padding:0 12px;border-radius:8px;font-size:12px;font-weight:600;cursor:pointer;transition:0.15s;display:inline-flex;align-items:center;gap:6px;}
    .btn:hover{background:#1f2b45;border-color:#324263;}
    .btn-danger{color:var(--lose);border-color:rgba(255,92,92,0.35);}
    .btn-danger:hover{background:rgba(255,92,92,0.1);}
    .stats{max-width:860px;margin:20px auto 14px;padding:0 16px;display:grid;grid-template-columns:repeat(4,1fr);gap:10px;}
    .stat{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:14px 10px;text-align:center;}
    .stat .lbl{font-size:10px;color:var(--muted);text-transform:uppercase;font-weight:700;letter-spacing:0.6px;margin-bottom:6px;}
    .stat .val{font-size:20px;font-weight:800;}
    .val.win{color:var(--win);}.val.lose{color:var(--lose);}.val.rate{color:var(--tai);}
    .wrap{max-width:860px;margin:0 auto;padding:0 16px;}
    .card{background:var(--panel);border:1px solid var(--line);border-radius:14px;overflow:hidden;}
    .table-scroll{max-height:68vh;overflow-y:auto;}
    table{width:100%;border-collapse:separate;border-spacing:0;}
    thead th{background:#0f1729;color:var(--muted);font-size:10px;font-weight:700;letter-spacing:0.7px;text-transform:uppercase;padding:12px 8px;text-align:center;border-bottom:1px solid var(--line);position:sticky;top:0;z-index:5;}
    tbody td{padding:12px 8px;text-align:center;border-bottom:1px solid var(--line);font-size:13px;font-weight:600;}
    tbody tr:last-child td{border-bottom:none;}
    tbody tr:hover{background:rgba(255,255,255,0.015);}
    tr.next{background:rgba(78,168,255,0.06);}
    tr.next td:first-child{box-shadow:inset 3px 0 0 var(--tai);}
    tr.next.flip{background:rgba(255,150,64,0.07);}
    tr.next.flip td:first-child{box-shadow:inset 3px 0 0 var(--flip);}
    .pill{display:inline-block;padding:5px 12px;border-radius:14px;font-size:11px;font-weight:700;min-width:56px;letter-spacing:0.3px;}
    .p-tai{color:var(--tai);background:rgba(78,168,255,0.12);border:1px solid rgba(78,168,255,0.25);}
    .p-xiu{color:var(--xiu);background:rgba(255,107,157,0.12);border:1px solid rgba(255,107,157,0.25);}
    .p-none{color:var(--muted);background:rgba(255,255,255,0.04);border:1px solid var(--line);}
    .meta{display:flex;flex-direction:column;align-items:center;gap:3px;}
    .conf{font-size:10px;color:var(--muted);font-weight:700;background:var(--panel-2);padding:2px 7px;border-radius:8px;}
    .conf.high{color:var(--win);background:rgba(53,208,127,0.1);}
    .conf.mid{color:var(--wait);background:rgba(240,180,41,0.1);}
    .flip-tag{font-size:9px;font-weight:800;color:var(--flip);background:rgba(255,150,64,0.12);border:1px solid rgba(255,150,64,0.35);padding:1px 6px;border-radius:6px;letter-spacing:0.4px;margin-top:2px;animation:pulse 1.6s infinite;}
    .pat-tag{font-size:9px;font-weight:700;padding:1px 6px;border-radius:6px;letter-spacing:0.3px;margin-top:2px;}
    .pat-tag.dao{color:var(--dao);background:rgba(167,139,250,0.12);}
    .pat-tag.thuan{color:var(--thuan);background:rgba(34,211,238,0.12);}
    .pat-tag.honhop{color:var(--wait);background:rgba(240,180,41,0.12);}
    .status{font-size:11px;font-weight:700;padding:5px 10px;border-radius:12px;display:inline-flex;align-items:center;gap:4px;}
    .s-win{color:var(--win);background:rgba(53,208,127,0.1);}
    .s-lose{color:var(--lose);background:rgba(255,92,92,0.1);}
    .s-wait{color:var(--wait);background:rgba(240,180,41,0.1);animation:pulse 1.6s infinite;}
    .s-flip{color:var(--flip);background:rgba(255,150,64,0.1);animation:pulse 1.6s infinite;}
    .s-none{color:var(--muted);}
    .dice{font-size:10px;color:var(--muted);font-weight:500;margin-top:3px;}
    .empty{text-align:center;padding:36px;color:var(--muted);font-size:13px;}
    .loading{text-align:center;padding:36px;color:var(--tai);font-size:13px;font-weight:600;}
    @keyframes pulse{0%,100%{opacity:1;}50%{opacity:0.45;}}
    @media (max-width:520px){
        thead th,tbody td{padding:10px 5px;font-size:12px;}
        .pill{padding:4px 8px;font-size:10px;min-width:46px;}
        .stats{grid-template-columns:repeat(2,1fr);}
        .stat .val{font-size:17px;}
        .clock{display:none;}
        .brand{font-size:15px;}
        .brand .pat{display:none;}
        .status{font-size:10px;padding:4px 7px;}
    }
</style>
</head>
<body>
<div class="header">
    <div class="brand">
        <span class="dot"></span> LE MINH <span class="tag">V10 · 5P</span>
        <span class="pat none" id="pat-badge">—</span>
    </div>
    <div class="actions">
        <span class="clock" id="clock">--:--:--</span>
        <button class="btn" onclick="fetchData()">↻</button>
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
                <thead><tr><th>Phiên</th><th>Dự đoán</th><th>Kết quả</th><th>Trạng thái</th></tr></thead>
                <tbody id="tbody"><tr><td colspan="4" class="loading">Đang kết nối...</td></tr></tbody>
            </table>
        </div>
    </div>
</div>
<script>
let busy = false;
function animate(el, target, suffix='') {
    const cur = parseInt(el.innerText.replace(/[^0-9]/g,'')) || 0;
    if (cur === target) { el.innerText = target + suffix; return; }
    const t0 = performance.now();
    function step(t){
        const p = Math.min((t-t0)/450,1);
        const e = 1 - Math.pow(1-p,3);
        el.innerText = Math.round(cur + (target-cur)*e) + suffix;
        if (p<1) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
}
function patternClass(pt){
    if (!pt) return 'none';
    if (pt.startsWith('dao') || pt.startsWith('perfect_alt') || pt.startsWith('strong_alt')) return 'dao';
    if (pt.startsWith('thuan') || pt.startsWith('streak')) return 'thuan';
    return 'honhop';
}
async function fetchData() {
    if (busy) return;
    try {
        const r = await fetch('/api/history',{cache:'no-store'});
        const data = await r.json();
        document.getElementById('clock').innerText = new Date().toLocaleTimeString('vi-VN');
        const badge = document.getElementById('pat-badge');
        if (data.pattern_label) {
            badge.innerText = data.pattern_label;
            badge.className = 'pat ' + patternClass(data.pattern_type);
        } else { badge.innerText = '—'; badge.className = 'pat none'; }
        render(data.rows||[], data.stats||{});
    } catch(e){ console.error(e); }
}
function render(rows, stats) {
    const tbody = document.getElementById('tbody');
    const total = stats.total||0, correct = stats.correct||0, wrong = total-correct;
    animate(document.getElementById('st-total'), total);
    animate(document.getElementById('st-win'), correct);
    animate(document.getElementById('st-lose'), wrong);
    animate(document.getElementById('st-rate'), total>0?Math.round(correct/total*100):0,'%');
    if (!rows.length){ tbody.innerHTML='<tr><td colspan="4" class="empty">Chưa có dữ liệu...</td></tr>'; return; }
    let html='';
    for (const row of rows){
        let trCls='';
        if (row.is_next) trCls = row.recovery_flipped ? 'class="next flip"' : 'class="next"';
        let predPill = '<span class="pill p-none">—</span>';
        if (row.prediction==='Tài') predPill='<span class="pill p-tai">TÀI</span>';
        else if (row.prediction==='Xỉu') predPill='<span class="pill p-xiu">XỈU</span>';
        let confHtml='';
        if (row.conf && row.conf>0){
            const cls = row.conf>=80?'conf high':(row.conf>=68?'conf mid':'conf');
            confHtml = `<span class="${cls}">${row.conf}%</span>`;
        }
        let flipHtml = row.recovery_flipped ? `<span class="flip-tag">⚡ FLIP</span>` : '';
        let patHtml = '';
        if (row.is_next && row.pattern_label) {
            patHtml = `<span class="pat-tag ${patternClass(row.pattern_type)}">${row.pattern_label}</span>`;
        }
        const predCell = `<div class="meta">${predPill}${confHtml}${flipHtml}${patHtml}</div>`;
        let resPill = '<span class="pill p-none">—</span>';
        if (row.result==='Tài') resPill='<span class="pill p-tai">TÀI</span>';
        else if (row.result==='Xỉu') resPill='<span class="pill p-xiu">XỈU</span>';
        let diceHtml='';
        if (row.dice && row.dice!=='? + ? + ?'){
            const parts = row.dice.split(' + ');
            const sum = parts.reduce((a,b)=>a+(parseInt(b)||0),0);
            diceHtml = `<div class="dice">${row.dice} = ${sum}</div>`;
        }
        const resCell = `<div class="meta">${resPill}${diceHtml}</div>`;
        let stHtml;
        if (row.is_next) stHtml = row.recovery_flipped ? '<span class="status s-flip">⚡ Đảo</span>' : '<span class="status s-wait">Chờ</span>';
        else if (row.is_correct===true) stHtml='<span class="status s-win">✔ Thắng</span>';
        else if (row.is_correct===false) stHtml='<span class="status s-lose">✖ Thua</span>';
        else stHtml='<span class="status s-none">—</span>';
        html += `<tr ${trCls}><td>#${row.phien}</td><td>${predCell}</td><td>${resCell}</td><td>${stHtml}</td></tr>`;
    }
    tbody.innerHTML = html;
}
async function confirmReset() {
    const res = await Swal.fire({
        title:'Reset lịch sử?', text:'Toàn bộ hiển thị sẽ xoá và bắt đầu lại.',
        icon:'warning', background:'#131c2e', color:'#e6edf7',
        showCancelButton:true, confirmButtonColor:'#4ea8ff', cancelButtonColor:'#7d8aa3',
        confirmButtonText:'Đồng ý', cancelButtonText:'Huỷ'
    });
    if (!res.isConfirmed) return;
    busy = true;
    Swal.fire({title:'Đang reset...',background:'#131c2e',color:'#e6edf7',allowOutsideClick:false,didOpen:()=>Swal.showLoading()});
    try {
        const r = await fetch('/api/reset',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'});
        const data = await r.json();
        if (data.status==='success'){
            Swal.fire({title:'Xong!',icon:'success',background:'#131c2e',color:'#e6edf7',confirmButtonColor:'#4ea8ff'});
            busy=false; fetchData();
        } else throw new Error(data.message||'Lỗi');
    } catch(e){
        Swal.fire({title:'Lỗi!',text:e.message,icon:'error',background:'#131c2e',color:'#e6edf7'});
        busy=false;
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

def _count_streak(results):
    if not results: return 0
    r0 = results[0]; c = 1
    for r in results[1:]:
        if r == r0: c += 1
        else: break
    return c

def get_groups(results):
    if not results: return []
    g = []; cur = results[0]; c = 1
    for r in results[1:]:
        if r == cur: c += 1
        else: g.append(c); cur = r; c = 1
    g.append(c)
    return g

def _regime(results):
    if len(results) < 5: return "balanced"
    s = _count_streak(results)
    a = sum(1 for i in range(min(5, len(results)-1)) if results[i] != results[i+1])
    if a >= 4 and a > s: return "alternation"
    if s >= 3: return "streak"
    return "balanced"

def _volatility(results, window=10):
    if len(results) < window: return 0.5
    seg = results[:window]
    alt = sum(1 for i in range(len(seg)-1) if seg[i] != seg[i+1])
    return alt / (window - 1)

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
        h = hashlib.md5(f"leminh_v10|{tx}".encode()).hexdigest()
        db[h][valid[i]['result']] += 1
    return db

# =====================================================================
# ═══════════════ V10 CORE: 5P ĐẢO NGHỊCH / THUẬN 1-1 ═══════════════
# =====================================================================
# Mục tiêu: nhận diện chính xác 2 chế độ:
#   1) ĐẢO NGHỊCH 1-1: T-X-T-X-T / X-T-X-T-X → predict = đối lập phiên cuối
#   2) THUẬN 1-1:      T-T-T-T-T / X-X-X-X-X → predict = phụ thuộc meta
# Cộng với FUZZY patterns (T-X-T-X-X, T-T-X-T-X...) để xử lý "bán đảo".

def analyze_5p_1_1(results):
    """
    Trả dict chi tiết về 5P:
      - pattern_type: dao | thuan | ban_dao | ban_thuan | hon_hop
      - strength: 0..1 (mức độ rõ của pattern)
      - pattern_label: nhãn tiếng Việt ngắn gọn
      - alt: số lần đảo (0..4)
      - seq: 5 kết quả
      - prediction: gợi ý dự đoán (Tài/Xỉu)
      - conf_base: confidence cơ bản cho pattern
    """
    if not results or len(results) < 5:
        return None

    seq = results[:5]
    alt = sum(1 for i in range(4) if seq[i] != seq[i+1])
    last = seq[0]

    # ---- 1-1 PERFECT ĐẢO: alt == 4 ----
    if alt == 4:
        return {
            "pattern_type": "dao",
            "strength": 1.0,
            "pattern_label": "ĐẢO 1-1 HOÀN HẢO",
            "alt": 4,
            "seq": seq,
            "prediction": _opp(last),
            "conf_base": 92,
            "reason": "T-X-T-X-T hoặc X-T-X-T-X → tiếp tục đảo",
        }

    # ---- 1-1 PERFECT THUẬN: alt == 0 ----
    if alt == 0:
        # Streak 5: nếu streak thực sự dài ≥ 6 (đã vượt 5) → break khẩn
        full_streak = _count_streak(results)
        if full_streak >= 7:
            return {
                "pattern_type": "thuan",
                "strength": 1.0,
                "pattern_label": f"THUẬN {full_streak} CỰC DÀI",
                "alt": 0, "seq": seq,
                "prediction": _opp(last),
                "conf_base": 90,
                "reason": f"Chuỗi thuần {full_streak} → break",
            }
        if full_streak >= 6:
            return {
                "pattern_type": "thuan",
                "strength": 0.95,
                "pattern_label": "THUẬN 6",
                "alt": 0, "seq": seq,
                "prediction": _opp(last),
                "conf_base": 86,
                "reason": "Chuỗi thuần 6 → break",
            }
        # streak 5
        return {
            "pattern_type": "thuan",
            "strength": 0.9,
            "pattern_label": "THUẬN 5",
            "alt": 0, "seq": seq,
            "prediction": _opp(last),
            "conf_base": 82,
            "reason": "Chuỗi thuần 5 → break",
        }

    # ---- BÁN ĐẢO: alt == 3 (gần đảo) ----
    if alt == 3:
        # Phân tích vị trí gãy
        # T-X-T-T-X: đảo ở [0,1], [1,2], [3,4] → vị trí 2-3 giống
        # T-T-X-T-X: đảo ở [1,2], [2,3], [3,4] → vị trí 0-1 giống
        # Xác định vị trí giống nhau
        same_idx = [i for i in range(4) if seq[i] == seq[i+1]]
        if same_idx:
            idx = same_idx[0]  # vị trí cặp giống
            # Nếu cặp giống ở đầu (idx 0-1) → pattern T-T-X-T-X → thiên về đảo
            # Nếu cặp giống ở giữa/cuối → pattern T-X-T-T-X / T-X-T-X-X
            if idx == 0:
                # T-T-X-T-X: nửa sau đảo hoàn hảo → tiếp đảo
                return {
                    "pattern_type": "ban_dao",
                    "strength": 0.85,
                    "pattern_label": "BÁN ĐẢO ĐẦU",
                    "alt": 3, "seq": seq,
                    "prediction": _opp(last),
                    "conf_base": 82,
                    "reason": "3 phiên cuối đảo hoàn hảo → tiếp",
                }
            else:
                # T-X-T-T-X: gãy ở giữa → xác suất 50/50, thiên đảo nhẹ
                return {
                    "pattern_type": "ban_dao",
                    "strength": 0.65,
                    "pattern_label": "BÁN ĐẢO GIỮA",
                    "alt": 3, "seq": seq,
                    "prediction": _opp(last),
                    "conf_base": 70,
                    "reason": "Gãy ở giữa → thiên đảo",
                }
        return {
            "pattern_type": "ban_dao",
            "strength": 0.7,
            "pattern_label": "BÁN ĐẢO",
            "alt": 3, "seq": seq,
            "prediction": _opp(last),
            "conf_base": 74,
            "reason": "Gần đảo",
        }

    # ---- BÁN THUẬN: alt == 1 (gần thuận) ----
    if alt == 1:
        streak = _count_streak(results)
        if streak >= 4:
            return {
                "pattern_type": "ban_thuan",
                "strength": 0.9,
                "pattern_label": f"BÁN THUẬN {streak}",
                "alt": 1, "seq": seq,
                "prediction": _opp(last),
                "conf_base": 80,
                "reason": f"Gần thuần {streak} → break",
            }
        if streak >= 3:
            return {
                "pattern_type": "ban_thuan",
                "strength": 0.75,
                "pattern_label": "BÁN THUẬN 3",
                "alt": 1, "seq": seq,
                "prediction": _opp(last),
                "conf_base": 72,
                "reason": "Gần thuần 3 → break",
            }
        # streak 2
        return {
            "pattern_type": "ban_thuan",
            "strength": 0.55,
            "pattern_label": "BÁN THUẬN",
            "alt": 1, "seq": seq,
            "prediction": _opp(last),
            "conf_base": 64,
            "reason": "Chuỗi ngắn → break",
        }

    # ---- HỖN HỢP: alt == 2 (2 đảo, 2 giống) ----
    # T-X-X-T-X, T-T-X-X-T, T-X-T-T-X, ...
    # Dùng vị trí cặp giống để đánh giá
    same_pairs = [(i, i+1) for i in range(4) if seq[i] == seq[i+1]]

    # Đối xứng: seq[0]==seq[4] và seq[1]==seq[3]
    sym = (1 if seq[0] == seq[4] else 0) + (1 if seq[1] == seq[3] else 0)

    if sym == 2:
        # T-X-X-X-T đối xứng nhưng khác biệt giữa
        if seq[2] != seq[0]:
            # T-X-T-X-T hoàn hảo (đã xử lý alt=4) — không vào đây
            pass
        return {
            "pattern_type": "hon_hop",
            "strength": 0.7,
            "pattern_label": "ĐỐI XỨNG",
            "alt": 2, "seq": seq,
            "prediction": seq[2],
            "conf_base": 68,
            "reason": "Đối xứng → dự đoán theo tâm",
        }

    # Nhìn 3 phiên cuối
    tail3 = seq[:3]
    tail_alt = sum(1 for i in range(2) if tail3[i] != tail3[i+1])
    if tail_alt == 2:
        # 3 phiên cuối đảo → tiếp đảo
        return {
            "pattern_type": "hon_hop",
            "strength": 0.75,
            "pattern_label": "ĐUÔI ĐẢO",
            "alt": 2, "seq": seq,
            "prediction": _opp(last),
            "conf_base": 72,
            "reason": "3 phiên cuối đảo → tiếp",
        }

    # 2 phiên cuối giống → có thể tiếp thuận ngắn
    if seq[0] == seq[1]:
        return {
            "pattern_type": "hon_hop",
            "strength": 0.5,
            "pattern_label": "ĐUÔI THUẬN",
            "alt": 2, "seq": seq,
            "prediction": _opp(last),
            "conf_base": 62,
            "reason": "Đuôi thuận ngắn → break",
        }

    return {
        "pattern_type": "hon_hop",
        "strength": 0.45,
        "pattern_label": "HỖN HỢP",
        "alt": 2, "seq": seq,
        "prediction": _opp(last),
        "conf_base": 58,
        "reason": "Hỗn hợp → thiên break",
    }

# =====================================================================
# V10 ALGO — 5P ĐẢO/THUẬN CHUYÊN SÂU
# =====================================================================

def algo_5p_11_primary(results):
    """Core V10: dự đoán trực tiếp từ analyze_5p_1_1."""
    info = analyze_5p_1_1(results)
    if not info: return None
    return info["prediction"], info["conf_base"], f"5p_{info['pattern_type']}"

def algo_5p_11_reversal(results):
    """Chỉ bet khi có pattern ĐẢO (kể cả bán đảo mạnh)."""
    info = analyze_5p_1_1(results)
    if not info: return None
    if info["pattern_type"] not in ("dao", "ban_dao"): return None
    if info["strength"] < 0.65: return None
    return info["prediction"], info["conf_base"], "5p_dao_exclusive"

def algo_5p_11_forward(results):
    """Chỉ bet khi có pattern THUẬN (kể cả bán thuận mạnh)."""
    info = analyze_5p_1_1(results)
    if not info: return None
    if info["pattern_type"] not in ("thuan", "ban_thuan"): return None
    if info["strength"] < 0.7: return None
    return info["prediction"], info["conf_base"], "5p_thuan_exclusive"

def algo_5p_micro_match(results):
    """
    Tìm lịch sử các lần xuất hiện micro 5P giống hiện tại.
    Vote theo outcome trước đó.
    """
    if len(results) < 10: return None
    cur_micro = tuple(results[:5])
    t = x = 0
    for i in range(5, len(results)):
        if tuple(results[i:i+5]) == cur_micro:
            if results[i-1] == "Tài": t += 1
            else: x += 1
    total = t + x
    if total < 2: return None
    p_t = t / total
    if p_t >= 0.7:
        return "Tài", 22 + min(total, 5) * 3, f"5p_micro_T_{total}"
    if p_t <= 0.3:
        return "Xỉu", 22 + min(total, 5) * 3, f"5p_micro_X_{total}"
    return None

def algo_5p_dao_streak(results):
    """
    Đếm số lần đảo liên tiếp trong 5 phiên gần nhất.
    Nếu đảo ≥ 4 lần liên tiếp trên toàn cửa sổ → rất mạnh.
    """
    if len(results) < 8: return None
    # Đếm chuỗi đảo dài nhất từ đầu
    alt_run = 0
    for i in range(len(results)-1):
        if results[i] != results[i+1]:
            alt_run += 1
        else:
            break
    if alt_run >= 5:  # 6 phiên đảo liên tiếp
        return _opp(results[0]), 90, f"dao_run_{alt_run}"
    if alt_run == 4:  # 5 phiên đảo hoàn hảo
        return _opp(results[0]), 85, "dao_run_4"
    return None

def algo_5p_thuan_streak(results):
    """Đếm chuỗi thuận dài nhất."""
    if len(results) < 8: return None
    streak = _count_streak(results)
    if streak >= 6:
        return _opp(results[0]), 85, f"thuan_break_{streak}"
    return None

# =====================================================================
# SUPPORT ALGOS (nhẹ, hỗ trợ)
# =====================================================================

def algo_streak_break(results):
    if len(results) < 6: return None
    s = _count_streak(results); v = results[0]
    if s >= 7: return _opp(v), 84, "st7"
    if s >= 6: return _opp(v), 80, "st6"
    if s >= 5: return _opp(v), 74, "st5"
    return None

def algo_zigzag(results):
    if len(results) < 6: return None
    g = get_groups(results)
    if len(g) < 3: return None
    if g[0] == 2 and g[1] == 2 and g[2] == 2: return _opp(results[0]), 74, "zz222"
    if g[0] == 3 and g[1] == 3 and g[2] == 3: return _opp(results[0]), 70, "zz333"
    return None

def algo_md5_deep(results, md5_db):
    if len(results) < 13: return None
    tx = encode_tx(results, 13)
    h = hashlib.md5(f"leminh_v10|{tx}".encode()).hexdigest()
    if h in md5_db:
        c = md5_db[h]; total = c["Tài"] + c["Xỉu"]
        if total >= 2:
            p = (c["Tài"] + 1) / (total + 2)
            if p >= 0.65: return "Tài", 22, "md5"
            if p <= 0.35: return "Xỉu", 22, "md5"
    return None

def algo_bayes(results, window=12):
    if len(results) < window: return None
    seg = results[:window]
    t = sum(1 for r in seg if r == "Tài")
    p = (t + 2) / (window + 4)
    if p >= 0.72: return "Tài", int(50 + (p - 0.5) * 80), "bay_T"
    if p <= 0.28: return "Xỉu", int(50 + (0.5 - p) * 80), "bay_X"
    return None

# =====================================================================
# REGISTRY V10
# =====================================================================

ALGO_REGISTRY = [
    # ═══ 5P CORE ═══
    ("5p_11",         algo_5p_11_primary,       "core",    ["alternation", "streak"]),
    ("5p_dao",        algo_5p_11_reversal,      "core",    ["alternation"]),
    ("5p_thuan",      algo_5p_11_forward,       "core",    ["streak"]),
    ("5p_micro",      algo_5p_micro_match,      "core",    []),
    ("5p_dao_run",    algo_5p_dao_streak,       "core",    ["alternation"]),
    ("5p_thuan_run",  algo_5p_thuan_streak,     "core",    ["streak"]),
    # ═══ SUPPORT ═══
    ("streak",        algo_streak_break,        "primary", ["streak"]),
    ("zigzag",        algo_zigzag,              "primary", ["alternation"]),
    ("bayes",         algo_bayes,               "aux",     ["mean_reversion"]),
]

# =====================================================================
# ACCURACY
# =====================================================================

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

# =====================================================================
# ACCURACY THEO PATTERN 1-1 (meta-learning)
# =====================================================================

@lru_cache(maxsize=64)
def _pattern_1_1_accuracy(hist_key):
    """
    Đo accuracy thực tế của từng pattern_type trên backtest.
    """
    hist = list(hist_key)
    n = len(hist)
    bins = defaultdict(lambda: [0, 0])
    if n < 20:
        return tuple((k, 0.5) for k in ["dao","thuan","ban_dao","ban_thuan","hon_hop"])
    max_steps = min(40, n - 6)
    for i in range(max_steps):
        h = hist[i+1:]
        if len(h) < 5: break
        info = analyze_5p_1_1(h)
        if not info: continue
        actual = hist[i]
        p = info["prediction"]
        b = info["pattern_type"]
        bins[b][0] += 1 if p == actual else 0
        bins[b][1] += 1
    out = {}
    for k in ["dao","thuan","ban_dao","ban_thuan","hon_hop"]:
        w, t = bins.get(k, [0, 0])
        out[k] = w / t if t >= 3 else 0.5
    return tuple(out.items())

def get_pattern_1_1_accuracy(results):
    if not results: return {}
    return dict(_pattern_1_1_accuracy(tuple(results[:60])))

# =====================================================================
# FALLBACK
# =====================================================================

def _fallback(results, algo_acc):
    if not results: return "Tài", 50, "fb"
    n = len(results); s = _count_streak(results); last = results[0]
    g = get_groups(results)
    if s >= 4: return _opp(last), 60, "fb_st"
    if len(g) >= 3 and all(x <= 2 for x in g[:3]): return _opp(last), 58, "fb_alt"
    t_all = sum(1 for r in results if r == "Tài"); p = t_all / n
    if p > 0.55: return "Xỉu", 52, "fb_pp"
    if p < 0.45: return "Tài", 52, "fb_pp"
    return _opp(last), 51, "fb_op"

# =====================================================================
# V10 ENGINE
# =====================================================================

def compute_prediction_v10(results, md5_db, algo_acc=None, pat_acc=None):
    if not results: return "Tài", 50, "empty"
    if len(results) == 1: return _opp(results[0]), 55, "single"

    if algo_acc is None: algo_acc = get_algorithm_accuracy(results)
    if pat_acc is None: pat_acc = get_pattern_1_1_accuracy(results)

    info5 = analyze_5p_1_1(results)
    regime = _regime(results)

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

    filtered = [s for s in signals if s[5] >= 0.42]
    if len(filtered) < 2: filtered = signals

    # Core boost rất mạnh — V10 tập trung vào 5P
    cat_boost = {"core": 2.2, "primary": 1.0, "aux": 0.6}
    st = sx = 0.0
    v_t = v_x = 0
    core_t = core_x = 0.0

    for name, cat, tags, pred, weight, acc in filtered:
        acc_m = 1.0 + (acc - 0.5) * 2.8
        cat_m = cat_boost.get(cat, 1.0)
        reg_m = 1.0
        if regime == "streak" and "streak" in tags: reg_m = 1.5
        elif regime == "alternation" and "alternation" in tags: reg_m = 1.6

        fw = weight * acc_m * cat_m * reg_m
        if pred == "Tài":
            st += fw; v_t += 1
            if cat == "core": core_t += fw
        else:
            sx += fw; v_x += 1
            if cat == "core": core_x += fw

    total = st + sx
    if total <= 0:
        return _fallback(results, algo_acc)

    if st > sx: pred = "Tài"; margin = (st - sx) / total
    elif sx > st: pred = "Xỉu"; margin = (sx - st) / total
    else: return _fallback(results, algo_acc)

    conf = 50 + margin * 100

    # Consensus
    tv = v_t + v_x
    agree = v_t if pred == "Tài" else v_x
    ratio = agree / tv if tv else 0
    if ratio >= 0.85: conf += 14
    elif ratio >= 0.70: conf += 9
    elif ratio >= 0.55: conf += 4
    elif ratio < 0.45: conf -= 6

    # 5P pattern meta-learning boost
    if info5:
        # Pattern accuracy
        p_acc = pat_acc.get(info5["pattern_type"], 0.5)
        if p_acc >= 0.65: conf += 8
        elif p_acc >= 0.55: conf += 4
        elif p_acc < 0.40: conf -= 5

        # Pattern strength
        conf += int(info5["strength"] * 6)

        # Core weight dominance
        cw = core_t if pred == "Tài" else core_x
        if cw > total * 0.4: conf += 8
        elif cw > total * 0.25: conf += 4

        # Đảo/Thuận 1-1 hoàn hảo → boost tối đa
        if info5["pattern_type"] in ("dao", "thuan"):
            conf += 5

    if regime == "streak" and margin > 0.35: conf += 4
    elif regime == "alternation" and margin < 0.15: conf -= 3

    if margin < 0.05: conf = min(conf, 55)

    conf = max(MIN_CONFIDENCE, min(MAX_CONFIDENCE, int(round(conf))))
    return pred, conf, f"{pred.lower()}_v10"

def apply_recovery_v10(pred, conf, loss_streak, results, algo_acc):
    if pred is None:
        pred, conf, _ = _fallback(results, algo_acc)
        return pred, conf, False
    if loss_streak < 2:
        return pred, conf, False

    regime = _regime(results) if results else "balanced"
    info5 = analyze_5p_1_1(results) if results else None

    # Nếu pattern đang cực rõ (đảo/thuận hoàn hảo) → không flip dù thua
    if info5 and info5["pattern_type"] in ("dao", "thuan") and info5["strength"] >= 0.9:
        if conf >= 85:
            return pred, conf, False

    if loss_streak == 2:
        if conf >= 86 or (regime == "alternation" and conf >= 80):
            return pred, conf, False
        return _opp(pred), min(MAX_CONFIDENCE, max(conf, 72)), True

    if loss_streak == 3:
        return _opp(pred), min(MAX_CONFIDENCE, max(74, conf + 8)), True

    return _opp(pred), min(MAX_CONFIDENCE, max(76, conf + 12)), True

def compute_loss_streak(valid, md5_db, algo_acc=None):
    if len(valid) < 5: return 0
    streak = 0
    for i in range(len(valid) - 1, max(2, len(valid) - 8), -1):
        if i < 3: break
        hist = [v['result'] for v in valid[:i]][::-1]
        pred, _, _ = compute_prediction_v10(hist, md5_db, algo_acc=algo_acc)
        if pred is None: continue
        if pred == valid[i]['result']: break
        streak += 1
    return streak

# =====================================================================
# API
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
                    rows.append({'phien': int(item['id']), 'result': res,
                                 'dice': f"{d[0]} + {d[1]} + {d[2]}", 'total': total})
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
            return jsonify({'rows': [], 'stats': {'total': 0, 'correct': 0},
                            'pattern_label': None, 'pattern_type': None})

        md5_db = learn_md5_db(valid)
        results = [v['result'] for v in valid][::-1]
        algo_acc = get_algorithm_accuracy(results)
        pat_acc = get_pattern_1_1_accuracy(results)
        loss_streak = compute_loss_streak(valid, md5_db, algo_acc=algo_acc)
        info5 = analyze_5p_1_1(results)

        out = []
        correct_count = total_past = 0

        bp, bc, _ = compute_prediction_v10(results, md5_db, algo_acc=algo_acc, pat_acc=pat_acc)
        np_, nc, flip = apply_recovery_v10(bp, bc, loss_streak, results, algo_acc)
        out.append({
            'phien': valid[-1]['phien'] + 1, 'is_next': True,
            'prediction': np_, 'result': 'Chờ...', 'dice': "? + ? + ?",
            'is_correct': None, 'conf': nc,
            'recovery_flipped': flip, 'loss_streak': loss_streak,
            'pattern_label': info5['pattern_label'] if info5 else None,
            'pattern_type': info5['pattern_type'] if info5 else None
        })

        for i in range(len(valid) - 1, max(-1, len(valid) - 150), -1):
            hist = [v['result'] for v in valid[:i]][::-1]
            if len(hist) >= 3:
                p, c, _ = compute_prediction_v10(hist, md5_db, algo_acc=algo_acc, pat_acc=pat_acc)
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
                'conf': c, 'recovery_flipped': False,
                'pattern_label': None, 'pattern_type': None
            })

        return jsonify({
            'rows': out, 'stats': {'total': total_past, 'correct': correct_count},
            'pattern_label': info5['pattern_label'] if info5 else None,
            'pattern_type': info5['pattern_type'] if info5 else None,
            'pattern_strength': round(info5['strength'], 2) if info5 else None,
            'pattern_seq': "".join("T" if r == "Tài" else "X" for r in info5['seq']) if info5 else None
        })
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
        pat_acc = get_pattern_1_1_accuracy(results)
        loss_streak = compute_loss_streak(valid, md5_db, algo_acc=algo_acc)

        bp, bc, method = compute_prediction_v10(results, md5_db, algo_acc=algo_acc, pat_acc=pat_acc)
        pred, conf, flip = apply_recovery_v10(bp, bc, loss_streak, results, algo_acc)
        info5 = analyze_5p_1_1(results)

        return jsonify({
            'last_phien': valid[-1]['phien'], 'next_phien': valid[-1]['phien'] + 1,
            'prediction': pred, 'confidence': conf, 'method': method,
            'status': 'predict', 'recovery_flipped': flip, 'loss_streak': loss_streak,
            'pattern_type': info5['pattern_type'] if info5 else None,
            'pattern_label': info5['pattern_label'] if info5 else None,
            'pattern_strength': round(info5['strength'], 2) if info5 else None,
            'pattern_reason': info5['reason'] if info5 else None,
            'seq_5p': "".join("T" if r == "Tài" else "X" for r in info5['seq']) if info5 else None,
            'alt_5p': info5['alt'] if info5 else None,
            'volatility': round(_volatility(results), 2),
            'regime': _regime(results),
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
        pat_acc = get_pattern_1_1_accuracy(results)
        info5 = analyze_5p_1_1(results)
        return jsonify({
            'total_results': len(results),
            'regime': _regime(results),
            'volatility': round(_volatility(results), 2),
            'pattern_current': {
                'type': info5['pattern_type'] if info5 else None,
                'label': info5['pattern_label'] if info5 else None,
                'seq': "".join("T" if r == "Tài" else "X" for r in info5['seq']) if info5 else None,
                'strength': round(info5['strength'], 2) if info5 else None,
            } if info5 else None,
            'algorithms': [
                {'name': n, 'accuracy': round(a * 100, 1),
                 'status': 'trusted' if a >= 0.55 else ('neutral' if a >= 0.45 else 'anti')}
                for n, a in sorted(accs.items(), key=lambda x: -x[1])
            ],
            'pattern_accuracy': [
                {'pattern': k, 'accuracy': round(v * 100, 1),
                 'status': 'trusted' if v >= 0.60 else ('neutral' if v >= 0.45 else 'anti')}
                for k, v in sorted(pat_acc.items(), key=lambda x: -x[1])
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
        pat_acc = get_pattern_1_1_accuracy(results)
        loss_streak = compute_loss_streak(valid, md5_db, algo_acc=algo_acc)
        bp, bc, method = compute_prediction_v10(results, md5_db, algo_acc=algo_acc, pat_acc=pat_acc)
        pred, conf, flip = apply_recovery_v10(bp, bc, loss_streak, results, algo_acc)
        if pred is None:
            pred, conf, method = _fallback(results, algo_acc)
        info5 = analyze_5p_1_1(results)
        g = get_groups(results)
        lich_su = "-" + "-".join(str(x) for x in g[:4])
        return jsonify({
            'id': '@cskhleminh', 'phien': str(valid[-1]['phien'] + 1),
            'ket_qua': f"{valid[-1]['result'].lower()} {valid[-1]['dice'].replace(' + ', '-')}",
            'du_doan': pred, 'do_tin_cay': f"{conf}%", 'status': 'predict',
            'method': method,
            'pattern_type': info5['pattern_type'] if info5 else None,
            'pattern_label': info5['pattern_label'] if info5 else None,
            'pattern_reason': info5['reason'] if info5 else None,
            'seq_5p': "".join("T" if r == "Tài" else "X" for r in info5['seq']) if info5 else None,
            'alt_5p': info5['alt'] if info5 else None,
            'volatility': round(_volatility(results), 2),
            'lich_su': lich_su, 'auto_flip': flip, 'chuoi_thua': loss_streak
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
                _pattern_1_1_accuracy.cache_clear()
                return jsonify({'status': 'success', 'reset_to': RESET_ID})
        return jsonify({'status': 'error', 'message': 'Lỗi mạng'})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)})

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, threaded=True)
