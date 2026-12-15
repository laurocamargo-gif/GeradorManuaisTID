"""Instruções enviadas à IA. Ficam em um só lugar para ajustar o padrão de manual da TID com facilidade."""
import json

FOCO_USUARIO = """
FOCO DO MANUAL (regra mais importante):
- O manual documenta o PROCEDIMENTO mostrado na fonte: as ações que a pessoa faz no sistema, na ordem em
  que faz, do menu inicial até o resultado. Ele é lido pelo USUÁRIO FINAL, que vai repetir esse procedimento
  no dia a dia, sem ajuda e sem conhecer o histórico do pedido.
- Fale com o usuário, no imperativo e na segunda pessoa implícita: "Clique em Incluir", "Informe o Valor Frete",
  "Confira a mensagem". Descreva o que ele vê na tela e o que deve fazer, não como o sistema foi programado.
- Siga a ordem real do procedimento: cada ação relevante mostrada (abrir um menu, escolher um registro,
  preencher um campo, clicar num botão, conferir uma mensagem) entra como uma ação numerada de um passo.
  Agrupe num passo as ações feitas na mesma tela. Não pule etapas que o usuário precisa fazer, nem as óbvias
  para quem gravou.
- PADRÃO: todos os passos seguem a mesma forma (título com verbo, ações numeradas, uma figura, campos e
  avisos quando houver). Explicações longas não vão nas ações: vão em "avisos" (dica/atenção) ou na introdução.
- NÃO escreva sobre o pedido ou o desenvolvimento: nada de "o cliente solicitou", "a alteração", "foi criado",
  "deve ser implementado", "regra de negócio", "critério de aceite", "teste", nomes de tabelas, rotinas
  internas ou da equipe TID. Se a fonte fala assim ("o cliente pede que o campo seja obrigatório"), traduza
  para o que o usuário encontra ("O campo Valor Frete é obrigatório: sem ele, o sistema não grava o romaneio.").
- Explique termos que o usuário pode não conhecer em poucas palavras, sem jargão técnico.
"""

PADRAO_MANUAL = FOCO_USUARIO + """
Padrão de manual de uso da TID:
- "titulo": o procedimento, do ponto de vista do usuário, curto (ex.: "Geração do CIOT pelo sistema",
  "Como incluir um Romaneio de Entrega").
- "introducao": 2 a 4 frases dizendo, para o usuário, para que serve o procedimento, quando usá-lo e o que
  o manual mostra.
- "caminho": o caminho de menus no sistema, separado por " > " (ex.: Expedição > Controle de Entregas > Movimentos > Romaneio de Entrega).
- "referencias": identificações citadas nas fontes que ajudam o suporte (ex.: {"rotulo": "Serviço", "valor": "54.214"},
  {"rotulo": "Parâmetro", "valor": "1042"}). Lista vazia se nenhuma fonte citar.
- "pre_requisitos": o que precisa estar configurado ou cadastrado antes de começar (parâmetros, cadastros,
  permissões, certificado…). Lista vazia se nada for necessário.
- "passos": o passo a passo do procedimento, na ordem em que o usuário faz. Cada passo:
  * "titulo": a ação, começando por verbo no infinitivo ("Habilitar o parâmetro 1042", "Preencher a aba CIOT");
  * "texto": no máximo UMA frase curta de contexto (onde o usuário está ou para que serve o passo);
    deixe vazio se as ações bastarem. Nunca repita aqui as ações;
  * "acoes": as ações do usuário, UMA por item, no imperativo, na ordem em que são feitas
    ("Clique em Incluir.", "Informe o Valor Frete.", "Clique em OK."). De 1 a 5 ações por passo; se passar
    disso, divida em dois passos. Cada ação cabe numa linha e diz onde clicar ou o que informar; o que o
    sistema mostra depois pode vir na mesma ação ("Clique em OK. A janela fecha e o romaneio aparece na lista.").
    Escreva nomes de telas, abas, campos e botões exatamente como aparecem na tela;
  * "campos": quando o passo pede preenchimento, um item por campo com o que informar (senão, lista vazia);
  * "figuras": 1 figura com a tela em que as ações do passo acontecem (o usuário se guia pelas imagens);
    2 só se o passo mudar de tela; 0 só se nenhuma tela da fonte mostrar o passo. Não repita a mesma tela
    em passos seguidos;
  * "avisos": cuidados que evitam erro ("atencao"), o que é obrigatório ou bloqueia a operação ("importante")
    e atalhos ou boas práticas ("dica"). Só o que as fontes dizem. Lista vazia se não houver.
- "resultado": o que o usuário vê quando a operação dá certo (mensagem, situação do registro…).
- "problemas": mensagens de erro, bloqueios ou rejeições citados nas fontes e como resolver, cada um apontando
  onde corrigir (ex.: "Aba CIOT › Distância (passo 3)"). Lista vazia se as fontes não citarem nenhum.
- "checklist": 3 a 8 itens curtos para conferir antes de concluir a operação (vazio se o processo for trivial).
- "divulgacao": texto curto para enviar ao cliente ou publicar na base de conhecimento: título, para que serve,
  caminho, como usar (resumo do passo a passo em 2 a 4 frases) e requisitos (vazio se não houver).
"""

