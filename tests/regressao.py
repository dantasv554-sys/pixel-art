"""Bateria de regressão do PIXEL ART.

Abre cada imagem de tests/imagens (e de tests/imagens-locais, se existir) no app de verdade,
num navegador sem janela, e compara a leitura com o resultado guardado. Se uma mudança no código
alterar a leitura de alguma imagem, aparece aqui antes de chegar em quem usa.

    python regressao.py            compara com o resultado guardado
    python regressao.py --gravar   guarda a leitura atual como a certa (depois de conferir!)

Precisa de: pip install -r tests/requisitos.txt   e   python -m playwright install chromium
Outro navegador: PIXELART_BROWSER=firefox (ou webkit), depois de instalar ele no playwright.
"""
import hashlib, json, os, pathlib, sys
from playwright.sync_api import sync_playwright
import navegador

AQUI = pathlib.Path(__file__).resolve().parent
APP = (navegador.app_de_teste() / 'index.html').as_uri()  # cópia carimbada, igual à publicada
CONJUNTOS = [('imagens', 'esperado.json'), ('imagens-locais', 'esperado-locais.json')]
TIPOS = {'.png', '.jpg', '.jpeg', '.webp', '.gif', '.bmp'}

# a grade inteira vai junto, compacta: paleta + uma letra (ou duas) por quadradinho, '.' = vazio.
# Assim, quando algo muda, dá pra dizer exatamente quais quadradinhos mudaram.
LER = r"""() => {
  const usadas = [...new Set(S.cells.flat().filter(v => v >= 0))], ix = new Map(usadas.map((v, i) => [v, i]));
  const A = '0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ', L = usadas.length > 62 ? 2 : 1;
  const cod = i => L === 1 ? A[i] : A[Math.floor(i / 62)] + A[i % 62];
  return {
    tipo: S.kind, tamanho: S.C + 'x' + S.R,
    cores: S.colors.filter(c => c.count > 0).length,
    vazios: S.cells.flat().filter(v => v < 0).length,
    duvidas: uncertainList().length,
    lido: $('detected').textContent.replace('Lido como: ', ''),
    paleta: usadas.map(v => hex(S.colors[v].rgb)),
    linhas: S.cells.map(r => r.map(v => v < 0 ? '.'.repeat(L) : cod(ix.get(v))).join(''))
  };
}"""
ALFA = '0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ'

def celulas(r):
    """grade guardada -> lista de linhas com a cor de cada quadradinho ('' = vazio)"""
    pal, L = r.get('paleta') or [], 2 if len(r.get('paleta') or []) > 62 else 1
    out = []
    for lin in r.get('linhas') or []:
        cel = [lin[i:i + L] for i in range(0, len(lin), L)]
        out.append(['' if c.startswith('.') else pal[ALFA.index(c[0]) * 62 + ALFA.index(c[1]) if L == 2 else ALFA.index(c)] for c in cel])
    return out

def diferenca_grade(a, b):
    ga, gb = celulas(a), celulas(b)
    if len(ga) != len(gb) or any(len(x) != len(y) for x, y in zip(ga, gb)): return 'o tamanho da grade mudou'
    muda = [(i + 1, j + 1, x, y) for i, (la, lb) in enumerate(zip(ga, gb)) for j, (x, y) in enumerate(zip(la, lb)) if x != y]
    if not muda: return ''
    ex = ', '.join(f'linha {i} coluna {j}: {x or "vazio"} -> {y or "vazio"}' for i, j, x, y in muda[:5])
    return f'{len(muda)} quadradinho(s) mudaram (ex.: {ex}{" ..." if len(muda) > 5 else ""})'

def ler(pagina, abrir):
    erros = []
    pagina.on('pageerror', lambda e: erros.append(str(e)[:200]))
    pagina.goto(APP); pagina.wait_for_timeout(300)
    pagina.evaluate("store('molde-craft','quad'); applyCraft('quad'); $('craftPick').hidden=true")
    abrir(pagina)
    navegador.esperar(pagina, "scr()==='ajustar' || $('pickErr').textContent", timeout=90000)
    if pagina.evaluate("scr()") != 'ajustar':
        return {'falhou': pagina.inner_text('#pickErr'), 'erros': erros}
    r = pagina.evaluate(LER)
    r['grade'] = hashlib.sha1(json.dumps([r['paleta'], r['linhas']]).encode()).hexdigest()[:16]  # assinatura da grade inteira
    if erros: r['erros'] = erros
    return r

def abrir_arquivo(caminho):
    def f(p):
        with p.expect_file_chooser() as fc: p.click('#openBtn')
        fc.value.set_files(str(caminho))
    return f

def abrir_exemplo(i):
    return lambda p: p.locator('.excard').nth(i).click()

def main():
    gravar = '--gravar' in sys.argv
    problemas = 0
    with sync_playwright() as pw:
        nav = navegador.abrir(pw)  # qual navegador: veja navegador.py (PIXELART_BROWSER, PIXELART_CHROME)
        for pasta, arq in CONJUNTOS:
            d = AQUI / pasta
            if not d.is_dir(): continue
            casos = {f.name: abrir_arquivo(f) for f in sorted(d.iterdir()) if f.suffix.lower() in TIPOS}
            if pasta == 'imagens':
                for i in range(4): casos[f'exemplo {i+1}'] = abrir_exemplo(i)
            agora = {}
            for nome, abrir in casos.items():
                pg = nav.new_page(viewport={'width': 1280, 'height': 900}, locale='pt-BR')
                agora[nome] = ler(pg, abrir); pg.close()
            alvo = AQUI / arq
            if gravar:
                alvo.write_text(json.dumps(agora, ensure_ascii=False, indent=1), encoding='utf-8')
                print(f'{pasta}: {len(agora)} leituras guardadas em {arq}')
                continue
            antes = json.loads(alvo.read_text(encoding='utf-8')) if alvo.exists() else {}
            for nome, r in agora.items():
                a = antes.get(nome)
                if a is None: print(f'  NOVO   {nome}: {r}  (rode com --gravar depois de conferir)'); continue
                dif = {k: (a.get(k), r.get(k)) for k in set(a) | set(r) if k not in ('paleta', 'linhas') and a.get(k) != r.get(k)}
                if dif:
                    problemas += 1
                    print(f'  MUDOU  {nome}: ' + ('; '.join(f'{k}: {x} -> {y}' for k, (x, y) in dif.items() if k != 'grade') or 'a grade'))
                    if 'grade' in dif and a.get('linhas'): print('         ' + diferenca_grade(a, r))
                else: print(f'  ok     {nome}  ({r.get("tamanho")}, {r.get("cores")} cores)')
            for nome in set(antes) - set(agora): print(f'  SUMIU  {nome}')
        nav.close()
    if not gravar:
        print('\nTudo igual.' if not problemas else f'\n{problemas} leitura(s) mudaram. Confira se foi de propósito.')
        sys.exit(1 if problemas else 0)

if __name__ == '__main__':
    main()
