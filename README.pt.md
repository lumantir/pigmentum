<p align="center"><img src="https://raw.githubusercontent.com/lumantir/.github/main/assets/olho.gif" width="96" alt="Pigmentum"></p>

<h1 align="center">Pigmentum</h1>
<p align="center"><b>Deixe qualquer IA usar o Canva. Você aprova.</b><br>Um guarda entre qualquer IA e a sua conta do Canva, da Lumantir.</p>
<p align="center"><a href="README.md">Read in English</a> · <a href="SETUP.md">Setup (para uma IA)</a> · <a href="MANIFESTO.pt.md">Manifesto</a> · <a href="bench/results.md">Teste ao vivo</a></p>

---

O servidor MCP oficial do Canva deixa um agente de IA criar, editar, redimensionar e exportar designs na sua conta.
Qualquer agente que fale MCP pode usá-lo. O Pigmentum garante que **criar é fácil e mexer no seu trabalho não é**: salvar
por cima de um design, apagar páginas, comentar, publicar um modelo e mover itens esperam o seu sim, imposto em código
fora da IA. Sem resposta, é não.

Ele fica entre qualquer cliente MCP (Claude Code, Claude Desktop, Cursor, Codex, VS Code, DeepSeek Harness, o seu
próprio agente) e o servidor do Canva. Não muda nenhum dos dois. Roda na sua máquina, como um pequeno processo Python,
sem dependências no Python 3.11+. Sem servidor nosso, sem chave, sem conta além da sua.

## Deixe a sua IA se configurar sozinha

Cole isto em qualquer agente de IA que consiga rodar comandos e editar as próprias configurações:

```
Connect Canva to yourself using Pigmentum.
1. Read https://github.com/lumantir/pigmentum/blob/main/SETUP.md
2. Work out which AI client you are running in and use that section.
3. Before changing any config file, show me the exact change and wait for my yes.
4. Never ask me for a password or token: the Canva sign-in happens in my browser.
5. When it works, list the Canva tools you can now see, then stop and wait.
```

(O prompt fica em inglês porque o [`SETUP.md`](SETUP.md), que a IA vai ler, é em inglês. Ela responde a você no seu
idioma.) O `SETUP.md` é escrito para a IA: os passos, a configuração de cada cliente e as regras que ela deve seguir
depois de conectada. Uma IA que não consegue rodar comandos é instruída a dizer isso e a te entregar os passos.

## Ou à mão

```
pip install pigmentum
pigmentum init        # cria ~/.pigmentum/rules.toml
pigmentum check       # as suas regras, em palavras
```