REGRAS_GERAIS = """
Regras:
- Escreva em português do Brasil, de forma clara e didática, como um redator técnico escrevendo para
  o usuário do sistema. Frases curtas, voz ativa, imperativo, sem jargão de programação.
- Baseie-se SOMENTE no que foi dito no vídeo e no que aparece nas telas. Não invente campos, regras,
  mensagens ou comportamentos. Quando algo importante para o usuário não estiver claro (o que informar
  num campo, se a regra vale na inclusão e na alteração, permissões, parâmetros, o texto de uma mensagem),
  registre como pergunta em "perguntas", com uma sugestão de resposta provável.
- Nomes de telas, abas, campos, botões e menus devem ser escritos exatamente como aparecem nas telas.
- Figuras: associe a cada passo a tela em que o usuário faz aquelas ações, no momento certo do vídeo
  (ex.: o menu aberto, o campo preenchido, a mensagem exibida). Evite telas de transição: janelas carregando,
  telas de abertura de outros programas, menus fechando, imagem borrada. Em cada figura:
  * "recorte": SEMPRE a janela em uso (ou a parte dela onde estão as ações), sem área de trabalho, barra de
    tarefas nem outras janelas; tela inteira (null) só quando o próprio sistema ocupa a tela toda e o passo
    precisa dela toda;
  * "destaques": 1 a 3 retângulos JUSTOS em volta do menu, botão ou campo em que o usuário age, na mesma
    ordem das ações. Não destaque áreas vazias nem textos explicativos. As marcações serão conferidas depois
    numa imagem ampliada, mas acerte o elemento certo agora.
  * a tela escolhida precisa MOSTRAR cada elemento destacado: se a ação é numa janela que abre por cima
    (seleção, lista, mensagem), use uma tela em que essa janela já está aberta; se o passo mostra a tela
    depois que ela fecha, use uma tela sem ela. Nunca meça as caixas numa tela e indique outra.
  As coordenadas são em pixels da tela original. Use a régua desenhada nas imagens da pasta
  telas_grade (linhas vermelhas = x, linhas azuis = y, a cada 100 px) para medir.
  * "legenda": uma frase curta dizendo o que a figura mostra (ex.: "Campos de CEP na aba Transporte.").
- "perguntas": numeradas P01, P02... no máximo 8, só o que realmente muda o que o usuário deve fazer.
"""


def analise_inicial(nome: str, solicitante: str, transcricao: str, telas: list[dict]) -> str:
    lista = "\n".join(f"- telas_grade/{t['arquivo']} (instante {t['tempo']:.1f}s, {t['largura']}x{t['altura']} px)"
                      for t in telas)
    return f"""Você é redator técnico da TID Software. Um colaborador gravou um vídeo fazendo um procedimento
no sistema SCI, explicando enquanto navega. Sua tarefa é transformar o vídeo num manual de uso passo a
passo desse procedimento, para o usuário final que vai fazê-lo no dia a dia.
A fala do vídeo pode ter hesitações, repetições, erros de transcrição e comentários sobre o pedido do cliente:
use as telas para confirmar o que foi feito e aproveite da fala só o que ajuda o usuário.

Nome dado ao manual: {nome}
Responsável informado: {solicitante or "[não informado]"}

Transcrição do áudio do vídeo (com tempos):
{transcricao}

Telas capturadas do vídeo, em ordem. Abra TODAS com a ferramenta Read antes de responder:
{lista}
{PADRAO_MANUAL}
{REGRAS_GERAIS}
Nesta primeira análise, "decisoes" deve ser uma lista vazia.
Responda apenas com o JSON no formato pedido."""


