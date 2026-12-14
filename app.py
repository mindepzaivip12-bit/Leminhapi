import os
import math
import hashlib
import traceback
from datetime import datetime
from collections import defaultdict, Counter, deque
from functools import lru_cache
import requests
from flask import Flask, render_template_string, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

API_URL_MD5 = "https://wtxmd52.tele68.com/v1/txmd5/lite-sessions?cp=R&cl=R&pf=web&at=d35795e07a393f91815436933a4852df"

HISTORY_CACHE = {}
MAX_CONFIDENCE = 96
MIN_CONFIDENCE = 50
RESET_ID = 0

# =====================================================================
# HTML TEMPLATE — V9 (giữ phong cách V8, thêm badge CTW + Calib)
# =====================================================================
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>LE MINH MD5 V9</title>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<script src="https://cdn.jsdelivr.net/npm/sweetalert2@11"></script>
<style>
    :root {
        --bg:#0b1220; --panel:#131c2e; --panel-2:#182238;
        --line:#243049; --txt:#e6edf7; --muted:#7d8aa3;
        --tai:#4ea8ff; --xiu:#ff6b9d; --win:#35d07f;
        --lose:#ff5c5c; --wait:#f0b429; --flip:#ff9640;
    }
    *{box-sizing:border-box;margin:0;padding:0;font-family:'Inter',sans-serif;}
    body{background:var(--bg);color:var(--txt);min-height:100vh;padding-bottom:40px;-webkit-font-smoothing:antialiased;}
    .header{background:var(--panel);border-bottom:1px solid var(--line);padding:14px 20px;display:flex;justify-content:space-between;align-items:center;position:sticky;top:0;z-index:100;}
    .brand{display:flex;align-items:center;gap:10px;font-weight:800;font-size:18px;letter-spacing:0.3px;}
    .brand .dot{width:9px;height:9px;border-radius:50%;background:var(--win);box-shadow:0 0 10px var(--win);animation:pulse 1.6s infinite;}
    .brand .tag{font-size:10px;font-weight:700;color:var(--muted);background:var(--panel-2);padding:3px 8px;border-radius:6px;border:1px solid var(--line);letter-spacing:0.6px;}
    .brand .pat{font-size:10px;font-weight:700;color:var(--tai);background:rgba(78,168,255,0.1);padding:3px 8px;border-radius:6px;border:1px solid rgba(78,168,255,0.25);letter-spacing:0.4px;}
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
    .pat-tag{font-size:9px;font-weight:700;color:var(--muted);background:var(--panel-2);padding:1px 6px;border-radius:6px;letter-spacing:0.3px;margin-top:2px;}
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
        .brand{font-size:16px;}
        .brand .pat{display:none;}
        .status{font-size:10px;padding:4px 7px;}
    }
