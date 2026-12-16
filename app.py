import os
import math
import traceback
from datetime import datetime
from collections import defaultdict
from functools import lru_cache
import requests
from flask import Flask, render_template_string, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

API_URL_MD5 = "https://wtxmd52.macminim6.online/v1/txmd5/lite-sessions?cp=R&cl=R&pf=web&at=2ef0a3e8a176e4d2e6a508c975b8ecfd"

HISTORY_CACHE = {}
RESET_ID = 0

# =====================================================================
# HTML — V12 (giữ V11, thêm cột thống kê pattern gọn)
# =====================================================================
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>LE MINH MD5 V12</title>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<script src="https://cdn.jsdelivr.net/npm/sweetalert2@11"></script>
<style>
    :root{
        --bg:#0b1220;--panel:#131c2e;--panel-2:#182238;
        --line:#243049;--txt:#e6edf7;--muted:#7d8aa3;
        --tai:#4ea8ff;--xiu:#ff6b9d;--win:#35d07f;--lose:#ff5c5c;--wait:#f0b429;
    }
    *{box-sizing:border-box;margin:0;padding:0;font-family:'Inter',sans-serif;}
    body{background:var(--bg);color:var(--txt);min-height:100vh;padding-bottom:40px;-webkit-font-smoothing:antialiased;}
    .header{background:var(--panel);border-bottom:1px solid var(--line);padding:14px 20px;display:flex;justify-content:space-between;align-items:center;position:sticky;top:0;z-index:100;}
    .brand{display:flex;align-items:center;gap:10px;font-weight:800;font-size:18px;}
    .brand .dot{width:9px;height:9px;border-radius:50%;background:var(--win);box-shadow:0 0 10px var(--win);animation:pulse 1.6s infinite;}
    .brand .tag{font-size:10px;font-weight:700;color:var(--muted);background:var(--panel-2);padding:3px 8px;border-radius:6px;border:1px solid var(--line);letter-spacing:0.6px;}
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
    .pill{display:inline-block;padding:5px 12px;border-radius:14px;font-size:11px;font-weight:700;min-width:56px;letter-spacing:0.3px;}
    .p-tai{color:var(--tai);background:rgba(78,168,255,0.12);border:1px solid rgba(78,168,255,0.25);}
    .p-xiu{color:var(--xiu);background:rgba(255,107,157,0.12);border:1px solid rgba(255,107,157,0.25);}
    .p-none{color:var(--muted);background:rgba(255,255,255,0.04);border:1px solid var(--line);}
    .meta{display:flex;flex-direction:column;align-items:center;gap:3px;}
    .conf{font-size:10px;color:var(--muted);font-weight:700;background:var(--panel-2);padding:2px 7px;border-radius:8px;}
    .conf.high{color:var(--win);background:rgba(53,208,127,0.1);}
    .conf.mid{color:var(--wait);background:rgba(240,180,41,0.1);}
    .status{font-size:11px;font-weight:700;padding:5px 10px;border-radius:12px;display:inline-flex;align-items:center;gap:4px;}
    .s-win{color:var(--win);background:rgba(53,208,127,0.1);}
    .s-lose{color:var(--lose);background:rgba(255,92,92,0.1);}
    .s-wait{color:var(--wait);background:rgba(240,180,41,0.1);animation:pulse 1.6s infinite;}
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
        .status{font-size:10px;padding:4px 7px;}
    }