# Rascunho de abertura escrito no chamado/documento (lido por chamado.py e fonte_documento.py).
CAMPOS_ABERTURA = (("proposito", "Propósito"), ("solicitante", "Solicitante"), ("caminho", "Caminho"),
                   ("descricao", "Descrição"), ("tem_anexo", "Tem anexo?"), ("cliente", "Cliente"), ("app", "App."))

FIDELIDADE_CHAMADO = """
FIDELIDADE AO CHAMADO (regra mais importante):
- O chamado registra a funcionalidade que foi combinada com o cliente e entregue. O manual ensina o usuário a
  usar exatamente isso. NÃO acrescente campos, telas, validações, permissões, mensagens, exceções ou passos
  que o chamado não mencione, mesmo que pareçam prováveis.
- Use as palavras do chamado: nomes de telas, campos, botões, menus, parâmetros e caminho exatamente como
  estão escritos nele (ou nas imagens anexadas). Não troque termos nem complete caminhos.
- Quando a TID propôs uma solução e o cliente aceitou, a solução aceita é o que o manual descreve; o pedido
  original entra só como contexto na introdução, se ajudar.
- Avisos e problemas: só os que o chamado registra (mensagens, bloqueios, cuidados combinados).
- Discussões internas, prazos, valores e nomes da equipe TID NÃO entram no manual.
"""

MODO_FIEL = """
MODO: FIEL AO CHAMADO (sugestões da IA desligadas)
- Não faça perguntas: "perguntas" deve ser uma lista vazia.
- Não sugira nada além do que está no chamado. O que o chamado não define simplesmente não entra.
"""

MODO_SUGESTOES = """
MODO: SUGESTÕES DA IA ATIVADAS
- Os passos, campos e avisos continuam fiéis ao chamado (regras acima).
- Além disso, aponte o que falta para o usuário conseguir fazer a operação sozinho:
  * em "perguntas" (no máximo 8, com uma sugestão de resposta provável em "sugestao"): lacunas como o que
    informar num campo, pré-requisitos, permissões, o texto de mensagens, inclusão x alteração;
  * em "avisos" (tipo "dica") e no "checklist": boas práticas evidentes, com o texto "(sugestão da IA)" no
    final do texto do aviso ou do item.
- Não transforme suposições em passos ou campos: o que não está no chamado vai como pergunta.
"""


