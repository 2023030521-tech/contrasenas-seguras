from flask import Flask, request, jsonify, render_template_string
import random, re, string

app = Flask(__name__)

HTML = """
<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<title>Contraseñas Seguras</title>
<style>
  body { font-family: Arial, sans-serif; max-width: 600px; margin: 60px auto; padding: 0 20px; background: #f5f5f5; }
  h1 { font-size: 1.4rem; margin-bottom: 30px; }
  h2 { font-size: 1rem; margin-bottom: 10px; color: #333; }
  .card { background: white; border-radius: 8px; padding: 24px; margin-bottom: 20px; box-shadow: 0 1px 4px rgba(0,0,0,0.1); }
  input { width: 100%; padding: 10px; font-size: 14px; border: 1px solid #ddd; border-radius: 6px; box-sizing: border-box; }
  button { margin-top: 10px; padding: 10px 20px; background: #2563eb; color: white; border: none; border-radius: 6px; cursor: pointer; font-size: 14px; }
  button:hover { background: #1d4ed8; }
  .result { margin-top: 14px; font-family: monospace; font-size: 14px; }
  .pw { background: #f0f0f0; padding: 8px 12px; border-radius: 4px; margin-top: 6px; display: flex; justify-content: space-between; align-items: center; }
  .copy { font-size: 12px; padding: 4px 10px; margin: 0; background: #555; }
  .copy:hover { background: #333; }
  .bar-wrap { margin-top: 12px; }
  .bar { height: 8px; border-radius: 4px; background: #e0e0e0; overflow: hidden; }
  .bar-fill { height: 100%; border-radius: 4px; transition: width 0.3s, background 0.3s; }
  .nivel { font-weight: bold; margin-top: 6px; font-size: 14px; }
  .tip { margin-top: 8px; font-size: 13px; color: #666; }
  .checks { margin-top: 10px; font-size: 13px; color: #555; display: grid; grid-template-columns: 1fr 1fr; gap: 4px; }
  .ok { color: #16a34a; }
  .no { color: #dc2626; }
</style>
</head>
<body>

<h1>🔐 Generador y Analizador de Contraseñas</h1>

<div class="card">
  <h2>Generar contraseñas desde una palabra</h2>
  <input type="text" id="palabra" placeholder="Escribe una palabra base..." maxlength="30">
  <button onclick="generar()">Generar</button>
  <div class="result" id="genResult"></div>
</div>

<div class="card">
  <h2>¿Qué tan segura es mi contraseña?</h2>
  <input type="text" id="pass" placeholder="Escribe tu contraseña..." oninput="analizar(this.value)">
  <div class="bar-wrap" id="barWrap" style="display:none">
    <div class="bar"><div class="bar-fill" id="barFill"></div></div>
    <div class="nivel" id="nivel"></div>
    <div class="checks" id="checks"></div>
    <div class="tip" id="tip"></div>
  </div>
</div>

<script>
async function generar() {
  const palabra = document.getElementById('palabra').value.trim();
  if (!palabra) return;
  const r = await fetch('/generar', { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({palabra}) });
  const data = await r.json();
  const div = document.getElementById('genResult');
  div.innerHTML = data.passwords.map(pw => `
    <div class="pw">
      <span>${pw}</span>
      <button class="copy" onclick="copiar('${pw}', this)">Copiar</button>
    </div>`).join('');
}

function copiar(text, btn) {
  navigator.clipboard.writeText(text);
  btn.textContent = '✓';
  setTimeout(() => btn.textContent = 'Copiar', 1500);
}

async function analizar(pw) {
  const wrap = document.getElementById('barWrap');
  if (!pw) { wrap.style.display = 'none'; return; }
  wrap.style.display = 'block';
  const r = await fetch('/analizar', { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({password: pw}) });
  const d = await r.json();
  const colors = {'Muy débil':'#dc2626','Débil':'#f97316','Regular':'#eab308','Fuerte':'#3b82f6','Muy fuerte':'#16a34a'};
  document.getElementById('barFill').style.width = d.score + '%';
  document.getElementById('barFill').style.background = colors[d.nivel];
  document.getElementById('nivel').style.color = colors[d.nivel];
  document.getElementById('nivel').textContent = d.nivel + ' (' + d.score + '/100)';
  document.getElementById('checks').innerHTML = d.checks.map(c =>
    `<span class="${c.ok ? 'ok' : 'no'}">${c.ok ? '✓' : '✗'} ${c.label}</span>`).join('');
  document.getElementById('tip').textContent = d.tip;
}
</script>
</body>
</html>
"""

def generar_passwords(palabra):
    leet = {'a':'@','e':'3','i':'1','o':'0','s':'$'}
    syms = '!@#$%&*_-+'
    results = []
    for _ in range(3):
        base = [leet.get(c, c.upper() if random.random()>0.5 else c) for c in palabra.lower()]
        pw = ''.join(base) + str(random.randint(10,99)) + random.choice(syms) + random.choice(syms)
        while len(pw) < 12:
            pw += random.choice(string.ascii_letters + string.digits)
        results.append(pw)
    return results

def analizar_password(pw):
    checks = [
        {'label': '12+ caracteres', 'ok': len(pw) >= 12},
        {'label': 'Mayúsculas',     'ok': bool(re.search(r'[A-Z]', pw))},
        {'label': 'Minúsculas',     'ok': bool(re.search(r'[a-z]', pw))},
        {'label': 'Números',        'ok': bool(re.search(r'\d', pw))},
        {'label': 'Símbolos',       'ok': bool(re.search(r'[!@#$%^&*()_+\-=]', pw))},
        {'label': 'Sin patrones comunes', 'ok': not any(c in pw.lower() for c in ['password','123456','qwerty','admin'])},
    ]
    score = min(sum(c['ok'] for c in checks) * 17, 100)
    niveles = [(100,'Muy fuerte'),(83,'Fuerte'),(66,'Regular'),(50,'Débil'),(0,'Muy débil')]
    nivel = next(n for s, n in niveles if score >= s)
    tips = [c['label'] for c in checks if not c['ok']]
    tip = ('💡 Falta: ' + ', '.join(tips)) if tips else '✅ ¡Contraseña muy segura!'
    return {'score': score, 'nivel': nivel, 'checks': checks, 'tip': tip}

@app.route('/')
def index(): return render_template_string(HTML)

@app.route('/generar', methods=['POST'])
def generar(): return jsonify({'passwords': generar_passwords(request.json['palabra'])})

@app.route('/analizar', methods=['POST'])
def analizar(): return jsonify(analizar_password(request.json['password']))

import os
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))
