"""Formato (JSON Schema) do manual que a IA devolve. O mesmo formato é usado pelo
documento Word, pela tela de resultado e pelo arquivo salvo no projeto."""

_TXT = {"type": "string"}
_LISTA_TXT = {"type": "array", "items": _TXT}
_RET = {"type": "array", "items": {"type": "integer"}, "minItems": 4, "maxItems": 4,
        "description": "Retângulo [x1, y1, x2, y2] em pixels da tela original"}

FIGURA = {
    "type": "object",
    "properties": {
        "tela": {"type": "string", "description": "Nome do arquivo da tela, ex.: tela_00132.png"},
        "legenda": _TXT,
        "recorte": {"anyOf": [_RET, {"type": "null"}],
                    "description": "Região a mostrar (ex.: só a janela). null = tela inteira"},
        "destaques": {"type": "array", "items": _RET,
                      "description": "Regiões a contornar em vermelho: o menu, botão ou campo em que o usuário age no passo"},
    },
    "required": ["tela", "legenda", "recorte", "destaques"],
    "additionalProperties": False,
}

AVISO = {
    "type": "object",
    "properties": {
        "tipo": {"type": "string", "enum": ["atencao", "importante", "dica"],
                 "description": "atencao = cuidado para não errar; importante = obrigatório/bloqueia; dica = atalho ou boa prática"},
        "titulo": {"type": "string", "description": "Título curto do aviso, ex.: Atenção à distância"},
        "texto": _TXT,
    },
    "required": ["tipo", "titulo", "texto"],
    "additionalProperties": False,
}

ANALISE = {
    "type": "object",
    "properties": {
        "titulo": {"type": "string", "description": "Título do manual, ex.: Geração do CIOT pelo sistema"},
        "modulo": _TXT,
        "rotina": _TXT,
        "introducao": {"type": "string",
                       "description": "Para que serve a funcionalidade e o que o manual mostra, em 2 a 4 frases para o usuário final"},
        "caminho": {"type": "string", "description": "Caminho de menus, separado por ' > '"},
        "referencias": {
            "type": "array",
            "description": "Identificações úteis citadas nas fontes: número do serviço/chamado, parâmetro, versão",
            "items": {"type": "object", "properties": {"rotulo": _TXT, "valor": _TXT},
                      "required": ["rotulo", "valor"], "additionalProperties": False},
        },
        "divulgacao": {
            "type": "object",
            "description": "Texto curto para copiar e enviar ao cliente ou publicar na base de conhecimento",
            "properties": {
                "titulo": _TXT,
                "para_que_serve": _TXT,
                "caminho": _TXT,
                "como_usar": {"type": "string", "description": "Resumo do passo a passo em 2 a 4 frases"},
                "requisitos": {"type": "string", "description": "O que precisa estar configurado antes; vazio se nada"},
            },
            "required": ["titulo", "para_que_serve", "caminho", "como_usar", "requisitos"],
            "additionalProperties": False,
        },
        "pre_requisitos": {**_LISTA_TXT, "description": "O que precisa estar configurado/cadastrado antes de começar"},
        "passos": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "titulo": {"type": "string", "description": "Ação do passo, começando por verbo: Preencher a aba CIOT"},
                    "texto": {"type": "string",
                              "description": "Uma frase curta de contexto do passo (onde o usuário está ou para que serve); vazio se as ações bastarem"},
                    "acoes": {"type": "array", "items": _TXT,
                              "description": "Ações do usuário, uma por item, no imperativo e na ordem: 'Clique em Incluir.'"},
                    "campos": {
                        "type": "array",
                        "description": "Campos a preencher neste passo (pode ser vazio)",
                        "items": {"type": "object", "properties": {"campo": _TXT, "descricao": _TXT},
                                  "required": ["campo", "descricao"], "additionalProperties": False},
                    },
                    "figuras": {"type": "array", "items": FIGURA, "description": "1 figura do passo (2 só se mudar de tela)"},
                    "avisos": {"type": "array", "items": AVISO},
                },
                "required": ["titulo", "texto", "acoes", "campos", "figuras", "avisos"],
                "additionalProperties": False,
            },
        },
        "resultado": {"type": "string", "description": "O que o usuário vê quando dá certo"},
        "problemas": {
            "type": "array",
            "description": "Mensagens, rejeições ou erros comuns e como resolver",
            "items": {"type": "object", "properties": {"problema": _TXT, "solucao": _TXT},
                      "required": ["problema", "solucao"], "additionalProperties": False},
        },
        "checklist": {**_LISTA_TXT, "description": "Conferência rápida antes de concluir a operação"},
        "perguntas": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": _TXT,
                    "pergunta": _TXT,
                    "motivo": {"type": "string", "description": "Por que isso importa / o que o vídeo mostrou"},
                    "sugestao": {"type": "string", "description": "Resposta mais provável, para o usuário só confirmar"},
                },
                "required": ["id", "pergunta", "motivo", "sugestao"], "additionalProperties": False,
            },
        },
        "decisoes": {
            "type": "array",
            "items": {"type": "object", "properties": {"pergunta": _TXT, "resposta": _TXT},
                      "required": ["pergunta", "resposta"], "additionalProperties": False},
        },
    },
    "required": ["titulo", "modulo", "rotina", "introducao", "caminho", "referencias", "divulgacao",
                 "pre_requisitos", "passos", "resultado", "problemas", "checklist", "perguntas", "decisoes"],
    "additionalProperties": False,
}


MARCACOES = {
    "type": "object",
    "properties": {
        "figuras": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string", "description": "Identificador da figura, ex.: P03F1"},
                    "tela": {"type": "string",
                             "description": "Tela a usar: a atual ou uma das vizinhas em que os elementos aparecem"},
                    "recorte": {"anyOf": [_RET, {"type": "null"}],
                                "description": "Região a mostrar, em pixels da tela original. null = tela inteira"},
                    "destaques": {"type": "array", "items": _RET,
                                  "description": "Retângulos justos, em pixels da tela original"},
                },
                "required": ["id", "tela", "recorte", "destaques"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["figuras"],
    "additionalProperties": False,
}


def _com_resumo(base: dict) -> dict:
    import copy
    s = copy.deepcopy(base)
    s["properties"]["resumo_mudancas"] = {
        "type": "string",
        "description": "O que mudou em relação à versão anterior, em até 6 linhas curtas começando com '- '",
    }
    s["required"] = s["required"] + ["resumo_mudancas"]
    return s


# Usado ao refazer uma análise: o mesmo formato, mais o resumo do que mudou.
ANALISE_COM_RESUMO = _com_resumo(ANALISE)