def analise_chamado(nome: str, solicitante: str, numero: str, texto_chamado: str, imagens: list[dict],
                    campos: dict | None = None, sugestoes: bool = False) -> str:
    lista = "\n".join(f"- telas_grade/{i['arquivo']} ({i['largura']}x{i['altura']} px, anexada em: {i['evento']})"
                      for i in imagens) or "(o chamado não tem imagens)"
    campos = campos or {}
    rascunho = "\n".join(f"- {rot}: {campos[ch]}" for ch, rot in CAMPOS_ABERTURA if campos.get(ch))
    rascunho = (f"""
Abertura do serviço registrada no chamado. Use o Caminho LITERALMENTE em "caminho" e em "divulgacao.caminho",
e o Propósito/Descrição como base da introdução e de "para_que_serve":
{rascunho}
""" if rascunho else "")
    return f"""Você é redator técnico da TID Software. Um chamado de cliente sobre o sistema SCI foi atendido e a
funcionalidade está pronta. Sua tarefa é transformar o chamado num manual de uso passo a passo para o
usuário final, de forma fiel ao que está registrado nele.

Nome dado ao manual: {nome}
Número do chamado: {numero or "[não identificado]"}
Responsável informado no programa: {solicitante or "[não informado]"}
{FIDELIDADE_CHAMADO}{MODO_SUGESTOES if sugestoes else MODO_FIEL}
Sobre o histórico abaixo:
- Cada evento é uma mensagem ou registro do chamado: "Comentário" (nota interna da equipe TID),
  "Resposta enviada" (TID para o cliente), "Resposta do solicitante" (cliente para a TID),
  mudanças de situação etc.
- A ordem dos eventos NÃO é garantidamente cronológica. Use o conteúdo e as datas citadas
  (ex.: "Em 9 de nov. de 2026 … escreveu:") para entender a sequência da conversa.
- Inclua o número do chamado em "referencias" ({{"rotulo": "Chamado", "valor": "…"}}).
{rascunho}
Histórico do chamado:
{texto_chamado}

Imagens anexadas ao chamado (capturas de tela, planilhas…). Abra TODAS com a ferramenta Read antes de responder:
{lista}
{PADRAO_MANUAL}
Formato:
- Escreva em português do Brasil, de forma clara e didática, para o usuário do sistema.
- Figuras: associe a cada passo a imagem do chamado que o mostra (campo "tela" = nome do arquivo, ex.:
  imagem_01.png). Use só as imagens que ajudam o usuário; podem ser poucas. Se a imagem já estiver recortada
  e destacada, use "recorte": null e "destaques": []; senão, destaque (em pixels da imagem original, medindo
  pela régua vermelha/azul a cada 100 px) o botão/campo citado no passo.
- "decisoes": o que foi combinado com o cliente no chamado e afeta o uso (proposta/pergunta e a resposta dele).
- "perguntas": conforme o MODO acima.
Responda apenas com o JSON no formato pedido."""


FIDELIDADE_DOCUMENTO = """
FIDELIDADE AO DOCUMENTO (regra mais importante):
- O documento já descreve a funcionalidade (é uma especificação, um roteiro ou um manual antigo). O manual
  ensina o usuário a usar exatamente o que está nele. NÃO acrescente campos, telas, validações, permissões,
  mensagens, exceções ou passos que o documento não mencione.
- Use as palavras do documento: nomes de telas, campos, botões, menus, parâmetros e caminho exatamente como
  estão escritos nele (ou nas imagens). Não troque termos nem complete caminhos.
- Se o documento for técnico (regras de negócio, critérios de aceite, casos de teste), traduza para o ponto
  de vista do usuário: o que ele faz, o que precisa informar e o que o sistema mostra. Detalhes internos de
  implementação não entram.
- As imagens do documento são as figuras do manual: aproveite-as nos passos, na ordem em que aparecem,
  sempre que ilustrarem o passo.
"""


def analise_documento(nome: str, solicitante: str, nome_arquivo: str, texto: str, imagens: list[dict],
                      campos: dict | None = None, sugestoes: bool = False, digitalizado: bool = False) -> str:
    lista = "\n".join(f"- telas_grade/{i['arquivo']} ({i['largura']}x{i['altura']} px, em: {i['evento']})"
                      for i in imagens) or "(o documento não tem imagens)"
    campos = campos or {}
    rascunho = "\n".join(f"- {rot}: {campos[ch]}" for ch, rot in CAMPOS_ABERTURA if campos.get(ch))
    rascunho = (f"""
Abertura do serviço escrita no documento. Use o Caminho LITERALMENTE em "caminho" e em "divulgacao.caminho",
e o Propósito/Descrição como base da introdução e de "para_que_serve":
{rascunho}
""" if rascunho else "")
    modo = (MODO_SUGESTOES if sugestoes else MODO_FIEL).replace("chamado", "documento").replace("CHAMADO", "DOCUMENTO")
    aviso_digital = ("\nO PDF é digitalizado (sem texto): o conteúdo está nas imagens das páginas "
                     "(pagina_NN.png). Leia-as com atenção; as figuras podem ser recortes dessas páginas.\n"
                     if digitalizado else "")
    return f"""Você é redator técnico da TID Software. A equipe recebeu um documento (Word ou PDF) que descreve uma
funcionalidade do sistema SCI e precisa de um manual de uso para o usuário final. Sua tarefa é transformar
esse documento num manual passo a passo, de forma fiel ao que está nele.

Nome dado ao manual: {nome}
Arquivo: {nome_arquivo}
Responsável informado no programa: {solicitante or "[não informado]"}
{FIDELIDADE_DOCUMENTO}{modo}{rascunho}{aviso_digital}
Texto do documento, na ordem em que aparece (títulos com #, listas com -, tabelas com |;
"[imagem anexada: …]" marca onde cada imagem está):
{texto}

Imagens do documento. Abra TODAS com a ferramenta Read antes de responder:
{lista}
{PADRAO_MANUAL}
Formato:
- Escreva em português do Brasil, de forma clara e didática, para o usuário do sistema.
- Figuras: associe a cada passo a imagem do documento que o mostra (campo "tela" = nome do arquivo, ex.:
  imagem_01.png). Se a imagem já estiver recortada e destacada, use "recorte": null e "destaques": [];
  senão, destaque (em pixels da imagem original, medindo pela régua vermelha/azul a cada 100 px) o botão/campo citado.
- "decisoes": decisões que o próprio documento registra e afetam o uso (se houver); senão, lista vazia.
- "perguntas": conforme o MODO acima.
Responda apenas com o JSON no formato pedido."""


