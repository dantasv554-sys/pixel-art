// Ajudante offline do PIXEL ART.
// Na primeira visita guarda o app no aparelho; depois ele abre mesmo sem internet.
//
// Cuidados, porque vários sites do mesmo usuário dividem o endereço seu-usuario.github.io:
// - os nomes dos guardados levam o prefixo do app E a pasta onde ele está publicado,
//   então este ajudante só apaga o que é dele (nunca o de outro app, nem o de outra cópia do PIXEL ART);
// - só guarda a página do app quando ela chegou inteira e certa (nada de página de erro, 404 ou redirecionamento);
// - a versão é trocada sozinha pela publicação do GitHub (o número do envio); localmente fica 'dev'.
const PASTA = new URL(self.registration.scope).pathname;
const PREFIXO = 'pixelart:' + PASTA + ':';
const VERSAO = PREFIXO + 'dev';
const ANTIGOS = ['pixelart-v1', 'pixelart-v2']; // nomes usados pelas versões antigas deste ajudante
const UM_DIA = 864e5;
const ARQUIVOS = [
  './', './index.html', './manifest.json',
  './icons/icon-192.png', './icons/icon-512.png', './icons/icon-maskable-512.png',
  './icons/apple-touch-icon.png', './icons/favicon-32.png',
];

self.addEventListener('install', e => {
  // cache:'reload' busca na internet de verdade, sem reaproveitar cópia velha do navegador
  e.waitUntil(caches.open(VERSAO)
    .then(c => c.addAll(ARQUIVOS.map(u => new Request(u, { cache: 'reload' }))))
    .then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil(
    caches.keys()
      .then(ks => Promise.all(ks.filter(k => (k.startsWith(PREFIXO) && k !== VERSAO) || ANTIGOS.includes(k)).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

const ehOApp = url => { const p = new URL(url).pathname; return p === PASTA || p === PASTA + 'index.html'; };
const boa = r => r && r.ok && r.type === 'basic' && !r.redirected;

self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET' || new URL(req.url).origin !== location.origin) return;
  if (req.mode === 'navigate') {
    if (!ehOApp(req.url)) return; // outra página do mesmo site: não é com este ajudante
    // a página do app: tenta a versão mais nova na internet; sem internet (ou se o servidor
    // respondeu com erro), usa a guardada, que é a última que chegou certa
    e.respondWith(
      fetch(req).then(r => {
        if (boa(r)) { const copia = r.clone(); caches.open(VERSAO).then(c => c.put('./index.html', copia)); return r; }
        return caches.match('./index.html').then(g => g || r);
      }).catch(() => caches.match('./index.html').then(g => g || Response.error()))
    );
    return;
  }
  // ícones, manifesto e o resto: responde com o guardado (rápido, funciona sem internet). Se a cópia guardada tem
  // mais de um dia, busca por trás a versão do servidor e troca o guardado se ela chegou certa: assim um ícone novo
  // aparece na visita seguinte mesmo quando a versão do ajudante não muda (publicação pelo "jeito simples"), sem
  // gastar uma requisição a mais por visita.
  e.respondWith(caches.match(req).then(g => {
    const idade = g ? Date.now() - (Date.parse(g.headers.get('date')) || 0) : Infinity;
    if (idade < UM_DIA) return g;
    const daRede = fetch(req).then(r => { if (boa(r)) { const copia = r.clone(); return caches.open(VERSAO).then(c => c.put(req, copia)).then(() => r); } return r; });
    e.waitUntil(daRede.then(() => {}, () => {}));
    return g || daRede;
  }));
});
