<p align="center"><img src="icon.svg" width="96" alt="Pictor"></p>

<h1 align="center">Pictor</h1>
<p align="center"><b>A IA desenha. Você aprova.</b><br>O Canva dentro do DeepSeek Harness, da Lumantir.</p>
<p align="center"><a href="README.md">Read in English</a> · <a href="MANIFESTO.pt.md">Manifesto</a> · <a href="MANIFESTO.md">Manifesto (EN)</a></p>

---

O Pictor conecta o [servidor MCP oficial do Canva](https://www.canva.dev/docs/apps/mcp/) ao [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness), para que o agente trabalhe na sua conta do Canva: crie designs a partir de um pedido, gere imagens, edite textos e imagens de designs existentes, redimensione, organize pastas e exporte PNG, JPG, PDF, PPTX ou MP4.

**Ele cria e edita. Não salva por cima do seu trabalho sozinho.** Mudanças em um design existente abrem um rascunho, o agente mostra uma prévia, e nada é salvo até você dizer sim.

É um bundle do DSH só de configuração. Não tem código próprio: ele inicia a ponte [`mcp-remote`](https://www.npmjs.com/package/mcp-remote), que se conecta a `https://mcp.canva.com/mcp` e cuida do login do Canva. Sem servidor nosso, sem chave, sem conta além da sua.

## Instalar

Requisitos: DeepSeek Harness 0.2.2 ou mais novo e Node.js 18+ (`npx` no `PATH`).

```sh
dsh plugin add github:lumantir/pictor
```

Ou, no app desktop: **Plugins** > **Add plugin**, e informe o repositório.

Na primeira inicialização abre uma janela do navegador para o login no Canva. O token é guardado pelo `mcp-remote` em `~/.mcp-auth`; apague essa pasta para entrar com outra conta. As ferramentas aparecem como `mcp__canva__*`.

## Usar

Peça em linguagem natural:

- "Crie um post vertical para o Instagram anunciando a minha palestra de sábado às 17h."
- "Faça uma apresentação de 10 slides com os resultados do trimestre, em tema escuro."
- "Gere uma imagem de uma ilustração botânica em traço fino sobre fundo azul-marinho."
- "Troque o texto do rodapé do meu último design, me mostre o resultado e exporte em PNG."
- "Redimensione o meu cartaz para um post quadrado do Instagram e coloque a cópia numa pasta nova chamada Campanha."
- "Busque nos meus designs o relatório de 2026 e resuma o que tem em cada página."

## O que ele faz

| | O que o agente faz |
|---|---|
| **Criar** | Designs e imagens novos a partir de um pedido escrito: posts, apresentações, documentos, cartazes, flyers, currículos |
| **Editar** | Textos, imagens, formas e páginas de um design existente, por um rascunho com prévia |
| **Redimensionar e reaproveitar** | Cópias, versões em outros tamanhos, páginas unidas, modelos de marca e preenchimento automático |
| **Organizar** | Buscar designs, navegar e criar pastas, mover itens |
| **Revisar** | Ler comentários, responder e deixar notas em um design |
| **Exportar** | PNG, JPG, PDF, PPTX, MP4, como arquivo para baixar |

O que dá para usar depende do seu plano do Canva e do que o servidor do Canva oferece hoje; a lista de ferramentas vem do Canva, não do Pictor.

## Dados e limites

- Tudo passa pelo servidor MCP do próprio Canva, na sua conta e com as suas permissões. Nada passa por um serviço de terceiros além do Canva e do registro do npm (para baixar o `mcp-remote`).
- A conta conectada é a que você aprovar no navegador. Não há credencial neste repositório.
- **A regra de aprovação não é imposta pelo Pictor.** Ela vem das instruções das ferramentas do próprio Canva, que o agente segue: edições são rascunhos, e salvar espera o seu sim. O Pictor não tem código que consiga parar um agente que as ignore. Se você precisa de uma barreira dura, rode o agente com permissões que você aceite e mantenha uma conta do Canva separada para ele.
- Um design novo é criado sem perguntar, porque não mexe no que você já tem. Apagar páginas é permanente e exige a sua aprovação explícita.
- Remoção de fundo e alguns recursos dependem do seu plano do Canva.
- Foi testado no Windows com o DeepSeek Harness 0.2.2-rc.5 e Node 24: conexão, criar designs, gerar uma imagem, editar e exportar PNG. Outras plataformas não foram testadas.
- "Canva" é marca registrada da Canva Pty Ltd. Este projeto não é afiliado nem endossado pelo Canva. Os [termos de desenvolvedor](https://www.canva.dev/docs/apps/mcp/prohibited-use/) do Canva valem para o seu uso do servidor MCP deles.

## A família

O Pictor é uma ferramenta à parte da Lumantir e não depende de nenhuma das outras. Os projetos abertos da Lumantir sobre quem controla a IA de uma instituição são
[VelumOS](https://github.com/lumantir/velumos), [Dominium](https://github.com/lumantir/dominium),
[Capistrum](https://github.com/lumantir/capistrum), [Probum](https://github.com/lumantir/probum),
[Archivum](https://github.com/lumantir/archivum) e [Tutela](https://github.com/lumantir/tutela).

## Apoie

O Pictor é aberto e não tem nada para rodar num servidor da Lumantir. Se ele é útil para você, apoie o trabalho em https://lumantir.com/apoiar/

## Licença

MIT. Veja [LICENSE](LICENSE).

---

<p align="center">
<a href="https://lumantir.com">lumantir.com</a> · <a href="https://github.com/lumantir">github.com/lumantir</a> · <a href="mailto:contact@lumantir.com">contact@lumantir.com</a>
</p>