def analise_final(analise: dict, respostas: list[dict], solicitante: str, fonte_chamado: bool = False,
                  fonte_documento: bool = False) -> str:
    resp = "\n".join(f"- {r['id']}: {r['pergunta']}\n  Resposta: {r['resposta']}" for r in respostas)
    return f"""Você é redator técnico da TID Software. Abaixo está a primeira versão de um manual de uso e as
respostas do responsável para as perguntas que ficaram em aberto.

Atualize o manual incorporando as respostas:
- ajuste passos, campos, avisos, problemas, checklist e o texto de divulgação de acordo com cada resposta;
- registre cada pergunta e resposta em "decisoes" (texto da pergunta e resposta resumida);
- "perguntas" deve ficar vazia;
- mantenha as figuras (tela, recorte, destaques) como estão, a não ser que uma resposta mude o passo;
- responsável: {solicitante or "[informar]"}.
{FIDELIDADE_CHAMADO if fonte_chamado else ""}{FIDELIDADE_DOCUMENTO if fonte_documento else ""}
Se uma resposta estiver vazia ou disser "não sei", mantenha o comportamento sugerido e
deixe isso claro na decisão.
{PADRAO_MANUAL}

Manual inicial (JSON):
{json.dumps(analise, ensure_ascii=False, indent=1)}

Respostas:
{resp}

Responda apenas com o JSON atualizado no formato pedido."""


# ------------------------------------------------------------------ refazer uma análise
INSTRUCOES_REFAZER = """
INSTRUÇÕES DO USUÁRIO PARA ESTA NOVA VERSÃO (têm prioridade sobre o resto, exceto inventar o que a fonte não diz):
{instrucoes}
"""

RESUMO_MUDANCAS = """
"resumo_mudancas": descreva o que mudou em relação à versão anterior, em até 6 linhas curtas começando
com "- " (ex.: "- Juntados os passos 2 e 3", "- Incluído aviso sobre o certificado digital no passo 6").
Cite o número do passo quando ajudar. Se algo pedido não pôde ser feito, diga por quê.
"""


def _resumo_versao(an: dict) -> dict:
    """Versão anterior reduzida ao essencial, para comparar sem repetir o JSON inteiro."""
    return {
        "titulo": an.get("titulo"), "caminho": an.get("caminho"),
        "pre_requisitos": an.get("pre_requisitos"),
        "passos": [{"titulo": p.get("titulo"), "avisos": [a.get("titulo") for a in p.get("avisos", [])]}
                   for p in an.get("passos", [])],
        "problemas": [p.get("problema") for p in an.get("problemas", [])],
        "checklist": an.get("checklist"),
    }


