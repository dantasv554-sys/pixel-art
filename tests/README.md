# Testes do PIXEL ART

São dois scripts. Os dois abrem o app de verdade, num navegador sem janela.

- **`regressao.py`**: lê cada imagem de `imagens/` (e os 4 exemplos do app) e compara com a leitura
  conferida e guardada em `esperado.json`: tipo, tamanho da grade, cores, vazios, dúvidas e a **grade
  inteira**. Quando algo muda, diz exatamente o quê, até o quadradinho:
  `MUDOU 01_pixelart_7x.jpg: 1 quadradinho(s) mudaram (ex.: linha 6 coluna 8: #3c77db -> #50b45a)`.
- **`fluxos.py`**: confere o que não é "ler uma imagem" (181 conferências no Chromium; o axe-core só roda no GitHub): montagem até o fim e o
  "Terminei a peça"; as quatro janelas (foco dentro, resto da página isolado, Tab preso, Esc, foco de
  volta pra quem abriu); a lista de cores e o gráfico pelo teclado (subir, renomear, andar pelos
  quadradinhos, pintar no Editar, pular de trecho, contar); o gráfico em texto; nenhum "botão de mentira";
  barras de progresso, ajuda "?" e títulos pra leitor de tela; "Tirar foto" pelo teclado no celular;
  projeto em arquivo indo pra outro aparelho; arquivos de projeto com defeito, maliciosos ou com campos
  que não batem entre si; arquivo grande demais; foto de 80 MP recusada sem decodificar; foto de 24 MP
  reduzida; SVG enorme aberto reduzido e formato desconhecido gigante recusado; imagem e miniatura de
  dentro do arquivo de projeto que não podem ser abertas com segurança; a imagem guardada uma
  vez só (cópia leve na tela, inteira no salvo) com o Comparar e o Endireitar no lugar certo; leitura
  recusada sem bagunçar a tela; trocar imagem e desfazer; forma lisa sobre fundo liso; e o
  **ajudante offline** num site de teste local com falhas de propósito (servidor com erro, sem
  internet, outros apps no mesmo endereço); a **política de segurança** (nada do app é barrado, código
  e estilo injetados não pegam, o carimbo funciona até com arquivo salvo no Windows); o HTML montado pelo
  código só entrando pelo molde que escapa tudo (e nenhum outro jeito de pôr HTML na página); contraste
  do erro no tema escuro e do botão de cor escondida; régua e dica de teclas no gráfico (e o mouse parado em cima dele não roubando a informação do cursor do
  teclado); botão direito só
  no gráfico; o canvas sem passar de 16 MP; a camada de cima do gráfico igual ao desenho completo (no WebKit a suavização da borda varia um
  tiquinho, então a conta aceita só isso) e sem acumular nada; todo
  campo com nome e nenhum rótulo com outro controle dentro; o nome lido igual ao texto da tela; o Voltar do
  navegador entre as telas e o título da aba; a gravação de emergência ao fechar a aba começando dentro do
  próprio evento; a lista de texto acompanhando o cursor; o aviso (e só ele) quando o app não consegue
  começar; o ajudante offline renovando ícones velhos sem gastar requisição com os novos; o app em inglês (navegador em inglês: nenhum texto, rótulo ou ajuda em português, troca de idioma
  no meio da montagem, ida e volta); o projeto guardado também no Safari em janela anônima, que não aceita a imagem como Blob no banco
  (imitado em qualquer navegador); e o site publicado só com os arquivos do app. Usa só os exemplos do app e
  imagens geradas na hora.
  Se uma parte quebrar no meio, ela aparece como falha e as outras continuam rodando.
- **`navegador.py`**: escolhe o navegador dos dois scripts (veja abaixo) e prepara o app que eles abrem: uma
  cópia com o mesmo carimbo da publicação (`.github/carimbar.py`). Assim os testes rodam com a política de
  segurança ligada, do jeito que o app vai ao ar.
- **`requisitos.txt`**: a versão do Playwright que os testes usam (`pip install -r tests/requisitos.txt`).

## Automático no GitHub

Com o arquivo `.github/workflows/testar-e-publicar.yml` no repositório (veja o README principal),
os dois scripts rodam a cada envio, e o app só é publicado se tudo passar no Chrome.
Eles também rodam no Firefox e no WebKit (Safari), só como aviso: uma falha lá aparece na aba Actions,
mas não segura a publicação.

## No seu computador

```
cd tests
pip install -r requisitos.txt
python -m playwright install chromium
python regressao.py            # compara as leituras
python fluxos.py               # confere os fluxos
python regressao.py --gravar   # guarda a leitura atual como a certa (só depois de conferir no app!)
```

Pra testar em outro navegador, instale ele no playwright e diga qual:

```
python -m playwright install firefox webkit
PIXELART_BROWSER=firefox python fluxos.py      # ou webkit (o motor do Safari)
```

`PIXELART_CHROME=/caminho/do/chrome` usa um Chrome já instalado no lugar do baixado pelo playwright.

## O que tem em `imagens/`

Desenhos abstratos feitos só para teste (podem ir para o GitHub):

| Imagem | O que confere |
|---|---|
| 01_pixelart_7x.jpg | pixel art ampliada 7×, com borrado de JPG |
| 02_grafico_linhas_cortado.jpg | gráfico com linha (grossa a cada 10) cortado rente: a beirada não pode sumir |
| 03_grafico_com_codigo.jpg | código escrito em cada quadradinho: o tamanho não pode sair pela metade |
| 04_regua_e_legenda.jpg | régua de números roxa nos 4 lados, fundo vazio e legenda de cores embaixo |
| 05_imagem_comprida.png | imagem comprida e estreita (muitas fileiras) |
| 06_contorno_na_beirada.png | desenho que encosta nas beiradas da imagem |
| 07 e 08 | desenhos em pixel exatos, 1 e 4 pixels por quadradinho |

## Suas imagens (sem publicar)

Prints de gráficos de personagens não podem ir para o GitHub, mas são o melhor teste que existe.
Eles ficam numa pasta `tests/imagens-locais/`, que o `.gitignore` deixa fora do GitHub.

O arquivo `esperado-locais.json` já traz a leitura conferida das **19 imagens da nossa conversa**, com
os nomes originais (`Arte_em_pixel_do_Hunter_x_Hunter.jpg`, `download_30.jpg`, `nose_.jpg`,
`download_25.jpg` ... `Digimon_Pixel_Art__Whamon_21_1311.jpg`). Coloque esses arquivos, com esses
nomes, em `imagens-locais/` e rode `python regressao.py`: ele confere as 19 junto com as públicas.
Se alguma aparecer como **MUDOU** logo na primeira vez, o arquivo do seu computador provavelmente não
é idêntico ao que foi enviado (salvo de novo, recortado); confira no app e rode `--gravar`.

Imagens novas que você colocar ali aparecem como **NOVO**: confira a leitura no app e rode `--gravar`.
