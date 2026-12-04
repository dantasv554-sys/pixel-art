"""Fluxos do PIXEL ART que não são "ler uma imagem": montagem até o fim, projeto em arquivo,
limites de tamanho, memória, troca de imagem com desfazer, janelas, acessibilidade e o ajudante offline.

Usa só os exemplos do próprio app e imagens geradas aqui mesmo (nada de fora).
O ajudante offline é testado num site de mentira que roda aqui mesmo (127.0.0.1), com falhas de propósito.

    python fluxos.py

Precisa de: pip install -r tests/requisitos.txt   e   python -m playwright install chromium
Outro navegador: PIXELART_BROWSER=firefox (ou webkit), depois de instalar ele no playwright.
"""
import base64, collections, contextlib, functools, http.server, importlib.util, json, os, pathlib, re, shutil, struct, sys, tempfile, threading, time, zlib
from playwright.sync_api import sync_playwright
import navegador

AQUI = pathlib.Path(__file__).resolve().parent
PASTA_APP = navegador.app_de_teste()  # cópia carimbada, igual à publicada
APP = (PASTA_APP / 'index.html').as_uri()
TMP = pathlib.Path(tempfile.mkdtemp(prefix='pixelart-'))
resultados = []


def png(w, h, cor):
    """PNG simples, sem depender de biblioteca de imagem: cor(x, y) -> (r, g, b)"""
    linhas = b''.join(b'\x00' + bytes(v for x in range(w) for v in cor(x, y)) for y in range(h))
    pedaco = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    return (b'\x89PNG\r\n\x1a\n' + pedaco(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
            + pedaco(b'IDAT', zlib.compress(linhas)) + pedaco(b'IEND', b''))


def arquivo(nome, dados):
    p = TMP / nome; p.write_bytes(dados); return str(p)


def confere(nome, ok, detalhe=''):
    resultados.append(ok)
    print(f'  {"ok    " if ok else "FALHOU"} {nome}' + (f'  ({detalhe})' if detalhe else ''))


def nova_pagina(nav, js_extra=None, **kw):
    # as conferências em português rodam com o navegador em português (a parte em inglês muda isso)
    kw.setdefault('locale', 'pt-BR')
    ctx = nav.new_context(accept_downloads=True, **kw)
    ctx.add_init_script(VIGIA_CSP)
    if js_extra: ctx.add_init_script(js_extra)
    pg = ctx.new_page(); erros = []
    pg.on('pageerror', lambda e: erros.append(str(e)[:200]))
    # Com um ouvinte fixo, o Playwright deixa a interceptação do seletor de arquivo ligada o tempo todo. Sem ele, cada
    # expect_file_chooser liga a interceptação na hora, e um Enter apertado logo em seguida às vezes chega antes dela:
    # o seletor abre "de verdade" (e some, sem tela) e o teste falha por acaso (1 em 3 vezes, medido num laço).
    pg.on('filechooser', lambda fc: None)
    pg.goto(APP); pg.wait_for_timeout(300)
    pg.evaluate("store('molde-craft','quad'); applyCraft('quad'); $('craftPick').hidden=true")
    return ctx, pg, erros


def tela(pg, nome):
    if pg.evaluate('scr()') != nome:
        pg.click(f'.stepsnav button[data-go={nome}]'); pg.wait_for_timeout(300)
        # voltar de tela faz o histórico do navegador voltar junto, e isso termina depois (de forma assíncrona):
        # espera terminar, pra próxima conferência começar com a tela parada
        navegador.esperar(pg, 'NAV.skip===0', 5000)


def abrir_imagem(pg, caminho):
    tela(pg, 'escolher'); pg.evaluate("$('pickErr').textContent=''")
    with pg.expect_file_chooser() as fc: pg.click('#openBtn')
    fc.value.set_files(caminho)
    navegador.esperar(pg, "scr()==='ajustar' || $('pickErr').textContent", timeout=60000)


def abrir_projeto(pg, caminho):
    tela(pg, 'escolher')
    with pg.expect_file_chooser() as fc: pg.click('#projOpenBtn')
    fc.value.set_files(caminho); pg.wait_for_timeout(2000)


@contextlib.contextmanager
def secao(nome):
    """Um problema inesperado numa parte vira uma falha anotada, e as outras partes continuam rodando."""
    print(nome)
    try:
        yield
    except Exception as e:
        confere(f'a parte "{nome}" rodou até o fim', False, (str(e).strip().splitlines() or [''])[0][:200])


# anota toda vez que a política de segurança (CSP) barrar alguma coisa
VIGIA_CSP = "window.__csp=[]; document.addEventListener('securitypolicyviolation', e => window.__csp.push(e.violatedDirective + ' ' + (e.blockedURI || '')))"

# O Safari em janela anônima (e o WebKit numa sessão que não grava em disco, como a dos testes) não aceita Blob
# no banco do aparelho: a transação é desfeita ("Error preparing Blob/File data to be stored in object store").
# Aqui o mesmo comportamento é imitado em qualquer navegador, pra conferir que o app se vira sem ele.
SEM_BLOB = """(() => { const put = IDBObjectStore.prototype.put;
  IDBObjectStore.prototype.put = function (v, ...a) {
    if (v && v.src instanceof Blob) { const r = put.call(this, Object.assign({}, v, {src: null}), ...a); this.transaction.abort(); return r; }
    return put.call(this, v, ...a); }; })()"""

# desenho completo × só a camada de cima redesenhada sobre a cópia da grade:
# [pixels diferentes, maior diferença, pixels com diferença que dá pra ver (mais de 40 níveis de 255)]
COMPARA_LEVE = """(()=>{ S.count=[[1,1],[2,2]]; S.kc=[1,3]; const cv=$('cv'), x=cv.getContext('2d'), ler=()=>x.getImageData(0,0,cv.width,cv.height).data;
  const dif=(P,Q)=>{ let px=0, mx=0, ve=0; for(let i=0;i<P.length;i+=4){ let m=0; for(let k=0;k<4;k++) m=Math.max(m,Math.abs(P[i+k]-Q[i+k])); if(m){ px++; mx=Math.max(mx,m); if(m>40) ve++; } } return [px, mx, ve]; };
  draw(); const A=ler(); drawLight(); drawLight(); const B=ler(); drawLight(); const C=ler();
  return {cheio:dif(A,B), deNovo:dif(B,C), pixels:cv.width*cv.height, baseOk:S._baseOk}; })()"""

# texto em português que sobrou na tela (texto, rótulos e dicas), pra conferir o app em inglês
SOBRA_PT = """(() => {
  const PT = /[ãõçáéíóúâêôà]|\\b(não|você|pra|com|uma|um|seu|sua|ou|da|das|dos|na|nas|nos|em|de|cores?|imagem|gráfico|projetos?|montar|linhas?|colunas?|etapas?|trechos?|dúvidas?|quadradinhos?|salvar|abrir|toque|clique|aqui|ajuda|tela|fundo|contorno|vazios?|pronto|desfazer|apagar|trocar|guardar|mais|menos|sem)\\b/i;
  const fora = n => n.closest && n.closest('#langBtn, script, style, #srcname');
  const achou = [];
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT);
  for (let n = w.currentNode; n; n = w.nextNode()) {
    if (n.nodeType === 3) { if (PT.test(n.nodeValue) && !fora(n.parentElement)) achou.push(n.nodeValue.trim().slice(0, 60)); continue; }
    if (fora(n)) continue;
    for (const a of ['aria-label', 'title', 'alt', 'aria-roledescription', 'aria-valuetext', 'placeholder'])
      if (n.hasAttribute(a) && PT.test(n.getAttribute(a))) achou.push(a + '=' + n.getAttribute(a).slice(0, 60));
  }
  return [...new Set(achou)];
})()"""


CONTRASTE = """(sel, fundoSel) => { const rgb = c => c.match(/[\\d.]+/g).slice(0, 3).map(Number);
    const L = ([r, g, b]) => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }; return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); };
    const a = L(rgb(getComputedStyle(document.querySelector(sel)).color)), b = L(rgb(getComputedStyle(document.querySelector(fundoSel)).backgroundColor));
    return Math.round((Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05) * 100) / 100; }"""


NOME_X_TEXTO = """(()=>{ const out=[]; const palavras=t=>(t.toLowerCase().match(/[\\p{L}\\p{N}]+/gu)||[]);
  document.querySelectorAll('button,summary,[role=button],a,[role=progressbar]').forEach(b=>{ if(!b.offsetParent) return; const al=b.getAttribute('aria-label'); if(!al) return;
    const c=b.cloneNode(true); c.querySelectorAll('[aria-hidden=true]').forEach(e=>e.remove());
    const w=[]; const tw=document.createTreeWalker(c,NodeFilter.SHOW_TEXT); while(tw.nextNode()) w.push(...palavras(tw.currentNode.textContent));
    const n=palavras(al); let i=0; for(const x of n){ if(x===w[i]) i++; } if(w.length && i<w.length) out.push((b.id||b.className)+': ['+al+'] x ['+w.join(' ')+']'); });
  return out; })()"""


def focado(pg):
    return pg.evaluate("(()=>{ const a=document.activeElement; return a ? (a.id || a.dataset.a || a.tagName) : null; })()")


def tab_preso(pg, janela, vezes=6):
    ok = True
    for _ in range(vezes):
        pg.keyboard.press('Tab'); ok &= pg.evaluate(f"$('{janela}').contains(document.activeElement)")
    return ok


ABERTO = "typeof S==='object' && !!document.getElementById('file') && !!document.getElementById('cv')"


class SiteDeTeste(http.server.SimpleHTTPRequestHandler):
    """Publica o app em /pixelart/ (como em seu-usuario.github.io/pixelart/) e um vizinho em /vizinho.
    modo: 'normal', 'erro' (responde 500 em tudo) ou 'fora' (fecha a conexão sem responder = sem internet)."""
    modo = 'normal'
    icone_novo = False  # o servidor passa a mandar outro ícone (pra ver se o guardado é atualizado)
    contagem = collections.Counter()  # quantas vezes cada endereço chegou no servidor

    def date_time_string(self, timestamp=None):
        if self.path.endswith('favicon-32.png'):  # o ícone vem "de dois dias atrás": a cópia guardada já está velha
            timestamp = time.time() - 2 * 86400
        return super().date_time_string(timestamp)

    def log_message(self, *a): pass

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store'); super().end_headers()

    def do_GET(self):
        SiteDeTeste.contagem[self.path] += 1
        if self.path.startswith('/vizinho'):
            corpo = b'<!doctype html><meta charset="utf-8"><title>vizinho</title><p>outro app do mesmo site'
            self.send_response(200); self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(corpo))); self.end_headers(); self.wfile.write(corpo); return
        if not self.path.startswith('/pixelart/'):
            return self.send_error(404)
        if SiteDeTeste.icone_novo and self.path.endswith('/icons/favicon-32.png'):
            corpo = b'ICONE-NOVO'
            self.send_response(200); self.send_header('Content-Type', 'image/png')
            self.send_header('Content-Length', str(len(corpo))); self.end_headers(); self.wfile.write(corpo); return
        if SiteDeTeste.modo == 'fora':
            self.close_connection = True; return
        if SiteDeTeste.modo == 'erro':
            return self.send_error(500, 'servidor com problema')
        self.path = self.path[len('/pixelart'):]
        return super().do_GET()


def estado(pg):
    return pg.evaluate("({C:S.C, R:S.R, grade:S.cells.flat().join(','), cores:S.colors.map(c=>hex(c.rgb)+'|'+(c.custom||'')).join(';'), etapa:S.step, tela:scr()})")


