"""Testes sem IA real e sem modelo Whisper: usam um vídeo sintético e a análise de exemplo."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest
from docx import Document

from gerador import documento, pipeline, video
from gerador.config import Config
from gerador.ia.base import ProvedorIA
from gerador.pipeline import Interrompido, Pipeline
from gerador.projeto import Projeto

FIX = Path(__file__).parent / "fixture_romaneio"
FFMPEG = shutil.which("ffmpeg")
precisa_ffmpeg = pytest.mark.skipif(not FFMPEG, reason="ffmpeg não instalado")


@pytest.fixture
def video_sintetico(tmp_path) -> Path:
    """6 s de vídeo: 2 s cinza, 2 s com um 'menu' pequeno aberto, 2 s com outra tela."""
    v = tmp_path / "teste.mp4"
    subprocess.run([
        FFMPEG, "-y", "-f", "lavfi", "-i", "color=c=gray:s=640x360:d=6",
        "-f", "lavfi", "-i", "sine=frequency=440:duration=6",
        "-vf", "drawbox=x=50:y=40:w=60:h=40:color=white:t=fill:enable='between(t,2,4)',"
               "drawbox=x=0:y=0:w=640:h=360:color=navy:t=fill:enable='gte(t,4)'",
        "-shortest", "-pix_fmt", "yuv420p", str(v)], check=True, capture_output=True)
    return v


def test_projeto_salva_e_retoma(tmp_path, video_sintetico):
    p = Projeto.criar(str(tmp_path / "proj"), "Teste: serviço/1", str(video_sintetico), "Fulano")
    assert p.proxima_etapa() == "transcrito"
    p.concluir("transcrito")
    p.concluir("telas")
    p2 = Projeto.abrir(p.pasta)                      # reabrir do disco
    assert p2.proxima_etapa() == "analisado"
    p2.reabrir_a_partir("telas")
    assert Projeto.abrir(p.pasta).dados["concluidas"] == ["importado", "transcrito"]
    assert [x.nome for x in Projeto.listar(str(tmp_path / "proj"))] == ["Teste: serviço/1"]


@precisa_ffmpeg
def test_selecao_de_telas_detecta_menu_pequeno(video_sintetico):
    t = video.selecionar_momentos(FFMPEG, video_sintetico)
    assert any(2.0 <= x <= 3.0 for x in t), t        # menu pequeno
    assert any(4.0 <= x <= 5.0 for x in t), t        # troca de tela


def test_documento_a_partir_da_analise(tmp_path):
    an = json.loads((FIX / "ia" / "analise_final.json").read_text(encoding="utf-8"))
    destino = documento.gerar(an, FIX / "telas", tmp_path / "fig",
                              json.loads((FIX / "video.json").read_text(encoding="utf-8")),
                              tmp_path / "saida" / "doc.docx")
    d = Document(destino)
    texto = "\n".join(p.text for p in d.paragraphs)
    assert an["titulo"] in texto
    assert "1. Antes de começar" in texto and "2. Visão geral" in texto and "3. Passo a passo" in texto
    assert "Problemas comuns e como resolver" in texto and "Checklist" in texto
    celulas = [c.text for t in d.tables for row in t.rows for c in row.cells]
    faixas = [p.text for p in d.paragraphs if p.style.name == "Heading 2"]
    assert faixas[3] == " PASSO 4    Informar o Valor Frete e gravar"            # faixa padrão do passo
    assert "1.\tMonte o conteúdo do romaneio na aba Principal." in texto               # ações numeradas
    assert "3.\tClique em OK. A janela fecha e o romaneio aparece na lista." in texto
    # ordem fixa no passo: ações, figura, campos, avisos
    corpo = [el.tag.split("}")[1] + (":img" if el.findall(".//{http://schemas.openxmlformats.org/wordprocessingml/2006/main}drawing") else "")
             for el in d.element.body.iterchildren()]
    # depois da faixa do passo 4: ações, figura, tabela de campos e aviso, nesta ordem
    from docx.text.paragraph import Paragraph
    els = list(d.element.body.iterchildren())
    i4 = next(i for i, el in enumerate(els) if el.tag.endswith("}p") and "PASSO 4" in Paragraph(el, d).text)
    seq = corpo[i4 + 1:]
    assert seq.index("p:img") < seq.index("tbl")
    tabs = [Paragraph(el, d) for el in els[i4 + 1:]]
    textos_tab = [el for el in els[i4 + 1:] if el.tag.endswith("}tbl")]
    from docx.table import Table
    assert Table(textos_tab[0], d).rows[0].cells[0].text == "Campo"
    assert Table(textos_tab[1], d).rows[0].cells[0].text.startswith("IMPORTANTE")
    assert "IMPORTANTE  Campo obrigatório" in "\n".join(celulas)        # aviso em caixa destacada
    assert "Valor Frete" in celulas and "Exige Valor Frete no Romaneio de Entrega" in celulas
    assert "Critérios de aceite" not in texto and "Transcrição" not in texto
    sec = d.sections[0]
    assert abs(sec.left_margin.cm - 1.27) < 0.01 and abs(sec.top_margin.cm - 1.27) < 0.01
    normal = d.styles["Normal"].paragraph_format
    assert normal.line_spacing == 1.5 and normal.alignment == 3   # 3 = justificado
    assert len(d.inline_shapes) == sum(len(p["figuras"]) for p in an["passos"])
    assert len(list((tmp_path / "fig").glob("*.png"))) == len(d.inline_shapes)


def test_figura_ignora_coordenadas_invalidas(tmp_path):
    tela = next((FIX / "telas").glob("*.png"))
    fig = {"tela": tela.name, "legenda": "x", "recorte": [5000, 5000, 6000, 6000], "destaques": [[-10, -10, 3, 3]]}
    out = documento.montar_figura(tela, fig, tmp_path / "f.png")
    assert out.exists()


class IAFalsa(ProvedorIA):
    nome = "falsa"

    def __init__(self):
        self.chamadas = []

    def verificar(self):
        return "ok"

    def gerar_json(self, prompt, esquema, pasta_trabalho, log):
        self.chamadas.append(prompt)
        arq = "analise_inicial.json" if len(self.chamadas) == 1 else "analise_final.json"
        return json.loads((FIX / "ia" / arq).read_text(encoding="utf-8"))


@precisa_ffmpeg
def test_pipeline_completo_com_pausa_nas_perguntas(tmp_path, video_sintetico, monkeypatch):
    ia = IAFalsa()
    monkeypatch.setattr(pipeline, "criar_provedor", lambda cfg: ia)
    monkeypatch.setattr(pipeline.transcricao, "transcrever",
                        lambda *a, **k: [{"inicio": 0.0, "fim": 5.0, "texto": "teste de fala"}])
    cfg = Config(pasta_projetos=str(tmp_path / "proj"), caminho_ffmpeg=FFMPEG)
    p = Projeto.criar(cfg.pasta_projetos, "Romaneio", str(video_sintetico), "Maria")

    with pytest.raises(Interrompido):
        Pipeline(p, cfg).executar()
    p = Projeto.abrir(p.pasta)
    assert p.proxima_etapa() == "respondido"
    assert list((p.pasta / "telas").glob("*.png")) and (p.pasta / "transcricao.json").exists()

    Pipeline(p, cfg).salvar_respostas({"P01": "Sim"}, finalizar=False)   # salvar e continuar depois
    p = Projeto.abrir(p.pasta)
    assert p.proxima_etapa() == "respondido" and p.dados["respostas"] == {"P01": "Sim"}

    Pipeline(p, cfg).salvar_respostas({"P01": "Sim"}, finalizar=True)
    Pipeline(p, cfg).executar()
    p = Projeto.abrir(p.pasta)
    assert p.proxima_etapa() is None
    assert (p.pasta / p.dados["documento"]).exists()
    div = (p.pasta / "saida" / "divulgacao.txt").read_text(encoding="utf-8")
    assert div.startswith("Romaneio de Entrega com Valor Frete obrigatório") and "Como usar:" in div
    assert (p.pasta / p.dados["documento"]).name == "Manual - Romaneio de Entrega com Valor Frete obrigatório.docx"
    d = Document(p.pasta / p.dados["documento"])
    assert any(c.text == "Maria" for t in d.tables for row in t.rows for c in row.cells)   # responsável
    assert "Sim" in ia.chamadas[1]                   # resposta chegou à IA


def test_localiza_claude_fora_do_path(tmp_path, monkeypatch):
    from gerador import config
    monkeypatch.setattr(config.shutil, "which", lambda nome: None)
    monkeypatch.setattr(config.Path, "home", classmethod(lambda cls: tmp_path))
    monkeypatch.setenv("APPDATA", str(tmp_path / "AppData" / "Roaming"))
    assert config.localizar_claude() is None
    exe = tmp_path / ".local" / "bin" / "claude.exe"
    exe.parent.mkdir(parents=True)
    exe.write_text("")
    assert config.localizar_claude() == str(exe)


def test_excluir_manual(tmp_path, video_sintetico, monkeypatch):
    enviados = []
    import send2trash
    monkeypatch.setattr(send2trash, "send2trash", lambda caminho: enviados.append(caminho))
    base = str(tmp_path / "proj")
    p = Projeto.criar(base, "Apagar", str(video_sintetico))
    p.excluir()                                       # padrão: vai para a Lixeira
    assert enviados == [str(p.pasta)]
    p.excluir(definitivo=True)
    assert not p.pasta.exists() and Projeto.listar(base) == []


# ---------------------------------------------------------------- vídeo por link
@pytest.fixture
def servidor_video(tmp_path, video_sintetico):
    """Servidor HTTP local com o vídeo direto e uma página HTML que exibe o vídeo."""
    import functools
    import http.server
    import threading
    raiz = tmp_path / "www"
    raiz.mkdir()
    shutil.copy(video_sintetico, raiz / "demo.mp4")
    (raiz / "pagina.html").write_text(
        '<html><head><title>Demonstração do manual</title></head><body>'
        '<video controls><source src="demo.mp4" type="video/mp4"></video></body></html>', encoding="utf-8")
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(raiz))
    handler.log_message = lambda *a: None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


@pytest.fixture(autouse=True)
def _sem_proxy_para_localhost(monkeypatch):
    monkeypatch.setenv("NO_PROXY", "127.0.0.1,localhost")
    monkeypatch.setenv("no_proxy", "127.0.0.1,localhost")


def test_link_valido():
    from gerador.download import link_valido
    assert link_valido("https://ferramenta.tid.com.br/v/abc123")
    assert not link_valido("ferramenta.tid.com.br/v/abc")
    assert not link_valido("C:\\videos\\a.mp4")


@precisa_ffmpeg
@pytest.mark.parametrize("caminho", ["demo.mp4", "pagina.html"])
def test_baixar_link_direto_e_pagina(tmp_path, servidor_video, caminho):
    from gerador import download
    url = f"{servidor_video}/{caminho}"
    info = download.informacoes(url, FFMPEG)
    assert info["duracao"] is None or 5 <= info["duracao"] <= 7
    arq = download.baixar(url, tmp_path / "baixado", FFMPEG)
    assert arq.exists() and arq.stat().st_size > 1000
    assert video.duracao(FFMPEG, arq) == pytest.approx(6, abs=0.5)


def test_link_sem_video_da_erro_amigavel(servidor_video):
    from gerador import download
    with pytest.raises(download.ErroDownload, match="404|Não encontrei um vídeo|Não foi possível"):
        download.informacoes(f"{servidor_video}/nao-existe.html")


@precisa_ffmpeg
def test_pipeline_a_partir_de_link(tmp_path, servidor_video, monkeypatch):
    ia = IAFalsa()
    monkeypatch.setattr(pipeline, "criar_provedor", lambda cfg: ia)
    monkeypatch.setattr(pipeline.transcricao, "transcrever",
                        lambda *a, **k: [{"inicio": 0.0, "fim": 5.0, "texto": "teste"}])
    cfg = Config(pasta_projetos=str(tmp_path / "proj"), caminho_ffmpeg=FFMPEG)
    p = Projeto.criar_de_link(cfg.pasta_projetos, "Via link", f"{servidor_video}/pagina.html", "Ana")
    assert p.proxima_etapa() == "importado"
    with pytest.raises(Interrompido):              # para nas perguntas
        Pipeline(p, cfg).executar()
    p = Projeto.abrir(p.pasta)
    assert p.concluida("importado") and p.video.exists()
    assert p.origem_url.endswith("pagina.html")


def test_titulo_da_pagina_sem_sufixo(servidor_video):
    from gerador import download
    assert download.informacoes(f"{servidor_video}/pagina.html")["titulo"] == "Demonstração do manual"


def test_link_404_explica(servidor_video):
    from gerador import download
    with pytest.raises(download.ErroDownload, match="404"):
        download.informacoes(f"{servidor_video}/nao-existe.html")


# ---------------------------------------------------------------- chamado (arquivo base64)
def _png(w, h, cor):
    import base64 as b64, io
    from PIL import Image
    buf = io.BytesIO(); Image.new("RGB", (w, h), cor).save(buf, "PNG")
    return b64.b64encode(buf.getvalue()).decode()


@pytest.fixture
def arquivo_chamado(tmp_path) -> Path:
    """Chamado fictício no formato exportado: base64 do HTML, começando no meio de um bloco."""
    import base64 as b64
    assin, tela, icone = _png(900, 160, "darkred"), _png(800, 450, "lightgray"), _png(16, 16, "blue")
    html_ = (
        '<h3>Resposta enviada</h3><p>Bom dia Ana,</p><p>Podemos manter o campo opcional e só avisar. Pode ser?</p>'
        f'<p>Atenciosamente,</p><p><img src="data:image/png;base64,{assin}" data-filename="Assinatura.png"></p>'
        '<p>A situação do chamado mudou de <b>Aberto</b> para <b>Aguardando cliente</b>.</p><hr />'
        '<h3>Comentário</h3><p>Cliente : Empresa Exemplo&nbsp;</p>'
        '<p>Caminho: Financeiro &gt; Contas a Pagar &gt; Movimentos &gt; Títulos</p><p>App.: FINANCEIRO.EXE</p>'
        f'<p>Tornar obrigatório o campo Centro de Custo.</p><p><img src="data:image/png;base64,{tela}" alt=""></p>'
        f'<p><img src="data:image/png;base64,{icone}"></p><hr />'
        '<h3>Resposta do solicitante</h3><div>Pode ser assim, obrigado.</div><div>Att</div><div>Ana Souza</div>'
        '<div>Em 3 de nov. de 2026, à(s) 10:00, Solicitação - TIDSoftware &lt;sol@exemplo.com&gt; escreveu:</div><hr />'
        '<h3>Resposta enviada</h3><p>Ok.</p><p>Atenciosamente,</p>'
        f'<p><img src="data:image/png;base64,{assin}" data-filename="Assinatura.png"></p><hr />'
        '<h3>Comentário</h3><p>Propósito: Avisar quando o Centro de Custo não for informado</p><p>Solicitante: Ana</p>'
        '<p>Tem anexo?: Possui detalhamento</p>')
    codificado = b64.b64encode(html_.encode("utf-8")).decode()
    arq = tmp_path / "Chamado_99999_.txt"
    arq.write_text(codificado[3:], encoding="ascii")        # como o real: começa no meio de um bloco
    return arq


def test_chamado_extrai_texto_campos_e_imagens(arquivo_chamado, tmp_path):
    from gerador import chamado
    d = chamado.extrair(arquivo_chamado, tmp_path / "imgs")
    assert d["numero"] == "99999"
    assert d["campos"]["cliente"] == "Empresa Exemplo"
    assert d["campos"]["caminho"] == "Financeiro > Contas a Pagar > Movimentos > Títulos"
    assert d["campos"]["solicitante"] == "Ana"
    assert d["campos"]["proposito"].startswith("Avisar quando")
    # só a captura de tela: assinatura (repetida, depois de "Atenciosamente") e ícone pequeno ficam de fora
    assert [i["arquivo"] for i in d["imagens"]] == ["imagem_01.png"]
    assert (tmp_path / "imgs" / "imagem_01.png").exists()
    texto = chamado.como_texto(d)
    assert "Pode ser assim" in texto and "Em 3 de nov. de 2026" in texto
    assert "[imagem anexada: telas_grade/imagem_01.png]" in texto
    assert "Resposta enviada" in d["eventos"][0]["titulo"]      # o 1º bloco cortado ainda é lido


def test_chamado_invalido(tmp_path):
    from gerador import chamado
    arq = tmp_path / "x.txt"
    arq.write_text("isto não é um chamado!!", encoding="utf-8")
    with pytest.raises(chamado.ErroChamado):
        chamado.extrair(arq)


def test_pipeline_a_partir_de_chamado(tmp_path, arquivo_chamado, monkeypatch):
    """Padrão (sugestões desligadas): fiel ao chamado, sem perguntas, direto ao documento."""
    ia = IAFalsa()
    monkeypatch.setattr(pipeline, "criar_provedor", lambda cfg: ia)
    cfg = Config(pasta_projetos=str(tmp_path / "proj"))
    p = Projeto.criar_de_chamado(cfg.pasta_projetos, "Chamado 99999", str(arquivo_chamado), "")
    assert p.tipo == "chamado" and p.rotulo("transcrito") == "Histórico do chamado lido"
    assert p.dados["chamado_sugestoes"] is False
    Pipeline(p, cfg).executar()                     # a análise de exemplo tem perguntas, mas são descartadas
    p = Projeto.abrir(p.pasta)
    assert p.proxima_etapa() is None and len(ia.chamadas) == 1
    assert (p.pasta / "chamado.txt").exists() and (p.pasta / "telas_grade" / "imagem_01.png").exists()
    pr = ia.chamadas[0]
    assert "Histórico do chamado" in pr and "Empresa Exemplo" in pr and "telas_grade/imagem_01.png" in pr
    assert "FIDELIDADE AO CHAMADO" in pr and "Use o Caminho LITERALMENTE" in pr
    assert "Propósito: Avisar quando o Centro de Custo não for informado" in pr
    assert "MODO: FIEL AO CHAMADO" in pr and "SUGESTÕES DA IA ATIVADAS" not in pr
    # o caminho usa literalmente o que está escrito no chamado, não o que a IA devolveu
    div = (p.pasta / "saida" / "divulgacao.txt").read_text(encoding="utf-8")
    assert "Caminho: Financeiro > Contas a Pagar > Movimentos > Títulos" in div
    an = p.ler_json("ia/analise_final.json")
    assert an["caminho"] == "Financeiro > Contas a Pagar > Movimentos > Títulos"
    d = Document(p.pasta / p.dados["documento"])
    assert any("Financeiro > Contas a Pagar" in c.text for t in d.tables for r in t.rows for c in r.cells)
    assert not (p.ler_json("ia/analise_final.json") or {}).get("perguntas")


def test_pipeline_chamado_com_sugestoes_da_ia(tmp_path, arquivo_chamado, monkeypatch):
    """Sugestões ligadas: a IA pode perguntar; o caminho continua literal do chamado."""
    ia = IAFalsa()
    monkeypatch.setattr(pipeline, "criar_provedor", lambda cfg: ia)
    cfg = Config(pasta_projetos=str(tmp_path / "proj"))
    p = Projeto.criar_de_chamado(cfg.pasta_projetos, "Chamado 99999", str(arquivo_chamado), "", sugestoes=True)
    with pytest.raises(Interrompido):              # para nas perguntas sugeridas
        Pipeline(p, cfg).executar()
    assert "SUGESTÕES DA IA ATIVADAS" in ia.chamadas[0] and "MODO: FIEL AO CHAMADO" not in ia.chamadas[0]
    Pipeline(p, cfg).salvar_respostas({}, finalizar=True)
    Pipeline(p, cfg).executar()
    assert "FIDELIDADE AO CHAMADO" in ia.chamadas[1]            # também na análise final
    p = Projeto.abrir(p.pasta)
    assert "Caminho: Financeiro > Contas a Pagar > Movimentos > Títulos" in \
        (p.pasta / "saida" / "divulgacao.txt").read_text(encoding="utf-8")


# ---------------------------------------------------------------- IA pela API (sem chamadas reais)
def test_esquema_compativel_com_saida_estruturada():
    from gerador.ia import esquema
    from gerador.ia.claude_api import esquema_para_api
    s = json.dumps(esquema_para_api(esquema.ANALISE))
    assert "minItems" not in s and "maxItems" not in s and '"type": [' not in s
    assert esquema.ANALISE["properties"]["passos"]["items"]["properties"]["figuras"]["items"]["properties"]["recorte"]["anyOf"]
    assert "resumo_mudancas" in esquema.ANALISE_COM_RESUMO["required"] and "resumo_mudancas" not in esquema.ANALISE["required"]


def test_exemplo_de_manual_segue_o_esquema():
    import jsonschema
    from gerador.ia import esquema
    for arq in ("analise_inicial.json", "analise_final.json"):
        jsonschema.validate(json.loads((FIX / "ia" / arq).read_text(encoding="utf-8")), esquema.ANALISE)


def test_endpoint_foundry():
    from gerador.ia.claude_api import normalizar_endpoint
    assert normalizar_endpoint("https://tid-x.services.ai.azure.com/anthropic/v1/messages") == {"resource": "tid-x"}
    # endpoint do projeto, copiado do portal: não serve para o Claude; usa só o recurso
    assert normalizar_endpoint("https://tid-x.services.ai.azure.com/api/projects/meu-projeto") == {"resource": "tid-x"}
    assert normalizar_endpoint("https://tid-x.cognitiveservices.azure.com/") == {"resource": "tid-x"}
    assert normalizar_endpoint("https://gw.empresa.com/x/anthropic/v1/messages") == \
        {"base_url": "https://gw.empresa.com/x/anthropic/"}
    assert normalizar_endpoint("tid-x") == {"resource": "tid-x"}
    assert normalizar_endpoint("") == {}


def test_chave_criptografada_e_provedores():
    from gerador import segredo
    from gerador.ia import criar_provedor
    from gerador.ia.claude_api import ClaudeAPI
    c = segredo.cifrar("sk-ant-123")
    assert "sk-ant-123" not in c and segredo.decifrar(c) == "sk-ant-123"
    assert segredo.decifrar("lixo") == ""
    cfg = Config(provedor_ia="claude_api", api_chave=c, api_qualidade="economico")
    p = criar_provedor(cfg)
    assert isinstance(p, ClaudeAPI) and p.modelo == "claude-haiku-5-5" and p.chave == "sk-ant-123"
    cfg = Config(provedor_ia="foundry", foundry_chave=c, foundry_endpoint="rec", foundry_implantacao="claude-opus-5-5")
    assert criar_provedor(cfg).modelo == "claude-opus-5-5"


def test_api_anexa_telas_e_le_json(tmp_path, monkeypatch):
    from types import SimpleNamespace as NS
    from gerador.ia.claude_api import ClaudeAPI
    (tmp_path / "telas_grade").mkdir()
    shutil.copy(next((FIX / "telas").glob("*.png")), tmp_path / "telas_grade" / "tela_00010.png")
    enviado = {}

    class Fluxo:
        def __init__(self, **kw): enviado.update(kw)
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def get_final_message(self):
            return NS(model="claude-opus-5-5", stop_reason="end_turn", usage=None,
                      content=[NS(type="text", text='{"ok": true}')])

    cliente = NS(messages=NS(stream=lambda **kw: Fluxo(**kw)),
                 beta=NS(messages=NS(stream=lambda **kw: Fluxo(**kw))))
    p = ClaudeAPI("anthropic", "sk-ant-x", "claude-opus-5-5")
    monkeypatch.setattr(p, "_cliente", lambda: cliente)
    r = p.gerar_json("Telas. Abra TODAS com a ferramenta Read antes de responder:\n- telas_grade/tela_00010.png",
                     {"type": "object"}, tmp_path, tmp_path / "ia" / "x.log")
    assert r == {"ok": True}
    blocos = enviado["messages"][0]["content"]
    assert "ferramenta Read" not in blocos[0]["text"]
    assert [b["type"] for b in blocos] == ["text", "text", "image"]
    assert enviado["output_config"]["format"]["type"] == "json_schema"
    assert enviado["fallbacks"] == "default"            # Opus pela API direta: modelo de reserva ligado


def test_limpa_aspas_escapadas_da_ia():
    an = {"introducao": 'botão \\"Importar\\"', "divulgacao": {"como_usar": 'x \\"y\\"'}, "lista": ['\\"z\\"']}
    limpo = Pipeline._limpar(an)
    assert limpo["introducao"] == 'botão "Importar"' and limpo["lista"] == ['"z"']
    assert limpo["divulgacao"]["como_usar"] == 'x "y"'


def test_figuras_com_nome_em_outro_formato(tmp_path):
    """Pela API, o modelo pode devolver 'telas_grade/tela.png', 'Imagem: tela', outra caixa…"""
    from gerador.documento import localizar_tela
    tela = next((FIX / "telas").glob("*.png"))
    for nome in (tela.name, f"telas_grade/{tela.name}", f"telas\\\\{tela.name}", f"Imagem: {tela.name}",
                 tela.stem, tela.name.upper()):
        assert localizar_tela(FIX / "telas", nome) == FIX / "telas" / tela.name, nome
    assert localizar_tela(FIX / "telas", "nao_existe.png") is None
    an = json.loads((FIX / "ia" / "analise_final.json").read_text(encoding="utf-8"))
    for p in an["passos"]:
        for fig in p["figuras"]:
            fig["tela"] = "telas_grade/" + fig["tela"]
    an["passos"][0]["figuras"][0]["tela"] = "sumiu.png"
    avisos = []
    d = Document(documento.gerar(an, FIX / "telas", tmp_path / "fig",
                                 json.loads((FIX / "video.json").read_text(encoding="utf-8")),
                                 tmp_path / "doc.docx", avisos))
    assert len(d.inline_shapes) == sum(len(p["figuras"]) for p in an["passos"]) - 1
    assert avisos and "sumiu.png" in avisos[0]


# ---------------------------------------------------------------- documento Word / PDF
@pytest.fixture
def docx_servico(tmp_path) -> Path:
    from docx.shared import Cm
    telas = sorted((FIX / "telas").glob("*.png"))
    d = Document()
    d.add_heading("Detalhamento do serviço", 1)
    d.add_paragraph("Propósito: Tornar obrigatório o campo Valor Frete no Romaneio de Entrega")
    d.add_paragraph("Caminho: Expedição > Controle de Entregas > Movimentos > Romaneio de Entrega")
    d.add_heading("Tela atual", 2)
    d.add_picture(str(telas[2]), width=Cm(12))
    d.add_paragraph("Ao clicar em OK sem Valor Frete, o sistema deve bloquear.", style="List Bullet")
    t = d.add_table(rows=2, cols=2)
    t.cell(0, 0).text, t.cell(0, 1).text = "Campo", "Regra"
    t.cell(1, 0).text, t.cell(1, 1).text = "Valor Frete", "Obrigatório"
    d.add_picture(str(telas[3]), width=Cm(12))
    d.add_picture(str(telas[3]), width=Cm(12))           # repetida: entra uma vez só
    arq = tmp_path / "servico.docx"
    d.save(arq)
    return arq


def _pdf_texto(caminho: Path, linhas: list[str]):
    """PDF mínimo de uma página com texto (sem depender de bibliotecas de escrita)."""
    texto = " ".join(f"({l}) Tj 0 -16 Td" for l in linhas)
    conteudo = f"BT /F1 12 Tf 50 750 Td {texto} ET".encode("latin-1")
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
            b"/Resources << /Font << /F1 5 0 R >> >> >>",
            b"<< /Length %d >>\nstream\n" % len(conteudo) + conteudo + b"\nendstream",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"]
    out, pos = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        pos.append(len(out)); out += b"%d 0 obj\n" % i + o + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1) + b"".join(b"%010d 00000 n \n" % p for p in pos)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)
    caminho.write_bytes(out)


def test_documento_word_texto_imagens_e_campos(docx_servico, tmp_path):
    from gerador import fonte_documento as fd
    d = fd.extrair(docx_servico, tmp_path / "imgs")
    assert d["tipo"] == "Word"
    assert d["campos"]["caminho"] == "Expedição > Controle de Entregas > Movimentos > Romaneio de Entrega"
    assert d["campos"]["proposito"].startswith("Tornar obrigatório")
    t = d["texto"]
    assert "# Detalhamento do serviço" in t and "## Tela atual" in t
    assert "- Ao clicar em OK" in t and "| Valor Frete | Obrigatório |" in t
    assert [i["arquivo"] for i in d["imagens"]] == ["imagem_01.png", "imagem_02.png"]   # repetida ignorada
    assert t.index("[imagem anexada: telas_grade/imagem_01.png]") < t.index("- Ao clicar em OK")
    assert (tmp_path / "imgs" / "imagem_02.png").exists()


def test_documento_pdf_com_texto_e_escaneado(tmp_path):
    from PIL import Image
    from gerador import fonte_documento as fd
    pdf = tmp_path / "texto.pdf"
    _pdf_texto(pdf, ["Proposito: Exigir Centro de Custo", "Caminho: Financeiro > Titulos"] + ["linha de texto"] * 8)
    d = fd.extrair(pdf, tmp_path / "a")
    assert d["tipo"] == "PDF" and not d.get("digitalizado")
    assert "Exigir Centro de Custo" in d["texto"] and d["campos"]["caminho"] == "Financeiro > Titulos"
    esc = tmp_path / "escaneado.pdf"
    tela = Image.open(next((FIX / "telas").glob("*.png"))).convert("RGB")
    tela.save(esc, save_all=True, append_images=[tela.rotate(180)])
    d = fd.extrair(esc, tmp_path / "b")
    assert d["digitalizado"] and [i["arquivo"] for i in d["imagens"]] == ["pagina_01.png", "pagina_02.png"]
    assert "[imagem anexada: telas_grade/pagina_01.png]" in d["texto"]


def test_documento_formatos_invalidos(tmp_path):
    from gerador import fonte_documento as fd
    (tmp_path / "velho.doc").write_bytes(b"x")
    with pytest.raises(fd.ErroDocumento, match="salve como .docx"):
        fd.extrair(tmp_path / "velho.doc")
    (tmp_path / "quebrado.pdf").write_bytes(b"nada")
    with pytest.raises(fd.ErroDocumento):
        fd.extrair(tmp_path / "quebrado.pdf")


def test_pipeline_a_partir_de_documento(tmp_path, docx_servico, monkeypatch):
    ia = IAFalsa()
    monkeypatch.setattr(pipeline, "criar_provedor", lambda cfg: ia)
    cfg = Config(pasta_projetos=str(tmp_path / "proj"))
    p = Projeto.criar_de_documento(cfg.pasta_projetos, "Doc", str(docx_servico), "Bia")
    assert p.tipo == "documento" and p.rotulo("transcrito") == "Texto do documento lido" and not p.sugestoes_ia
    Pipeline(p, cfg).executar()                         # modo fiel: sem perguntas, direto ao Word
    p = Projeto.abrir(p.pasta)
    assert p.proxima_etapa() is None
    pr = ia.chamadas[0]
    assert "FIDELIDADE AO DOCUMENTO" in pr and "MODO: FIEL AO DOCUMENTO" in pr
    assert "telas_grade/imagem_01.png" in pr and "| Valor Frete | Obrigatório |" in pr
    div = (p.pasta / "saida" / "divulgacao.txt").read_text(encoding="utf-8")
    assert "Caminho: Expedição > Controle de Entregas > Movimentos > Romaneio de Entrega" in div
    d = Document(p.pasta / p.dados["documento"])
    assert any(c.text == "Bia" for t in d.tables for r in t.rows for c in r.cells)


# ---------------------------------------------------------------- refazer análise e versões
class IARefazer(ProvedorIA):
    """Devolve a análise de exemplo; nas refações, muda o título e informa o resumo."""
    nome = "falsa"

    def __init__(self):
        self.chamadas = []

    def verificar(self):
        return "ok"

    def gerar_json(self, prompt, esquema, pasta_trabalho, log):
        self.chamadas.append(prompt)
        an = json.loads((FIX / "ia" / "analise_final.json").read_text(encoding="utf-8"))
        an["perguntas"] = []
        if "resumo_mudancas" in esquema["properties"]:
            an["titulo"] = f"Versão refeita {len(self.chamadas)}"
            an["passos"] = an["passos"][:2]
            an["resumo_mudancas"] = "- Mantidos só os passos 1 e 2"
        return an


@pytest.fixture
def manual_pronto(tmp_path, arquivo_chamado, monkeypatch):
    ia = IARefazer()
    monkeypatch.setattr(pipeline, "criar_provedor", lambda cfg: ia)
    cfg = Config(pasta_projetos=str(tmp_path / "proj"))
    p = Projeto.criar_de_chamado(cfg.pasta_projetos, "Chamado 99999", str(arquivo_chamado), "")
    Pipeline(p, cfg).executar()
    return Projeto.abrir(p.pasta), cfg, ia


def test_primeira_geracao_cria_versao_original(manual_pronto):
    p, cfg, ia = manual_pronto
    assert [v["modo"] for v in p.versoes] == ["original"] and p.versao_atual == 1
    assert (p.pasta / p.versoes[0]["documento"]).exists()
    Pipeline(p, cfg).gerar_documento()                 # gerar o Word de novo não cria versão
    assert len(Projeto.abrir(p.pasta).versoes) == 1


@pytest.mark.parametrize("modo", ["ajuste", "zero"])
def test_refazer_cria_nova_versao_com_resumo(manual_pronto, modo):
    p, cfg, ia = manual_pronto
    p.preparar_refazer(modo, "Deixe só os dois primeiros passos.")
    assert p.proxima_etapa() == ("refinado" if modo == "ajuste" else "analisado")
    Pipeline(p, cfg).executar()
    p = Projeto.abrir(p.pasta)
    assert p.proxima_etapa() is None and "refazer" not in p.dados
    v = p.versoes[-1]
    assert (v["n"], v["modo"], p.versao_atual) == (2, modo, 2)
    assert v["instrucoes"] == "Deixe só os dois primeiros passos." and v["resumo"] == "- Mantidos só os passos 1 e 2"
    assert len(p.ler_json("ia/analise_final.json")["passos"]) == 2
    assert "resumo_mudancas" not in p.ler_json("ia/analise_final.json")
    prompt = ia.chamadas[-1]
    assert "Deixe só os dois primeiros passos." in prompt and "FIDELIDADE AO CHAMADO" in prompt
    if modo == "ajuste":
        assert "Manual atual (JSON)" in prompt and "Histórico do chamado" not in prompt
    else:
        assert "Histórico do chamado" in prompt and "Versão anterior" in prompt
    # o caminho literal do chamado continua valendo (a instrução não fala dele)
    assert "Caminho: Financeiro > Contas a Pagar > Movimentos > Títulos" in \
        (p.pasta / "saida" / "divulgacao.txt").read_text(encoding="utf-8")


def test_refazer_pedindo_outro_caminho_nao_forca_o_do_chamado(manual_pronto):
    p, cfg, ia = manual_pronto
    p.preparar_refazer("ajuste", "Corrija o caminho para: Financeiro > Títulos")
    Pipeline(p, cfg).executar()
    assert Projeto.abrir(p.pasta).ler_json("ia/analise_final.json")["caminho"] != \
        "Financeiro > Contas a Pagar > Movimentos > Títulos"


def test_voltar_para_versao_anterior(manual_pronto):
    p, cfg, ia = manual_pronto
    original = p.ler_json("ia/analise_final.json")
    p.preparar_refazer("ajuste", "Encurte.")
    Pipeline(p, cfg).executar()
    p = Projeto.abrir(p.pasta)
    assert p.ler_json("ia/analise_final.json") != original
    p.restaurar_versao(1)
    p = Projeto.abrir(p.pasta)
    assert p.versao_atual == 1 and p.ler_json("ia/analise_final.json") == original
    assert (p.pasta / p.dados["documento"]).exists() and len(p.versoes) == 2


def test_manual_antigo_ganha_versao_original_ao_refazer(manual_pronto):
    p, cfg, ia = manual_pronto
    shutil.rmtree(p.pasta / "versoes")
    p.dados.pop("versoes"); p.dados.pop("versao_atual"); p.salvar()   # como um manual anterior ao recurso
    p.preparar_refazer("ajuste", "Encurte.")
    Pipeline(p, cfg).executar()
    assert [v["modo"] for v in Projeto.abrir(p.pasta).versoes] == ["original", "ajuste"]


# ---------------------------------------------------------------- várias fontes
@precisa_ffmpeg
def test_varias_fontes_video_documento_chamado(tmp_path, video_sintetico, docx_servico, arquivo_chamado, monkeypatch):
    ia = IAFalsa()
    monkeypatch.setattr(pipeline, "criar_provedor", lambda cfg: ia)
    monkeypatch.setattr(pipeline.multiplas.transcricao, "transcrever",
                        lambda *a, **k: [{"inicio": 0.0, "fim": 5.0, "texto": "explicação no vídeo"}])
    cfg = Config(pasta_projetos=str(tmp_path / "proj"), caminho_ffmpeg=FFMPEG)
    fontes = [{"tipo": "video", "origem": str(video_sintetico)},
              {"tipo": "documento", "origem": str(docx_servico)},
              {"tipo": "chamado", "origem": str(arquivo_chamado)}]
    p = Projeto.criar_multiplo(cfg.pasta_projetos, "Três fontes", fontes, "")
    assert p.tipo == "multiplo" and [f["id"] for f in p.fontes] == ["f1", "f2", "f3"]
    assert p.proxima_etapa() == "transcrito" and p.rotulo("importado") == "Fontes importadas (3)"
    with pytest.raises(Interrompido):           # modo fiel: perguntas só de contradição (a IA de teste devolve 6)
        Pipeline(p, cfg).executar()
    p = Projeto.abrir(p.pasta)
    telas = [t["arquivo"] for t in p.ler_json("video.json")["telas"]]
    assert any(t.startswith("f1_tela_") for t in telas)
    assert {"f2_imagem_01.png", "f2_imagem_02.png", "f3_imagem_01.png"} <= set(telas)
    assert all((p.pasta / "telas_grade" / t).exists() for t in telas)
    pr = ia.chamadas[0]
    assert "VÁRIAS FONTES — REGRA DE PRIORIDADE" in pr and "MODO: FIEL ÀS FONTES" in pr
    assert "## Fonte 1 – Vídeo" in pr and "[COMPLEMENTA]" in pr and "explicação no vídeo" in pr
    assert "## Fonte 2 – Documento (servico.docx)  [DEFINE A FUNCIONALIDADE]" in pr
    assert "telas_grade/f2_imagem_01.png" in pr and "telas_grade/f3_imagem_01.png" in pr
    assert "Use o Caminho LITERALMENTE" in pr and "Quando algo importante" not in pr
    Pipeline(p, cfg).salvar_respostas({}, finalizar=True)
    Pipeline(p, cfg).executar()
    p = Projeto.abrir(p.pasta)
    assert p.proxima_etapa() is None and [v["modo"] for v in p.versoes] == ["original"]
    div = (p.pasta / "saida" / "divulgacao.txt").read_text(encoding="utf-8")
    assert "Caminho: Financeiro > Contas a Pagar > Movimentos > Títulos" in div      # o chamado vem antes do documento
    assert (p.pasta / p.dados["documento"]).exists()


@precisa_ffmpeg
def test_varias_fontes_com_link_retoma_download(tmp_path, servidor_video, docx_servico, monkeypatch):
    ia = IAFalsa()
    monkeypatch.setattr(pipeline, "criar_provedor", lambda cfg: ia)
    monkeypatch.setattr(pipeline.multiplas.transcricao, "transcrever",
                        lambda *a, **k: [{"inicio": 0.0, "fim": 5.0, "texto": "fala"}])
    cfg = Config(pasta_projetos=str(tmp_path / "proj"), caminho_ffmpeg=FFMPEG)
    p = Projeto.criar_multiplo(cfg.pasta_projetos, "Link + doc",
                               [{"tipo": "link", "origem": f"{servidor_video}/demo.mp4"},
                                {"tipo": "documento", "origem": str(docx_servico)}], "", sugestoes=True)
    assert p.proxima_etapa() == "importado"                # o link ainda precisa ser baixado
    with pytest.raises(Interrompido):
        Pipeline(p, cfg).executar()
    p = Projeto.abrir(p.pasta)
    assert (p.pasta / p.fontes[0]["arquivo"]).exists() and "SUGESTÕES DA IA ATIVADAS" in ia.chamadas[0]
    assert all(f["feito"] == ["importado", "lido", "imagens"] for f in p.fontes)


def test_varias_fontes_pede_ao_menos_duas(tmp_path, docx_servico):
    with pytest.raises(ValueError):
        Projeto.criar_multiplo(str(tmp_path), "x", [{"tipo": "documento", "origem": str(docx_servico)}])


# ---------------------------------------------------------------- estabilidade da interface
def test_progresso_atualiza_a_tela_so_na_thread_principal(tmp_path, video_sintetico, monkeypatch):
    """Regressão: uma lambda ligada ao sinal de progresso redesenhava a tela a partir da thread de
    processamento, o que fecha o programa de forma aleatória no Windows."""
    import os
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))
    from PySide6.QtCore import QThread
    from PySide6.QtWidgets import QApplication
    from gerador import gui

    class PipelineFalso:
        def __init__(self, projeto, cfg, aviso):
            self.aviso = aviso
        def executar(self):
            for i in range(20):
                self.aviso("Transcrevendo o áudio…", i / 20)
        def cancelar(self):
            pass

    monkeypatch.setattr(gui, "Pipeline", PipelineFalso)
    app = QApplication.instance() or QApplication([])
    Config(pasta_projetos=str(tmp_path / "proj")).salvar()
    w = gui.Janela()
    principal = QThread.currentThread()
    threads = []
    original = w.p_proj.mostrar
    monkeypatch.setattr(w.p_proj, "mostrar", lambda *a, **k: (threads.append(QThread.currentThread()), original(*a, **k)))
    w.projeto = Projeto.criar(str(tmp_path / "proj"), "Teste", str(video_sintetico))
    w._executar()
    import time
    limite = time.time() + 10
    while w._rodando() and time.time() < limite:
        app.processEvents(); time.sleep(0.01)
    assert not w._rodando() and threads
    assert all(t is principal for t in threads)
    w.close()


def test_prompts_focam_no_procedimento_para_o_usuario_final():
    from gerador.ia import prompts
    v = prompts.analise_inicial("Romaneio", "", "[0:01] o cliente pede…", [])
    assert "FOCO DO MANUAL" in v and "PROCEDIMENTO" in v and "USUÁRIO FINAL" in v
    assert "o cliente solicitou" in v and "imperativo" in v          # o que evitar e como escrever
    for pr in (prompts.analise_chamado("x", "", "1", "texto", []),
               prompts.analise_documento("x", "", "a.docx", "texto", []),
               prompts.analise_multipla("x", "", [{"rotulo": "Fonte 1", "texto": "t", "define": False}], [])):
        assert "FOCO DO MANUAL" in pr
    assert "MOSTRA O PROCEDIMENTO" in prompts.analise_multipla(
        "x", "", [{"rotulo": "F", "texto": "t", "define": True}], [])



# ---------------------------------------------------------------- conferência das marcações
def test_marcacoes_imagem_ampliada_e_aplicacao(tmp_path):
    from PIL import Image
    from gerador import marcacao
    from gerador.ia import prompts
    pasta = tmp_path / "proj"
    shutil.copytree(FIX / "telas", pasta / "telas")
    an = json.loads((FIX / "ia" / "analise_final.json").read_text(encoding="utf-8"))
    figs = marcacao.preparar(an, pasta)
    assert [f["id"] for f in figs] == ["P01F1", "P02F1", "P03F1", "P04F1"]
    for f in figs:
        with Image.open(pasta / f["zoom"]) as im:
            assert max(im.size) <= marcacao.LADO_ZOOM + 46
    # recorte pequeno (960x200) é ampliado
    with Image.open(pasta / "zoom" / "P02F1.png") as im:
        assert im.width > 960 * 1.4
    pr = prompts.conferir_marcacoes(figs)
    assert "zoom/P04F1.png" in pr and "Informe o Valor Frete." in pr and "PIXELS DA TELA ORIGINAL" in pr
    antes = json.loads(json.dumps(an))
    resp = {"figuras": [
        {"id": "P04F1", "recorte": [482, 228, 1444, 880], "destaques": [[860, 750, 1070, 800], [1210, 820, 1325, 860]]},
        {"id": "P01F1", "recorte": [370, 170, 1550, 860], "destaques": [[-5, -5, 2, 2], "lixo"]},   # inválido: mantém
        {"id": "P03F1", "recorte": [500, 300, 510, 310], "destaques": [[1127, 724, 1229, 758]]},    # recorte minúsculo: mantém
        {"id": "X99", "recorte": None, "destaques": []},
    ]}
    n = marcacao.aplicar(an, figs, resp)
    p4 = an["passos"][3]["figuras"][0]
    assert p4["destaques"] == [[860, 750, 1070, 800], [1210, 820, 1325, 860]]
    assert an["passos"][0]["figuras"][0]["destaques"] == antes["passos"][0]["figuras"][0]["destaques"]
    assert an["passos"][2]["figuras"][0]["recorte"] == antes["passos"][2]["figuras"][0]["recorte"]
    assert n == 2


def test_recorte_sempre_contem_os_destaques(tmp_path):
    from gerador import marcacao
    pasta = tmp_path / "proj"
    shutil.copytree(FIX / "telas", pasta / "telas")
    an = json.loads((FIX / "ia" / "analise_final.json").read_text(encoding="utf-8"))
    figs = marcacao.preparar(an, pasta)
    marcacao.aplicar(an, figs, {"figuras": [{"id": "P04F1", "recorte": [600, 300, 1000, 700],
                                             "destaques": [[1210, 820, 1325, 860]]}]})
    assert an["passos"][3]["figuras"][0]["recorte"] == [600, 300, 1325, 860]


def test_marcacoes_mostram_telas_vizinhas_e_aceitam_troca(tmp_path):
    from gerador import marcacao
    from gerador.ia import prompts
    pasta = tmp_path / "proj"
    shutil.copytree(FIX / "telas", pasta / "telas")
    (pasta / "telas" / "imagem_01.png").write_bytes((FIX / "telas" / "tela_00120.png").read_bytes())
    assert marcacao.vizinhas(pasta / "telas", "tela_00235.png") == ["tela_00120.png", "tela_00175.png",
                                                                      "tela_00360.png"]
    assert marcacao.vizinhas(pasta / "telas", "imagem_01.png") == []      # imagem de chamado: sem vizinhas
    an = json.loads((FIX / "ia" / "analise_final.json").read_text(encoding="utf-8"))
    figs = marcacao.preparar(an, pasta)
    f3 = next(f for f in figs if f["id"] == "P03F1")
    assert f3["tela"] == "tela_00235.png" and (pasta / f3["folha_vizinhas"]).exists()
    pr = prompts.conferir_marcacoes(figs)
    assert "zoom/P03F1_vizinhas.png" in pr and "tela_00360.png" in pr and "ERRO MAIS COMUM" in pr
    resp = {"figuras": [
        {"id": "P03F1", "tela": "telas_grade/tela_00360.png", "recorte": [459, 208, 1461, 896],
         "destaques": [[1214, 825, 1321, 858]]},
        {"id": "P04F1", "tela": "tela_99999.png", "recorte": [482, 228, 1444, 880],      # fora das vizinhas
         "destaques": [[858, 744, 1073, 815]]},
    ]}
    marcacao.aplicar(an, figs, resp)
    assert an["passos"][2]["figuras"][0]["tela"] == "tela_00360.png"
    assert an["passos"][3]["figuras"][0]["tela"] == "tela_00360.png"
    pend = marcacao.pendencias(an, pasta, figs)
    assert "P03F1" in pend and "trocada" in pend["P03F1"][0]
    assert "P04F1" not in pend
    # segunda conferência: só as figuras pendentes, com o motivo no prompt
    figs2 = marcacao.preparar(an, pasta, set(pend))
    assert [f["id"] for f in figs2] == ["P03F1"]
    pr2 = prompts.conferir_marcacoes(figs2, pend)
    assert "SEGUNDA CONFERÊNCIA" in pr2 and "trocada" in pr2


def test_caixa_em_area_lisa_e_apontada(tmp_path):
    from PIL import Image, ImageDraw
    from gerador import marcacao
    im = Image.new("RGB", (800, 600), (240, 240, 240))
    d = ImageDraw.Draw(im)
    d.rectangle((100, 100, 300, 130), fill="white", outline=(120, 120, 120))       # campo vazio
    d.rectangle((400, 100, 520, 140), fill=(225, 225, 225), outline=(90, 90, 90))  # botão com texto
    d.text((430, 112), "Seleciona", fill="black")
    d.line((650, 0, 650, 600), fill=(90, 90, 90))                                   # grade de lista vazia
    tela = tmp_path / "t.png"
    im.save(tela)
    caixas = [[100, 100, 300, 130], [400, 100, 520, 140], [100, 300, 300, 360], [600, 300, 700, 360]]
    assert marcacao.caixas_vazias(tela, caixas) == [3, 4]


def test_pipeline_confere_marcacoes_antes_do_word(tmp_path, arquivo_chamado, monkeypatch):
    class IA(IAFalsa):
        def gerar_json(self, prompt, esquema_, pasta_trabalho, log):
            self.chamadas.append(prompt)
            if "figuras" in esquema_["properties"] and len(esquema_["properties"]) == 1:
                return {"figuras": [{"id": "P01F1", "recorte": [0, 0, 800, 450],
                                     "destaques": [[100, 120, 300, 160]]}]}
            an = json.loads((FIX / "ia" / "analise_final.json").read_text(encoding="utf-8"))
            for p in an["passos"]:                       # as imagens do chamado viram as telas das figuras
                for f in p["figuras"]:
                    f["tela"] = "imagem_01.png"
            return an
    ia = IA()
    monkeypatch.setattr(pipeline, "criar_provedor", lambda cfg: ia)
    cfg = Config(pasta_projetos=str(tmp_path / "proj"))
    p = Projeto.criar_de_chamado(cfg.pasta_projetos, "Chamado 99999", str(arquivo_chamado), "")
    Pipeline(p, cfg).executar()
    p = Projeto.abrir(p.pasta)
    assert p.proxima_etapa() is None and p.concluida("marcado")
    assert "imagem ampliada" in ia.chamadas[-1].lower() and (p.pasta / "zoom" / "P01F1.png").exists()
    an = p.ler_json("ia/analise_final.json")
    assert an["passos"][0]["figuras"][0]["destaques"] == [[100, 120, 300, 160]]
    assert p.ler_json("ia/analise_antes_das_marcacoes.json") is not None
    # "Gerar o Word novamente" não chama a IA de novo
    n = len(ia.chamadas)
    p.reabrir_a_partir("documento")
    Pipeline(p, cfg).executar()
    assert len(ia.chamadas) == n


def test_manual_antigo_sem_etapa_de_marcacoes_continua_concluido(manual_pronto):
    p, cfg, ia = manual_pronto
    p.dados["concluidas"].remove("marcado"); p.salvar()
    assert Projeto.abrir(p.pasta).proxima_etapa() is None
