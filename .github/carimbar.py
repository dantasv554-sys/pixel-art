"""Carimbo da publicação do PIXEL ART.

Roda sozinho no GitHub na hora de publicar (e os testes usam o mesmo carimbo, pra testar o que vai ao ar).

    python .github/carimbar.py PASTA [--site DESTINO] [--versao V] [--endereco https://seu-usuario.github.io/repositorio/]

Com --site, primeiro copia pra DESTINO só o que vai ao ar (PUBLICADOS) e carimba a cópia; o repositório fica intacto.

O que ele faz no index.html (e no sw.js) da PASTA:
- coloca a política de segurança (CSP) com a impressão digital (hash) de cada <script> da página: o navegador
  só roda script que bate com ela, então um código injetado por um arquivo malicioso não roda;
- com --endereco: completa a prévia de link (endereço e imagem com o endereço completo, que Reddit, WhatsApp e
  companhia exigem);
- com --versao: carimba a versão do ajudante offline (sw.js), pra quem já instalou receber a atualização.

Como a impressão digital é calculada aqui, na hora de publicar, mexer no index.html à mão continua funcionando.
(Se a política fosse escrita no arquivo, qualquer mudança no código faria o navegador bloquear o app inteiro.)
"""
import argparse, base64, hashlib, html, pathlib, re, shutil, sys

# o que vai ao ar: o resto do repositório (testes, automação, README) fica só no GitHub
PUBLICADOS = ['index.html', 'sw.js', 'manifest.json', 'icons', 'screenshots/previa.png']

SCRIPT = re.compile(r'<script(\s[^>]*)?>(.*?)</script>', re.S | re.I)
STYLE = re.compile(r'<style(?:\s[^>]*)?>(.*?)</style>', re.S | re.I)
META_CSP = re.compile(r'\s*<meta http-equiv="Content-Security-Policy"[^>]*>', re.I)


def impressao(codigo):
    # o navegador lê as quebras de linha do Windows (\r\n) como \n antes de calcular: aqui também
    codigo = codigo.replace('\r\n', '\n').replace('\r', '\n')
    return "'sha256-" + base64.b64encode(hashlib.sha256(codigo.encode('utf-8')).digest()).decode() + "'"


def politica(pagina):
    """A política pra esta página: só os scripts e os estilos dela, nada de fora."""
    impressoes = []
    for atributos, codigo in SCRIPT.findall(pagina):
        if atributos and 'src=' in atributos.lower():
            raise SystemExit('carimbar: esta página tem <script src=...>; a política só sabe lidar com script dentro da página.')
        impressoes.append(impressao(codigo))
    if not impressoes:
        raise SystemExit('carimbar: não achei nenhum <script> na página.')
    estilos = [impressao(css) for css in STYLE.findall(pagina)]
    return '; '.join([
        "default-src 'none'",
        'script-src ' + ' '.join(impressoes),       # só os scripts desta página, do jeito que foram publicados
        'style-src ' + (' '.join(estilos) or "'none'"),  # só o <style> desta página; nenhum estilo escrito direto num elemento
        "img-src 'self' data: blob:",                # ícones do app e imagens abertas no aparelho
        "connect-src 'self' data: blob:",            # ler a imagem guardada no projeto
        "worker-src 'self'",                         # o ajudante offline (sw.js)
        "manifest-src 'self'",
        "object-src 'none'", "base-uri 'none'", "form-action 'none'",
        "require-trusted-types-for 'script'",       # HTML em texto puro é recusado pelo navegador...
        'trusted-types pixelart',                    # ...a não ser pela única política, que só o setHTML usa
    ])


def com_politica(pagina):
    """Devolve a página com a política (refaz, se já tinha)."""
    pagina = META_CSP.sub('', pagina)
    meta = '<meta http-equiv="Content-Security-Policy" content="' + html.escape(politica(pagina), quote=False).replace('"', '&quot;') + '">'
    m = re.search(r'<meta charset="?utf-8"?\s*/?>', pagina, re.I)
    if not m:
        raise SystemExit('carimbar: não achei <meta charset="utf-8"> pra colocar a política logo depois.')
    return pagina[:m.end()] + '\n' + meta + pagina[m.end():]