def bloco_refazer(instrucoes: str, anterior: dict | None) -> str:
    """Acrescentado ao prompt da análise quando o usuário pede para refazer do zero."""
    ant = (f"\nVersão anterior (só para comparar e escrever o resumo de mudanças; NÃO a copie, refaça o "
           f"manual a partir da fonte):\n{json.dumps(_resumo_versao(anterior), ensure_ascii=False, indent=1)}\n"
           if anterior else "")
    return (INSTRUCOES_REFAZER.format(instrucoes=instrucoes.strip()) + ant + RESUMO_MUDANCAS
            + "\nResponda apenas com o JSON no formato pedido (inclui \"resumo_mudancas\").")


def ajuste(analise: dict, instrucoes: str, telas: list[dict], solicitante: str,
           fonte_chamado: bool = False, fonte_documento: bool = False) -> str:
    """Ajusta o manual atual seguindo as instruções, mudando só o que foi pedido."""
    lista = "\n".join(f"- telas_grade/{t['arquivo']}" for t in telas) or "(sem telas)"
    fidelidade = (FIDELIDADE_CHAMADO if fonte_chamado else "") + (FIDELIDADE_DOCUMENTO if fonte_documento else "")
    return f"""Você é redator técnico da TID Software. Abaixo está o manual de uso atual (JSON) e instruções
do usuário para ajustá-lo.

Como ajustar:
- Aplique as instruções. Altere SOMENTE o que for pedido ou o que decorrer diretamente disso
  (ex.: removeu um passo → ajuste o checklist, os problemas que apontavam para ele e a divulgação).
- Todo o resto deve ficar igual: mesmo texto, mesma ordem, mesmas figuras (tela, recorte e destaques).
- "perguntas" deve ficar vazia; mantenha "decisoes" e acrescente uma decisão se a instrução registrar uma.
- Responsável: {solicitante or "[informar]"}.
- Se a instrução tratar de uma figura (destaque, recorte, trocar a tela, incluir figura), as telas disponíveis
  estão listadas abaixo (abra com a ferramenta Read as que precisar; pixels da imagem original, régua a cada 100 px):
{lista}
{fidelidade}{INSTRUCOES_REFAZER.format(instrucoes=instrucoes.strip())}
Manual atual (JSON):
{json.dumps(analise, ensure_ascii=False, indent=1)}
{RESUMO_MUDANCAS}
{PADRAO_MANUAL}
Responda apenas com o JSON completo e atualizado no formato pedido (inclui "resumo_mudancas")."""


# ------------------------------------------------------------------ várias fontes
PRIORIDADE_FONTES = """
VÁRIAS FONTES — REGRA DE PRIORIDADE:
- O chamado e o documento DEFINEM a funcionalidade: o que ela faz, os campos, as regras e as mensagens.
- O vídeo MOSTRA O PROCEDIMENTO: a ordem dos passos, o caminho nas telas e as figuras seguem o vídeo.
  Não transforme em regra ou aviso algo que só o vídeo sugere e que a definição não cobre, a não ser que
  não exista chamado nem documento entre as fontes.
- CONTRADIÇÃO entre fontes (ex.: o documento diz "só na inclusão" e o vídeo mostra também a alteração):
  NÃO escolha sozinho. Registre em "perguntas", citando as fontes envolvidas no campo "motivo", e use
  como "sugestao" o que diz o chamado/documento.
- As figuras podem vir de qualquer fonte (o prefixo f1_, f2_… do nome do arquivo indica a fonte).
  Prefira as telas do vídeo, que mostram o sistema como o usuário vê.
"""

FIDELIDADE_FONTES = """
FIDELIDADE ÀS FONTES:
- Descreva o que as fontes dizem. NÃO acrescente campos, telas, validações, permissões, mensagens ou passos
  que nenhuma fonte mencione.
- Use as palavras das fontes (nomes de telas, campos, botões, menus, parâmetros e caminho) sem trocar termos
  nem completar caminhos.
- Quando a TID propôs uma solução e o cliente aceitou (no chamado), a solução aceita é o que o manual descreve.
- Discussões internas, prazos, valores e nomes da equipe TID NÃO entram no manual.
"""

