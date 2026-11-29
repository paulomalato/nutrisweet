"""Nutri Sweet - servidor (só biblioteca padrão do Python 3, sem instalar nada).
Rodar:  ADMIN_TOKEN=minha-senha python3 server.py   ->  http://localhost:8000
"""
import json, os, re, sqlite3, mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).parent
PUBLIC = ROOT / "public"
DB = ROOT / "loja.db"
ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN", "troque-esta-senha")
PORT = int(os.environ.get("PORT", 8000))
import time
RATE = {}  # ip -> horários dos últimos pedidos (anti-spam)

def db():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c

def init():
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS produtos(id INTEGER PRIMARY KEY, nome TEXT, descricao TEXT,
            peso TEXT, preco_centavos INTEGER, ativo INTEGER DEFAULT 1);
        CREATE TABLE IF NOT EXISTS pedidos(id INTEGER PRIMARY KEY AUTOINCREMENT, criado TEXT DEFAULT CURRENT_TIMESTAMP,
            nome TEXT, telefone TEXT, endereco TEXT, obs TEXT, total_centavos INTEGER, status TEXT DEFAULT 'novo');
        CREATE TABLE IF NOT EXISTS itens(pedido_id INTEGER, produto_id INTEGER, qtd INTEGER, preco_centavos INTEGER);
        """)
        if not c.execute("SELECT 1 FROM produtos").fetchone():
            # AJUSTE O PREÇO AQUI (em centavos)
            c.execute("INSERT INTO produtos(nome,descricao,peso,preco_centavos) VALUES(?,?,?,?)",
                ("Nutri Sweet", "Adoçante em pó, zero açúcar. Dilua em café, chá, sucos e receitas.", "100 g", 1490))

class H(BaseHTTPRequestHandler):
    def send(self, code, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        if ctype.startswith("image"): self.send_header("Cache-Control", "public, max-age=86400")
        self.end_headers()
        self.wfile.write(data)

    def admin_ok(self):
        return self.headers.get("X-Admin-Token") == ADMIN_TOKEN

    def do_GET(self):
        p = self.path.split("?")[0]
        if p == "/api/produtos":
            with db() as c:
                return self.send(200, [dict(r) for r in c.execute("SELECT * FROM produtos WHERE ativo=1")])
        if p == "/api/pedidos":
            if not self.admin_ok(): return self.send(401, {"erro": "Senha inválida."})
            with db() as c:
                peds = [dict(r) for r in c.execute("SELECT * FROM pedidos ORDER BY id DESC")]
                for o in peds:
                    o["itens"] = [dict(r) for r in c.execute(
                        "SELECT i.qtd,i.preco_centavos,p.nome FROM itens i JOIN produtos p ON p.id=i.produto_id WHERE pedido_id=?", (o["id"],))]
            return self.send(200, peds)
        f = PUBLIC / ("index.html" if p == "/" else p.lstrip("/"))
        if p == "/admin": f = PUBLIC / "admin.html"
        if f.is_file() and PUBLIC in f.resolve().parents:
            return self.send(200, f.read_bytes(), mimetypes.guess_type(f.name)[0] or "application/octet-stream")
        self.send(404, {"erro": "Não encontrado."})

    def body(self):
        try: return json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        except Exception: return None

    def do_POST(self):
        d = self.body()
        if d is None: return self.send(400, {"erro": "JSON inválido."})
        if self.path == "/api/pedidos":
            ip = self.client_address[0]; agora = time.time()
            RATE[ip] = [t for t in RATE.get(ip, []) if agora - t < 600]
            if len(RATE[ip]) >= 5: return self.send(429, {"erro": "Muitos pedidos seguidos. Tente de novo em alguns minutos."})
            RATE[ip].append(agora)
            nome, tel, end = (str(d.get(k, "")).strip() for k in ("nome", "telefone", "endereco"))
            if len(nome) < 2 or len(re.sub(r"\D", "", tel)) < 10 or len(end) < 8:
                return self.send(400, {"erro": "Preencha nome, WhatsApp com DDD e endereço completo."})
            itens = d.get("itens") or []
            with db() as c:
                total, linhas = 0, []
                for it in itens:
                    try: pid, q = int(it["produto_id"]), int(it["qtd"])
                    except Exception: return self.send(400, {"erro": "Itens inválidos."})
                    pr = c.execute("SELECT * FROM produtos WHERE id=? AND ativo=1", (pid,)).fetchone()
                    if not pr or not 1 <= q <= 50: return self.send(400, {"erro": "Produto ou quantidade inválidos."})
                    total += pr["preco_centavos"] * q   # preço sempre vem do servidor
                    linhas.append((pid, q, pr["preco_centavos"]))
                if not linhas: return self.send(400, {"erro": "Carrinho vazio."})
                cur = c.execute("INSERT INTO pedidos(nome,telefone,endereco,obs,total_centavos) VALUES(?,?,?,?,?)",
                                (nome, tel, end, str(d.get("obs", ""))[:300], total))
                c.executemany("INSERT INTO itens VALUES(?,?,?,?)", [(cur.lastrowid, *l) for l in linhas])
            return self.send(201, {"pedido": cur.lastrowid, "total_centavos": total})
        if self.path == "/api/pedidos/status":
            if not self.admin_ok(): return self.send(401, {"erro": "Senha inválida."})
            if d.get("status") not in ("novo", "pago", "enviado", "cancelado"): return self.send(400, {"erro": "Status inválido."})
            with db() as c: c.execute("UPDATE pedidos SET status=? WHERE id=?", (d["status"], d.get("id")))
            return self.send(200, {"ok": True})
        self.send(404, {"erro": "Não encontrado."})

if __name__ == "__main__":
    init()
    print(f"Loja no ar: http://localhost:{PORT}  |  Admin: /admin")
    ThreadingHTTPServer(("0.0.0.0", PORT), H).serve_forever()
