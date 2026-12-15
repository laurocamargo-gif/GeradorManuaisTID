# Gerador de Manuais TID

Aplicação Windows que transforma um **vídeo mostrando como usar uma funcionalidade** do SCI (ou o chamado, ou um documento que a descreve) em:

1. **Manual de uso em Word** para o usuário final, com a identidade visual da TID: introdução, "Antes de começar" (pré-requisitos), visão geral, **passo a passo** com as telas do vídeo recortadas e destacadas, campos a preencher, avisos (*Importante*, *Atenção*, *Dica*), resultado esperado, **problemas comuns e como resolver** e **checklist**;
2. **Texto de divulgação** (título, para que serve, caminho, como usar e requisitos), pronto para copiar e enviar ao cliente ou publicar na base de conhecimento junto com o manual;
3. Transcrição do vídeo.

É o "irmão" do [Gerador de Serviços TID](https://github.com/laurocamargo-gif/GeradorServicosTID): mesma lógica, mesmas fontes, mesma IA e o mesmo fluxo de perguntas, versões e "continuar depois". Muda o resultado: em vez de especificação e testes para o desenvolvimento, um manual para quem usa o sistema.

## Foco: o procedimento, para o usuário final

O manual documenta **o procedimento feito no vídeo**, na ordem em que é feito, do menu até o resultado, para quem vai usar o sistema no dia a dia:
- texto no imperativo ("Clique em Incluir", "Informe o Valor Frete"), dizendo onde clicar, o que informar e o que aparece na tela;
- em geral uma tela destacada por passo;
- nada de linguagem de pedido ou de desenvolvimento ("o cliente solicitou", "regra de negócio", "teste"): o que a fonte diz assim é traduzido para o que o usuário encontra no sistema.

As instruções que garantem esse foco ficam em `FOCO_USUARIO`, em `gerador/ia/prompts.py`.

## Formato padrão de cada passo

Todos os passos seguem a mesma ordem: faixa com o número e o título, ações numeradas (uma por linha, no imperativo), a figura da tela com as marcações, a tabela de campos e os avisos. As figuras usam a mesma escala (os botões ficam do mesmo tamanho em todas), têm moldura e no máximo 10,5 cm de altura, para o passo caber junto na página.

## Como funciona

| Etapa | O que acontece | Onde roda |
|---|---|---|
| Vídeo importado | O vídeo é copiado para a pasta do manual, ou baixado do link informado (para chamado: o arquivo é copiado) | local / internet |
| Áudio transcrito | Whisper (faster-whisper) transcreve a fala | local, offline após baixar o modelo |
| Telas extraídas | ffmpeg captura cada mudança de tela, inclusive menus | local |
| Análise inicial | O Claude lê a transcrição, olha as telas e monta o manual e as perguntas | Claude Code instalado na máquina |
| Perguntas respondidas | **O app pergunta na tela** o que o vídeo não deixou claro | você |
| Análise final | O Claude incorpora as respostas | Claude Code |
| Marcações conferidas | O Claude revê cada figura numa imagem ampliada, com régua fina, e compara com as telas vizinhas do vídeo: corrige a posição das caixas e troca a tela quando a janela do passo ainda não abriu ou já fechou. Um teste local aponta caixas em área sem nenhum elemento, e essas figuras passam por uma segunda conferência | Claude Code + local |
| Documentação gerada | Manual em Word + texto de divulgação | local |

### Vídeo por arquivo ou por link

Na tela **Novo manual**, escolha **Arquivo do computador** (arraste o vídeo ou clique para escolher) ou **Link da web** (cole o link gerado pela ferramenta de vídeos e clique em **Verificar** para ver título, duração e miniatura). O download usa o [yt-dlp](https://github.com/yt-dlp/yt-dlp) e funciona com links diretos (.mp4 etc.), páginas que exibem o vídeo e plataformas como YouTube, Vimeo, Loom e SharePoint. O link precisa abrir **sem login**. Se a ferramenta exigir login, gere um link público de compartilhamento ou baixe o vídeo e use a opção de arquivo.

### Arquivo de chamado

A terceira opção, **Chamado (arquivo)**, recebe o arquivo `.txt` exportado do sistema de chamados: o histórico do chamado em HTML, codificado em base64. O programa lê todas as mensagens (comentários internos, respostas à cliente e respostas do solicitante) e as imagens anexadas, descartando as assinaturas de e-mail. Também identifica número, cliente, caminho, app e propósito, e preenche o nome do manual. O manual descreve **a solução combinada com o cliente**; conversas internas, prazos e nomes da equipe não entram. O **caminho** escrito no chamado é usado literalmente e o número do chamado vai para as referências do manual.

### Documento Word ou PDF

A quarta opção, **Word / PDF**, recebe um documento que descreve a funcionalidade (`.docx` ou `.pdf`; um `.doc` antigo deve ser salvo antes como `.docx`): a especificação gerada pelo Gerador de Serviços, um roteiro ou um manual antigo. O programa lê o texto na ordem, com títulos, listas e tabelas, e **aproveita as imagens do documento como figuras**. Imagens repetidas, ícones e formatos que não consegue abrir (EMF/WMF) são ignorados, com um aviso no histórico. Um PDF escaneado, sem texto, tem as páginas lidas como imagens. Um documento técnico (regras, critérios de aceite, testes) é traduzido para o ponto de vista do usuário.

### Fiel à fonte ou com sugestões da IA

Com chamado ou documento, o manual é **fiel à fonte** por padrão: nada de campos, mensagens ou passos que a fonte não cite, e sem perguntas. Marcando **Permitir que a IA sugira pontos pertinentes**, a IA também pergunta sobre lacunas (o que informar num campo, pré-requisitos, o texto de uma mensagem) e sugere dicas e itens de checklist, marcados como "(sugestão da IA)". Com vídeo, a IA sempre pode perguntar o que o vídeo não deixou claro.

### Várias fontes no mesmo manual

Em **Novo manual**, escolha uma fonte e clique em **Adicionar outra fonte** quantas vezes precisar, combinando vídeos, links, chamados e documentos, sem limite. A fonte que estiver escolhida ao clicar em **Iniciar** também entra. Cada fonte é processada como numa fonte única, na pasta `fontes/fN`, e as telas e imagens recebem o prefixo da fonte (`f1_`, `f2_`…). A IA monta **um único manual** seguindo esta regra de prioridade:
- **chamado e documento definem** a funcionalidade: o que ela faz, os campos, as regras e as mensagens;
- **o vídeo complementa**, com a demonstração, o caminho nas telas e as figuras (o caso mais comum: o documento ou chamado do serviço + um vídeo gravado mostrando a funcionalidade pronta);
- **contradições entre as fontes viram perguntas**, mesmo no modo fiel, com a sugestão de seguir o chamado ou o documento.

Um manual com uma fonte só funciona normalmente.

### Refazer a análise e versões

Na tela de resultado, **Refazer análise…** abre uma janela para passar instruções à IA. Vale para as quatro fontes: vídeo, link, chamado e Word/PDF.
- **Ajustar a análise atual** (recomendado): a IA muda só o que foi pedido e mantém o resto. É mais rápido e mais barato.
- **Refazer do zero**: a IA lê de novo a fonte e as telas e refaz tudo, levando as instruções em conta.
- **Atalhos** acrescentam pedidos comuns ao texto: mais avisos e dicas, texto mais enxuto, linguagem mais simples, juntar passos curtos, não acrescentar nada, corrigir o caminho.
- Cada refação gera uma **nova versão** (v1, v2…), com o seu próprio Word e as instruções usadas, guardada em `versoes/`. A tela mostra **o que mudou** e permite abrir ou **voltar a usar** qualquer versão.
- A fidelidade ao chamado e ao documento continua valendo, e o caminho escrito na fonte segue literal, a não ser que a instrução fale do caminho.

### Salvar e continuar depois

Cada manual fica em uma pasta própria (padrão: `Documentos\Manuais TID`). Ao terminar, cada etapa grava o seu resultado em `projeto.json`. Se o programa for fechado, pausado ou der erro, basta abrir o manual na lista e clicar em **Continuar**: o que já foi feito não é refeito. Na tela de perguntas existe **Salvar e continuar depois**. **Refazer a partir de…** permite repetir uma etapa.

```
2026-12-01 1930 - Romaneio Valor Frete/
├─ projeto.json          estado, respostas e histórico
├─ video/                cópia do vídeo
├─ transcricao.json/.txt
├─ telas/  telas_grade/  telas capturadas (e com régua de coordenadas, para a IA)
├─ ia/                   análises, prompts e logs do Claude
├─ figuras/              figuras recortadas e destacadas
└─ saida/                divulgacao.txt e Manual - ....docx
```

## Requisitos na máquina

- Windows 10/11 64 bits.
- **Inteligência artificial**, em uma destas três formas (escolha em **Configurações › Inteligência artificial** e clique em **Testar conexão**):
  1. **Minha conta Claude (sem custo por manual):** Claude Code de linha de comando instalado e com login feito. Para instalar, rode no PowerShell `irm https://claude.ai/install.ps1 | iex`, depois `claude` uma vez para fazer login (`/exit` para sair). O app encontra o Claude no PATH ou em `%USERPROFILE%\.local\bin\claude.exe`.
  2. **Chave de API da Anthropic (cobrança por uso):** chave criada em console.anthropic.com, guardada criptografada (DPAPI do Windows). *Econômico* usa o Claude Haiku 5.5 (cerca de US$ 0,02 por manual) e *Máxima qualidade* usa o Claude Opus 5.5 (cerca de US$ 0,50 a 1,00 por manual).
  3. **Azure · Claude no Microsoft Foundry (conta da empresa):** Endpoint (ou nome do recurso), Key e nome da implantação, copiados do portal do Foundry. A cobrança fica na assinatura Azure.
Nas opções 2 e 3, as telas são anexadas à mensagem como imagens e a resposta volta pela saída estruturada (JSON no formato de `gerador/ia/esquema.py`). Em nenhuma das opções o vídeo ou o áudio sai do computador.

## Instalar

1. Baixe `GeradorManuaisTID-windows.zip` em **GitHub › Actions › Gerar executável Windows › (última execução) › Artifacts**.
2. Descompacte em uma pasta (ex.: `C:\Programas\GeradorManuaisTID`).
3. Execute `GeradorManuaisTID.exe`.

## Dicas para gravar o vídeo

- Grave em Full HD e com a janela do sistema maximizada ou bem visível.
- Faça a operação completa, como o usuário faria: do menu até o resultado final (registro gravado, documento gerado…).
- Fale o caminho de menus enquanto navega e diga o nome do campo/botão envolvido e o que informar nele.
- Mostre o que precisa estar configurado antes (parâmetros, cadastros) e comente os erros comuns e como resolver.

## Desenvolvimento

```bash
pip install -r requirements-dev.txt
python main.py                      # interface
python main.py --cli VIDEO "Nome"   # sem interface (também LINK, CHAMADO.txt ou DOC.docx/.pdf)
python -m pytest -q tests
pyinstaller gerador.spec            # gera dist/GeradorManuaisTID/
```

O padrão de manual e as instruções da IA ficam em `gerador/ia/prompts.py`; o formato que a IA devolve, em `gerador/ia/esquema.py`; o Word, em `gerador/documento.py`. A identidade visual fica em `gerador/marca.py`.

## Exemplo

`exemplos/romaneio-valor-frete/`: manual gerado a partir do vídeo do Romaneio (Valor Frete obrigatório), com o texto de divulgação e a transcrição.
