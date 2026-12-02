"""Qual navegador os testes usam, e qual app eles abrem.

    PIXELART_BROWSER=chromium (padrão) | firefox | webkit
    PIXELART_CHROME=/caminho/do/chrome   (opcional, só pro chromium: usa um Chrome já instalado)

Os testes abrem uma cópia do app com o mesmo carimbo da publicação (a política de segurança, veja
.github/carimbar.py): assim o que é testado é o que vai ao ar.
"""
import importlib.util, os, pathlib, shutil, tempfile

RAIZ = pathlib.Path(__file__).resolve().parent.parent

NAVEGADOR = os.environ.get('PIXELART_BROWSER', 'chromium').strip().lower() or 'chromium'
if NAVEGADOR not in ('chromium', 'firefox', 'webkit'):
    raise SystemExit(f'PIXELART_BROWSER="{NAVEGADOR}" não existe: use chromium, firefox ou webkit.')


def abrir(pw):
    if NAVEGADOR == 'chromium':
        cam = os.environ.get('PIXELART_CHROME')
        return pw.chromium.launch(executable_path=cam, args=['--no-sandbox'] if cam else [])
    return getattr(pw, NAVEGADOR).launch()


def celular():
    """Opções de um celular de tela estreita e com toque (o Firefox não aceita is_mobile)."""
    kw = dict(viewport={'width': 412, 'height': 860}, has_touch=True)
    if NAVEGADOR != 'firefox':
        kw['is_mobile'] = True
    return kw


def carimbo():
    spec = importlib.util.spec_from_file_location('carimbar', RAIZ / '.github' / 'carimbar.py')
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def app_de_teste():
    """Pasta com o site montado e carimbado do mesmo jeito que a publicação faz (só os arquivos que vão ao ar)."""
    destino = pathlib.Path(tempfile.mkdtemp(prefix='pixelart-app-')) / 'site'
    c = carimbo()
    c.montar_site(RAIZ, destino)
    c.carimbar(destino)
    return destino


def esperar(pg, expressao, timeout=60000):
    """Espera a expressão ficar verdadeira na página. (O wait_for_function do playwright monta a conta com eval,
    e a política de segurança do app, com razão, não deixa: aqui a conta é feita de fora, a cada 100 ms.)"""
    fim = timeout / 100
    while not pg.evaluate(expressao):
        fim -= 1
        if fim <= 0:
            raise TimeoutError(f'esperei {timeout // 1000} s por: {expressao}')
        pg.wait_for_timeout(100)
