const $ = id => document.getElementById(id);
const R = c => (c / 100).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' });
let prod = null, qtd = 1;

function total() { $('q').textContent = qtd; if (prod) $('total').textContent = R(prod.preco_centavos * qtd); atualizaZap(); }
function atualizaZap() {
  const f = $('f');
  const linhas = [`Olá! Quero pedir ${qtd} ${qtd > 1 ? 'unidades' : 'unidade'} de Nutri Sweet${prod ? ' ' + prod.peso : ''}${prod ? ' (' + R(prod.preco_centavos * qtd) + ')' : ''}.`];
  if (f.nome.value.trim()) linhas.push('Nome: ' + f.nome.value.trim());
  if (f.endereco.value.trim()) linhas.push('Endereço: ' + f.endereco.value.trim());
  $('zapPedido').href = `https://wa.me/${CFG.whatsapp}?text=${encodeURIComponent(linhas.join('\n'))}`;
  $('zapPedido').target = '_blank'; $('zapPedido').rel = 'noopener';
}
$('menos').onclick = () => { qtd = Math.max(1, qtd - 1); total(); };
$('mais').onclick = () => { qtd = Math.min(50, qtd + 1); total(); };
$('f').addEventListener('input', atualizaZap);

fetch('/api/produtos').then(r => r.json()).then(l => {
  prod = l[0];
  $('pnome').textContent = prod.nome + ' · ' + prod.peso;
  $('pdesc').textContent = prod.descricao;
  $('ppreco').textContent = R(prod.preco_centavos);
  total();
}).catch(() => { $('msg').className = 'erro'; $('msg').textContent = 'Não foi possível carregar o produto. Recarregue a página ou peça pelo WhatsApp.'; });
atualizaZap();

$('f').onsubmit = async e => {
  e.preventDefault();
  const m = $('msg'); m.className = ''; m.textContent = '';
  const d = Object.fromEntries(new FormData(e.target));
  let falta = false;
  [['nome', d.nome.trim().length < 2], ['telefone', d.telefone.replace(/\D/g, '').length < 10], ['endereco', d.endereco.trim().length < 8]]
    .forEach(([k, ruim]) => { e.target[k].setAttribute('aria-invalid', ruim); if (ruim && !falta) { e.target[k].focus(); falta = true; } });
  if (falta) { m.className = 'erro'; m.textContent = 'Confira os campos marcados: nome, WhatsApp com DDD e endereço completo.'; return; }
  if (!prod) return;
  $('enviar').disabled = true; m.textContent = 'Enviando…';
  d.itens = [{ produto_id: prod.id, qtd }];
  try {
    const r = await fetch('/api/pedidos', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(d) });
    const j = await r.json();
    if (!r.ok) throw new Error(j.erro);
    m.className = 'ok';
    m.textContent = `Pedido #${j.pedido} recebido (${R(j.total_centavos)}). Entraremos em contato pelo WhatsApp.`;
    e.target.reset(); qtd = 1; total();
  } catch (x) { m.className = 'erro'; m.textContent = x.message || 'Erro ao enviar. Tente de novo.'; }
  $('enviar').disabled = false;
};
