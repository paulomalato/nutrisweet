const $ = id => document.getElementById(id);

// Botões de WhatsApp (qualquer elemento com data-zap)
document.querySelectorAll('[data-zap]').forEach(a => {
  a.href = `https://wa.me/${CFG.whatsapp}?text=${encodeURIComponent(a.dataset.zap)}`;
  a.target = '_blank'; a.rel = 'noopener';
});

// Calculadora de dose
const abas = [...document.querySelectorAll('#abas button')];
function receita() {
  const a = Math.max(0, +$('acucar').value || 0);
  $('rg').textContent = (Math.round(a / 10 * 10) / 10).toLocaleString('pt-BR') + ' g';
}
abas.forEach(b => b.onclick = () => {
  abas.forEach(x => x.setAttribute('aria-selected', x === b));
  const rec = b.dataset.g === 'receita';
  $('fixo').hidden = rec; $('rec').hidden = !rec;
  if (rec) receita();
  else { $('gr').textContent = b.dataset.g + ' g'; $('gt').textContent = 'de Nutri Sweet para ' + b.dataset.t; }
});
$('acucar').oninput = receita;

// Aparece suavemente ao rolar
const itens = document.querySelectorAll('.rev');
if ('IntersectionObserver' in window && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
  document.documentElement.classList.add('anim');
  const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { e.target.classList.add('vis'); io.unobserve(e.target); } }), { threshold: .15 });
  itens.forEach((el, i) => { el.style.transitionDelay = (i % 4) * 80 + 'ms'; io.observe(el); });
}