def main():
    with sync_playwright() as pw:
        nav = navegador.abrir(pw)
        print(f'(navegador: {navegador.NAVEGADOR})')
        ctx, pg, erros = nova_pagina(nav)

        with secao('Montagem até o fim'):
            pg.locator('.excard').nth(0).click(); navegador.esperar(pg, "scr()==='ajustar'")
            pg.click('#goMontar'); pg.wait_for_timeout(700)
            confere('o card de parabéns escondido fica fora do Tab', pg.evaluate("$('done').inert === true"))
            pg.evaluate('S.step=S.order.length-1; renderAll()'); pg.click('#next'); pg.wait_for_timeout(1200)
            card = pg.evaluate("$('done').classList.contains('show')")
            confere('com o card aberto, o resto da página fica isolado (nem Tab, nem leitor de tela, nem clique)',
                    pg.evaluate("document.querySelector('main').inert && $('mbar').inert && !$('done').inert"))
            barra = pg.evaluate("parseFloat($('barFill').style.width)")
            confere('o card de parabéns aparece quando a última cor aparece', card)
            confere('a barra ainda não diz 100% antes de "Terminei"', barra < 100, f'{barra}%')
            foco = pg.evaluate("document.activeElement && document.activeElement.id")
            modal = pg.evaluate("$('done').getAttribute('aria-modal')") == 'true'
            confere('o card é uma janela: o foco vai pra ele e o Tab não sai dele', modal and foco == 'doneClose' and tab_preso(pg, 'done'), f'foco em {foco}')
            aria = pg.evaluate("[$('barWrap').getAttribute('role'), $('barWrap').getAttribute('aria-valuenow'), $('mProg').getAttribute('role')]")
            confere('as barras de progresso são anunciadas como barra, com o mesmo número', aria[0] == 'progressbar' == aria[2] and float(aria[1]) == barra, str(aria))
            pg.keyboard.press('Escape'); pg.wait_for_timeout(300)
            volta = pg.evaluate("document.activeElement && document.activeElement.id")
            pg.evaluate('S.step=S.order.length-1; renderAll()'); pg.click('#next'); pg.wait_for_timeout(60)
            pg.keyboard.press('Tab'); antes = focado(pg); pg.wait_for_timeout(700)  # o card põe o foco no Fechar aos 400 ms
            confere('quem já andou com o Tab dentro do card não tem o foco puxado de volta', antes == focado(pg) == 'doneAgain', f'{antes} -> {focado(pg)}')
            pg.keyboard.press('Escape'); pg.wait_for_timeout(300)
            # no fim o ▶ fica desligado (não aceita foco): o foco vai pro ◀ ao lado
            confere('fechar o card devolve o foco pros botões de etapa (não fica preso no card escondido)', volta == 'prev' and not pg.evaluate("$('done').classList.contains('show')"), f'foco em {volta}')
            pg.evaluate('S.step=S.order.length-1; renderAll()'); pg.click('#next'); pg.wait_for_timeout(900)
            pg.mouse.click(8, 700); pg.wait_for_timeout(500)
            confere('um toque fora do card fecha ele (e a página volta a responder)',
                    not pg.evaluate("$('done').classList.contains('show')") and not pg.evaluate("document.querySelector('main').inert"))
            pg.click('button.hlp[data-h=ordem]'); pg.wait_for_timeout(150)
            ligada = pg.evaluate("[document.querySelector('button.hlp[data-h=ordem]').getAttribute('aria-describedby'), !$('tip').hidden]")
            pg.keyboard.press('Escape'); pg.wait_for_timeout(150)
            solta = pg.evaluate("document.querySelector('button.hlp[data-h=ordem]').getAttribute('aria-describedby')")
            confere('a ajuda "?" fica ligada ao botão enquanto aberta (o leitor de tela lê junto)', ligada == ['tip', True] and solta is None, f'{ligada} / {solta}')
            titulos = pg.evaluate("[...document.querySelectorAll('h2')].map(h=>h.textContent.trim())")
            confere('as seções têm títulos de verdade (h2) pra quem navega por título',
                    all(any(t.startswith(x) for t in titulos) for x in ('Meus projetos', 'Ou experimente', 'Cores, na ordem')), '; '.join(titulos))
            pg.evaluate('saveProject()'); pg.wait_for_timeout(500); tela(pg, 'escolher')
            txt = pg.locator('.proj .pi').first.inner_text()
            confere('a lista mostra "Última cor", não "Pronto"', txt.startswith('Última cor'), txt[:30])
            tela(pg, 'montar'); pg.evaluate('S.step=S.order.length-1; renderAll()'); pg.click('#next'); pg.wait_for_timeout(1200)
            pg.click('#doneFinish'); pg.wait_for_timeout(800)
            confere('"Terminei a peça" leva a barra a 100% (e o número anunciado também)', pg.evaluate("$('barFill').style.width") == '100%' and pg.evaluate("$('barWrap').getAttribute('aria-valuenow')") == '100')
            tela(pg, 'escolher'); txt = pg.locator('.proj .pi').first.inner_text()
            confere('e a lista passa a dizer "✓ Pronto"', txt.startswith('✓ Pronto'), txt[:30])

        with secao('Lista de cores pelo teclado'):
            tela(pg, 'montar'); pg.evaluate("S.step=0; renderAll()")
            estrutura = pg.evaluate("""[document.querySelectorAll('#clist button button, #clist [role=button] button').length,
                $('clist').tagName, [...$('clist').children].every(r=>r.tagName==='LI')]""")
            confere('nenhum botão dentro de outro: uma lista numerada de verdade (ol/li), com botões lado a lado', estrutura == [0, 'OL', True], str(estrutura))
            pg.evaluate("S.hidden.add(S.order[1]); renderAll()")
            olho = pg.evaluate("""[...document.querySelectorAll('#clist [data-a=eye]')].slice(0,2).map(b=>b.getAttribute('aria-pressed'))""")
            ctr = pg.evaluate(f"({CONTRASTE})('#clist .crow:nth-child(2) .mini.off', '.card')")
            confere('o ◉ diz ao leitor de tela se a cor está escondida, e o "escondida" tem contraste de pelo menos 3:1',
                    olho == ['false', 'true'] and ctr >= 3, f'{olho}, contraste {ctr}:1')
            pg.evaluate("S.hidden.clear(); renderAll()")
            antes = pg.evaluate("S.order.slice()")
            pg.locator('#clist .crow').nth(1).locator('[data-a=up]').focus(); pg.keyboard.press('Enter'); pg.wait_for_timeout(200)
            depois = pg.evaluate("[S.order.slice(), S.step, document.activeElement.dataset.a, +document.activeElement.closest('.crow').dataset.ci]")
            confere('Enter no ▲ sobe a cor (antes pulava de etapa) e o foco fica no ▲ da mesma cor',
                    depois[0][0] == antes[1] and depois[0][1] == antes[0] and depois[1] == 0 and depois[2] == 'up' and depois[3] == antes[1], str(depois))
            pg.keyboard.press('Space'); pg.wait_for_timeout(200)
            confere('Espaço também funciona e o foco continua no lugar', pg.evaluate("S.order[0]") == antes[1] and focado(pg) == 'up')
            pg.locator('#clist .crow').nth(0).locator('[data-a=ren]').focus(); pg.keyboard.press('Enter'); pg.wait_for_timeout(150)
            pg.keyboard.press('Control+A'); pg.keyboard.type('Meu azul'); pg.keyboard.press('Enter'); pg.wait_for_timeout(200)
            confere('renomear pelo teclado: ✎, digitar, Enter (e o foco volta pro ✎)',
                    pg.evaluate("S.colors[S.order[0]].custom") == 'Meu azul' and focado(pg) == 'ren')
            pg.evaluate("S.step=S.order.length-1; renderAll()")
            pg.locator('#clist .crow').last.locator('.cmain').focus(); pg.keyboard.press('Enter'); pg.wait_for_timeout(900)
            confere('Enter na última cor da lista mostra o card de parabéns, igual ao clique', pg.evaluate("$('done').classList.contains('show')"))
            pg.keyboard.press('Escape'); pg.wait_for_timeout(300)
            confere('e ao fechar o foco volta pra linha de onde veio', focado(pg) == 'go')

        with secao('Gráfico pelo teclado'):
            pg.evaluate("S.step=0; S.kc=null; renderAll()")
            confere('o gráfico tem uma descrição pra leitor de tela', pg.evaluate("$('cv').getAttribute('aria-label')").startswith('Gráfico de'))
            pg.evaluate("window.__pm=[]; $('cv').addEventListener('pointermove', e => __pm.push([e.isTrusted, e.clientX, e.clientY]))")
            pg.focus('#cv'); pg.keyboard.press('ArrowRight'); pg.keyboard.press('ArrowDown'); pg.wait_for_timeout(100)
            info = pg.evaluate("[$('info').textContent, $('cvLive').textContent, S.step]")
            pm = pg.evaluate('__pm')
            confere('as setas andam pelos quadradinhos e dizem onde estão (sem trocar a etapa)',
                    info[0].startswith('Linha 2, coluna 2:') and info[1] == info[0] and info[2] == 0, str(info) + (f' · pointermove sem mexer o mouse: {pm}' if pm else ''))
            pg.keyboard.press('End'); fim = pg.evaluate("$('info').textContent")
            confere('End vai pro fim da linha', fim.startswith(f"Linha 2, coluna {pg.evaluate('S.C')}:"), fim[:30])
            pg.keyboard.press('Home'); pg.keyboard.press('c'); pg.wait_for_timeout(100)
            confere('C marca o quadradinho na contagem', pg.evaluate("S.count && S.count.length") == 1)
            pg.evaluate("S.count=null; updateRulerUI(); draw()")
            pg.focus('#zoom')
            for _ in range(8):
                if pg.evaluate("document.activeElement===$('cv')"): break
                pg.keyboard.press('Tab')
            dica = pg.evaluate("$('info').textContent")
            confere('chegando pelo Tab, a dica das teclas aparece na tela (não só pro leitor de tela)', dica.startswith('⌨️') and 'R mede' in dica, dica[:40])
            n0 = pg.evaluate("S.rulers.length")
            pg.keyboard.press('Home'); pg.keyboard.press('r'); pg.keyboard.press('ArrowRight'); pg.keyboard.press('ArrowRight'); pg.keyboard.press('ArrowRight'); pg.keyboard.press('r')
            regua = pg.evaluate("[S.rulers.length, $('info').textContent]")
            confere('R no começo e R no fim fazem uma régua pelo teclado', regua[0] == n0 + 1 and 'régua' in regua[1], regua[1][:60])
            # No WebKit, a régua desenhada sobre a cópia da grade sai com a suavização das bordas um pouco diferente
            # (no WebKit 26: uns 20 pixels, até 11 níveis de cor de 255; no 27: uns 70 pixels, até 23), sem acumular.
            # No Chromium e no Firefox sai igual, bit a bit. A conta exige que a diferença não dê pra ver: nenhum pixel
            # com mais de 40 níveis e no máximo 1% dos pixels. Um defeito de verdade passa longe disso (régua faltando:
            # ~1900 pixels, até 209 níveis; um pixel fora do lugar: ~700 pixels, até 229; desenhada duas vezes: ~2900).
            comp = pg.evaluate(COMPARA_LEVE)
            px, mx, ve = comp['cheio']
            confere('redesenhar só a camada de cima (régua, contagem, cursor) dá o mesmo desenho (sem diferença que dê pra ver)',
                    comp['baseOk'] and ve == 0 and px <= comp['pixels'] * 0.01, f"{px} pixels diferentes, até {mx} níveis")
            confere('e redesenhar de novo dá exatamente o mesmo (nada se acumula)', comp['deNovo'] == [0, 0, 0], str(comp['deNovo']))
            pg.keyboard.press('Escape'); pg.wait_for_timeout(100)
            confere('Esc apaga as medidas', pg.evaluate("!S.rulers.length && !S.count"))
            # corrigir um quadradinho no Editar, só com o teclado
            tela(pg, 'ajustar'); pg.click('#editBtn'); pg.wait_for_timeout(200)
            alvo = pg.evaluate("(()=>{ const v=S.cells[1][0]; const k=S.order.find(i=>i!==v); S.edit.color=k; return k; })()")
            pg.focus('#cv'); pg.keyboard.press('Home'); pg.keyboard.press('Enter'); pg.wait_for_timeout(150)
            confere('Enter pinta o quadradinho quando o Editar está ligado', pg.evaluate("S.cells[1][0]") == alvo)
            pg.click('#edUndo'); pg.click('#edClose'); pg.wait_for_timeout(200)
            # passo a passo por trechos: Enter num trecho da cor atual pula pra ele
            tela(pg, 'montar')
            t = pg.evaluate("""(()=>{ $('runMode').checked=true; S.step=1; S.seg=0; renderAll(); const RN=runsOf(S.order[0]);
                const i=RN.idx.findIndex(v=>v>0); if(i<0) return null; S.kc=[Math.floor(i/S.C), i%S.C]; return RN.idx[i]; })()""")
            pg.focus('#cv'); pg.keyboard.press('Enter'); pg.wait_for_timeout(150)
            confere('Enter num trecho da cor atual pula pra ele (como o clique)', t is not None and pg.evaluate("S.seg") == t, f'trecho {t}')
            pg.evaluate("$('runMode').checked=false; S.step=0; renderAll()")
            # o Safari manda "pointermove" sem o mouse ter mexido quando a página muda embaixo dele (imitado aqui):
            # o cursor do teclado não pode perder a linha de informação pra casa embaixo do mouse parado
            pg.locator('#cv').scroll_into_view_if_needed(); caixa = pg.locator('#cv').bounding_box()
            mx_, my_ = round(caixa['x'] + 30), round(caixa['y'] + 30)
            pg.mouse.move(mx_, my_); pg.wait_for_timeout(50); pelo_mouse = pg.evaluate("$('info').textContent")
            pg.evaluate("S.kc=[5,5]"); pg.focus('#cv'); pg.keyboard.press('ArrowDown'); pg.wait_for_timeout(50); teclado = pg.evaluate("$('info').textContent")
            pg.evaluate(f"$('cv').dispatchEvent(new PointerEvent('pointermove', {{pointerType:'mouse', clientX:{mx_}, clientY:{my_}, bubbles:true}}))")
            depois = pg.evaluate("$('info').textContent")
            pg.mouse.move(mx_ + 40, my_); pg.wait_for_timeout(50); mexeu = pg.evaluate("$('info').textContent")
            confere('mouse parado em cima do gráfico não rouba a informação do cursor do teclado (e mexer o mouse mostra a casa dele)',
                    teclado.startswith('Linha 7, coluna 6') and depois == teclado and mexeu not in (teclado, pelo_mouse),
                    f'{pelo_mouse[:22]} / {teclado[:22]} / {depois[:22]} / {mexeu[:22]}')
            pg.mouse.move(0, 0); pg.keyboard.press('Escape'); pg.evaluate("S.kc=null; renderAll()")

        with secao('Gráfico em texto'):
            pg.evaluate("document.querySelectorAll('details.grp').forEach(d=>d.open=true)")
            with pg.expect_download() as dl: pg.click('#expRows')
            texto = pathlib.Path(dl.value.path()).read_text(encoding='utf-8-sig')
            C, R = pg.evaluate("[S.C, S.R]")
            linhas = [l for l in texto.splitlines() if l.startswith('Linha ')]
            def soma(l):
                corpo = l.split(': ', 1)[1]
                return C if corpo == 'vazia' else sum(int(p.split(' ', 1)[0]) for p in corpo.split(', '))
            confere('uma linha de texto pra cada linha do gráfico, e cada uma soma a largura inteira',
                    len(linhas) == R and all(soma(l) == C for l in linhas), f'{len(linhas)} linhas, gráfico {C}×{R}')
            confere('com as cores na ordem de montagem no começo', pg.evaluate("cname(S.colors[S.order[0]])") in texto.split('Linha 1:')[0])

        with secao('Auditoria de dezembro: teclado, avisos e leitor de tela'):
            ctxA, pA, errosA = nova_pagina(nav)
            pA.locator('.excard').nth(0).click(); navegador.esperar(pA, "scr()==='ajustar'")
            vt = pA.evaluate("['cvW','cvK','tol','zoom','manPv','cmpPos'].map(id=>$(id).getAttribute('aria-valuetext'))")
            confere('os controles deslizantes dizem o valor com a unidade (aria-valuetext), e o número visível fica fora da leitura',
                    vt[0].endswith('de largura') and vt[1].endswith('cores') and all(vt) and pA.evaluate("[...document.querySelectorAll('.val')].every(v=>v.getAttribute('aria-hidden')==='true')"), str(vt))
            escalas = pA.evaluate("[$('tol').getAttribute('aria-valuetext'), $('cvClean').getAttribute('aria-valuetext')]")
            confere('controles sem unidade dizem a escala ("12, de 8 a 80", "nível 3 de 8")', escalas == ['12, de 8 a 80', 'nível 3 de 8'], str(escalas))
            # o gráfico em texto já no Ajustar (é onde se confere a leitura)
            pA.focus('#cv'); pA.keyboard.press('Tab'); aj = focado(pA); pA.keyboard.press('Enter'); pA.wait_for_timeout(200)
            confere('no Ajustar também: depois do gráfico, o botão "Ver o gráfico em texto" abre o texto logo embaixo do gráfico',
                    aj == 'cvTxt' and focado(pA) == 'rowsView' and pA.evaluate("$('rowsView').parentElement.id==='rightCol' && $('rowsView').textContent.includes('Linha 1:')"), f'{aj} -> {focado(pA)}')
            pA.evaluate("$('tol').value=30; $('tol').dispatchEvent(new Event('input',{bubbles:true}))"); pA.wait_for_timeout(600)
            pA.evaluate("$('seeRows').click()")
            pA.evaluate("$('cvW').value=60; $('cvW').dispatchEvent(new Event('input',{bubbles:true}))")
            confere('e acompanham quando o valor muda', pA.evaluate("$('cvW').getAttribute('aria-valuetext')").startswith('60 '), pA.evaluate("$('cvW').getAttribute('aria-valuetext')"))
            confere('erros são anunciados na hora (role=alert)', pA.evaluate("[$('err').getAttribute('role'), $('pickErr').getAttribute('role')]") == ['alert', 'alert'])
            confere('Ajustar, Montar e o gráfico são regiões com título', pA.evaluate("['pnlAjustar','pnlMontar','rightCol'].map(id=>{ const e=$(id), h=$(e.getAttribute('aria-labelledby')); return e.getAttribute('role')==='region' && h && h.tagName==='H2' && h.textContent.trim(); })") == ['Ajustar', 'Montar', 'Gráfico'])
            pA.click('#goMontar'); pA.wait_for_timeout(600)
            # na lista de ordem a seta troca a ordem (e a etapa acompanha a mesma cor): o que conta é continuar na mesma cor
            cor = pA.evaluate("document.querySelectorAll('details.grp').forEach(d=>d.open=true); S.step=1; renderAll(); $('sortBy').focus(); S.order[0]")
            pA.keyboard.press('ArrowRight'); pA.wait_for_timeout(100)
            na_lista = 1 if pA.evaluate("$('sortBy')===document.activeElement && S.order[S.step-1]") == cor else pA.evaluate('S.step')
            pA.evaluate("$('sortBy').value='auto'; $('sortBy').dispatchEvent(new Event('change')); S.step=1; renderAll()")
            pA.evaluate("document.activeElement.blur()")
            pA.keyboard.press('Alt+ArrowRight'); pA.wait_for_timeout(100)
            com_alt = pA.evaluate('S.step')
            pA.evaluate("askNewImage(null)"); pA.wait_for_timeout(100)
            pA.evaluate("document.activeElement.blur()"); pA.keyboard.press('ArrowRight'); pA.wait_for_timeout(100)
            com_janela = pA.evaluate('[S.step, !$("newPick").hidden]')
            pA.keyboard.press('Escape'); pA.wait_for_timeout(200)
            pA.evaluate("document.activeElement.blur()"); pA.keyboard.press('ArrowRight'); pA.wait_for_timeout(100)
            livre = pA.evaluate('S.step')
            confere('← e → trocam de etapa só fora de campos, sem Alt/Ctrl/Shift e sem janela aberta',
                    [na_lista, com_alt, com_janela, livre] == [1, 1, [1, True], 2], str([na_lista, com_alt, com_janela, livre]))
            pA.evaluate("if(!$('rowsView').hidden) $('seeRows').click()")
            pA.focus('#cv'); pA.keyboard.press('Tab')
            txt = pA.evaluate("[document.activeElement.id, getComputedStyle(document.activeElement).width]")
            pA.keyboard.press('Enter'); pA.wait_for_timeout(300)
            confere('depois do gráfico, um Tab mostra o botão "Ver o gráfico em texto", que abre e leva até o texto',
                    txt[0] == 'cvTxt' and txt[1] != '1px' and focado(pA) == 'rowsView' and not pA.evaluate("$('rowsView').hidden"), f'{txt} -> {focado(pA)}')
            pA.evaluate("toast('Aviso de teste')"); pA.wait_for_timeout(100)
            fala = pA.evaluate("[$('toastLive').textContent, $('toast').getAttribute('role'), $('toastLive').closest('[inert]')===null]")
            confere('o aviso é falado por uma região que fica sempre na página', fala == ['Aviso de teste', None, True], str(fala))
            pA.evaluate("toast('Aviso que espera', null, null, 300)"); pA.hover('#toastT'); pA.wait_for_timeout(700)
            parado = pA.evaluate("!$('toast').hidden")
            pA.mouse.move(5, 600); pA.wait_for_timeout(700)
            confere('o aviso não some com o mouse em cima (e some depois que ele sai)', parado and pA.evaluate("$('toast').hidden"))
            pA.evaluate("setTimeout(()=>{ throw new Error('erro de teste') }); setTimeout(()=>Promise.reject(new Error('outro')))"); pA.wait_for_timeout(300)
            confere('um erro inesperado avisa (uma vez só) que o progresso está guardado',
                    not pA.evaluate("$('toast').hidden") and 'progresso foi guardado' in pA.evaluate("$('toastT').textContent"), pA.evaluate("$('toastT').textContent"))
            pA.evaluate("document.documentElement.style.fontSize='20px'")
            fonte = pA.evaluate("[getComputedStyle($('sCm')).fontSize, getComputedStyle(document.querySelector('.legend')).fontSize]")
            pA.evaluate("document.documentElement.style.fontSize=''")
            confere('o tamanho das letras acompanha a letra padrão do navegador (rem)', fonte == ['22.5px', '16.25px'], str(fonte))
            confere('números de cima e legenda são listas de verdade (dl, ul)', pA.evaluate("[document.querySelector('.stats').tagName, document.querySelector('.legend').tagName]") == ['DL', 'UL'])
            ctxA.close()

        with secao('Réplica da auditoria: letra grande, erros, ajuda e o que o navegador expõe'):
            # letra a 200%: nada passa da largura da tela, no computador e no celular
            estouro = []
            for nome_tela, kw in (('computador', {}), ('celular 412', navegador.celular()), ('celular 320', dict(navegador.celular(), viewport={'width': 320, 'height': 700}))):
                ctxG, pG, _ = nova_pagina(nav, **kw)
                pG.evaluate("document.documentElement.style.fontSize='32px'")
                for t in ('escolher', 'ajustar', 'montar'):
                    if t == 'ajustar': pG.locator('.excard').nth(0).click(); navegador.esperar(pG, "scr()==='ajustar'"); pG.evaluate("document.querySelectorAll('details.grp').forEach(d=>d.open=true)")
                    if t == 'montar': pG.evaluate("go('montar')"); pG.wait_for_timeout(300)
                    l = pG.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
                    if l[0] > l[1]: estouro.append(f'{nome_tela}/{t}: {l[0]} > {l[1]}')
                ctxG.close()
            confere('com a letra a 200%, nenhuma tela fica mais larga que o aparelho', not estouro, '; '.join(estouro))
            ctxC, pC, errosC = nova_pagina(nav)
            pC.locator('.excard').nth(0).click(); navegador.esperar(pC, "scr()==='ajustar'")
            pC.evaluate("document.querySelectorAll('details.grp').forEach(d=>d.open=true)")
            ordem = pC.evaluate("""[...document.querySelectorAll('.lbl')].filter(l=>l.querySelector('.hlp') && l.querySelector('input:not([type=checkbox]),select'))
                .map(l=>{ const f=[...l.querySelectorAll('button.hlp, input:not([type=checkbox]), select')]; return f[f.length-1].classList.contains('hlp'); })""")
            confere('o "?" vem depois do controle (o Tab segue rótulo, campo, ajuda)', len(ordem) >= 8 and all(ordem), str(ordem))
            pC.evaluate("window.scrollTo(0,0); document.activeElement.blur()"); escondidos = []
            for _ in range(45):
                pC.keyboard.press('Tab'); pC.wait_for_timeout(20)
                e = pC.evaluate("(()=>{ const a=document.activeElement; if(!a||a===document.body||a.id==='goMontar') return null; const r=a.getBoundingClientRect(), g=$('goMontar').getBoundingClientRect(); return (r.bottom>g.top+1 && r.top<g.bottom && r.right>g.left && r.left<g.right) ? (a.id||a.dataset.h||a.tagName) : null; })()")
                if e: escondidos.append(e)
            confere('andando com o Tab, nenhum foco fica escondido atrás do "Começar a montar" preso embaixo', not escondidos, ', '.join(escondidos))
            pC.focus('button.hlp[data-h=juntar]'); pC.keyboard.press('Enter'); pC.wait_for_timeout(150)
            ajuda = pC.evaluate("[$('tip').getAttribute('role'), $('toastLive').textContent]")
            pC.keyboard.press('Escape')
            confere('a ajuda aberta pelo teclado é falada (e o balão não finge ser "tooltip")', ajuda[0] is None and ajuda[1].startswith('Juntar cores'), str(ajuda)[:120])
            borda = pC.evaluate("""(()=>{ const L=c=>{ const v=c.match(/\\d+/g).slice(0,3).map(x=>{ x/=255; return x<=.03928?x/12.92:((x+.055)/1.055)**2.4; }); return .2126*v[0]+.7152*v[1]+.0722*v[2]; };
                const b=L(getComputedStyle(document.querySelector('.btn')).borderTopColor), f=L(getComputedStyle(document.querySelector('.card')).backgroundColor);
                return (Math.max(b,f)+.05)/(Math.min(b,f)+.05); })()""")
            confere('a borda dos botões tem contraste de pelo menos 3:1 com o fundo', borda >= 3, f'{borda:.2f}:1')
            pC.evaluate("go('escolher'); PICK.t='Imagem com defeito de teste.'; toast('⚠️ Imagem com defeito de teste.')"); pC.wait_for_timeout(120)
            confere('um erro que já está no alerta não é falado de novo pelo aviso', 'defeito de teste' not in pC.evaluate("$('toastLive').textContent"), pC.evaluate("$('toastLive').textContent")[:80])
            pC.evaluate("PICK.t=''; go('montar')"); pC.wait_for_timeout(300)
            pC.evaluate("DB.lastErr='QuotaExceededError'; setTimeout(()=>Promise.reject(new Error('erro de teste')))"); pC.wait_for_timeout(300)
            aviso = pC.evaluate("[$('toastT').textContent, $('toastB').hidden ? '' : $('toastB').textContent]")
            confere('se não dá pra guardar, o aviso de erro não diz "guardado": pede pra salvar em arquivo, com o botão',
                    'não está deixando guardar' in aviso[0] and 'guardado;' not in aviso[0] and aviso[1] == 'Salvar em arquivo', str(aviso))
            pC.evaluate("DB.lastErr=null; S.step=S.order.length-1; renderAll()"); pC.click('#next'); pC.wait_for_timeout(900)
            nome = pC.evaluate("[$($('done').getAttribute('aria-labelledby')).textContent, $('done').getAttribute('aria-describedby')]")
            confere('o card de parabéns tem nome curto; o título de piada vem como descrição', nome == ['Parabéns! Peça completa.', 'doneTitle'], str(nome))
            pC.keyboard.press('Escape'); pC.wait_for_timeout(200)
            # o que o próprio navegador calcula pra leitores de tela (árvore de acessibilidade), não só os atributos
            if navegador.NAVEGADOR == 'chromium':
                cdp = ctxC.new_cdp_session(pC)
                def ax(sel):
                    raiz = cdp.send('DOM.getDocument', {'depth': 0})['root']['nodeId']
                    no = cdp.send('DOM.querySelector', {'nodeId': raiz, 'selector': sel})['nodeId']
                    n = cdp.send('Accessibility.getPartialAXTree', {'nodeId': no, 'fetchRelatives': False})['nodes'][0]
                    return [n.get('role', {}).get('value'), n.get('name', {}).get('value')]
                tela(pC, 'ajustar'); pC.evaluate("$('cmp').checked=true; $('cmp').dispatchEvent(new Event('change'))"); pC.wait_for_timeout(200)
                arv = {sel: ax(sel) for sel in ('#tol', '#cmpPos', '#zoom', '#err', '#pnlAjustar')}
                tela(pC, 'montar'); arv['#cvTxt'] = ax('#cvTxt')
                pC.evaluate("S.step=S.order.length-1; renderAll()"); pC.click('#next'); pC.wait_for_timeout(900)
                arv['#done'] = ax('#done')
                pC.keyboard.press('Escape')
                # (o valor falado, aria-valuetext, não aparece nessa árvore nem num controle de teste: só um leitor de tela de verdade confirma)
                esperado = {'#tol': ['slider', 'Juntar cores'], '#cmpPos': ['slider', 'Divisória da comparação'], '#zoom': ['slider', 'Zoom'],
                            '#err': ['alert', None], '#pnlAjustar': ['region', 'Ajustar'], '#done': ['dialog', 'Parabéns! Peça completa.'], '#cvTxt': ['button', 'Ver o gráfico em texto']}
                ruins = [f'{k}: {arv[k]}' for k, (papel, nm) in esperado.items() if arv[k][0] != papel or (nm is not None and arv[k][1] != nm)]
                confere('a árvore de acessibilidade calculada pelo navegador mostra o papel e o nome esperados', not ruins, '; '.join(ruins)[:300])
            # verificador independente (axe-core), quando instalado (no GitHub ele é instalado pelo fluxo de testes)
            axe = os.environ.get('AXE_JS')
            if axe and navegador.NAVEGADOR == 'chromium':
                codigo_axe = pathlib.Path(axe).read_text(encoding='utf-8')
                ctxX, pX, _ = nova_pagina(nav, bypass_csp=True)
                achados = {}
                def roda_axe(onde):
                    # rolado até o fim: o botão preso embaixo fica no lugar dele, sem nada por baixo (rolando, o Tab já foi conferido acima)
                    pX.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)"); pX.wait_for_timeout(100)
                    pX.evaluate(codigo_axe + ';0')
                    res = pX.evaluate("""(async()=>{ const r=await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}});
                        return r.violations.map(v=>[v.id, v.impact, v.nodes.length, v.nodes.slice(0,3).map(n=>n.target.join(' ')).join(' | ')]); })()""")
                    for v in res: achados.setdefault(v[0], []).append(f'{onde}: {v[1]}, {v[2]}× ({v[3]})')
                roda_axe('Escolher')
                pX.locator('.excard').nth(0).click(); navegador.esperar(pX, "scr()==='ajustar'"); pX.evaluate("document.querySelectorAll('details.grp').forEach(d=>d.open=true)")
                roda_axe('Ajustar')
                pX.evaluate("go('montar')"); pX.wait_for_timeout(300); pX.evaluate("document.querySelectorAll('details.grp').forEach(d=>d.open=true)")
                roda_axe('Montar')
                pX.evaluate("S.step=S.order.length-1; renderAll()"); pX.click('#next'); pX.wait_for_timeout(900)
                roda_axe('Parabéns')
                ctxX.close()
                for k, v in achados.items(): print(f'    axe {k}: ' + ' / '.join(v)[:400])
                confere('o axe-core (verificador independente, WCAG 2.2 A/AA) não acha nenhuma violação nas telas e no card de parabéns', not achados, ', '.join(achados))
            else:
                print('    (axe-core não instalado aqui: essa conferência roda no GitHub)')
            ctxC.close()
            ctxB, pB, errosB = nova_pagina(nav, **navegador.celular())
            pB.locator('.excard').nth(1).click(); navegador.esperar(pB, "scr()==='ajustar'"); pB.click('#goMontar'); pB.wait_for_timeout(600)
            fechada = pB.evaluate("[$('mMenu').getAttribute('aria-expanded'), $('mLab').getAttribute('aria-expanded'), $('mbar').getAttribute('role')]")
            pB.click('#mMenu'); pB.wait_for_timeout(300)
            aberta = pB.evaluate("[$('mMenu').getAttribute('aria-expanded'), $('mLab').getAttribute('aria-expanded')]")
            confere('no celular, o ☰ diz se a gaveta está aberta; a barra de baixo é um grupo', fechada == ['false', 'false', 'group'] and aberta == ['true', 'true'], f'{fechada} {aberta}')
            ctxB.close()

        with secao('Segunda auditoria: perda de trabalho e casos de borda'):
            ctxW, pW, errosW = nova_pagina(nav)
            pW.evaluate("store('molde-craft','contas'); applyCraft('contas')")
            pW.locator('.excard').nth(0).click(); navegador.esperar(pW, "scr()==='ajustar'")
            # sem trabalho feito: trocar o material não oferece desfazer
            pW.evaluate("hideToast(); chooseCraft('pontocruz')"); pW.wait_for_timeout(400)
            confere('sem nada editado, trocar o material não mostra aviso de perda', pW.evaluate("$('toast').hidden || $('toastB').hidden"))
            pW.evaluate("chooseCraft('contas')"); pW.wait_for_timeout(400)
            # com edição e etapa: refaz, avisa e o Desfazer devolve tudo
            pW.evaluate("go('montar'); pushUndo(); S.cells[5][5]=(S.cells[5][5]+1)%S.colors.length; recount(); S.step=3; renderAll()")
            antes = pW.evaluate("[S.cells[5][5], S.step, CRK]")
            pW.evaluate("chooseCraft('pontocruz')"); pW.wait_for_timeout(400)
            aviso = pW.evaluate("[$('toast').hidden, $('toastB').textContent, S.cells[5][5], S.step]")
            pW.click('#toastB'); pW.wait_for_timeout(300)
            depois = pW.evaluate("[S.cells[5][5], S.step, CRK, $('craftBtn').textContent.includes('Beads')]")
            confere('trocar o material com edições e etapa avisa e o Desfazer devolve as edições, a etapa e o material',
                    not aviso[0] and aviso[1] == 'Desfazer' and depois[:3] == antes and depois[3], f'{antes} {aviso} {depois}')
            # nos ajustes: editar e depois mexer num controle
            tela(pW, 'ajustar'); pW.evaluate("hideToast(); pushUndo(); S.cells[6][6]=(S.cells[6][6]+1)%S.colors.length; recount(); renderAll()")
            ed = pW.evaluate("[S.cells[6][6], $('tol').value]")
            pW.evaluate("$('tol').value=40; $('tol').dispatchEvent(new Event('input',{bubbles:true})); $('tol').dispatchEvent(new Event('change',{bubbles:true}))"); pW.wait_for_timeout(500)
            pW.click('#toastB'); pW.wait_for_timeout(300)
            confere('mexer num ajuste depois de editar também oferece Desfazer, que volta a edição e o valor do ajuste',
                    pW.evaluate("[S.cells[6][6], $('tol').value]") == ed, str(ed))
            confere('as edições ficam marcadas no projeto (o aviso vale também depois de recarregar)', pW.evaluate("(()=>{ const p={}; fillRecord(p); return p.edited; })()") is True)
            # banco: projeto apagado em outra aba
            pW.evaluate("saveProject()"); pW.wait_for_timeout(600)
            volta = pW.evaluate("""(async()=>{ const id=S.projId; await DB.run('readwrite',st=>st.delete(id)); const vazio=await DB.get(id);
                const ok=await saveProject(); const p=await DB.get(id); return [vazio, ok, !!p && p.id===id]; })()""")
            confere('projeto apagado em outra aba: o banco responde "não existe" e o próximo salvamento recria o projeto', volta == [None, True, True], str(volta))
            # material que não é nosso
            mat = pW.evaluate("""[validateProject(Object.assign(JSON.parse(JSON.stringify((()=>{ const p={id:'p1',name:'x',created:1}; fillRecord(p); return p; })())), {craft:'toString'})).p?.craft,
                (()=>{ const k=CRK; applyCraft('constructor'); const r=CRK; applyCraft(k); return r; })()]""")
            confere('"toString" ou "constructor" como material viram o material padrão', mat == ['quad', 'quad'], str(mat))
            # espaço cheio: fechar a aba pergunta
            fecha = pW.evaluate("""(async()=>{ const put=DB.put; DB.put=async()=>null; await saveProject(); DB.put=put;
                const e=new Event('beforeunload',{cancelable:true}); dispatchEvent(e); const r=e.defaultPrevented; await saveProject(); return r; })()""")
            confere('com o último salvamento recusado (sem espaço), fechar a aba pede confirmação', fecha is True)
            # foco visível no "Cor nova"
            pW.evaluate("setEdit(true)"); pW.wait_for_timeout(200); pW.focus('#edNew')
            contorno = pW.evaluate("getComputedStyle($('edNew').closest('label')).outlineStyle")
            pW.evaluate("setEdit(false)")
            confere('o "Cor nova" mostra o contorno de foco no botão (o seletor de cor em si é invisível)', contorno == 'solid', contorno)
            # arquivo solto com uma janela aberta
            nome = pW.evaluate("S.name")
            pW.evaluate("openPersp()"); pW.wait_for_timeout(300)
            pW.evaluate("""(()=>{ const c=document.createElement('canvas'); c.width=c.height=8; const u=c.toDataURL('image/png'), b=atob(u.split(',')[1]), a=new Uint8Array(b.length);
                for(let i=0;i<b.length;i++) a[i]=b.charCodeAt(i); const dt=new DataTransfer(); dt.items.add(new File([a],'solto.png',{type:'image/png'}));
                document.body.dispatchEvent(new DragEvent('drop',{dataTransfer:dt,bubbles:true,cancelable:true})); })()""")
            pW.wait_for_timeout(800)
            solto = pW.evaluate("[S.name, $('newPick').hidden, !$('persp').hidden]")
            pW.evaluate("$('pCancel').click()")
            confere('imagem solta na página com "Endireitar foto" aberto é ignorada', solto == [nome, True, True], str(solto))
            # duas leituras: vale a última pedida
            pW.evaluate("""(async()=>{ const im=new Image(); im.src=EXAMPLES['Morango']; await im.decode(); const c=document.createElement('canvas'); c.width=c.height=2400;
                const x=c.getContext('2d'); x.imageSmoothingEnabled=false; x.drawImage(im,0,0,2400,2400); const b=await new Promise(r=>c.toBlob(r,'image/png'));
                hasWork=()=>false; loadFile(new File([b],'grande.png',{type:'image/png'})); readImage(EXAMPLES['Cacto'], 'Exemplo: Cacto'); })()""")
            navegador.esperar(pW, "!S.loadingToast", 30000); pW.wait_for_timeout(4000)
            confere('abrindo duas imagens seguidas, fica a última pedida (a mais lenta não passa por cima)', pW.evaluate("S.name") == 'Exemplo: Cacto', pW.evaluate("S.name"))
            confere('nenhum erro na página', not errosW, '; '.join(errosW)[:150])
            ctxW.close()
            codigo = (PASTA_APP / 'index.html').read_text(encoding='utf-8')
            confere('sem CSS morto do tema escolhido à mão nem de classes que ninguém usa', 'data-theme' not in codigo and '.deskonly' not in codigo and '.review' not in codigo)

        with secao('Reauditoria: progresso e Desfazer em cada caminho'):
            ctxR, pR, errosR = nova_pagina(nav)
            pR.evaluate("store('molde-craft','contas'); applyCraft('contas')")
            pR.locator('.excard').nth(0).click(); navegador.esperar(pR, "scr()==='ajustar'")
            # 1. voltar aos ajustes e retornar não zera a etapa
            pR.click('#goMontar'); pR.wait_for_timeout(400); pR.click('#next'); pR.click('#next'); pR.click('#next'); pR.wait_for_timeout(200)
            tela(pR, 'ajustar')
            nos_ajustes = pR.evaluate("[S.step, S.order.every(ci=>stateOf(ci)==='show')]")
            tela(pR, 'montar'); pR.evaluate("saveProject()"); pR.wait_for_timeout(500)
            gravado = pR.evaluate("(async()=>(await DB.get(S.projId)).step)()")
            confere('voltar aos ajustes e retornar mantém a etapa (e nos ajustes o gráfico aparece inteiro)',
                    nos_ajustes == [3, True] and pR.evaluate('S.step') == 3 and gravado == 3, f'{nos_ajustes} {gravado}')
            # 5. andar de etapa depois de refazer: o Desfazer deixa de valer e o aviso sai
            pR.evaluate("chooseCraft('pontocruz')"); pR.wait_for_timeout(400)
            oferta = pR.evaluate("!$('toast').hidden && $('toastB').textContent")
            pR.click('#next'); pR.wait_for_timeout(200)
            confere('andar de etapa depois de refazer tira o Desfazer (ele apagaria o trabalho novo)', oferta == 'Desfazer' and pR.evaluate("$('toast').hidden"), str(oferta))
            pR.evaluate("chooseCraft('contas')"); pR.wait_for_timeout(300)
            # 4. com o mouse em cima o aviso fica, e o Desfazer continua funcionando depois dos 20 s da cópia
            tela(pR, 'ajustar'); pR.evaluate("hideToast(); pushUndo(); S.cells[4][4]=(S.cells[4][4]+1)%S.colors.length; recount(); renderAll()")
            ed = pR.evaluate("S.cells[4][4]")
            pR.evaluate("$('tol').value=40; $('tol').dispatchEvent(new Event('change',{bubbles:true}))"); pR.wait_for_timeout(400)
            pR.evaluate("RB.snap=null") # o mesmo que os 20 s passarem
            pR.click('#toastB'); pR.wait_for_timeout(300)
            confere('o Desfazer funciona enquanto estiver na tela, mesmo depois que a cópia geral expirou', pR.evaluate("S.cells[4][4]") == ed, str(ed))
            # 3. imagem que falha não desliga a proteção
            pR.evaluate("hideToast(); pushUndo(); S.cells[3][3]=(S.cells[3][3]+1)%S.colors.length; recount(); renderAll()")
            # (a leitura é forçada a recusar, como faz com uma imagem que não dá gráfico)
            pR.evaluate("""(()=>{ const c=document.createElement('canvas'); c.width=c.height=40; const bi=buildInner; buildInner=()=>false;
                try{ fromSource(c, 40, 40, 'recusada.png'); } finally{ buildInner=bi; } })()""")
            pR.wait_for_timeout(300)
            falhou = pR.evaluate("[S.name.startsWith('Exemplo'), S.edited]")
            pR.evaluate("$('tol').value=20; $('tol').dispatchEvent(new Event('change',{bubbles:true}))"); pR.wait_for_timeout(400)
            confere('depois de uma imagem que não abriu, as edições continuam protegidas pelo Desfazer',
                    falhou == [True, True] and pR.evaluate("!$('toast').hidden && $('toastB').textContent") == 'Desfazer', str(falhou))
            pR.click('#toastB'); pR.wait_for_timeout(300)
            # 2. Endireitar e Foto original oferecem Desfazer
            pR.evaluate("""(async()=>{ const im=new Image(); im.src=EXAMPLES['Morango']; await im.decode(); const c=document.createElement('canvas'); c.width=c.height=320;
                const x=c.getContext('2d'); x.imageSmoothingEnabled=false; x.drawImage(im,0,0,320,320); fromSource(c,320,320,'grande.png'); })()""")
            navegador.esperar(pR, "S.name==='grande.png'")
            pR.evaluate("hideToast(); pushUndo(); S.cells[5][5]=(S.cells[5][5]+1)%S.colors.length; recount(); renderAll()"); ed2 = pR.evaluate("S.cells[5][5]")
            pR.evaluate("document.querySelectorAll('details.grp').forEach(d=>d.open=true)"); pR.click('#perspBtn'); pR.wait_for_timeout(300)
            pR.evaluate('PP.pts=[[4,4],[316,4],[316,316],[4,316]]; drawPersp()'); pR.click('#pGo'); pR.wait_for_timeout(800)
            endireitou = pR.evaluate("[!!S.rawOrig, !$('toast').hidden && $('toastB').textContent]")
            pR.click('#toastB'); pR.wait_for_timeout(300)
            voltou = pR.evaluate("[S.cells[5][5], !!S.rawOrig, $('perspUndo').hidden]")
            confere('"Endireitar" com edições oferece Desfazer, que volta as edições e a imagem de antes',
                    endireitou == [True, 'Desfazer'] and voltou == [ed2, False, True], f'{endireitou} {voltou}')
            pR.click('#perspBtn'); pR.wait_for_timeout(300); pR.evaluate('PP.pts=[[4,4],[316,4],[316,316],[4,316]]; drawPersp()'); pR.click('#pGo'); pR.wait_for_timeout(800)
            pR.evaluate("hideToast(); pushUndo(); S.cells[6][6]=(S.cells[6][6]+1)%S.colors.length; recount(); renderAll()"); ed3 = pR.evaluate("S.cells[6][6]")
            pR.click('#perspUndo'); pR.wait_for_timeout(800)
            oferta2 = pR.evaluate("!$('toast').hidden && $('toastB').textContent"); pR.click('#toastB'); pR.wait_for_timeout(300)
            confere('"Foto original" com edições também oferece Desfazer, e o botão volta a aparecer',
                    oferta2 == 'Desfazer' and pR.evaluate("[S.cells[6][6], !!S.rawOrig, $('perspUndo').hidden, S.srcDirty]") == [ed3, True, False, True], str(oferta2))
            # 6. projeto pedido e depois uma imagem: vale a imagem, e o "Lendo a imagem…" não fica preso
            pR.evaluate("saveProject()"); pR.wait_for_timeout(500)
            corrida = pR.evaluate("""(async()=>{ const id=S.projId; const get=DB.get.bind(DB); DB.get=async k=>{ await new Promise(r=>setTimeout(r,600)); return get(k); };
                const pr=openProject(id,'montar'); readImage(EXAMPLES['Cacto'], 'Exemplo: Cacto'); await pr; DB.get=get; await new Promise(r=>setTimeout(r,800));
                return [S.name, !!S.loadingToast]; })()""")
            confere('um projeto lento não passa por cima de uma imagem pedida depois', corrida == ['Exemplo: Cacto', False], str(corrida))
            corrida2 = pR.evaluate("""(async()=>{ showLoading(); const f=new File([JSON.stringify({app:'x'})],'p.pixelart.json',{type:'application/json'}); await importProjectFile(f);
                return !!S.loadingToast; })()""")
            confere('abrir um projeto tira o "Lendo a imagem…" de uma imagem cancelada', corrida2 is False)
            confere('nenhum erro na página', not errosR, '; '.join(errosR)[:150])
            ctxR.close()

        with secao('Rótulos e nomes'):
            tela(pg, 'ajustar'); pg.evaluate("document.querySelectorAll('details.grp').forEach(d=>d.open=true)")
            sem_nome = pg.evaluate("""[...document.querySelectorAll('input:not([type=file]),select')].filter(e=>e.offsetParent && !(e.labels&&e.labels.length) && !e.getAttribute('aria-label') && !e.getAttribute('aria-labelledby')).map(e=>e.id)""")
            invalido = pg.evaluate("""[...document.querySelectorAll('label')].filter(l=>[...l.querySelectorAll('button,input,select,textarea,meter,output,progress')].some(x=>x!==l.control)).map(l=>l.textContent.trim().slice(0,20))""")
            confere('todo campo tem nome, e nenhum rótulo tem outro controle dentro (o "?" ficou fora)', not sem_nome and not invalido, f'{sem_nome} {invalido}')
            pg.click('label[for=mode]'); pg.wait_for_timeout(100)
            ajuda = pg.evaluate("!$('tip').hidden")
            confere('clicar no texto "Tipo" vai pro controle, não abre a ajuda', focado(pg) == 'mode' and not ajuda)
            antes = pg.evaluate("$('cmp').checked"); pg.click('label[for=cmp]'); pg.wait_for_timeout(100)
            confere('clicar no texto da caixa de marcar marca ela', pg.evaluate("$('cmp').checked") != antes)
            pg.evaluate("$('cmp').checked=false; $('cmp').dispatchEvent(new Event('change'))")
            diferentes = []
            for t in ('escolher', 'ajustar', 'montar'):
                tela(pg, t); pg.evaluate("document.querySelectorAll('details.grp').forEach(d=>d.open=true)"); diferentes += pg.evaluate(NOME_X_TEXTO)
            confere('o nome lido é o texto que está na tela (quem usa comando de voz consegue acionar)', not diferentes, str(diferentes[:3]))
            confere('o título "PIXEL ART" é texto de verdade', pg.evaluate("document.querySelector('h1').textContent.trim()") == 'PIXEL ART' and not pg.evaluate("document.querySelector('h1').getAttribute('aria-label')"))
            nomes = pg.evaluate("[$('barWrap').getAttribute('aria-label'), $('mProg').getAttribute('aria-label'), $('pTitle').tagName]")
            confere('as duas barras de progresso têm nomes diferentes; a janela Endireitar tem título de verdade', nomes[0] != nomes[1] and nomes[2] == 'H2', str(nomes))
            alvo = pg.evaluate("""(()=>{ tela=null; const b=[...document.querySelectorAll('.hlp')].find(e=>e.offsetParent); b.scrollIntoView({block:'center'}); const r=b.getBoundingClientRect(), cx=r.x+r.width/2, cy=r.y+r.height/2;
                return [Math.round(r.width), [[-11.5,0],[11.5,0],[0,-11.5],[0,11.5]].every(([dx,dy])=>{ const e=document.elementFromPoint(cx+dx,cy+dy); return e===b; })]; })()""")
            confere('o "?" tem área de toque de 24×24 (o desenho continua do mesmo tamanho)', alvo[1], str(alvo))
            pend = pg.evaluate(f"(()=>{{ const d=document.createElement('div'), f=document.createElement('div'); d.style.color=css('--pending-dot'); f.style.background=css('--pending'); f.appendChild(d); document.body.appendChild(f); f.id='tpend'; d.id='tdot'; const r=({CONTRASTE})('#tdot','#tpend'); f.remove(); return r; }})()")
            confere('o ponto de "ainda falta" tem contraste de pelo menos 3:1 com o fundo do quadradinho', pend >= 3, f'{pend}:1')
            tela(pg, 'montar'); pg.evaluate("document.querySelectorAll('details.grp').forEach(d=>d.open=true)")
            pg.click('#seeRows'); pg.wait_for_timeout(150)
            vis = pg.evaluate("[!$('rowsView').hidden, $('seeRows').getAttribute('aria-expanded'), $('rowsView').querySelectorAll('li').length, S.R+S.order.length]")
            confere('o gráfico em texto também abre na própria tela, uma linha por item', vis[0] and vis[1] == 'true' and vis[2] == vis[3], str(vis))
            pg.focus('#cv'); pg.keyboard.press('ArrowDown'); pg.keyboard.press('ArrowDown'); pg.wait_for_timeout(100)
            marcada = pg.evaluate("(()=>{ const li=$('rowsView').querySelector('li.aqui'); return [li ? li.textContent : null, S.kc[0]+1, li && li.getAttribute('aria-current')]; })()")
            confere('a linha de texto onde está o cursor do teclado fica destacada', marcada[0] is not None and marcada[0].startswith(f'Linha {marcada[1]}:') and marcada[2] == 'true', str(marcada)[:80])
            pg.click('#seeRows')

        with secao('Voltar do navegador e título da aba'):
            tela(pg, 'escolher'); pg.locator('.excard').nth(0).click(); navegador.esperar(pg, "scr()==='ajustar'")
            t_aj = pg.title(); pg.click('#goMontar'); pg.wait_for_timeout(400)
            t_mo = pg.title(); aviso = pg.evaluate("$('scrLive').textContent")
            pg.evaluate("history.back()"); pg.wait_for_timeout(400)
            v1 = pg.evaluate("scr()")
            confere('o Voltar do navegador volta de Montar pra Ajustar (antes saía do app)', v1 == 'ajustar', v1)
            confere('o título da aba diz a tela, e a troca é anunciada pro leitor de tela',
                    t_aj.startswith('Ajustar') and t_mo.startswith('Montar') and aviso == 'Tela 3 de 3: Montar', f'{t_aj} / {t_mo} / {aviso}')
            pg.evaluate("askNewImage()"); pg.wait_for_timeout(200); pg.evaluate("history.back()"); pg.wait_for_timeout(400)
            confere('com uma janela aberta, o Voltar fecha a janela e fica na mesma tela', pg.evaluate("$('newPick').hidden") and pg.evaluate("scr()") == 'ajustar')
            pg.click('#goMontar'); pg.wait_for_timeout(300); pg.click('#backAjustar'); pg.wait_for_timeout(400)
            pg.evaluate("history.back()"); pg.wait_for_timeout(400)
            confere('voltar pelos botões do app mantém o histórico em ordem (o Voltar seguinte vai pra Escolher)', pg.evaluate("scr()") == 'escolher' and pg.title() == 'PIXEL ART')

        with secao('Fechar a aba e ordem guardada'):
            pg.locator('.excard').nth(0).click(); navegador.esperar(pg, "scr()==='ajustar'"); pg.click('#goMontar'); pg.wait_for_timeout(1200)
            sinc = pg.evaluate("""(()=>{ let n=0; const orig=IDBObjectStore.prototype.put; IDBObjectStore.prototype.put=function(...a){ n++; return orig.apply(this,a); };
                S.step=2; renderAll(); queueSave();
                Object.defineProperty(document,'visibilityState',{value:'hidden',configurable:true}); document.dispatchEvent(new Event('visibilitychange'));
                const dentro=n; IDBObjectStore.prototype.put=orig; return dentro; })()""")
            confere('a gravação de emergência começa dentro do próprio evento (sem ler o banco nem refazer a imagem antes)', sinc == 1, f'gravações começadas no evento: {sinc}')
            pg.wait_for_timeout(300)  # menos que os 0,7 s do salvamento automático
            salvo = pg.evaluate("(async()=>{ await saving; return (await DB.get(S.projId)).step; })()")
            pg.evaluate("delete document.visibilityState")
            confere('se a aba some antes do salvamento automático, o que faltava é salvo na hora', salvo == 2, f'etapa salva: {salvo}')
            pergunta = pg.evaluate("""(()=>{ const r=[]; for(const quebrado of [false,true]){ DB.broken=quebrado; const e=new Event('beforeunload',{cancelable:true}); dispatchEvent(e); r.push(e.defaultPrevented); } DB.broken=false; return r; })()""")
            confere('só pergunta "tem certeza?" ao fechar quando salvar neste aparelho não funciona', pergunta == [False, True], str(pergunta))
            pg.evaluate("store('pa-sort', JSON.stringify({by:'qtd', dir:'abc'}))"); pg.reload(); pg.wait_for_timeout(500)
            confere('ordenação guardada estragada não bagunça a ordem (volta pro sentido normal)', pg.evaluate("S.sortDir") == 1 and pg.evaluate("$('sortBy').value") == 'qtd')
            confere('o aviso de "não conseguiu começar" some quando o app começa', pg.evaluate("!document.getElementById('semApp')"))
            pg.evaluate("store('molde-craft','quad'); applyCraft('quad'); $('craftPick').hidden=true")
            pg.locator('.excard').nth(0).click(); navegador.esperar(pg, "scr()==='ajustar'")  # (o recarregamento esvaziou a tela)

        with secao('Botão direito'):
            tela(pg, 'montar'); pg.evaluate("S.rulers=[{a:[0,0],b:[0,3]}]; draw(); updateRulerUI()")
            pg.click('#stepLabel', button='right'); pg.wait_for_timeout(100)
            fora = pg.evaluate("S.rulers.length")
            pg.click('#cv', button='right', position={'x': 5, 'y': 5}); pg.wait_for_timeout(100)
            confere('botão direito fora do gráfico não apaga a régua (e o menu normal do navegador aparece)', fora == 1 and pg.evaluate("S.rulers.length") == 0)

        with secao('Janelas'):
            tela(pg, 'escolher'); pg.focus('#craftBtn'); pg.keyboard.press('Enter'); pg.wait_for_timeout(200)
            aberta = pg.evaluate("[!$('craftPick').hidden, document.querySelector('main').inert, $('craftPick').contains(document.activeElement)]")
            confere('"O que você vai montar" isola a página e põe o foco dentro', aberta == [True, True, True], str(aberta))
            confere('o Tab dá a volta dentro dela', tab_preso(pg, 'craftPick'))
            pg.keyboard.press('Escape'); pg.wait_for_timeout(200)
            confere('Esc fecha e o foco volta pro botão que abriu', pg.evaluate("$('craftPick').hidden") and focado(pg) == 'craftBtn' and not pg.evaluate("document.querySelector('main').inert"))
            pg.keyboard.press('Enter'); pg.wait_for_timeout(200)
            pg.locator('#cpGrid button').nth(1).focus(); pg.keyboard.press('Enter'); pg.wait_for_timeout(300)
            confere('escolher o material também devolve o foco (antes ele se perdia)', pg.evaluate("$('craftPick').hidden") and focado(pg) == 'craftBtn')
            pg.evaluate("store('molde-craft','quad'); applyCraft('quad')")
            pg.locator('.excard').nth(0).click(); navegador.esperar(pg, "scr()==='ajustar'")
            pg.click('#newImgBtn'); pg.wait_for_timeout(200); pg.keyboard.press('Escape'); pg.wait_for_timeout(200)
            confere('"Abrir outra imagem": Esc fecha e o foco volta pro botão', pg.evaluate("$('newPick').hidden") and focado(pg) == 'newImgBtn')
            pg.evaluate("document.querySelectorAll('details.grp').forEach(d=>d.open=true)"); pg.click('#perspBtn'); pg.wait_for_timeout(200)
            pg.keyboard.press('Escape'); pg.wait_for_timeout(200)
            confere('"Endireitar": Esc fecha e o foco volta pro botão', pg.evaluate("$('persp').hidden") and focado(pg) == 'perspBtn')
            falsos = pg.evaluate("[...document.querySelectorAll('[role=button]')].filter(e=>e.tagName!=='BUTTON').map(e=>e.tagName+'#'+e.id)")
            confere('nenhum "botão de mentira" sobrou (label ou div fingindo ser botão)', not falsos, str(falsos))
            tela(pg, 'escolher'); navegador.esperar(pg, 'NAV.skip===0', 5000); pg.focus('#openBtn')
            motivo = ''
            try:
                with pg.expect_file_chooser(timeout=5000) as fc: pg.keyboard.press('Enter')
                abriu = fc.value.element.evaluate('e => e.id') == 'file'
            except Exception as e:
                abriu = False
                motivo = (str(e).strip().splitlines() or [''])[0][:90] + ' · ' + str(pg.evaluate("[document.activeElement && document.activeElement.id, NAV.skip, JSON.stringify(history.state), scr(), !!dlgTopEl()]"))
            confere('"Abrir imagem" é um botão de verdade e abre o seletor com Enter', abriu and pg.evaluate("$('openBtn').tagName") == 'BUTTON', motivo)

        with secao('Projeto em arquivo'):
            tela(pg, 'montar')
            pg.evaluate("S.colors[S.order[0]].custom='<b>Vermelho</b> & cia'; S.step=2; renderAll()")
            nome_ok = pg.evaluate("document.querySelector('#clist .nm').childNodes[0].textContent") == '<b>Vermelho</b> & cia'
            confere('nome de cor com < e & aparece como foi escrito', nome_ok)
            ref = estado(pg)
            pg.evaluate("document.querySelectorAll('details.grp').forEach(d=>d.open=true)")
            with pg.expect_download() as dl: pg.click('#expProj')
            salvo = str(TMP / dl.value.suggested_filename); dl.value.save_as(salvo)
            j = json.loads(pathlib.Path(salvo).read_text(encoding='utf-8'))
            confere('o arquivo tem versão e a imagem original', j.get('formato') == 1 and str(j['projeto'].get('src', '')).startswith('data:image/'))
            ctx2, pg2, erros2 = nova_pagina(nav, **navegador.celular())
            abrir_projeto(pg2, salvo)
            got = estado(pg2)
            confere('abre igual em outro aparelho (grade, cores, nomes, etapa)', all(got[k] == ref[k] for k in ('C', 'R', 'grade', 'cores', 'etapa')))
            tela(pg2, 'escolher')
            confere('e fica guardado em Meus projetos', pg2.locator('.proj').count() == 1)
            camera = pg2.locator('#camBtn'); visivel = camera.is_visible(); camera.focus()
            try:
                with pg2.expect_file_chooser(timeout=5000) as fc: pg2.keyboard.press('Enter')
                abriu = fc.value.element.evaluate('e => e.id') == 'cam'
            except Exception:
                abriu = False
            confere('"Tirar foto" chega pelo Tab e abre com Enter', visivel and abriu)

        with secao('Arquivos de projeto ruins'):
            ruim = json.loads(json.dumps(j)); ruim['projeto']['cells'] = ruim['projeto']['cells'][:5]
            abrir_projeto(pg2, arquivo('cortado.pixelart.json', json.dumps(ruim).encode()))
            confere('grade cortada é recusada', 'Não consegui abrir' in pg2.inner_text('#toastT'))
            mal = json.loads(json.dumps(j)); mal['projeto']['thumb'] = '"><img src=x onerror=alert(1)>'
            mal['projeto']['colors'][0]['custom'] = '<img src=x onerror=alert(2)>'
            alertas = []; pg2.on('dialog', lambda d: (alertas.append(d.message), d.dismiss()))
            abrir_projeto(pg2, arquivo('malicioso.pixelart.json', json.dumps(mal).encode())); tela(pg2, 'escolher')
            confere('arquivo preparado pra rodar código não roda nada', not alertas and not erros2)
            grande = TMP / 'enorme.pixelart.json'
            with open(grande, 'wb') as f: f.write(b'{"app":"PIXEL ART"'); f.write(b' ' * (65 * 1024 * 1024)); f.write(b'}')
            abrir_projeto(pg2, str(grande))
            confere('arquivo de 65 MB é recusado antes de ser lido', 'grande demais' in pg2.inner_text('#toastT'))
            sem_img = json.loads(json.dumps(j)); sem_img['projeto']['src'] = 'data:image/png;base64,' + base64.b64encode(
                b'\x89PNG\r\n\x1a\n' + struct.pack('>I', 13) + b'IHDR' + struct.pack('>IIBBBBB', 20000, 20000, 8, 2, 0, 0, 0) + b'\0' * 4).decode()
            abrir_projeto(pg2, arquivo('imagem_gigante.pixelart.json', json.dumps(sem_img).encode()))
            confere('projeto com imagem gigante abre sem decodificar ela', pg2.evaluate('scr()') == 'montar' and pg2.evaluate('S.raw.w*S.raw.h') <= 16e6)

        with secao('Imagens dentro do arquivo de projeto'):
            bomba = 'data:image/png;base64,' + base64.b64encode(b'\x89PNG\r\n\x1a\n' + struct.pack('>I', 13) + b'IHDR' + struct.pack('>IIBBBBB', 30000, 30000, 8, 2, 0, 0, 0) + b'\0' * 4).decode()
            m1 = json.loads(json.dumps(j)); m1['projeto']['thumb'] = bomba
            abrir_projeto(pg2, arquivo('miniatura_bomba.pixelart.json', json.dumps(m1).encode()))
            dims = pg2.evaluate("""(async()=>{ const p=await DB.get(S.projId); const d=await imageDims(await (await fetch(p.thumb)).blob()); return [d.w,d.h,S.C,S.R]; })()""")
            confere('a miniatura que vem no arquivo é ignorada e refeita a partir da grade', dims[:2] == dims[2:], str(dims))
            svg = '<svg xmlns="http://www.w3.org/2000/svg" width="20000" height="20000"><rect width="20000" height="20000" fill="red"/></svg>'
            m2 = json.loads(json.dumps(j)); m2['projeto']['src'] = 'data:image/svg+xml;base64,' + base64.b64encode(svg.encode()).decode()
            abrir_projeto(pg2, arquivo('com_svg.pixelart.json', json.dumps(m2).encode()))
            r2 = pg2.evaluate("[scr(), S.raw.w, S.raw.h, S.C, S.R]")
            confere('imagem SVG dentro do projeto não é aberta: o projeto abre com a imagem feita do gráfico',
                    r2[0] == 'montar' and r2[1] == r2[3] * 8 and r2[2] == r2[4] * 8, str(r2))
            m3 = json.loads(json.dumps(j)); m3['projeto']['src'] = 'data:image/png;base64,' + base64.b64encode(os.urandom(4000)).decode()
            abrir_projeto(pg2, arquivo('cabecalho_estranho.pixelart.json', json.dumps(m3).encode()))
            r3 = pg2.evaluate("[scr(), S.raw.w, S.C]")
            confere('imagem com cabeçalho que não dá pra ler também não é decodificada', r3[0] == 'montar' and r3[1] == r3[2] * 8, str(r3))

        with secao('Projeto com campos que não batem entre si'):
            torto = json.loads(json.dumps(j)); P = torto['projeto']
            usada = next(v for v in P['cells'] if v >= 0)
            P['order'] = [v for v in P['order'] if v != usada]
            P['autoOrder'] = [v for v in (P.get('autoOrder') or P['order']) if v != usada]
            P['gx'] = list(range(P['C'], -1, -1))  # linhas da grade de trás pra frente
            P.setdefault('settings', {})['convRegion'] = {'x0': -50, 'y0': -50, 'x1': 1e9, 'y1': 1e9}
            abrir_projeto(pg2, arquivo('torto.pixelart.json', json.dumps(torto).encode()))
            r = pg2.evaluate("""({tela: scr(), gx: S.gx, reg: S.convRegion, w: S.raw.w, h: S.raw.h,
                faltando: [...new Set(S.cells.flat().filter(v=>v>=0))].filter(v=>!S.order.includes(v)).length})""")
            confere('cor usada que faltava na ordem de montagem volta pra lista', r['tela'] == 'montar' and r['faltando'] == 0)
            confere('linhas da grade fora de ordem são descartadas', r['gx'] is None)
            confere('área de conversão maior que a imagem é cortada no tamanho dela', r['reg'] == {'x0': 0, 'y0': 0, 'x1': r['w'], 'y1': r['h']}, str(r['reg']))
            confere('nada disso gera erro de JavaScript', not erros2, '; '.join(erros2[:2]))
            v2 = pg2.evaluate('window.__csp')
            confere('nem esbarra na política de segurança (no celular)', not v2, str(v2)[:200])
            ctx2.close()

        with secao('Tamanho das imagens'):
            falso = bytes([0xFF, 0xD8, 0xFF, 0xC0, 0, 17, 8]) + (8000).to_bytes(2, 'big') + (10000).to_bytes(2, 'big') + bytes([3, 1, 0x22, 0, 2, 0x11, 1, 3, 0x11, 1, 0xFF, 0xD9])
            abrir_imagem(pg, arquivo('foto_80mp.jpg', falso))
            confere('foto de 80 MP é recusada sem decodificar', pg.evaluate('scr()') == 'escolher' and 'megapixels' in pg.inner_text('#pickErr'))
            b64 = pg.evaluate("""(async()=>{ const c=document.createElement('canvas'); c.width=6000; c.height=4000; const x=c.getContext('2d');
                x.fillStyle='#eee'; x.fillRect(0,0,6000,4000); x.fillStyle='#c33'; x.beginPath(); x.arc(3000,2000,1500,0,7); x.fill();
                const b=await new Promise(r=>c.toBlob(r,'image/jpeg',0.8)); const u=new Uint8Array(await b.arrayBuffer()); let s='';
                for(let i=0;i<u.length;i+=32768) s+=String.fromCharCode(...u.subarray(i,i+32768)); return btoa(s); })()""")
            abrir_imagem(pg, arquivo('foto_24mp.jpg', base64.b64decode(b64)))
            grande = pg.evaluate("""(()=>{ $('mode').value='convert'; $('mode').dispatchEvent(new Event('change')); $('cvW').value=200; $('zoom').value=40; build(false); go('montar'); draw();
                const cv=$('cv'); return [cv.width*cv.height, parseFloat(cv.style.width), S.C]; })()""")
            confere('gráfico enorme com zoom alto: o canvas não passa de 16 MP (o Safari do iPhone deixaria em branco)', grande[0] <= 16e6 and grande[1] > 4000, str(grande))
            pg.evaluate("$('zoom').value=20; $('cvW').value=48; $('mode').value='auto'; $('mode').dispatchEvent(new Event('change')); go('ajustar')"); pg.wait_for_timeout(500)
            confere('foto de 24 MP chega reduzida a 16 MP', pg.evaluate('scr()') == 'ajustar' and pg.evaluate('S.raw.w*S.raw.h') <= 16e6, pg.evaluate("S.raw.w+'x'+S.raw.h"))
            m = pg.evaluate("""(async()=>{ const b=await srcBlob(), d=await imageDims(b);
                return {raw:[S.raw.w,S.raw.h], tela:[S.srcCanvas.width,S.srcCanvas.height], salvo:[d.w,d.h]}; })()""")
            confere('a imagem fica guardada uma vez: a tela usa cópia de até 2 MP e o salvo sai inteiro',
                    m['tela'][0] * m['tela'][1] <= 2e6 and m['salvo'] == m['raw'], str(m))
            cmp = pg.evaluate("""(()=>{ const cv=$('cv'), x=cv.getContext('2d'), ler=()=>x.getImageData(0,0,cv.width,cv.height).data;
                $('cmp').checked=true; draw(); const a=ler();
                const guardada=S.srcCanvas; S.srcCanvas=fullCanvas(S.raw); draw(); const b=ler();
                S.srcCanvas.width=0; S.srcCanvas=guardada; $('cmp').checked=false; draw();
                let s=0; for(let i=0;i<a.length;i+=4) s+=Math.abs(a[i]-b[i])+Math.abs(a[i+1]-b[i+1])+Math.abs(a[i+2]-b[i+2]);
                return {linhas: !!(S.gx&&S.gy), dif: s/(a.length/4)/3}; })()""")
            confere('"Comparar com a original" com a cópia reduzida fica no mesmo lugar que com a inteira',
                    cmp['linhas'] and cmp['dif'] < 4, f"diferença média {cmp['dif']:.2f}")
            pg.evaluate("document.querySelectorAll('details.grp').forEach(d=>d.open=true)"); pg.click('#perspBtn'); pg.wait_for_timeout(300)
            pp = pg.evaluate("[PP.img.width*PP.img.height, PP.src.w, PP.src.h, S.raw.w, S.raw.h]")
            pg.keyboard.press('Escape'); pg.wait_for_timeout(100)
            confere('"Endireitar" mostra a cópia reduzida, marca os cantos na imagem inteira e solta a cópia ao fechar',
                    pp[0] <= 2e6 and pp[1:3] == pp[3:5] and pg.evaluate('PP.img === null'), str(pp))
            svg = (b'<svg xmlns="http://www.w3.org/2000/svg" width="10000" height="8000"><rect width="10000" height="8000" fill="#eee"/>'
                   b'<circle cx="5000" cy="4000" r="3000" fill="#36c"/></svg>')
            abrir_imagem(pg, arquivo('desenho_enorme.svg', svg))
            confere('SVG de 10000×8000 abre reduzido (é vetor: o tamanho declarado não custa memória)',
                    pg.evaluate('scr()') == 'ajustar' and 0 < pg.evaluate('S.raw.w*S.raw.h') <= 16e6, pg.evaluate("S.raw.w+'x'+S.raw.h"))
            antes = estado(pg); pg.evaluate("$('pickErr').textContent=''; fromSource({}, 10000, 8000, 'foto.heic')")
            confere('formato sem cabeçalho conhecido (ex.: HEIC no iPhone) é recusado pela dimensão antes de desenhar',
                    'megapixels' in pg.inner_text('#pickErr') and estado(pg) == antes)

        with secao('Leitura recusada não mexe na tela'):
            abrir_imagem(pg, arquivo('comprida.png', png(200, 1400, lambda x, y: (200, (y * 3) % 255, 80) if 20 < x < 180 and y % 40 < 35 else (255, 255, 255))))
            pg.evaluate("$('mode').value='convert'; $('mode').dispatchEvent(new Event('change'))"); pg.wait_for_timeout(600)
            antes = pg.evaluate("[S.C,S.R,S.conf.length,S.conf[0].length,S.gx.length,$('detected').textContent]")
            pg.evaluate("$('cvW').value=200; $('cvW').dispatchEvent(new Event('input'))"); pg.wait_for_timeout(900)
            depois = pg.evaluate("[S.C,S.R,S.conf.length,S.conf[0].length,S.gx.length,$('detected').textContent]")
            confere('a leitura grande demais é recusada e o gráfico anterior fica inteiro', antes == depois and 'grande demais' in pg.inner_text('#err'))

        with secao('Trocar imagem e desfazer'):
            tela(pg, 'escolher'); pg.locator('.excard').nth(1).click(); navegador.esperar(pg, "scr()==='ajustar'")
            confere('imagem nova volta a ser lida no automático (o "Tipo" forçado era da anterior)', pg.evaluate("$('mode').value") == 'auto' and pg.evaluate('S.kind') == 'sprite')
            pg.click('#goMontar'); pg.wait_for_timeout(700); pg.evaluate('S.step=Math.min(2,S.order.length); renderAll(); saveProject()'); pg.wait_for_timeout(500)
            ref = estado(pg)
            pg.click('#newImgBtn'); pg.wait_for_timeout(200)
            tab_ok = True
            for _ in range(6):
                pg.keyboard.press('Tab'); tab_ok &= pg.evaluate("$('newPick').contains(document.activeElement)")
            confere('o Tab não sai da janela de nova imagem', tab_ok)
            with pg.expect_file_chooser() as fc: pg.click('#npSwap')
            fc.value.set_files(arquivo('outra.png', png(16, 16, lambda x, y: (40, 90, 220) if (x // 4 + y // 4) % 2 else (250, 200, 60))))
            pg.wait_for_timeout(1500)
            trocou = estado(pg)['grade'] != ref['grade']
            pg.click('#toastB'); pg.wait_for_timeout(1500)
            voltou = estado(pg)
            confere('"Trocar a imagem" troca, e "Desfazer" devolve o projeto com a etapa', trocou and voltou['grade'] == ref['grade'] and voltou['etapa'] == ref['etapa'])

        with secao('Forma lisa sobre fundo liso'):
            abrir_imagem(pg, arquivo('quadro.png', png(300, 200, lambda x, y: (60, 60, 60) if 40 < x < 260 and 30 < y < 170 else (230, 230, 230))))
            confere('um retângulo de uma cor só não some como se fosse fundo', pg.evaluate('scr()') == 'ajustar' and pg.evaluate('S.C*S.R') > 0)

        with secao('Endireitar foto'):
            pg.evaluate("document.querySelectorAll('details.grp').forEach(d=>d.open=true)"); pg.click('#perspBtn'); pg.wait_for_timeout(300)
            pg.evaluate('PP.pts=[[10,10],[100,100],[200,200],[290,190]]; drawPersp()')
            confere('cantos em linha travam o botão "Endireitar"', pg.is_disabled('#pGo'))
            pg.evaluate('PP.pts=[[40,30],[260,30],[260,170],[40,170]]; drawPersp()')
            confere('cantos bons liberam', not pg.is_disabled('#pGo'))
            pg.keyboard.press('Escape')
            confere('Esc fecha a janela', pg.evaluate("$('persp').hidden"))

        confere('nenhum erro de JavaScript na página', not erros, '; '.join(erros[:2]))
        v1 = pg.evaluate('window.__csp')
        confere('a política de segurança não barrou nada do app em todos esses fluxos', not v1, str(v1)[:200])

        with secao('Safari em janela anônima (o banco não aceita a imagem como Blob)'):
            ctx7, p7, erros7 = nova_pagina(nav, js_extra=SEM_BLOB)
            p7.locator('.excard').nth(0).click(); navegador.esperar(p7, "scr()==='ajustar'")
            p7.click('#goMontar'); p7.wait_for_timeout(700)
            ok = p7.evaluate('saveProject()')
            gravado = p7.evaluate("(async()=>{ const p=await DB.get(S.projId); return p && [typeof p.src, String(p.src).slice(0,11)]; })()")
            aviso = p7.evaluate("$('saveState').textContent")
            confere('o projeto é guardado mesmo assim, com a imagem como texto', ok is True and gravado == ['string', 'data:image/'] and aviso.startswith('💾'), f'{ok} {gravado} {aviso[:30]}')
            sinc = p7.evaluate("""(()=>{ let n=0; const orig=IDBObjectStore.prototype.put; IDBObjectStore.prototype.put=function(...a){ n++; return orig.apply(this,a); };
                S.step=2; renderAll(); queueSave();
                Object.defineProperty(document,'visibilityState',{value:'hidden',configurable:true}); document.dispatchEvent(new Event('visibilitychange'));
                const dentro=n; IDBObjectStore.prototype.put=orig; return dentro; })()""")
            p7.wait_for_timeout(300)
            etapa = p7.evaluate("(async()=>{ await saving; const p=await DB.get(S.projId); return p && p.step; })()")
            p7.evaluate("delete document.visibilityState")
            confere('a gravação de emergência ao fechar também funciona', sinc == 1 and etapa == 2, f'gravações no evento: {sinc}, etapa guardada: {etapa}')
            p7.evaluate("document.querySelectorAll('details.grp').forEach(d=>d.open=true)")
            with p7.expect_download() as dl: p7.click('#expProj')
            arq7 = str(TMP / ('anonima-' + dl.value.suggested_filename)); dl.value.save_as(arq7)
            j7 = json.loads(pathlib.Path(arq7).read_text(encoding='utf-8'))
            confere('o arquivo de projeto continua levando a imagem original', str(j7['projeto'].get('src', '')).startswith('data:image/'))
            ref7 = estado(p7)
            p7.reload(); p7.wait_for_timeout(500)
            p7.evaluate("store('molde-craft','quad'); applyCraft('quad'); $('craftPick').hidden=true")
            p7.locator('.proj [data-a=open]').first.click(); navegador.esperar(p7, "scr()==='montar'", 10000)
            got7 = estado(p7)
            confere('e o projeto reabre igual, com a imagem original', all(got7[k] == ref7[k] for k in ('C', 'R', 'grade', 'cores', 'etapa')) and p7.evaluate('!!S.raw'),
                    f"etapa {got7['etapa']}")
            confere('nenhum erro na página', not erros7, '; '.join(erros7)[:120])
            ctx7.close()

        with secao('Em inglês (navegador em inglês)'):
            ctx8, p8, erros8 = nova_pagina(nav, locale='en-US')
            confere('abre em inglês quando o navegador não está em português',
                    p8.evaluate("[document.documentElement.lang, $('openBtn').textContent.trim(), $('langBtn').textContent]") == ['en', '📂 Open image', 'Português'])
            sobras = []
            sobras += p8.evaluate(SOBRA_PT)
            p8.locator('.excard').nth(0).click(); navegador.esperar(p8, "scr()==='ajustar'")
            p8.evaluate("document.querySelectorAll('details.grp').forEach(d=>d.open=true); $('unc').click(); $('cmp').click()")
            sobras += p8.evaluate(SOBRA_PT)
            confere('a leitura da imagem é descrita em inglês', p8.evaluate("$('detected').textContent").startswith('Read as: Pixel drawing'), p8.evaluate("$('detected').textContent"))
            # cada "?" de ajuda
            ajudas = p8.evaluate("""(()=>{ const out=[]; document.querySelectorAll('[data-h]').forEach(b=>{ b.click(); out.push($('tip').innerText); b.click(); }); return out; })()""")
            pt_ajuda = [a[:60] for a in ajudas if p8.evaluate("t => /[ãõçáéíóúâêôà]|\\b(não|você|pra|com|uma|cores|quadradinhos)\\b/i.test(t)", a)]
            p8.click('#goMontar'); p8.wait_for_timeout(600)
            p8.evaluate("$('runMode').click()"); p8.click('#next'); p8.click('#next'); p8.wait_for_timeout(200)
            p8.evaluate("$('seeRows').click()")
            sobras += p8.evaluate(SOBRA_PT)
            texto = p8.evaluate('rowsText()')
            confere('nenhum texto em português na tela, nos rótulos nem nas dicas de ajuda', not sobras and not pt_ajuda and len(ajudas) >= 30,
                    '; '.join(sobras + pt_ajuda)[:300])
            confere('o gráfico em texto sai em inglês', 'Colors, in building order:' in texto and 'Row 1:' in texto and 'Linha' not in texto, texto[:120])
            # celular: a barra de baixo
            ctx9, p9, erros9 = nova_pagina(nav, locale='en-US', **navegador.celular())
            p9.locator('.excard').nth(1).click(); navegador.esperar(p9, "scr()==='ajustar'"); p9.click('#goMontar'); p9.wait_for_timeout(600)
            p9.click('#mNext'); p9.wait_for_timeout(200)
            confere('a barra de baixo do celular também', not p9.evaluate(SOBRA_PT), str(p9.evaluate(SOBRA_PT))[:200])
            ctx9.close()
            # trocar de idioma no meio da montagem, ida e volta
            antes = p8.evaluate('[S.step, S.seg]')
            p8.click('#langBtn'); p8.wait_for_timeout(200)
            pt = p8.evaluate("[document.documentElement.lang, $('langBtn').textContent, $('stepLabel').textContent, $('backAjustar').textContent.trim(), load('pixelart-lang')]")
            confere('o botão troca pra português na hora, sem perder a etapa', pt[0] == 'pt-BR' and pt[1] == 'English' and pt[2].startswith(f'Etapa {antes[0]} de') and pt[3] == '◀ Voltar aos ajustes' and pt[4] == 'pt'
                    and p8.evaluate('[S.step, S.seg]') == antes and antes[0] >= 1, f'{pt} {antes}')
            p8.click('#langBtn'); p8.wait_for_timeout(200)
            confere('e volta pro inglês sem sobrar nada em português', not p8.evaluate(SOBRA_PT) and p8.evaluate("$('stepLabel').textContent").startswith(f'Step {antes[0]} of'),
                    str(p8.evaluate(SOBRA_PT))[:200])
            p8.reload(); p8.wait_for_timeout(500)
            confere('a escolha fica guardada', p8.evaluate("document.documentElement.lang") == 'en')
            nomes = p8.evaluate("""(()=>{ const out=new Set(); for(let r=0;r<256;r+=17) for(let g=0;g<256;g+=17) for(let b=0;b<256;b+=17){
                const n=colorName([r,g,b]); for(const suf of ['', ' mais claro', ' médio', ' mais escuro', ' 2']) out.add(colorLabel(n+suf)); }
                return [...out]; })()""")
            pt_cor = [n for n in nomes if p8.evaluate("t => /[ãõçáéíóúâêôà]|\\b(mais|claro|escuro|médio|acinzentado|vivo|de|cinza|preto|branco|vermelho|azul|verde|amarelo|rosa|roxo|marrom|laranja)\\b/i.test(t)", n)]
            confere('nomes de cor em inglês para qualquer cor, com todos os modificadores', not pt_cor and len(nomes) > 50, f'{len(nomes)} nomes; em português: {pt_cor[:6]}')
            confere('nenhum erro na página', not erros8, '; '.join(erros8)[:120])
            ctx8.close()

        with secao('Ajudante offline (site de teste em 127.0.0.1)'):
            site = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(SiteDeTeste, directory=str(PASTA_APP)))
            threading.Thread(target=site.serve_forever, daemon=True).start()
            base = f'http://127.0.0.1:{site.server_address[1]}'
            if navegador.NAVEGADOR == 'chromium':
                # servidor à parte, simples (não mexe nas contagens do site de teste)
                class Quieto(http.server.SimpleHTTPRequestHandler):
                    def log_message(self, *a): pass
                lento = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quieto, directory=str(PASTA_APP)))
                threading.Thread(target=lento.serve_forever, daemon=True).start()
                # conexão lenta (~60 KB/s: a página leva uns 5 s pra chegar): o aviso de falha nunca pode aparecer
                falsos = []
                for loc in ('pt-BR', 'en-US'):
                    ctxL = nav.new_context(locale=loc, service_workers='block'); pL = ctxL.new_page()
                    cdpL = ctxL.new_cdp_session(pL); cdpL.send('Network.enable')
                    cdpL.send('Network.emulateNetworkConditions', {'offline': False, 'latency': 150, 'downloadThroughput': 60000, 'uploadThroughput': 60000})
                    pL.goto(f'http://127.0.0.1:{lento.server_address[1]}/', wait_until='commit'); t0 = time.time(); comecou = None
                    while time.time() - t0 < 30:
                        try:
                            e = pL.evaluate("(()=>{ const a=document.getElementById('semApp'); return [!!a && getComputedStyle(a).visibility==='visible', typeof S==='object' && !a]; })()")
                        except Exception: e = [False, False]
                        if e[0]: falsos.append(f'{loc} aos {time.time() - t0:.1f} s'); break
                        if e[1]: comecou = time.time() - t0; break
                        time.sleep(0.15)
                    if comecou is None and not falsos: falsos.append(f'{loc}: não começou em 30 s')
                    elif comecou is not None and comecou < 2.5: falsos.append(f'{loc}: começou em {comecou:.1f} s, a conexão lenta não pegou')
                    ctxL.close()
                lento.shutdown()
                confere('com conexão lenta, o aviso "não conseguiu começar" nunca aparece enquanto o app ainda está chegando', not falsos, '; '.join(falsos))
            ctx3 = nav.new_context(locale='pt-BR'); ctx3.add_init_script(VIGIA_CSP); p3 = ctx3.new_page(); erros3 = []
            p3.on('pageerror', lambda e: erros3.append(str(e)[:200]))
            try:
                p3.goto(base + '/vizinho')
                if not p3.evaluate("'serviceWorker' in navigator && 'caches' in self"):
                    print('  (pulado: este navegador não roda o ajudante offline aqui)')
                else:
                    # guardados que já existiam no mesmo endereço: de outro app, de outra cópia do PIXEL ART,
                    # uma versão velha deste e o nome usado pelas versões antigas do ajudante
                    p3.evaluate("""(async()=>{ for(const n of ['outro-app','pixelart:/outra-copia/:dev','pixelart:/pixelart/:velho','pixelart-v2']){
                        const c=await caches.open(n); await c.put('/guardado-'+encodeURIComponent(n), new Response('oi')); } })()""")
                    p3.goto(base + '/pixelart/')
                    navegador.esperar(p3, '!!navigator.serviceWorker.controller', 30000)
                    ks = p3.evaluate('caches.keys()')
                    confere('o ajudante apaga só o guardado antigo dele; o de outro app e o de outra cópia ficam',
                            'outro-app' in ks and 'pixelart:/outra-copia/:dev' in ks and 'pixelart:/pixelart/:dev' in ks
                            and 'pixelart:/pixelart/:velho' not in ks and 'pixelart-v2' not in ks, str(ks))
                    c0 = SiteDeTeste.contagem['/pixelart/manifest.json']
                    p3.evaluate("Promise.all([fetch('/pixelart/manifest.json'), fetch('/pixelart/manifest.json')])"); p3.wait_for_timeout(400)
                    confere('cópia guardada com menos de um dia não gasta requisição a mais', SiteDeTeste.contagem['/pixelart/manifest.json'] == c0,
                            f"{c0} -> {SiteDeTeste.contagem['/pixelart/manifest.json']}")
                    ler = "fetch('/pixelart/icons/favicon-32.png').then(r=>r.text()).then(t=>t.slice(0,10))"
                    SiteDeTeste.icone_novo = True
                    primeiro = p3.evaluate(ler); p3.wait_for_timeout(600); segundo = p3.evaluate(ler)
                    SiteDeTeste.icone_novo = False
                    confere('ícone trocado no servidor (cópia guardada com mais de um dia): abre o guardado na hora e na visita seguinte já vem o novo', primeiro != 'ICONE-NOVO' and segundo == 'ICONE-NOVO', f'{primeiro!r} -> {segundo!r}')
                    p3.goto(base + '/pixelart/nao-existe.html')  # outra página do mesmo site (um 404)
                    SiteDeTeste.modo = 'erro'; p3.goto(base + '/pixelart/')
                    confere('servidor com erro: abre o app guardado, não a página de erro', p3.evaluate(ABERTO))
                    guardado = p3.evaluate("caches.match('/pixelart/index.html').then(r=>r?r.text():'').then(t=>t.includes('PIXEL ART') && t.length>100000)")
                    confere('nem a página de erro nem outra página do site tomam o lugar do app guardado', guardado)
                    SiteDeTeste.modo = 'fora'; p3.goto(base + '/pixelart/')
                    confere('sem internet: o app abre do aparelho', p3.evaluate(ABERTO))
                    confere('e sem erro de JavaScript', not erros3, '; '.join(erros3[:2]))
                    v3 = p3.evaluate('window.__csp')
                    confere('nem esbarra na política de segurança (servidor, ajudante offline, manifesto e ícones)', not v3, str(v3)[:200])
            finally:
                SiteDeTeste.modo = 'normal'; ctx3.close(); site.shutdown()
        with secao('O que vai ao ar'):
            arquivos = sorted(str(f.relative_to(PASTA_APP)) for f in PASTA_APP.rglob('*') if f.is_file())
            esperado = ['icons/apple-touch-icon.png', 'icons/favicon-32.png', 'icons/icon-192.png', 'icons/icon-512.png', 'icons/icon-maskable-512.png',
                        'index.html', 'manifest.json', 'screenshots/previa.png', 'sw.js']
            confere('a publicação leva só os arquivos do app (sem testes, automação ou README)', arquivos == esperado, str(arquivos))
            pagina = (PASTA_APP / 'index.html').read_text(encoding='utf-8')
            dic = json.loads(re.search(r'^const EN = (\{.*\});$', pagina, re.M).group(1))
            sem_traducao = set()
            for bloco in re.findall(r'<script>(.*?)</script>', pagina, re.S):
                for m in re.finditer(r"\btt\(\s*(?:'((?:[^'\\]|\\.)*)'|\"((?:[^\"\\]|\\.)*)\"|`((?:[^`\\$]|\\.)*)`)\s*[,)]", bloco):
                    if '//' in bloco[bloco.rfind('\n', 0, m.start()) + 1:m.start()]: continue  # exemplo dentro de comentário
                    k = next(g for g in m.groups() if g is not None)
                    if k not in dic: sem_traducao.add(k)
            confere('todo texto escrito direto no código (tt("...")) tem tradução em inglês', not sem_traducao, '; '.join(sorted(sem_traducao))[:200])
            quebrado = pathlib.Path(tempfile.mkdtemp(prefix='pixelart-quebrado-'))
            original = (PASTA_APP / 'index.html').read_text(encoding='utf-8'); i = original.rindex('</script>')  # o script do app é o último
            (quebrado / 'index.html').write_text(original[:i] + '/* mexido depois do carimbo */' + original[i:], encoding='utf-8')
            ctx6 = nav.new_context(locale='pt-BR'); p6 = ctx6.new_page(); p6.goto((quebrado / 'index.html').as_uri()); p6.wait_for_timeout(3200)
            confere('se o app não consegue começar, aparece um aviso dizendo o que fazer (em vez de página parada)',
                    p6.evaluate("getComputedStyle($$aviso=document.getElementById('semApp')).visibility") == 'visible' if False else
                    p6.evaluate("(()=>{ const a=document.getElementById('semApp'); return !!a && getComputedStyle(a).visibility==='visible'; })()"))
            confere('e a página parada embaixo dele some (só o aviso fica), enquanto no app que começou nada some',
                    p6.evaluate("getComputedStyle(document.querySelector('main')).visibility") == 'hidden' and pg.evaluate("getComputedStyle(document.querySelector('main')).visibility") == 'visible')
            ctx6.close()
            ctxN = nav.new_context(locale='pt-BR', java_script_enabled=False); pN = ctxN.new_page(); pN.goto(APP); pN.wait_for_timeout(3000)
            confere('sem JavaScript, o aviso aparece (pelo relógio, já que nada vai começar)',
                    pN.evaluate("getComputedStyle(document.getElementById('semApp')).visibility") == 'visible' if False else
                    pN.locator('#semApp').is_visible())
            ctxN.close()
            ctx7 = nav.new_context(locale='en-US'); p7 = ctx7.new_page(); p7.goto((quebrado / 'index.html').as_uri()); p7.wait_for_timeout(3200)
            confere('com o navegador em inglês também (a página escondida pra trocar o idioma não esconde o aviso)',
                    p7.evaluate("(()=>{ const a=document.getElementById('semApp'); return !!a && getComputedStyle(a).visibility==='visible' && getComputedStyle(document.querySelector('main')).visibility==='hidden'; })()"))
            ctx7.close()

        with secao('Política de segurança e carimbo da publicação'):
            ctx4, p4, erros4 = nova_pagina(nav)
            tem = p4.evaluate("!!document.querySelector('meta[http-equiv=\"Content-Security-Policy\"]')")
            p4.evaluate("""try{ document.body.insertAdjacentHTML('beforeend', '<img src=x onerror="window.__xss=1">'); }catch(e){ /* Trusted Types: recusado antes de entrar */ }
                try{ const sc=document.createElement('script'); sc.textContent='window.__xss2=1'; document.body.appendChild(sc); }catch(e){ /* idem */ }""")
            p4.wait_for_timeout(400)
            confere('código injetado na página não roda (nem atributo onerror, nem <script> novo)',
                    tem and p4.evaluate("[window.__xss, window.__xss2]") == [None, None] and len(p4.evaluate('window.__csp')) >= 2)
            estilo = p4.evaluate("""(async()=>{ const d=document.createElement('div'); d.id='inj'; d.textContent='x'; d.setAttribute('style','color: rgb(255, 0, 0)');
                document.body.appendChild(d); const st=document.createElement('style'); st.textContent='#inj{background: rgb(0, 255, 0)}'; document.head.appendChild(st);
                await new Promise(r=>setTimeout(r,100)); const c=getComputedStyle(d); return [c.color, c.backgroundColor]; })()""")
            confere('estilo injetado também não pega (nem atributo style, nem <style> novo): a política não tem mais unsafe-inline',
                    estilo[0] != 'rgb(255, 0, 0)' and estilo[1] != 'rgb(0, 255, 0)' and "unsafe-inline" not in p4.evaluate("document.querySelector('meta[http-equiv=\"Content-Security-Policy\"]').content"), str(estilo))
            tt_ = p4.evaluate("""(()=>{ if(!window.trustedTypes) return 'sem'; try{ document.createElement('div').innerHTML='<b>x</b>'; return 'aceitou'; }catch(e){ return 'recusou'; } })()""")
            confere('HTML em texto puro é recusado pelo próprio navegador (Trusted Types), onde ele sabe fazer isso',
                    tt_ in ('recusou', 'sem') and "require-trusted-types-for 'script'" in p4.evaluate("document.querySelector('meta[http-equiv=\"Content-Security-Policy\"]').content"), tt_)
            molde = p4.evaluate("""(()=>{ let jogou=false; try{ setHTML(document.createElement('div'), '<b>x</b>'); }catch(e){ jogou=e instanceof TypeError; }
                return [jogou, h`<i>${'<img src=x onerror=alert(1)>'}</i>`.s, h`${[h`<b>${'&'}</b>`, '<']}`.s]; })()""")
            confere('HTML do código só entra pelo molde: texto solto é recusado e tudo é escapado por padrão',
                    molde == [True, '<i>&lt;img src=x onerror=alert(1)&gt;</i>', '<b>&amp;</b>&lt;'], str(molde))
            codigo = (PASTA_APP / 'index.html').read_text(encoding='utf-8')
            js = ''.join(re.findall(r'<script>(.*?)</script>', codigo, re.S))
            soltos = [m for m in ('insertAdjacentHTML', 'outerHTML', 'document.write') if m in js]
            confere('nenhum outro jeito de pôr HTML na página no código (só o setHTML usa innerHTML)', js.count('.innerHTML') == 1 and not soltos and ' style="' not in codigo,
                    f"innerHTML: {js.count('.innerHTML')}, outros: {soltos}")
            # o nome que o leitor de tela lê: o texto sem o que está escondido dele (aria-hidden), ou o aria-label
            emo = p4.evaluate("""[...document.querySelectorAll('button, summary')].map(b=>{ if(b.getAttribute('aria-label')) return '';
                const c=b.cloneNode(true); c.querySelectorAll('[aria-hidden=true]').forEach(e=>e.remove()); return c.textContent.trim(); })
                .filter(t=>/^[\\u2190-\\u27bf\\u2b00-\\u2bff]|^\\p{Extended_Pictographic}/u.test(t) && /\\s\\S/.test(t)).map(t=>t.slice(0,20))""")
            confere('botões com emoji no começo têm nome sem o emoji pro leitor de tela', not emo, str(emo))
            p4.evaluate("document.documentElement.dataset.theme='dark'; $('pickErr').textContent='Erro de teste'")
            ctr = p4.evaluate(f"({CONTRASTE})('#pickErr', '#drop')")
            confere('mensagem de erro legível no tema escuro (pelo menos 4,5:1)', ctr >= 4.5, f'{ctr}:1')
            ctx4.close()
            spec = importlib.util.spec_from_file_location('carimbar', AQUI.parent / '.github' / 'carimbar.py')
            carimbo = importlib.util.module_from_spec(spec); spec.loader.exec_module(carimbo)
            pub = pathlib.Path(tempfile.mkdtemp(prefix='pixelart-pub-'))
            for n in ('index.html', 'sw.js'): shutil.copy(AQUI.parent / n, pub / n)
            carimbo.carimbar(pub, versao='abc123def456', endereco='https://alguem.github.io/pixel-art')
            carimbo.carimbar(pub, versao='abc123def456', endereco='https://alguem.github.io/pixel-art')  # de novo: não duplica nada
            pag = (pub / 'index.html').read_text(encoding='utf-8')
            confere('a publicação ganha a prévia de link com endereço completo, o endereço oficial (canonical) e a versão do ajudante offline',
                    pag.count('Content-Security-Policy') == 1 and pag.count('og:image" content="https://alguem.github.io/pixel-art/screenshots/previa.png"') == 1
                    and pag.count('<link rel="canonical" href="https://alguem.github.io/pixel-art/">') == 1
                    and "const VERSAO = PREFIXO + 'abc123def456';" in (pub / 'sw.js').read_text(encoding='utf-8'))
            # arquivo salvo no Windows (quebra de linha \r\n): a impressão digital tem que bater do mesmo jeito
            crlf = pathlib.Path(tempfile.mkdtemp(prefix='pixelart-crlf-'))
            (crlf / 'index.html').write_bytes((AQUI.parent / 'index.html').read_text(encoding='utf-8').replace('\n', '\r\n').encode('utf-8'))
            carimbo.carimbar(crlf)
            ctx5 = nav.new_context(locale='pt-BR'); p5 = ctx5.new_page(); p5.goto((crlf / 'index.html').as_uri()); p5.wait_for_timeout(400)
            confere('index.html com quebra de linha do Windows continua abrindo depois do carimbo', p5.evaluate(ABERTO))
            ctx5.close()
        nav.close()
    falhas = resultados.count(False)
    print(f'\n{len(resultados) - falhas} de {len(resultados)} conferências ok.' + ('' if not falhas else f' {falhas} FALHARAM.'))
    sys.exit(1 if falhas else 0)


if __name__ == '__main__':
    main()