def com_previa(pagina, endereco):
    """Prévia de link com endereço completo (og:url, og:image) e o endereço oficial da página (canonical)."""
    endereco = endereco.rstrip('/') + '/'
    for prop in ('og:url', 'og:image', 'og:image:width', 'og:image:height', 'og:image:alt'):
        pagina = re.sub(r'\s*<meta property="' + re.escape(prop) + r'"[^>]*>', '', pagina)
    pagina = re.sub(r'\s*<meta name="twitter:card"[^>]*>', '', pagina)
    pagina = re.sub(r'\s*<link rel="canonical"[^>]*>', '', pagina)
    e = html.escape(endereco, quote=True)
    tags = (f'\n<meta property="og:url" content="{e}">'
            f'\n<meta property="og:image" content="{e}screenshots/previa.png">'
            '\n<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">'
            '\n<meta property="og:image:alt" content="PIXEL ART: um desenho vira gráfico de quadradinhos, montado cor por cor">'
            '\n<meta name="twitter:card" content="summary_large_image">'
            f'\n<link rel="canonical" href="{e}">')
    m = re.search(r'<meta property="og:type"[^>]*>', pagina)
    if m:
        return pagina[:m.end()] + tags + pagina[m.end():]
    i = pagina.lower().index('</head>')
    return pagina[:i] + tags.lstrip('\n') + '\n' + pagina[i:]


def com_versao(sw, versao):
    if not re.fullmatch(r'[A-Za-z0-9._-]{1,64}', versao):
        raise SystemExit(f'carimbar: versão "{versao}" inválida (só letras, números, ponto, traço e sublinhado).')
    novo, n = re.subn(r"^const VERSAO = PREFIXO \+ '[^']*';", f"const VERSAO = PREFIXO + '{versao}';", sw, flags=re.M)
    if n != 1:
        raise SystemExit('carimbar: não achei a linha "const VERSAO = PREFIXO + ..." no sw.js.')
    return novo


def montar_site(raiz, destino):
    """Copia pra destino só os arquivos publicados e confere que tudo o que o ajudante offline guarda está lá."""
    raiz, destino = pathlib.Path(raiz), pathlib.Path(destino)
    if destino.exists():
        shutil.rmtree(destino)
    for item in PUBLICADOS:
        de, para = raiz / item, destino / item
        if not de.exists():
            raise SystemExit(f'carimbar: falta {item} no repositório.')
        para.parent.mkdir(parents=True, exist_ok=True)
        (shutil.copytree if de.is_dir() else shutil.copy2)(de, para)
    sw = (destino / 'sw.js').read_text(encoding='utf-8')
    lista = re.search(r'const ARQUIVOS = \[(.*?)\];', sw, re.S)
    if not lista:
        raise SystemExit('carimbar: não achei a lista ARQUIVOS no sw.js.')
    for nome in re.findall(r"'\./([^']*)'", lista.group(1)):
        if not (destino / (nome or 'index.html')).is_file():
            raise SystemExit(f'carimbar: o sw.js guarda "{nome}", mas esse arquivo não vai ao ar.')
    return destino


def carimbar(pasta, versao=None, endereco=None):
    pasta = pathlib.Path(pasta)
    idx = pasta / 'index.html'
    pagina = idx.read_text(encoding='utf-8')
    if endereco:
        pagina = com_previa(pagina, endereco)
    idx.write_text(com_politica(pagina), encoding='utf-8')
    if versao:
        sw = pasta / 'sw.js'
        sw.write_text(com_versao(sw.read_text(encoding='utf-8'), versao), encoding='utf-8')


if __name__ == '__main__':
    a = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    a.add_argument('pasta')
    a.add_argument('--site')
    a.add_argument('--versao')
    a.add_argument('--endereco')
    o = a.parse_args()
    alvo = montar_site(o.pasta, o.site) if o.site else o.pasta
    carimbar(alvo, o.versao, o.endereco)
    print('carimbado:', alvo, '(política de segurança' + (', versão ' + o.versao if o.versao else '') + (', prévia ' + o.endereco if o.endereco else '') + ')')