</style>
</head>
<body>
<div class="header">
    <div class="brand">
        <span class="dot"></span> LE MINH <span class="tag">V9</span>
        <span class="pat" id="pat-badge">—</span>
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
async function fetchData() {
    if (busy) return;
    try {
        const r = await fetch('/api/history',{cache:'no-store'});
        const data = await r.json();
        document.getElementById('clock').innerText = new Date().toLocaleTimeString('vi-VN');
        if (data.pattern_5p) document.getElementById('pat-badge').innerText = data.pattern_5p;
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
    if (!rows.length){ tbody.innerHTML='<tr><td colspan="4" class="empty">Chưa có dữ liệu. Đợi phiên mới...</td></tr>'; return; }
    let html='';
    for (const row of rows){
        let trCls='';
        if (row.is_next) trCls = row.recovery_flipped ? 'class="next flip"' : 'class="next"';
        let predPill = '<span class="pill p-none">—</span>';
        if (row.prediction==='Tài') predPill='<span class="pill p-tai">TÀI</span>';
        else if (row.prediction==='Xỉu') predPill='<span class="pill p-xiu">XỈU</span>';
        let confHtml='';
        if (row.conf && row.conf>0){
            const cls = row.conf>=78?'conf high':(row.conf>=68?'conf mid':'conf');
            confHtml = `<span class="${cls}">${row.conf}%</span>`;
        }
        let flipHtml = row.recovery_flipped ? `<span class="flip-tag">⚡ FLIP</span>` : '';
        let patHtml = (row.is_next && row.pattern_5p) ? `<span class="pat-tag">${row.pattern_5p}</span>` : '';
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
        h = hashlib.md5(f"leminh_v9|{tx}".encode()).hexdigest()
        db[h][valid[i]['result']] += 1
    return db

# =====================================================================
# V9 #1 — CTW (Context Tree Weighting) — thay Markov bậc thấp
# =====================================================================
# Dùng weighted mixture of contexts từ dài đến ngắn, trọng số phụ thuộc vào
# số mẫu khớp. Cải tiến Markov vì không cần hard-pick bậc.

def algo_ctw(results, max_depth=6):
    """
    CTW-lite: mixed prediction từ nhiều bậc context.
    Weight ∝ (1 + samples) * (2^depth) để ưu tiên bậc sâu khi có mẫu.
    """
    n = len(results)
    if n < 12: return None

    probs = []  # (tai_prob, weight)
    for depth in range(1, min(max_depth, n-5) + 1):
        key = tuple(results[:depth])
        t = 1.0; x = 1.0  # Laplace smoothing
        for i in range(depth, n):
            if tuple(results[i-depth:i]) == key:
                if results[i-1] == "Tài": t += 1
                else: x += 1
        samples = (t + x) - 2
        if samples < 2: continue
        p_t = t / (t + x)
        weight = (1 + samples) * (2 ** depth)
        probs.append((p_t, weight))

    if not probs: return None
    total_w = sum(w for _, w in probs)
    p_tai = sum(p * w for p, w in probs) / total_w
    if p_tai >= 0.66: return "Tài", int(24 + (p_tai - 0.5) * 60), "ctw_T"
    if p_tai <= 0.34: return "Xỉu", int(24 + (0.5 - p_tai) * 60), "ctw_X"
    return None

# =====================================================================
# V9 #2 — PATTERN DISCOVERY (auto tìm pattern đang active)
# =====================================================================

def algo_pattern_discovery(results, min_support=3, max_len=7):
    """
    Tự động tìm pattern ngắn (2-7) xuất hiện ≥ min_support lần gần đây,
    dự đoán theo outcome phổ biến sau pattern đó.
    Khác pattern_match: dùng window sliding + scoring theo recency.
    """
    n = len(results)
    if n < 15: return None

    best = None
    for plen in range(2, min(max_len, n-5) + 1):
        pat = tuple(results[:plen])
        t = x = 0
        last_seen = -1
        for i in range(plen, n):
            if tuple(results[i:i+plen]) == pat:
                if results[i-1] == "Tài": t += 1
                else: x += 1
                last_seen = i
        total = t + x
        if total < min_support: continue
        # Recency weight: pattern càng gần càng quan trọng
        recency = 1.0 + max(0, (n - last_seen) / n)
        p_t = t / total
        strength = abs(p_t - 0.5) * 2
        score = strength * total * recency
        if best is None or score > best[0]:
            if p_t >= 0.65:
                best = (score, "Tài", plen, total, int(18 + strength * 25 + min(total, 6) * 2))
            elif p_t <= 0.35:
                best = (score, "Xỉu", plen, total, int(18 + strength * 25 + min(total, 6) * 2))
    if best:
        return best[1], best[4], f"patd_{best[2]}_{best[3]}"
    return None

# =====================================================================
# V9 #3 — CHANGE-POINT DETECTION (Bayesian-lite)
# =====================================================================

def detect_change_point(results, window=12):
    """
    So sánh distribution nửa trước/nửa sau trong window gần nhất.
    Trả về ('recent', 'old') nếu có break rõ rệt, None nếu không.
    """
    if len(results) < window * 2: return None
    recent = results[:window]
    old = results[window:window*2]
    p_r = sum(1 for r in recent if r == "Tài") / len(recent)
    p_o = sum(1 for r in old if r == "Tài") / len(old)
    # KL divergence
    eps = 0.01
    kl = 0
    for p, q in [(p_r, p_o), (1-p_r, 1-p_o)]:
        if p > 0 and q > 0:
            kl += p * math.log(p / q + eps)
    if kl >= 0.25:
        # break detected — nếu recent chuyển sang Xỉu nhiều thì bet Tài (mean rev)
        if p_r <= 0.30: return "Tài"
        if p_r >= 0.70: return "Xỉu"
    return None

def algo_change_point_reversal(results):
    """Đảo chiều khi phát hiện regime change."""
    if len(results) < 24: return None
    cp = detect_change_point(results)
    if cp is None: return None
    return cp, 68, "cp_rev"

# =====================================================================
# V9 #4 — CONFIDENCE CALIBRATION
# =====================================================================
# Theo dõi bins confidence thực tế để điều chỉnh confidence dự đoán.

def calibrate_confidence(raw_conf, calibration_bins):
    """
    calibration_bins: dict bin_center → actual_accuracy
    raw_conf: 50..96
    """
    if not calibration_bins: return raw_conf
    # tìm bin gần nhất
    best_bin = min(calibration_bins.keys(), key=lambda b: abs(b - raw_conf))
    actual = calibration_bins[best_bin]
    # blend 70% raw + 30% calibrated
    return int(round(raw_conf * 0.7 + actual * 0.3))

def compute_calibration(results, algo_acc):
    """
    Chạy backtest 40 phiên, đo actual accuracy theo bin conf dự đoán.
    Trả dict bin → actual acc.
    """
    n = len(results)
    if n < 20: return {}
    bins = defaultdict(lambda: [0, 0])  # [wins, total]
    max_steps = min(40, n - 8)
    for i in range(max_steps):
        hist = results[i+1:]
        if len(hist) < 5: break
        try:
            pred, conf, _ = _raw_predict(hist, algo_acc)
        except Exception:
            continue
        if pred is None: continue
        # bin center
        b = (conf // 10) * 10 + 5
        wins, total = bins[b]
        bins[b] = [wins + (1 if pred == results[i] else 0), total + 1]
    return {b: (w / t * 100 if t >= 3 else 55) for b, (w, t) in bins.items() if t >= 3}

# =====================================================================
# V9 #5 — STACKING META-LEARNER (logistic-lite)
# =====================================================================
# Học trọng số tối ưu cho từng algo từ lịch sử thay vì boost tay.

@lru_cache(maxsize=64)
def _stacking_weights_cached(results_key):
    """
    Trả dict algo_name → weight (0.5..2.0).
    Học bằng gradient-lite trên accuracy + consistency.
    """
    results = list(results_key)
    n = len(results)
    if n < 25:
        return tuple((name, 1.0) for name, _, _, _ in ALGO_REGISTRY)

    max_steps = min(40, n - 10)
    per_algo = {}  # name → [correct, total, recent_correct, recent_total]
    for name, fn, _, _ in ALGO_REGISTRY:
        per_algo[name] = [0, 0, 0, 0]

    for i in range(max_steps):
        hist = results[i+1:]
        if len(hist) < 5: break
        actual = results[i]
        for name, fn, _, _ in ALGO_REGISTRY:
            try:
                sig = fn(hist)
            except Exception:
                continue
            if sig is None: continue
            p = per_algo[name]
            p[1] += 1
            if sig[0] == actual: p[0] += 1
            # recent = 15 phiên gần đây
            if i < 15:
                p[3] += 1
                if sig[0] == actual: p[2] += 1

    weights = {}
    for name, (w, t, rw, rt) in per_algo.items():
        if t < 3:
            weights[name] = 1.0
            continue
        acc = w / t
        rec_acc = rw / rt if rt >= 3 else acc
        # blend 60% overall + 40% recent
        blended = acc * 0.6 + rec_acc * 0.4
        # map 0..1 → 0.5..2.0
        weights[name] = 0.5 + blended * 1.5
    return tuple(weights.items())

def get_stacking_weights(results):
    if not results: return {}
    return dict(_stacking_weights_cached(tuple(results[:80])))

# =====================================================================
# 5P ANALYSIS (giữ V8, bổ sung micro_trans)
# =====================================================================

PATTERN_NAMES = ["perfect_alt","strong_alt","balanced","short_streak","streak_5"]

def analyze_5p(results):
    if not results or len(results) < 5: return None
    last5 = results[:5]
    alt = sum(1 for i in range(4) if last5[i] != last5[i+1])
    streak = _count_streak(results)
    groups = get_groups(last5)

    if alt == 4: ptype = "perfect_alt"
    elif alt == 3: ptype = "strong_alt"
    elif alt == 2: ptype = "balanced"
    elif alt == 1: ptype = "short_streak"
    else: ptype = "streak_5"

    tail3 = last5[:3]
    ta = sum(1 for i in range(2) if tail3[i] != tail3[i+1])
    tail_type = "alt_3" if ta == 2 else ("mixed_3" if ta == 1 else "same_3")

    micro = "".join("T" if r == "Tài" else "X" for r in last5)
    sym = (1 if last5[0] == last5[4] else 0) + (1 if last5[1] == last5[3] else 0)

    micro_repeat = False
    if len(results) >= 10:
        prev5 = results[1:6]
        prev_micro = "".join("T" if r == "Tài" else "X" for r in prev5)
        micro_repeat = (prev_micro == micro)

    return {"seq": last5, "alt": alt, "streak": streak, "groups": groups,
            "ptype": ptype, "tail_type": tail_type, "micro": micro,
            "symmetry": sym, "micro_repeat": micro_repeat}

# =====================================================================
# 5P ALGOS (giữ V8)
# =====================================================================

def algo_5p_primary(results):
    info = analyze_5p(results)
    if not info: return None
    seq = info["seq"]; alt = info["alt"]; streak = info["streak"]
    ptype = info["ptype"]; tail = info["tail_type"]; last = seq[0]

    if ptype == "perfect_alt":
        base = _opp(last); conf = 85
        if len(results) >= 7:
            prev5 = results[1:6]
            if sum(1 for i in range(4) if prev5[i] != prev5[i+1]) == 4: conf = 90
        if info["micro_repeat"]: conf = min(93, conf + 4)
        return base, conf, "5p_perfect"
    if ptype == "strong_alt":
        if seq[0] == seq[1] == seq[2]: return _opp(seq[2]), 78, "5p_3same"
        if tail == "alt_3": return _opp(last), 82, "5p_tail_alt"
        return _opp(last), 80, "5p_strong"
    if ptype == "balanced":
        if tail == "alt_3": return _opp(last), 72, "5p_bal_alt"
        if tail == "same_3":
            if streak >= 3: return _opp(last), 70, "5p_bal_break"
            return last, 64, "5p_bal_cont"
        return _opp(last), 65, "5p_bal_mix"
    if ptype == "short_streak":
        if streak >= 4: return _opp(last), 78, "5p_ss4"
        if streak >= 3: return _opp(last), 70, "5p_ss3"
        return _opp(last), 62, "5p_ss"
    if ptype == "streak_5":
        if streak >= 6: return _opp(last), 86, "5p_s6"
        if streak >= 5: return _opp(last), 82, "5p_s5"
        return _opp(last), 76, "5p_s5b"
    return None

def algo_5p_reversal(results):
    info = analyze_5p(results)
    if not info or info["alt"] < 3: return None
    if info["tail_type"] == "alt_3": return _opp(info["seq"][0]), 84, "5p_rev_tail"
    if info["alt"] == 4: return _opp(info["seq"][0]), 88, "5p_rev_perfect"
    return _opp(info["seq"][0]), 74, "5p_rev"

def algo_5p_forward(results):
    info = analyze_5p(results)
    if not info or info["alt"] > 1: return None
    seq = info["seq"]; streak = info["streak"]
    if info["alt"] == 0:
        if streak >= 5:
            g = get_groups(results)
            if len(g) >= 3 and g[0] < max(g): return seq[0], 62, "5p_fwd_cont"
            return _opp(seq[0]), 76, "5p_fwd_br5"
        return _opp(seq[0]), 68, "5p_fwd_br"
    if streak >= 3: return _opp(seq[0]), 68, "5p_fwd_br3"
    return seq[0], 60, "5p_fwd_bet"

def algo_5p_symmetry(results):
    info = analyze_5p(results)
    if not info or info["symmetry"] < 2: return None
    if info["alt"] == 4: return _opp(info["seq"][0]), 82, "5p_sym_alt"
    if info["alt"] == 0: return _opp(info["seq"][2]), 68, "5p_sym_same"
    return None

# =====================================================================
# SUPPORT ALGOS
# =====================================================================

def algo_streak_break(results):
    if len(results) < 6: return None
    s = _count_streak(results); v = results[0]
    if s >= 7: return _opp(v), 84, "st7"
    if s >= 6: return _opp(v), 80, "st6"
    if s >= 5: return _opp(v), 74, "st5"
    if s == 4:
        if len(results) >= 10:
            same = sum(1 for r in results[:10] if r == v)
            if same >= 8: return v, 64, "st4_cont"
        return _opp(v), 70, "st4"
    if s == 3:
        if len(results) >= 10:
            same = sum(1 for r in results[:10] if r == v)
            if same >= 8: return v, 62, "st3_cont"
        return _opp(v), 60, "st3"
    return None

def algo_zigzag(results):
    if len(results) < 6: return None
    g = get_groups(results)
    if len(g) < 3: return None
    if g[0] == 2 and g[1] == 2 and g[2] == 2: return _opp(results[0]), 76, "zz222"
    if g[0] == 3 and g[1] == 3 and g[2] == 3: return _opp(results[0]), 72, "zz333"
    return None

def algo_bayes(results, window=12):
    if len(results) < window: return None
    seg = results[:window]
    t = sum(1 for r in seg if r == "Tài")
    p = (t + 2) / (window + 4)
    if p >= 0.70: return "Tài", int(50 + (p - 0.5) * 80), "bay_T"
    if p <= 0.30: return "Xỉu", int(50 + (0.5 - p) * 80), "bay_X"
    return None

def algo_run_length(results):
    if len(results) < 20: return None
    g = get_groups(results)
    if len(g) < 5: return None
    avg = sum(g) / len(g); cur = _count_streak(results)
    if cur >= avg * 2.0 and cur >= 4: return _opp(results[0]), 72, "rl"
    return None

def algo_entropy(results, window=15):
    if len(results) < window: return None
    seg = results[:window]
    p = sum(1 for r in seg if r == "Tài") / window
    q = 1 - p; ent = 0
    if p > 0: ent -= p * math.log2(p)
    if q > 0: ent -= q * math.log2(q)
    if ent <= 0.5:
        s = _count_streak(results)
        if s >= 3: return _opp(results[0]), 68, "ent"
    return None

def algo_md5_deep(results, md5_db):
    if len(results) < 13: return None
    tx = encode_tx(results, 13)
    h = hashlib.md5(f"leminh_v9|{tx}".encode()).hexdigest()
    if h in md5_db:
        c = md5_db[h]; total = c["Tài"] + c["Xỉu"]
        if total >= 2:
            p = (c["Tài"] + 1) / (total + 2)
            if p >= 0.65: return "Tài", 24, "md5"
            if p <= 0.35: return "Xỉu", 24, "md5"
    return None

# =====================================================================
# REGISTRY V9
# =====================================================================

ALGO_REGISTRY = [
    # 5P core
    ("5p_primary",  algo_5p_primary,       "core",    ["alternation","streak"]),
    ("5p_reversal", algo_5p_reversal,      "core",    ["alternation"]),
    ("5p_forward",  algo_5p_forward,       "core",    ["streak"]),
    ("5p_symmetry", algo_5p_symmetry,      "core",    ["alternation"]),
    # V9 mới
    ("ctw",             algo_ctw,             "core",    []),
    ("pattern_discovery",algo_pattern_discovery,"primary",[]),
    ("change_point",    algo_change_point_reversal,"primary",["alternation"]),
    # Hỗ trợ
    ("streak_break", algo_streak_break,    "primary", ["streak"]),
    ("zigzag",       algo_zigzag,          "primary", ["alternation"]),
    ("bayes",        algo_bayes,           "aux",     ["mean_reversion"]),
    ("runlen",       algo_run_length,      "aux",     ["streak"]),
    ("entropy",      algo_entropy,         "aux",     ["alternation"]),
]

# =====================================================================
# ACCURACY (giữ)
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

def _fallback(results, algo_acc):
    if not results: return "Tài", 50, "fb"
    n = len(results); s = _count_streak(results); last = results[0]
    g = get_groups(results)
    if s >= 4: return _opp(last), 60, "fb_st"
    if len(g) >= 3 and all(x <= 2 for x in g[:3]): return _opp(last), 58, "fb_alt"
    if n >= 8:
        t8 = sum(1 for r in results[:8] if r == "Tài")
        if t8 >= 6: return "Xỉu", 57, "fb_fq"
        if t8 <= 2: return "Tài", 57, "fb_fq"
    t_all = sum(1 for r in results if r == "Tài"); p = t_all / n
    if p > 0.55: return "Xỉu", 52, "fb_pp"
    if p < 0.45: return "Tài", 52, "fb_pp"
    return _opp(last), 51, "fb_op"

# =====================================================================
# RAW PREDICT (không calibration) — dùng cho backtest
# =====================================================================

def _raw_predict(results, algo_acc):
    """Trả (pred, conf, method) — không calibration, dùng cho backtest."""
    if not results: return "Tài", 50, "empty"
    if len(results) == 1: return _opp(results[0]), 55, "single"

    regime = _regime(results)
    vol = _volatility(results)

    signals = []
    for name, fn, cat, tags in ALGO_REGISTRY:
        try:
            sig = fn(results)
            if sig:
                signals.append((name, cat, tags, sig[0], sig[1], algo_acc.get(name, 0.5)))
        except Exception:
            continue

    if not signals:
        return _fallback(results, algo_acc)

    filtered = [s for s in signals if s[5] >= 0.42]
    if len(filtered) < 2: filtered = signals

    cat_boost = {"core": 1.9, "primary": 1.25, "aux": 0.7}
    st = sx = 0.0
    v_t = v_x = 0
    for name, cat, tags, pred, weight, acc in filtered:
        acc_m = 1.0 + (acc - 0.5) * 2.5
        cat_m = cat_boost.get(cat, 1.0)
        reg_m = 1.0
        if regime == "streak" and "streak" in tags: reg_m = 1.5
        elif regime == "alternation" and "alternation" in tags: reg_m = 1.4
        fw = weight * acc_m * cat_m * reg_m
        if pred == "Tài": st += fw; v_t += 1
        else: sx += fw; v_x += 1

    total = st + sx
    if total <= 0: return _fallback(results, algo_acc)
    if st > sx: pred = "Tài"; margin = (st - sx) / total
    elif sx > st: pred = "Xỉu"; margin = (sx - st) / total
    else: return _fallback(results, algo_acc)

    conf = 50 + margin * 100
    tv = v_t + v_x
    agree = v_t if pred == "Tài" else v_x
    ratio = agree / tv if tv else 0
    if ratio >= 0.85: conf += 10
    elif ratio >= 0.70: conf += 6
    elif ratio < 0.45: conf -= 5
    if margin < 0.05: conf = min(conf, 55)
    return pred, max(MIN_CONFIDENCE, min(MAX_CONFIDENCE, int(round(conf)))), "raw"

# =====================================================================
# V9 ENGINE — STACKING + CALIBRATION + CTW + CHANGE-POINT
# =====================================================================

def compute_prediction_v9(results, md5_db, algo_acc=None, stack_w=None, calib=None):
    if not results: return "Tài", 50, "empty"
    if len(results) == 1: return _opp(results[0]), 55, "single"

    if algo_acc is None: algo_acc = get_algorithm_accuracy(results)
    if stack_w is None: stack_w = get_stacking_weights(results)
    if calib is None: calib = compute_calibration(results, algo_acc)

    regime = _regime(results)
    vol = _volatility(results)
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

    filtered = [s for s in signals if s[5] >= 0.42]
    if len(filtered) < 2: filtered = signals

    cat_boost = {"core": 1.9, "primary": 1.25, "aux": 0.7}
    st = sx = 0.0
    v_t = v_x = 0
    core_t = core_x = 0.0

    for name, cat, tags, pred, weight, acc in filtered:
        acc_m = 1.0 + (acc - 0.5) * 2.5
        stack_m = stack_w.get(name, 1.0)  # V9: stacking weight
        cat_m = cat_boost.get(cat, 1.0)
        reg_m = 1.0
        if regime == "streak" and "streak" in tags: reg_m = 1.5
        elif regime == "alternation" and "alternation" in tags: reg_m = 1.4

        fw = weight * acc_m * stack_m * cat_m * reg_m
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
    if ratio >= 0.85: conf += 12
    elif ratio >= 0.70: conf += 8
    elif ratio >= 0.55: conf += 4
    elif ratio < 0.45: conf -= 6

    # 5P bonus
    if info5:
        cw = core_t if pred == "Tài" else core_x
        if cw > total * 0.35: conf += 6
        if info5["ptype"] in ("perfect_alt","streak_5"): conf += 4
        if info5["micro_repeat"]: conf += 3

    # Volatility
    if vol >= 0.75 and info5 and info5["ptype"] in ("perfect_alt","strong_alt"): conf += 3
    elif vol <= 0.25 and info5 and info5["ptype"] in ("streak_5","short_streak"): conf += 3

    if regime == "streak" and margin > 0.35: conf += 4
    elif regime == "alternation" and margin < 0.15: conf -= 3

    if margin < 0.05: conf = min(conf, 55)

    # V9: CALIBRATION
    conf = calibrate_confidence(conf, calib)
    conf = max(MIN_CONFIDENCE, min(MAX_CONFIDENCE, int(round(conf))))

    return pred, conf, f"{pred.lower()}_v9"

# =====================================================================
# V9 RECOVERY — LOSS-AWARE (Kelly-inspired)
# =====================================================================

def apply_recovery_v9(pred, conf, loss_streak, results, algo_acc):
    if pred is None:
        pred, conf, _ = _fallback(results, algo_acc)
        return pred, conf, False
    if loss_streak < 2:
        return pred, conf, False

    regime = _regime(results) if results else "balanced"
    vol = _volatility(results) if results else 0.5

    if loss_streak == 2:
        # Nếu regime đảo hoặc vol cao + conf cao → giữ
        if conf >= 84 or (regime == "alternation" and conf >= 78) or vol >= 0.75:
            return pred, conf, False
        return _opp(pred), min(MAX_CONFIDENCE, max(conf, 72)), True

    if loss_streak == 3:
        # Kelly: nếu conf rất cao + regime ổn định → giữ, không flip
        if conf >= 88 and vol <= 0.35:
            return pred, conf, False
        return _opp(pred), min(MAX_CONFIDENCE, max(74, conf + 8)), True

    # loss_streak >= 4 → flip mạnh, tăng conf để recover
    return _opp(pred), min(MAX_CONFIDENCE, max(76, conf + 12)), True

def compute_loss_streak(valid, md5_db, algo_acc=None):
    if len(valid) < 5: return 0
    streak = 0
    for i in range(len(valid) - 1, max(2, len(valid) - 8), -1):
        if i < 3: break
        hist = [v['result'] for v in valid[:i]][::-1]
        pred, _, _ = compute_prediction_v9(hist, md5_db, algo_acc=algo_acc)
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
            return jsonify({'rows': [], 'stats': {'total': 0, 'correct': 0}, 'pattern_5p': None})

        md5_db = learn_md5_db(valid)
        results = [v['result'] for v in valid][::-1]
        algo_acc = get_algorithm_accuracy(results)
        stack_w = get_stacking_weights(results)
        calib = compute_calibration(results, algo_acc)
        loss_streak = compute_loss_streak(valid, md5_db, algo_acc=algo_acc)
        info5 = analyze_5p(results)

        out = []
        correct_count = total_past = 0

        bp, bc, _ = compute_prediction_v9(results, md5_db, algo_acc=algo_acc,
                                          stack_w=stack_w, calib=calib)
        np_, nc, flip = apply_recovery_v9(bp, bc, loss_streak, results, algo_acc)
        out.append({
            'phien': valid[-1]['phien'] + 1, 'is_next': True,
            'prediction': np_, 'result': 'Chờ...', 'dice': "? + ? + ?",
            'is_correct': None, 'conf': nc,
            'recovery_flipped': flip, 'loss_streak': loss_streak,
            'pattern_5p': info5['ptype'] if info5 else None
        })

        for i in range(len(valid) - 1, max(-1, len(valid) - 150), -1):
            hist = [v['result'] for v in valid[:i]][::-1]
            if len(hist) >= 3:
                p, c, _ = compute_prediction_v9(hist, md5_db, algo_acc=algo_acc,
                                                 stack_w=stack_w, calib=calib)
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

        return jsonify({'rows': out, 'stats': {'total': total_past, 'correct': correct_count},
                        'pattern_5p': info5['ptype'] if info5 else None})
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
        stack_w = get_stacking_weights(results)
        calib = compute_calibration(results, algo_acc)
        loss_streak = compute_loss_streak(valid, md5_db, algo_acc=algo_acc)

        bp, bc, method = compute_prediction_v9(results, md5_db, algo_acc=algo_acc,
                                                stack_w=stack_w, calib=calib)
        pred, conf, flip = apply_recovery_v9(bp, bc, loss_streak, results, algo_acc)
        info5 = analyze_5p(results)

        return jsonify({
            'last_phien': valid[-1]['phien'], 'next_phien': valid[-1]['phien'] + 1,
            'prediction': pred, 'confidence': conf, 'method': method,
            'status': 'predict', 'recovery_flipped': flip, 'loss_streak': loss_streak,
            'pattern_5p': info5['ptype'] if info5 else None,
            'alt_5p': info5['alt'] if info5 else None,
            'micro_5p': info5['micro'] if info5 else None,
            'volatility': round(_volatility(results), 2),
            'regime': _regime(results),
            'change_point': detect_change_point(results),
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
        stack_w = get_stacking_weights(results)
        calib = compute_calibration(results, algo_acc=accs)
        info5 = analyze_5p(results)
        return jsonify({
            'total_results': len(results),
            'regime': _regime(results),
            'volatility': round(_volatility(results), 2),
            'pattern_5p': info5['ptype'] if info5 else None,
            'change_point': detect_change_point(results),
            'algorithms': [
                {'name': n, 'accuracy': round(a * 100, 1),
                 'stack_w': round(stack_w.get(n, 1.0), 2),
                 'status': 'trusted' if a >= 0.55 else ('neutral' if a >= 0.45 else 'anti')}
                for n, a in sorted(accs.items(), key=lambda x: -x[1])
            ],
            'calibration_bins': {str(k): round(v, 1) for k, v in sorted(calib.items())}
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
        stack_w = get_stacking_weights(results)
        calib = compute_calibration(results, algo_acc)
        loss_streak = compute_loss_streak(valid, md5_db, algo_acc=algo_acc)
        bp, bc, method = compute_prediction_v9(results, md5_db, algo_acc=algo_acc,
                                                stack_w=stack_w, calib=calib)
        pred, conf, flip = apply_recovery_v9(bp, bc, loss_streak, results, algo_acc)
        if pred is None:
            pred, conf, method = _fallback(results, algo_acc)
        info5 = analyze_5p(results)
        g = get_groups(results)
        lich_su = "-" + "-".join(str(x) for x in g[:4])
        return jsonify({
            'id': '@cskhleminh', 'phien': str(valid[-1]['phien'] + 1),
            'ket_qua': f"{valid[-1]['result'].lower()} {valid[-1]['dice'].replace(' + ', '-')}",
            'du_doan': pred, 'do_tin_cay': f"{conf}%", 'status': 'predict',
            'method': method, 'pattern_5p': info5['ptype'] if info5 else None,
            'micro_5p': info5['micro'] if info5 else None,
            'volatility': round(_volatility(results), 2),
            'change_point': detect_change_point(results),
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
                _stacking_weights_cached.cache_clear()
                return jsonify({'status': 'success', 'reset_to': RESET_ID})
        return jsonify({'status': 'error', 'message': 'Lỗi mạng'})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)})

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, threaded=True)