</style>
</head>
<body>
<div class="header">
    <div class="brand">
        <span class="dot"></span> LE MINH <span class="tag">V12 · 5P APC</span>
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
async function fetchData() {
    if (busy) return;
    try {
        const r = await fetch('/api/history',{cache:'no-store'});
        const data = await r.json();
        document.getElementById('clock').innerText = new Date().toLocaleTimeString('vi-VN');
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
        const trCls = row.is_next ? 'class="next"' : '';
        let predPill = '<span class="pill p-none">—</span>';
        if (row.prediction==='Tài') predPill='<span class="pill p-tai">TÀI</span>';
        else if (row.prediction==='Xỉu') predPill='<span class="pill p-xiu">XỈU</span>';
        let confHtml='';
        if (row.conf && row.conf>0){
            const cls = row.conf>=75?'conf high':(row.conf>=62?'conf mid':'conf');
            confHtml = `<span class="${cls}">${row.conf}%</span>`;
        }
        const predCell = `<div class="meta">${predPill}${confHtml}</div>`;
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
        if (row.is_next) stHtml = '<span class="status s-wait">Chờ</span>';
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
# CORE UTILITIES
# =====================================================================

def _opp(v): return "Xỉu" if v == "Tài" else "Tài"

def _alt_count(seq):
    return sum(1 for i in range(len(seq)-1) if seq[i] != seq[i+1])

# =====================================================================
# V12 CORE — Adaptive Pattern Confidence (APC)
# =====================================================================
# Ý tưởng: thay vì hard-code conf cho mỗi alt (90/75/85/70/60),
# đo accuracy thực tế của từng loại pattern trên lịch sử gần đây.
#
# Cách hoạt động:
#   1. Duyệt ngược N phiên gần nhất
#   2. Ở mỗi vị trí, xác định alt_level của 5 phiên trước đó
#   3. So sánh dự đoán của pattern đó với kết quả thực tế
#   4. Tính accuracy theo từng alt_level: alt4, alt3, alt2, alt1, alt0
#   5. Conf = Bayesian smoothed accuracy (prior = 50%, weight = 5 mẫu)
#   6. Conf cuối = clamp(52..92)

@lru_cache(maxsize=64)
def _pattern_accuracy_cached(hist_key):
    """
    Trả tuple((alt_level, accuracy), ...) cho 5 mức alt.
    Dùng Bayesian smoothing tránh overfit khi mẫu ít.
    """
    hist = list(hist_key)
    n = len(hist)
    # alt_levels: 0..4
    # Mỗi level: [wins, total]
    stats = {a: [0, 0] for a in range(5)}

    if n < 10:
        return tuple((a, 0.5) for a in range(5))

    # Cần ít nhất 5 phiên trước để tính alt
    # Duyệt i từ 5 đến n-1 (kết quả tại i)
    max_steps = min(120, n - 5)
    for i in range(max_steps):
        # 5 phiên trước kết quả tại vị trí i
        # hist[0] = gần nhất, hist[i] = kết quả cần đoán
        # 5 phiên "biết trước" là hist[i+1 : i+6]
        if i + 6 > n:
            break
        window = hist[i+1:i+6]  # 5 phiên gần nhất tính từ i+1
        if len(window) < 5:
            break
        alt = _alt_count(window)
        # Dự đoán của pattern: đối lập phiên gần nhất (hist[i+1])
        pred = _opp(window[0])
        actual = hist[i]
        stats[alt][1] += 1
        if pred == actual:
            stats[alt][0] += 1

    # Bayesian smoothing: conf = (wins + prior_weight * 0.5) / (total + prior_weight)
    # prior_weight = 5 → mẫu ít bị kéo về 50%
    prior_w = 5
    out = []
    for a in range(5):
        w, t = stats[a]
        acc = (w + prior_w * 0.5) / (t + prior_w)
        out.append((a, acc))
    return tuple(out)

def get_pattern_accuracy(results):
    if not results or len(results) < 10:
        return {a: 0.5 for a in range(5)}
    return dict(_pattern_accuracy_cached(tuple(results[:200])))

# =====================================================================
# ENSEMBLE 3 SIGNALS — 5P + STREAK + FREQUENCY
# =====================================================================

def signal_5p(results):
    """Tín hiệu chính: 5P 1-1."""
    if len(results) < 5:
        return None
    seq = results[:5]
    alt = _alt_count(seq)
    last = seq[0]
    # Luôn dự đoán đối lập phiên gần nhất
    # (đảo → đảo tiếp; thuận → break; hỗn hợp → đối lập)
    return {
        "pred": _opp(last),
        "alt": alt,
        "strength": 1.0 if alt in (0, 4) else (0.7 if alt in (1, 3) else 0.5),
    }

def signal_streak(results):
    """Tín hiệu phụ: streak ngắn 2-3 phiên → break."""
    if len(results) < 4:
        return None
    streak = 1
    v0 = results[0]
    for r in results[1:]:
        if r == v0: streak += 1
        else: break
    if streak == 2:
        return {"pred": _opp(v0), "strength": 0.45}
    if streak == 3:
        return {"pred": _opp(v0), "strength": 0.55}
    if streak >= 4:
        return {"pred": _opp(v0), "strength": 0.75}
    return None  # streak 1 → không có tín hiệu

def signal_frequency(results, window=20):
    """Tín hiệu phụ: nếu lệch distribution → mean reversion nhẹ."""
    if len(results) < window:
        return None
    seg = results[:window]
    tai = sum(1 for r in seg if r == "Tài")
    p_tai = tai / window
    # Chỉ tín hiệu khi lệch rõ rệt
    if p_tai >= 0.70:
        return {"pred": "Xỉu", "strength": 0.40}
    if p_tai <= 0.30:
        return {"pred": "Tài", "strength": 0.40}
    return None

# =====================================================================
# V12 ENGINE — ỔN ĐỊNH, KHÔNG FLIP, KHÔNG RECOVERY
# =====================================================================

def predict_v12(results, pat_acc=None):
    """
    Trả (pred, conf). ỔN ĐỊNH — không flip, không recovery.
    Conf dựa trên:
      - 5P pattern accuracy thực tế (APC)
      - Đồng thuận giữa 3 tín hiệu
      - Strength của 5P
    """
    if not results:
        return "Tài", 50
    if len(results) == 1:
        return _opp(results[0]), 55

    if pat_acc is None:
        pat_acc = get_pattern_accuracy(results)

    # --- Thu thập tín hiệu ---
    s5 = signal_5p(results)
    ss = signal_streak(results)
    sf = signal_frequency(results)

    signals = []
    if s5: signals.append(("5p", s5["pred"], s5["strength"], 2.5))  # core weight
    if ss: signals.append(("st", ss["pred"], ss["strength"], 1.0))
    if sf: signals.append(("fq", sf["pred"], sf["strength"], 0.8))

    if not signals:
        return _opp(results[0]), 55

    # --- Vote có trọng số ---
    st = sx = 0.0
    votes_t = votes_x = 0
    for name, pred, strength, cat_w in signals:
        w = strength * cat_w
        if pred == "Tài":
            st += w; votes_t += 1
        else:
            sx += w; votes_x += 1

    total = st + sx
    if total <= 0:
        return _opp(results[0]), 55

    if st > sx:
        pred = "Tài"; margin = (st - sx) / total
    elif sx > st:
        pred = "Xỉu"; margin = (sx - st) / total
    else:
        # Tie → 5P quyết định
        pred = s5["pred"] if s5 else _opp(results[0])
        margin = 0.0

    # --- Confidence: APC (đây là điểm cốt lõi) ---
    # 1. Base từ pattern accuracy thực tế
    alt_level = s5["alt"] if s5 else 2
    p_acc = pat_acc.get(alt_level, 0.5)  # 0..1

    # 2. Margin vote boost
    # margin cao → đồng thuận cao → conf cao hơn
    margin_boost = margin * 20  # tối đa +20

    # 3. Strength boost từ 5P
    strength_boost = (s5["strength"] - 0.5) * 20 if s5 else 0  # ±10

    # 4. Kết hợp
    # conf = 50 + (p_acc - 0.5) * 100  ← đây là APC chính
    # + margin boost + strength boost
    conf = 50 + (p_acc - 0.5) * 100 + margin_boost + strength_boost

    # 5. Clamp ổn định — không bao giờ dưới 52, không quá 92
    conf = max(52.0, min(92.0, conf))

    return pred, int(round(conf))

# =====================================================================
# API FETCH — LINH HOẠT
# =====================================================================

def _parse_item(item):
    phien = None
    for k in ('id', 'sessionId', 'phien', 'issue', 'issueNumber'):
        if k in item and item[k] is not None:
            try:
                phien = int(item[k]); break
            except (ValueError, TypeError):
                continue
    if phien is None: return None

    result_raw = None
    for k in ('resultTruyenThong', 'result', 'ket_qua', 'ketQua', 'outcome'):
        if k in item and item[k] is not None:
            result_raw = str(item[k]).strip().upper(); break
    if result_raw is None: return None

    if result_raw in ('TAI','TÀI','T','1','BIG'): res = "Tài"
    elif result_raw in ('XIU','XỈU','X','0','SMALL'): res = "Xỉu"
    else: return None

    dices = item.get('dices') or item.get('dice') or item.get('xuc_xac') or [0,0,0]
    if isinstance(dices, str):
        try:
            parts = dices.replace('-', ' ').replace('+', ' ').split()
            dices = [int(p) for p in parts[:3]]
        except Exception:
            dices = [0,0,0]
    if not isinstance(dices, list) or len(dices) < 3:
        dices = [0,0,0]

    total = item.get('point') or item.get('total') or item.get('tong')
    if total is None:
        try: total = sum(int(x) for x in dices[:3])
        except Exception: total = 0

    return {'phien': phien, 'result': res,
            'dice': f"{dices[0]} + {dices[1]} + {dices[2]}", 'total': total}

def fetch_sessions():
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                          '(KHTML, like Gecko) Chrome/120.0 Safari/537.36',
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'vi-VN,vi;q=0.9,en;q=0.8',
            'Referer': 'https://wtxmd52.macminim6.online/',
            'Origin': 'https://wtxmd52.macminim6.online',
        }
        r = requests.get(API_URL_MD5, timeout=10, headers=headers)
        if r.status_code != 200:
            print(f"[API STATUS]: {r.status_code}"); return [], False
        data = r.json()
        candidates = []
        if isinstance(data, dict):
            for k in ('list','data','sessions','result','items'):
                v = data.get(k)
                if isinstance(v, list): candidates.append(v)
                elif isinstance(v, dict):
                    for k2 in ('list','data','sessions','items'):
                        v2 = v.get(k2)
                        if isinstance(v2, list): candidates.append(v2)
        elif isinstance(data, list):
            candidates.append(data)
        for arr in candidates:
            if not arr: continue
            rows = []
            for item in arr:
                parsed = _parse_item(item)
                if parsed: rows.append(parsed)
            if rows: return rows, True
        return [], False
    except Exception as e:
        print(f"[API ERROR]: {e}"); return [], False

# =====================================================================
# ROUTES
# =====================================================================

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

        results = [v['result'] for v in valid][::-1]
        pat_acc = get_pattern_accuracy(results)

        out = []
        correct_count = total_past = 0

        next_pred, next_conf = predict_v12(results, pat_acc)
        out.append({
            'phien': valid[-1]['phien'] + 1, 'is_next': True,
            'prediction': next_pred, 'result': 'Chờ...', 'dice': "? + ? + ?",
            'is_correct': None, 'conf': next_conf
        })

        for i in range(len(valid) - 1, max(-1, len(valid) - 150), -1):
            hist = [v['result'] for v in valid[:i]][::-1]
            if len(hist) >= 3:
                p, c = predict_v12(hist, pat_acc)
                is_c = (p == valid[i]['result'])
            else:
                p, c, is_c = "-", 0, None
            if is_c is not None:
                total_past += 1
                if is_c: correct_count += 1
            out.append({
                'phien': valid[i]['phien'], 'is_next': False,
                'prediction': p, 'result': valid[i]['result'],
                'dice': valid[i]['dice'], 'is_correct': is_c, 'conf': c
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
        pat_acc = get_pattern_accuracy(results)
        pred, conf = predict_v12(results, pat_acc)

        return jsonify({
            'last_phien': valid[-1]['phien'],
            'next_phien': valid[-1]['phien'] + 1,
            'prediction': pred,
            'confidence': conf,
            'pattern_accuracy': {str(k): round(v * 100, 1) for k, v in pat_acc.items()},
            'status': 'predict',
            'timestamp': datetime.now().isoformat()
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
        pat_acc = get_pattern_accuracy(results)
        pred, conf = predict_v12(results, pat_acc)

        return jsonify({
            'id': '@cskhleminh',
            'phien': str(valid[-1]['phien'] + 1),
            'ket_qua': f"{valid[-1]['result'].lower()} {valid[-1]['dice'].replace(' + ', '-')}",
            'du_doan': pred,
            'do_tin_cay': f"{conf}%",
            'status': 'predict'
        })
    except Exception as e:
        return jsonify({'id': '@cskhleminh', 'phien': '-', 'du_doan': '-',
                        'do_tin_cay': '0%', 'error': str(e)})

@app.route('/api/pattern_accuracy')
def pattern_accuracy_api():
    try:
        raw, _ = fetch_sessions()
        if raw:
            for row in raw: HISTORY_CACHE[row['phien']] = row
            for k in [k for k in HISTORY_CACHE if k < RESET_ID]:
                del HISTORY_CACHE[k]
        valid = sorted(HISTORY_CACHE.values(), key=lambda x: x['phien'])
        if not valid: return jsonify({'error': 'Chưa có dữ liệu'})
        results = [v['result'] for v in valid][::-1]
        pat_acc = get_pattern_accuracy(results)
        labels = {0: "THUẬN 5 (alt=0)", 1: "Gần thuận (alt=1)", 2: "Hỗn hợp (alt=2)",
                  3: "Gần đảo (alt=3)", 4: "ĐẢO 5 (alt=4)"}
        return jsonify({
            'total_results': len(results),
            'patterns': [
                {'alt': a, 'label': labels[a], 'accuracy': round(pat_acc[a] * 100, 1)}
                for a in [4, 3, 2, 1, 0]
            ]
        })
    except Exception as e:
        return jsonify({'error': str(e)})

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
                _pattern_accuracy_cached.cache_clear()
                return jsonify({'status': 'success', 'reset_to': RESET_ID})
        return jsonify({'status': 'error', 'message': 'Lỗi mạng'})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)})

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, threaded=True
