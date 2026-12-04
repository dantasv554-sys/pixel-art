# PIXEL ART

[English](README.md) · **Português**

**Transforma qualquer imagem num gráfico de quadradinhos e guia a montagem, cor por cor.**

Serve pra contas de passar ferro (hama/perler beads), ponto-cruz, crochê e tricô, pintura com diamantes, mosaico de bloquinhos de montar e pixel art. Funciona no computador e no celular, dá pra instalar como app, funciona sem internet e está em português e inglês.

👉 **Abrir o app:** https://dantasv554-sys.github.io/pixel-art/

📥 **Sem internet e sem instalar nada:** baixe o `PIXEL_ART.html` na [última versão](https://github.com/dantasv554-sys/pixel-art/releases/latest) e abra com dois cliques.

![Tela Montar: passo a passo por trechos, com o total de cada sequência](screenshots/3-montar.png)

---

## O que ele faz

**1. Escolher** · Abra uma imagem, tire uma foto ou experimente um dos exemplos. Pode ser:
- um desenho em pixel (sprite);
- o print de um gráfico com quadradinhos, até pequeno ou borrado;
- a foto de um gráfico tirada de lado (o app endireita pelos 4 cantos e corrige a luz);
- qualquer imagem comum, que o app transforma em quadradinhos.

**2. Ajustar** · Escolha o tamanho, o número de cores e se quer cores mais vivas. Compare com a imagem original, confira os quadradinhos em que o app ficou em dúvida e corrija com o lápis. Cada opção tem um **?** que explica pra que serve e como usar.

**3. Montar** · Uma cor por vez, na ordem que fizer mais sentido pra você:
- **passo a passo por trechos**: mostra uma sequência seguida por vez, numerada, com o total na etiqueta;
- ordem **automática**, **por quantidade**, **por tom** (degradê) ou **por posição** (de dentro pra fora);
- nomes de cor **comuns** ("Verde-água") ou **técnicos** (`#3C7D4B`);
- régua e contagem por clique, modo espelhado (verso) e tela sempre acesa no celular;
- um card de comemoração no fim, com dicas pra passar o ferro.

**E mais:**
- 🧵 **Fala a língua do seu material**: na primeira vez o app pergunta o que você vai montar e troca as palavras e as medidas (contas mini ou midi, tecido de ponto-cruz, diamantes, pecinhas 1×1).
- 💾 **Meus projetos**: salva sozinho o progresso no aparelho; dá pra fechar e continuar depois de onde parou.
- 📦 **Projeto em arquivo**: guarda o projeto inteiro (imagem, cores, nomes, etapa) num arquivo `.pixelart.json`, pra ter cópia de segurança ou continuar em outro aparelho.
- 🖼️ **Salvar como imagem**: gráfico com grade, números e legenda pra imprimir, ou a imagem pequena com 1 pixel por quadradinho.
- 📝 **Gráfico em texto**: linha por linha ("Linha 3: 2 vazios, 5 Vermelho, 1 Preto"), pra quem monta lendo, pra imprimir sem gastar tinta ou pra usar com leitor de tela.
- ⌨️ **Teclado e leitor de tela**: tudo funciona pelo teclado, inclusive andar pelo gráfico quadradinho por quadradinho (as setas dizem linha, coluna e cor).
- ↩️ **Botão Voltar**: o Voltar do navegador (e o gesto de voltar do celular) volta de Montar pra Ajustar e de Ajustar pra Escolher; com uma janela aberta, fecha a janela.
- 📴 **Sem internet**: depois da primeira visita, abre e funciona offline.
- 🔒 **Privado**: tudo roda no seu aparelho. Nenhuma imagem é enviada pra lugar nenhum.
- 🌐 **Português e inglês**: o app segue o idioma do navegador, e o botão no topo troca na hora, sem perder onde você está.

| Escolher | Ajustar | Celular |
|---|---|---|
| ![Tela Escolher](screenshots/1-escolher.png) | ![Tela Ajustar](screenshots/2-ajustar.png) | ![No celular](screenshots/4-celular.png) |

## Instalar no celular ou no computador

Abra o endereço do app no navegador:
- **Android (Chrome)**: toque em **⬇ Instalar** no topo do app, ou no menu ⋮ → *Instalar app* / *Adicionar à tela inicial*.
- **iPhone (Safari)**: botão de compartilhar → *Adicionar à Tela de Início*.
- **Computador (Chrome/Edge)**: ícone de instalar na barra de endereço, ou o botão **⬇ Instalar**.

---

## Publicar no GitHub Pages (grátis)

O jeito recomendado: o GitHub roda os testes a cada envio e **só publica se todos passarem**.

1. Crie um repositório público no GitHub (por exemplo, `pixel-art`).
2. Em **Add file → Upload files**, arraste **todo o conteúdo desta pasta**, incluindo as pastas `tests` e `.github` (o `index.html` tem que ficar na raiz do repositório, não dentro de outra pasta) e confirme.
   - A pasta `.github` começa com ponto e às vezes fica escondida no computador. Se ela não subir: **Add file → Create new file**, escreva o nome `.github/workflows/testar-e-publicar.yml`, cole o conteúdo desse arquivo e confirme.
3. Vá em **Settings → Pages**. Em *Build and deployment → Source*, escolha **GitHub Actions**.
4. Abra a aba **Actions**. A cada envio aparece um "Testar e publicar":
   - ✅ verde: os testes passaram e o app foi publicado;
   - ❌ vermelho: algum teste falhou e o app **não** foi atualizado (o endereço continua com a versão anterior). Clique nele pra ver qual teste e o que mudou.
5. Em alguns minutos o app fica no ar em `https://SEU-USUARIO.github.io/NOME-DO-REPOSITORIO/`. Troque o link no topo dos dois README.

### Atualizar depois

1. Substitua os arquivos que mudaram (normalmente o `index.html`, às vezes a pasta `tests`).
2. O GitHub testa sozinho e publica se estiver tudo certo. Só vão ao ar os arquivos do app (página, ajudante offline, manifesto, ícones e a imagem de prévia): testes, automação e os README ficam só no repositório. Na publicação ele também "carimba" o app (veja `.github/carimbar.py`):
   - a **política de segurança** da página, com a impressão digital do código e do estilo publicados: o navegador só aceita esses dois, então nada injetado por um arquivo malicioso (nem código, nem estilo) pega;
   - a **prévia de link** com o endereço do seu site e a imagem `screenshots/previa.png` (é ela que aparece quando você cola o link no Reddit ou no WhatsApp);
   - a **versão do ajudante offline**, pra quem já instalou receber a atualização.

   Como isso é feito na hora de publicar, você pode mexer no `index.html` à vontade: o carimbo é refeito a cada envio.

As peças da automação estão presas numa versão exata, e o **Dependabot** abre um pedido de atualização quando sai versão nova delas ou do Playwright dos testes: é só conferir se os testes passaram e aceitar.

Na aba **Actions** também aparecem os mesmos testes rodando no **Firefox** e no **Safari (WebKit)**. Por enquanto eles só avisam: se um deles falhar, o app é publicado do mesmo jeito, mas vale abrir pra ver o que aconteceu naquele navegador. Quando eles passam, a execução mostra um lembrete. Depois que passarem com folga em alguns envios, torne-os obrigatórios: **Settings → Secrets and variables → Actions → Variables → New repository variable**, nome `OUTROS_NAVEGADORES_OBRIGATORIOS`, valor `sim`. A partir daí, uma falha neles também segura a publicação (e o lembrete some).

### Jeito simples (sem a trava dos testes)

Em **Settings → Pages**, escolha *Deploy from a branch*, branch **main**, pasta **/ (root)**. Publica tudo o que você enviar, sem testar antes.
Nesse jeito ninguém carimba o app: ele funciona normalmente, mas fica sem a política de segurança e sem a imagem na prévia de link. A página do app se atualiza sozinha mesmo assim (ela sempre busca a mais nova quando tem internet), e ícones e manifesto trocados chegam em até um dia.

### Qual cópia tem a política de segurança

A política de segurança (só roda o código e o estilo do próprio app) é colocada pelo carimbo, então depende de qual cópia do app você abre:

| Cópia | Tem a política? |
|---|---|
| O site publicado pelas Actions | Sim, carimbado a cada publicação. |
| O `PIXEL_ART.html` de dois cliques (na página de versões, *Releases*) | Sim, carimbado na montagem. |
| O `index.html` deste repositório, aberto direto | Não, de propósito: é o arquivo que você edita (a impressão digital tem que ser calculada sobre o que vai ao ar). |

Nas três, o texto que vem de fora (nome de projeto, nome de cor, arquivo importado) passa pelo mesmo escape antes de virar HTML; a política é uma segunda camada. Nas cópias carimbadas a política também liga os *Trusted Types*: o próprio navegador recusa qualquer HTML escrito como texto puro, a não ser pela única política do app, que só a função de escape usa. Pra gerar uma cópia de dois cliques carimbada a partir do repositório: `python .github/carimbar.py . --site minha-copia` e abra `minha-copia/index.html`.

### Por que o arquivo de dois cliques não é igual ao `index.html`

Os dois saem do mesmo código, mas o `PIXEL_ART.html` de dois cliques deixa de fora, de propósito, o que só funciona num site: o botão *Instalar*, o ajudante offline (`sw.js`) e os links pro manifesto e pros ícones. Aberto como arquivo, essas partes não fariam nada ou mostrariam erro. Todo o resto (ler imagens, montar, guardar projetos, os dois idiomas) é igual.

### Pendências

- **Firefox e Safari obrigatórios**: depois que passarem com folga em alguns envios, crie a variável descrita acima.
- **Gráfico com leitor de tela de verdade**: o gráfico é navegável pelo teclado (`role="application"` e anúncio de cada quadradinho). Uma alternativa seria uma grade virtual (`role="grid"` com `aria-activedescendant` e a posição em `aria-rowindex`/`aria-colindex`), mas o suporte dos leitores de tela a isso é desigual. Só vale trocar depois de testar as duas formas no NVDA (Windows) e no VoiceOver (iPhone e Mac).

## Navegadores

| Navegador | Funciona a partir de |
|---|---|
| Chrome / Edge (computador e Android) | versão 111 |
| Firefox | versão 113 |
| Safari (Mac, iPhone e iPad) | versão 16.2 (iOS 16.2) |

Em versões mais antigas o app pode abrir, mas alguma parte (cores, janelas, leitura de imagens grandes) pode não funcionar direito.

---

## Arquivos

| Arquivo | Pra que serve |
|---|---|
| `index.html` | O app inteiro (tela, estilos e código num arquivo só). Os textos estão escritos em português no código; a tradução em inglês fica no dicionário `EN`, no começo do script. |
| `manifest.json` | A "identidade" do app: nome, cores e ícones, pra ele poder ser instalado. |
| `sw.js` | O ajudante offline: guarda o app no aparelho pra abrir sem internet. Só mexe no que é dele (o endereço `github.io` é dividido com seus outros sites) e só guarda a página quando ela chega certa. |
| `icons/` | Ícones do app em vários tamanhos. |
| `screenshots/` | Imagens dos dois README (`en-` = em inglês, `demo.gif` = demonstração) e `previa.png`, a imagem da prévia de link. |
| `.nojekyll` | Diz ao GitHub Pages pra servir os arquivos como estão. |
| `tests/` | Testes: leitura de imagens de teste e fluxos do app (projeto em arquivo, conclusão, limites...). Veja `tests/README.md`. |
| `.github/` | Automação do GitHub: roda os testes a cada envio e só publica se passarem. `carimbar.py` monta o site só com os arquivos do app e coloca a política de segurança, a prévia de link e a versão do ajudante offline. `dependabot.yml` avisa de versões novas. |