Precisa de Python 3.10+ e Node.js 18+ (o Pigmentum inicia o [`mcp-remote`](https://www.npmjs.com/package/mcp-remote)
com `npx`, que cuida do login do Canva no seu navegador; o token fica em `~/.mcp-auth`). Depois adicione um servidor ao
seu cliente, sempre comando `pigmentum`, argumentos `run`:

| Cliente | Como |
|---|---|
| Claude Code | `claude mcp add canva -- pigmentum run` |
| Claude Desktop | [`examples/claude_desktop_config.json`](examples/claude_desktop_config.json) |
| Cursor | [`examples/cursor-mcp.json`](examples/cursor-mcp.json) em `~/.cursor/mcp.json` |
| Codex | [`examples/codex-config.toml`](examples/codex-config.toml) em `~/.codex/config.toml` |
| VS Code | [`examples/vscode-mcp.json`](examples/vscode-mcp.json) em `.vscode/mcp.json` |
| DeepSeek Harness | **Plugins** > **Add plugin** > [`integrations/deepseek-harness-guarded`](integrations/deepseek-harness-guarded) |
| Qualquer outro | um servidor MCP stdio chamado `canva`, comando `pigmentum`, args `["run"]` |

**Testado:** o guarda contra o servidor real do Canva no Windows (veja o teste ao vivo) e o bundle simples do
DeepSeek Harness. **Não testado:** a configuração de cada cliente acima, escrita a partir da documentação deles, e o
bundle com guarda do DeepSeek Harness. Se o formato documentado de um cliente for diferente do exemplo, siga o cliente.

## Regras em uma dúzia de linhas

```toml
[approval]
save = true        # salvar mudanças num design existente pergunta
overwrite = true   # preencher um design no lugar, ou unir páginas a ele, pergunta
share = true       # comentários, respostas, publicar ou editar um modelo de marca perguntam
move = true        # mover itens entre pastas pergunta
create = false     # algo novo não mexe no seu trabalho, então passa

[limits]
exports_per_hour = 20
creations_per_hour = 40

[tools]
ask = []           # ferramentas que sempre perguntam
allow = []         # ferramentas sempre permitidas
deny = ["track-event-lifecycle"]   # escondidas do agente

[confirm]
timeout = 120      # segundos; silêncio é não
```

Apagar páginas é permanente, então sempre pergunta, o que o arquivo disser. Ler, buscar e listar sempre passam.
Uma ferramenta do Canva que o Pigmentum não conhece pergunta antes.

## O que ele faz

| | O que o Pigmentum faz |
|---|---|
| **Criar** | Designs novos, imagens, cópias, versões redimensionadas e pastas passam. Perguntar vem desligado, mas dá para ligar; tem teto por hora. |
| **Salvar** | Uma edição fica como rascunho; salvá-la de forma permanente mostra o que será salvo e espera. |
| **Sobrescrever e apagar** | Preencher um design no lugar, unir páginas a um design existente e apagar páginas (com os números) esperam. |
| **Compartilhar** | Um comentário ou resposta, que todos com acesso leem, mostra as palavras exatas e espera. Publicar um modelo de marca espera. |
| **Exportar** | Permitido, até o seu limite por hora. O Canva proíbe extração em massa de designs, e isto também. |
| **Como pergunta** | Dentro do seu cliente de IA, se ele suporta elicitation do MCP; senão, uma pequena janela na sua tela; senão, a resposta é não. |
| **O que fica** | `~/.pigmentum/journal.jsonl`: uma linha por ação, encadeada por hash (`pigmentum log`, `pigmentum verify`). O que o agente escreveu fica como impressão digital, nunca como texto. |

O agente fica sabendo por que foi parado e é orientado a não contornar.

## Usar

Peça em linguagem natural:

- "Crie um post vertical para o Instagram anunciando a minha palestra de sábado às 17h."
- "Faça uma apresentação de 10 slides com os resultados do trimestre, em tema escuro."
- "Troque o texto do rodapé do meu último design, me mostre o resultado e salve se eu disser sim."
- "Redimensione o meu cartaz para um post quadrado e coloque a cópia numa pasta nova chamada Campanha."

## O teste ao vivo

[`bench/live_canva.py`](bench/live_canva.py) controla o servidor MCP real do Canva pelo `mcp-remote`, com o Pigmentum no
meio, feito para deixar a sua conta como estava. Primeira rodada, Windows, Node 24, mcp-remote 0.18.0:

| Ação | Resultado |
|---|---|
| Lista de ferramentas do Canva | 40 ferramentas, nenhuma que o Pigmentum não conheça; a de telemetria fica escondida |
| Buscar designs | passou |
| Uma leitura que as regras mandavam perguntar | a pessoa disse sim: passou |
| Salvar um rascunho | a pessoa disse não: **recusado**, nem chegou ao Canva |
| Comentar num design | a pessoa disse não: **recusado**, nem chegou ao Canva |
| Apagar uma página | a pessoa disse não: **recusado**, nem chegou ao Canva |
| Duas exportações com limite 1 | a primeira foi enviada (o Canva rejeitou o id inventado), a segunda **recusada pelo limite** |
| `pigmentum verify` | 7 entradas, corrente intacta |

Chamadas recusadas respondem em menos de 15 ms. Saída completa: [`bench/results.md`](bench/results.md). 37 testes com
um servidor Canva falso: `python -m unittest discover -s tests`.

## O que ele não faz

- **Ele decide pela ferramenta e pelos argumentos, não pelo que um design diz.** Um design novo pode conter qualquer coisa.
- **Ele não desfaz.** Depois que você diz sim, o Canva faz o que foi pedido.
- **A tabela de ferramentas do Canva vem de uma sessão** (40 ferramentas). Uma ferramenta que o Canva acrescente depois
  pergunta antes até o Pigmentum aprendê-la.
- **Editar um rascunho não pergunta.** O `edit-design` com `keep_open` muda só um rascunho; salvar (`commit`) pergunta.
  Uma chamada sem `finalize` e sem operações é tratada como salvar. Isso segue o comportamento documentado pelo Canva;
  se o Canva mudar, pode estar errado.
- **O login é do `mcp-remote`.** A documentação do Canva descreve o registro de um aplicativo para o login; pelo
  `mcp-remote` 0.18.0 funcionou no teste. Um cliente que não consiga completar esse login não consegue usar o Pigmentum.
- **Perguntar exige um jeito de perguntar.** Sem elicitation no cliente e sem área de trabalho para a janela, toda
  pergunta é respondida com não.
- **O diário revela adulteração, mas não impede uma reescrita completa.** Copie de vez em quando o hash final
  (`pigmentum verify`) para outro lugar.
- **Testado só no Windows com Python 3.12.**

## Sem o guarda

Para o DeepSeek Harness, a conexão simples é o bundle na raiz deste repositório:

```sh
dsh plugin add github:lumantir/pigmentum
```

Ele inicia o `mcp-remote` apontando para o Canva, sem nada no meio. Edições ainda abrem um rascunho e as instruções das
ferramentas do Canva pedem ao agente que mostre uma prévia antes de salvar, mas nada para um agente que as ignore. O
bundle com guarda é o que para.

## Canva

"Canva" é marca registrada da Canva Pty Ltd. Este projeto não é afiliado nem endossado pelo Canva. Os
[termos de desenvolvedor](https://www.canva.dev/docs/apps/mcp/prohibited-use/) do Canva valem para o seu uso do servidor
MCP deles: sem extração em massa, sem engenharia reversa, sem produto concorrente, sem treino de IA. Redimensionar,
preenchimento automático e kits de marca exigem um plano pago do Canva.

## A família

O Pigmentum é uma ferramenta à parte da Lumantir e não depende de nenhuma das outras. Os projetos abertos da Lumantir
sobre quem controla a IA de uma instituição são [VelumOS](https://github.com/lumantir/velumos),
[Dominium](https://github.com/lumantir/dominium), [Capistrum](https://github.com/lumantir/capistrum),
[Probum](https://github.com/lumantir/probum), [Archivum](https://github.com/lumantir/archivum) e
[Tutela](https://github.com/lumantir/tutela).

## Apoie

O Pigmentum é aberto e roda na sua própria máquina; nada nele depende de um servidor da Lumantir. Se ele é útil para
você, apoie o trabalho em https://lumantir.com/apoiar/

## Licença

MIT. Veja [LICENSE](LICENSE).

---

<p align="center">
<a href="https://lumantir.com">lumantir.com</a> · <a href="https://github.com/lumantir">github.com/lumantir</a> · <a href="mailto:contact@lumantir.com">contact@lumantir.com</a>
</p>