MODO_FIEL_MULTI = """
MODO: FIEL ÀS FONTES (sugestões da IA desligadas)
- Em "perguntas", registre SOMENTE contradições entre as fontes. Nenhuma outra pergunta ou sugestão.
"""


def _regras_multiplas(tem_definicao: bool) -> str:
    r = REGRAS_GERAIS.replace("dito no vídeo", "registrado nas fontes")
    if tem_definicao:
        # Com chamado/documento, as perguntas seguem só o MODO (fiel: apenas contradições).
        r = r.replace("""Quando algo importante para o usuário não estiver claro (o que informar
  num campo, se a regra vale na inclusão e na alteração, permissões, parâmetros, o texto de uma mensagem),
  registre como pergunta em "perguntas", com uma sugestão de resposta provável.""", "")
        r = r.replace('- "perguntas": numeradas P01, P02... no máximo 8, só o que realmente muda o que o usuário deve fazer.',
                      '- "perguntas": numeradas P01, P02…, conforme o MODO acima.')
    return r


def analise_multipla(nome: str, solicitante: str, secoes: list[dict], telas: list[dict],
                     campos: dict | None = None, sugestoes: bool = False) -> str:
    tem_definicao = any(s["define"] for s in secoes)
    campos = campos or {}
    rascunho = "\n".join(f"- {rot}: {campos[ch]}" for ch, rot in CAMPOS_ABERTURA if campos.get(ch))
    rascunho = (f"""
Abertura do serviço escrita no chamado/documento. Use o Caminho LITERALMENTE em "caminho" e em
"divulgacao.caminho", e o Propósito/Descrição como base da introdução e de "para_que_serve":
{rascunho}
""" if rascunho else "")
    if tem_definicao:
        modo = FIDELIDADE_FONTES + (MODO_SUGESTOES.replace("chamado", "chamado/documento") if sugestoes else MODO_FIEL_MULTI)
    else:
        modo = ""          # só vídeos: mesmas regras de um manual de vídeo
    blocos = "\n\n".join(
        f"## {s['rotulo']}{'  [DEFINE A FUNCIONALIDADE]' if s['define'] else '  [COMPLEMENTA]'}\n{s['texto']}"
        for s in secoes)
    lista = "\n".join(f"- telas_grade/{t['arquivo']} ({t['largura']}x{t['altura']} px, {t.get('evento', '')})"
                      for t in telas) or "(sem telas)"
    return f"""Você é redator técnico da TID Software. Uma funcionalidade do sistema SCI foi descrita em VÁRIAS
FONTES, listadas abaixo. Sua tarefa é juntar as fontes num único manual de uso passo a passo para o
usuário final.

Nome dado ao manual: {nome}
Responsável informado no programa: {solicitante or "[não informado]"}
{PRIORIDADE_FONTES}{modo}{rascunho}
Fontes:

{blocos}

Telas e imagens de todas as fontes. Abra TODAS com a ferramenta Read antes de responder:
{lista}
{PADRAO_MANUAL}
{_regras_multiplas(tem_definicao)}
"decisoes": registre o que o chamado mostra como combinado com o cliente e afeta o uso (se houver).
Responda apenas com o JSON no formato pedido."""


# ------------------------------------------------------------------ conferência das marcações
def conferir_marcacoes(figuras: list[dict], pendencias: dict[str, list[str]] | None = None) -> str:
    """Olhada nas figuras, em imagens ampliadas, para acertar a tela, o recorte e os destaques.
    Com `pendencias`, é a segunda conferência: só as figuras com problema, cada uma com o que foi apontado."""
    blocos = []
    for f in figuras:
        acoes = "\n".join(f"    {i}. {a}" for i, a in enumerate(f["acoes"], 1)) or "    (sem ações)"
        viz = ""
        if f.get("folha_vizinhas"):
            viz = (f"\n  Telas vizinhas (pode trocar por uma delas): {', '.join(f['vizinhas'])}\n"
                   f"  Folha com a tela atual e as vizinhas: {f['folha_vizinhas']}")
        atencao = ""
        if pendencias and pendencias.get(f["id"]):
            atencao = "\n  ATENÇÃO, o teste automático apontou:\n" + "\n".join(
                f"    - {m}" for m in pendencias[f["id"]])
        blocos.append(
            f"- Figura {f['id']} (passo {f['passo']}: {f['titulo']})\n"
            f"  Legenda: {f['legenda']}\n"
            f"  Ações do passo:\n{acoes}\n"
            f"  Tela atual: {f.get('tela', '')} ({f['largura']}x{f['altura']} px)\n"
            f"  Recorte atual: {json.dumps(f['recorte'])}\n"
            f"  Destaques atuais: {json.dumps(f['destaques'])}\n"
            f"  Imagem ampliada: {f['zoom']}{viz}{atencao}")
    lista = "\n".join(f"- {f['zoom']}" + (f"\n- {f['folha_vizinhas']}" if f.get("folha_vizinhas") else "")
                      for f in figuras)
    segunda = ""
    if pendencias:
        segunda = """
ESTA É A SEGUNDA CONFERÊNCIA: só voltaram as figuras em que o teste automático achou problema. Para cada uma,
resolva o que foi apontado. Se a tela foi trocada, meça de novo as caixas na imagem ampliada da tela nova.
"""
    return f"""Você é revisor de manuais da TID Software. As figuras de um manual de uso precisam ter as marcações
(retângulos vermelhos) EXATAMENTE em volta do elemento da tela em que o usuário age em cada passo.
A primeira análise marcou as figuras olhando a tela inteira, reduzida, e algumas caixas ficaram deslocadas,
grandes demais ou em volta do elemento errado.

O ERRO MAIS COMUM é a figura usar a tela de um instante vizinho do vídeo: a janela citada no passo (ex.: uma
janela de seleção, uma lista, uma mensagem) ainda não abriu ou já fechou, ou outra janela está por cima. Aí as
caixas ficam sobre área vazia ou sobre outro elemento, mesmo com as coordenadas "certas".
{segunda}
Para cada figura há uma imagem AMPLIADA da região do recorte. Nela:
- a régua cinza traz as coordenadas em PIXELS DA TELA ORIGINAL (números nas bordas de cima e da esquerda);
- os retângulos LARANJA tracejados, numerados, são os destaques atuais.
Figuras de vídeo têm também uma FOLHA DE TELAS VIZINHAS: a mesma região na tela atual (contorno vermelho,
"ATUAL") e nas telas capturadas logo antes e logo depois, com os mesmos destaques desenhados.

Sua tarefa, figura por figura:
1. Leia as ações do passo e a legenda. Confira na imagem ampliada se a tela atual mostra o que o passo
   descreve: a janela citada aberta e cada elemento citado VISÍVEL, sem nada por cima.
2. Se não mostrar, procure na folha de vizinhas a tela em que aparece e devolva em "tela" o nome dela
   (exatamente como na lista de vizinhas). Prefira a tela em que o elemento aparece pronto para a ação
   (antes do clique) ou, se o passo pede o resultado, a tela com o resultado. Se a tela atual está certa,
   devolva o nome dela.
3. Devolva "destaques" com um retângulo JUSTO em volta de cada elemento citado (margem de 2 a 6 px), na ordem
   das ações, no máximo 3, medidos NA TELA QUE VOCÊ DEVOLVEU em "tela". As vizinhas costumam ter as janelas
   no mesmo lugar; se a janela mudou de lugar, meça pela régua da imagem ampliada e pela posição relativa.
   Meça pelas linhas da régua; não copie os atuais sem conferir.
4. Remova destaques que estejam em área vazia, em texto explicativo ou em elemento que as ações não citam.
5. "recorte": mantenha o atual, ou aperte-o para mostrar só a janela em uso (sem área de trabalho, barra de
   tarefas ou outras janelas), mantendo dentro dele todos os destaques. Use null só se o atual for null e a
   tela inteira for necessária.
6. Todas as coordenadas em pixels da TELA ORIGINAL, como [x1, y1, x2, y2].
7. Devolva todas as figuras, com o mesmo "id".

Figuras:
{chr(10).join(blocos)}

Imagens. Abra TODAS com a ferramenta Read antes de responder:
{lista}

Responda apenas com o JSON no formato pedido."""
