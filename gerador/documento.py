"""Gera o manual de uso em Word (.docx) com a identidade visual da TID Software."""
from datetime import date
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from PIL import Image, ImageDraw

from . import marca

_RGB = lambda h: RGBColor.from_string(h)


# ---------------------------------------------------------------- figuras
def localizar_tela(pasta_telas: Path, nome: str | None) -> Path | None:
    """Acha a imagem citada pela IA mesmo que ela venha com caminho ("telas_grade/tela_00120.png"),
    rótulo ("Imagem: …"), outra caixa de letras ou sem extensão."""
    if not nome:
        return None
    base = str(nome).replace("\\", "/").split("/")[-1].strip().strip('"\'')
    base = base.split(":")[-1].strip()
    candidatos = [base, base + ".png"] if not base.lower().endswith(".png") else [base]
    for c in candidatos:
        if (pasta_telas / c).exists():
            return pasta_telas / c
    existentes = {p.name.lower(): p for p in pasta_telas.glob("*.png")} if pasta_telas.exists() else {}
    for c in candidatos:
        if c.lower() in existentes:
            return existentes[c.lower()]
    return None


def montar_figura(tela: Path, figura: dict, destino: Path) -> Path:
    """Recorta a tela e contorna as regiões de destaque em vermelho TID."""
    im = Image.open(tela).convert("RGB")
    w, h = im.size
    cor = tuple(int(marca.VERMELHO[i:i + 2], 16) for i in (0, 2, 4))

    def limitar(r):
        x1, y1, x2, y2 = r
        x1, x2 = sorted((max(0, min(w, x1)), max(0, min(w, x2))))
        y1, y2 = sorted((max(0, min(h, y1)), max(0, min(h, y2))))
        return x1, y1, x2, y2

    d = ImageDraw.Draw(im)
    esp = max(3, w // 400)
    for r in figura.get("destaques") or []:
        x1, y1, x2, y2 = limitar(r)
        if x2 - x1 > 4 and y2 - y1 > 4:
            d.rectangle((x1 - esp, y1 - esp, x2 + esp, y2 + esp), outline=cor, width=esp)
    rec = figura.get("recorte")
    if rec:
        x1, y1, x2, y2 = limitar(rec)
        if x2 - x1 > 50 and y2 - y1 > 50:
            m = 8
            im = im.crop((max(0, x1 - m), max(0, y1 - m), min(w, x2 + m), min(h, y2 + m)))
    ImageDraw.Draw(im).rectangle((0, 0, im.width - 1, im.height - 1),
                                 outline=tuple(int(marca.CINZA[i:i + 2], 16) for i in (0, 2, 4)), width=2)
    im.save(destino)
    return destino


# ---------------------------------------------------------------- utilitários docx
def _sombra(cell, cor: str):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), cor)
    tcPr.append(shd)


def _bordas(tabela, cor: str = marca.CINZA, esquerda_cor: str | None = None, esquerda_esp: int = 0):
    tblPr = tabela._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for lado in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{lado}")
        if lado == "left" and esquerda_cor:
            e.set(qn("w:val"), "single"); e.set(qn("w:sz"), str(esquerda_esp)); e.set(qn("w:color"), esquerda_cor)
        else:
            e.set(qn("w:val"), "single"); e.set(qn("w:sz"), "4"); e.set(qn("w:color"), cor)
        e.set(qn("w:space"), "0")
        b.append(e)
    tblPr.append(b)


def _campo(paragrafo, instrucao: str):
    r = paragrafo.add_run()
    for tipo, texto in (("begin", None), (None, instrucao), ("end", None)):
        if tipo:
            fc = OxmlElement("w:fldChar"); fc.set(qn("w:fldCharType"), tipo); r._r.append(fc)
        else:
            it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = texto; r._r.append(it)
    return r


def _simples(paragrafo):
    """Espaçamento simples e alinhado à esquerda (tabelas, cabeçalho, figuras)."""
    paragrafo.paragraph_format.line_spacing = 1.0
    if paragrafo.alignment is None:
        paragrafo.alignment = WD_ALIGN_PARAGRAPH.LEFT


class _Doc:
    def __init__(self):
        self.d = Document()
        st = self.d.styles["Normal"]
        st.font.name = marca.FONTE
        st.element.rPr.rFonts.set(qn("w:eastAsia"), marca.FONTE)
        st.font.size = Pt(10)
        st.font.color.rgb = _RGB(marca.TEXTO)
        st.paragraph_format.space_after = Pt(4)
        st.paragraph_format.line_spacing = 1.5                 # espaçamento 1,5
        st.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        for nivel, tam in ((1, 14), (2, 11.5)):
            h = self.d.styles[f"Heading {nivel}"]
            h.font.name = marca.FONTE
            h.element.rPr.rFonts.set(qn("w:ascii"), marca.FONTE)
            h.element.rPr.rFonts.set(qn("w:hAnsi"), marca.FONTE)
            for tema in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
                h.element.rPr.rFonts.attrib.pop(qn(tema), None)   # a fonte do tema (Calibri Light) venceria a Arial
            h.font.size = Pt(tam)
            h.font.bold = True
            h.font.color.rgb = _RGB(marca.VERMELHO)
            h.paragraph_format.space_before = Pt(14 if nivel == 1 else 8)
            h.paragraph_format.space_after = Pt(6)
            h.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
            h.paragraph_format.line_spacing = 1.15
        s = self.d.sections[0]
        s.left_margin = s.right_margin = Cm(1.27)            # margens estreitas
        s.top_margin = s.bottom_margin = Cm(1.27)
        s.header_distance = s.footer_distance = Cm(0.6)
        self.largura = 18.4

    def cabecalho_rodape(self, titulo: str):
        s = self.d.sections[0]
        cab = s.header
        t = cab.add_table(rows=1, cols=2, width=Cm(self.largura))
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        c1, c2 = t.rows[0].cells
        c1.width, c2.width = Cm(6), Cm(self.largura - 6)
        logo = marca.logo()
        if logo.exists():
            c1.paragraphs[0].add_run().add_picture(str(logo), width=Cm(4.2))
        p = c2.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        r = p.add_run("MANUAL DE USO\n")
        r.bold = True; r.font.size = Pt(8); r.font.color.rgb = _RGB(marca.CINZA)
        curto = titulo if len(titulo) <= 70 else titulo[:68].rsplit(" ", 1)[0] + "…"   # uma linha só
        r = p.add_run(curto)
        r.font.size = Pt(8); r.font.color.rgb = _RGB(marca.VERMELHO)
        # linha vermelha sob o cabeçalho
        linha = cab.add_paragraph()
        pPr = linha._p.get_or_add_pPr()
        bdr = OxmlElement("w:pBdr"); bt = OxmlElement("w:bottom")
        for k, v in (("val", "single"), ("sz", "12"), ("space", "1"), ("color", marca.VERMELHO)):
            bt.set(qn(f"w:{k}"), v)
        bdr.append(bt); pPr.append(bdr)
        if cab.paragraphs and not cab.paragraphs[0].text and len(cab.paragraphs) > 1:
            cab.paragraphs[0]._p.getparent().remove(cab.paragraphs[0]._p)
        for par in cab.paragraphs + c1.paragraphs + c2.paragraphs:
            _simples(par)

        rod = s.footer.paragraphs[0]
        _simples(rod)
        rod.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = rod.add_run("TID Software — Sistemas Específicos   |   Página ")
        r.font.size = Pt(8); r.font.color.rgb = _RGB(marca.CINZA)
        for instr, sep in (("PAGE", " de "), ("NUMPAGES", "")):
            f = _campo(rod, instr); f.font.size = Pt(8); f.font.color.rgb = _RGB(marca.CINZA)
            if sep:
                r = rod.add_run(sep); r.font.size = Pt(8); r.font.color.rgb = _RGB(marca.CINZA)

    def tabela(self, cab: list[str], linhas: list[list[str]], larguras: list[float]):
        t = self.d.add_table(rows=1, cols=len(cab))
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        _bordas(t)
        for i, c in enumerate(cab):
            cell = t.rows[0].cells[i]
            _sombra(cell, marca.VERMELHO)
            _simples(cell.paragraphs[0])
            r = cell.paragraphs[0].add_run(c)
            r.bold = True; r.font.size = Pt(9); r.font.color.rgb = _RGB(marca.BRANCO)
        for n, ln in enumerate(linhas):
            cells = t.add_row().cells
            for i, v in enumerate(ln):
                if n % 2 == 1:
                    _sombra(cells[i], marca.CINZA_FUNDO)
                partes = str(v).split("\n")
                for k, parte in enumerate(partes):
                    p = cells[i].paragraphs[0] if k == 0 else cells[i].add_paragraph()
                    _simples(p)
                    p.paragraph_format.space_after = Pt(1)
                    r = p.add_run(parte); r.font.size = Pt(9)
        for k, row in enumerate(t.rows):
            trPr = row._tr.get_or_add_trPr()
            trPr.append(OxmlElement("w:cantSplit"))
            if k == 0:
                trPr.append(OxmlElement("w:tblHeader"))          # repete o cabeçalho se a tabela quebrar
            if k < len(t.rows) - 1 and (k == 0 or len(t.rows) <= 4):
                for c in row.cells:                              # cabeçalho (e tabelas curtas) não ficam sozinhos
                    for par in c.paragraphs:
                        par.paragraph_format.keep_with_next = True
        fator = self.largura / sum(larguras)
        larguras = [w * fator for w in larguras]
        for i, w in enumerate(larguras):
            t.columns[i].width = Cm(w)
            for row in t.rows:
                row.cells[i].width = Cm(w)
        esp = self.d.add_paragraph(); _simples(esp); esp.paragraph_format.space_after = Pt(4)
        return t

    def caixa(self, blocos: list[list[tuple[str, dict]]], mono=False, barra: str = marca.VERMELHO,
              fundo: str = marca.CINZA_FUNDO):
        """Caixa com faixa colorida à esquerda (vermelho TID por padrão). Cada bloco é um parágrafo de runs."""
        t = self.d.add_table(rows=1, cols=1)
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        _bordas(t, cor=marca.CINZA_CLARO, esquerda_cor=barra, esquerda_esp=24)
        c = t.rows[0].cells[0]
        c.width = Cm(self.largura)
        _sombra(c, fundo)
        for i, bloco in enumerate(blocos):
            p = c.paragraphs[0] if i == 0 else c.add_paragraph()
            _simples(p)
            p.paragraph_format.space_after = Pt(6 if mono else 2)
            for texto, fmt in bloco:
                r = p.add_run(texto)
                r.font.size = Pt(9.5)
                if mono:
                    r.font.name = "Consolas"
                if fmt.get("negrito"):
                    r.bold = True
                if fmt.get("cor"):
                    r.font.color.rgb = _RGB(fmt["cor"])
        self.d.add_paragraph().paragraph_format.space_after = Pt(0)

    CM_POR_PX = 0.0125          # escala única: os elementos da tela ficam do mesmo tamanho em todas as figuras
    ALTURA_MAX = 10.5           # cm: figura e passo cabem juntos na página, sem deixar buracos

    def figura(self, arq: Path, legenda: str):
        with Image.open(arq) as im:
            w, h = im.size
        largura = w * self.CM_POR_PX
        largura = max(largura, min(8.0, w * self.CM_POR_PX * 2))   # recortes pequenos: até 2x, mínimo ~8 cm
        largura = min(largura, self.largura - 1)
        if h / w * largura > self.ALTURA_MAX:
            largura = self.ALTURA_MAX * w / h
        self.d.add_picture(str(arq), width=Cm(largura))
        p = self.d.paragraphs[-1]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        _simples(p)                                   # 1,5 aumentaria o espaço em volta da imagem
        p.paragraph_format.keep_with_next = True
        p.paragraph_format.space_before = Pt(4)
        lp = self.d.add_paragraph()
        lp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        _simples(lp)
        lp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        lp.paragraph_format.space_after = Pt(8)
        r = lp.add_run(legenda)
        r.italic = True; r.font.size = Pt(8.5); r.font.color.rgb = _RGB(marca.CINZA)


    def cabecalho_passo(self, n: int, titulo: str):
        """Faixa do passo: número em vermelho TID e título, sempre no mesmo formato.

        É um parágrafo sombreado (e não uma tabela) para "manter com o próximo" funcionar no Word e no
        LibreOffice: a faixa nunca fica sozinha no pé da página."""
        p = self.d.add_paragraph(style="Heading 2")           # aparece no painel de navegação do Word
        _simples(p)
        pf = p.paragraph_format
        pf.space_before = Pt(10); pf.space_after = Pt(6); pf.keep_with_next = True
        pPr = p._p.get_or_add_pPr()
        shd = OxmlElement("w:shd"); shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), marca.CINZA_FUNDO); pPr.append(shd)
        bdr = OxmlElement("w:pBdr"); esq = OxmlElement("w:left")
        for k, v in (("val", "single"), ("sz", "36"), ("space", "4"), ("color", marca.VERMELHO)):
            esq.set(qn(f"w:{k}"), v)
        bdr.append(esq); pPr.append(bdr)
        r = p.add_run(f" PASSO {n} ")
        r.bold = True; r.font.size = Pt(9.5); r.font.color.rgb = _RGB(marca.BRANCO)
        rPr = r._r.get_or_add_rPr()
        sh = OxmlElement("w:shd"); sh.set(qn("w:val"), "clear"); sh.set(qn("w:color"), "auto")
        sh.set(qn("w:fill"), marca.VERMELHO); rPr.append(sh)
        r = p.add_run("   " + titulo)
        r.bold = True; r.font.size = Pt(11.5); r.font.color.rgb = _RGB(marca.TEXTO)

    def acoes(self, itens: list[str], manter_com_proximo: bool):
        for i, txt in enumerate(itens, 1):
            p = self.d.add_paragraph()
            _simples(p)
            pf = p.paragraph_format
            pf.left_indent = Cm(0.9); pf.first_line_indent = Cm(-0.6)
            pf.space_after = Pt(3)
            pf.keep_with_next = manter_com_proximo or i < len(itens)
            r = p.add_run(f"{i}.\t"); r.bold = True; r.font.color.rgb = _RGB(marca.VERMELHO)
            pf.tab_stops.add_tab_stop(Cm(0.9))
            p.add_run(txt)


# ---------------------------------------------------------------- documento
AVISOS = {   # tipo: (rótulo, cor da faixa, cor do fundo)
    "importante": ("IMPORTANTE", marca.VERMELHO, marca.VERMELHO_CLARO),
    "atencao": ("ATENÇÃO", marca.AMBAR, marca.AMBAR_CLARO),
    "dica": ("DICA", marca.CINZA_ESCURO, marca.CINZA_FUNDO),
}


def texto_divulgacao(d: dict) -> str:
    """Texto curto para copiar e enviar ao cliente ou publicar na base de conhecimento."""
    partes = [d.get("titulo", ""),
              f"Para que serve: {d.get('para_que_serve', '')}",
              f"Caminho: {d.get('caminho', '')}",
              f"Como usar: {d.get('como_usar', '')}"]
    if (d.get("requisitos") or "").strip():
        partes.append(f"Antes de começar: {d['requisitos']}")
    partes.append("Manual completo em anexo.")
    return "\n\n".join(p for p in partes if p.strip())


def _origem(info_video: dict) -> str:
    tipo = info_video.get("tipo")
    if tipo == "chamado":
        return f"Chamado {info_video.get('numero') or ''} ({info_video.get('nome_arquivo', '')})"
    if tipo == "documento":
        return f"Documento {info_video.get('nome_arquivo', '')}"
    if tipo == "multiplo":
        rot = {"video": "Vídeo", "link": "Link de vídeo", "chamado": "Chamado", "documento": "Documento"}
        return "Várias fontes: " + "; ".join(f"{rot[f['tipo']]} {f['nome']}" for f in info_video.get("fontes", []))
    return f"Vídeo explicativo ({_mmss(info_video.get('duracao', 0))}) — {info_video.get('nome_video', '')}"


def _mmss(t: float) -> str:
    return f"{int(t // 60)}:{int(t % 60):02d}"


def gerar(an: dict, pasta_telas: Path, pasta_figuras: Path, info_video: dict, destino: Path,
          avisos: list | None = None, responsavel: str = "") -> Path:
    pasta_figuras.mkdir(parents=True, exist_ok=True)
    doc = _Doc()
    d = doc.d
    doc.cabecalho_rodape(an["titulo"])

    # ---- capa / identificação
    p = d.add_paragraph()
    r = p.add_run("Manual de Uso" + (f" · {an['modulo']}" if an.get("modulo") else ""))
    r.font.size = Pt(9); r.bold = True; r.font.color.rgb = _RGB(marca.VERMELHO)
    p.paragraph_format.space_after = Pt(0)
    p = d.add_paragraph()
    r = p.add_run(an["titulo"])
    r.font.size = Pt(22); r.bold = True; r.font.color.rgb = _RGB(marca.TEXTO)
    p.paragraph_format.line_spacing = 1.1
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    if an.get("introducao"):
        p = d.add_paragraph(an["introducao"])
        p.paragraph_format.space_after = Pt(10)
    linhas = [["Módulo", an.get("modulo", "")], ["Rotina", an.get("rotina", "")],
              ["Caminho", an.get("caminho", "")]]
    linhas += [[x["rotulo"], x["valor"]] for x in an.get("referencias") or [] if x.get("valor")]
    if responsavel:
        linhas.append(["Responsável", responsavel])
    linhas.append(["Data", date.today().strftime("%d/%m/%Y")])
    doc.tabela(["Item", "Informação"], [l for l in linhas if l[1]], [4.5, 12.5])

    n = 0

    def secao(titulo: str):
        nonlocal n
        n += 1
        d.add_heading(f"{n}. {titulo}", 1)

    passos = an.get("passos") or []

    # ---- antes de começar
    if an.get("pre_requisitos"):
        secao("Antes de começar")
        d.add_paragraph("Confira se estes itens estão configurados:").paragraph_format.keep_with_next = True
        doc.caixa([[("✓  ", {"negrito": True, "cor": marca.VERMELHO}), (item, {})]
                   for item in an["pre_requisitos"]])

    # ---- sumário dos passos
    if len(passos) > 1:
        secao("Visão geral")
        for i, passo in enumerate(passos, 1):
            p = d.add_paragraph()
            _simples(p)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.left_indent = Cm(0.4)
            r = p.add_run(f"{i}.  "); r.bold = True; r.font.color.rgb = _RGB(marca.VERMELHO)
            p.add_run(passo["titulo"])
        d.add_paragraph()

    # ---- passo a passo
    secao("Passo a passo")
    nfig = 0
    for i, passo in enumerate(passos, 1):
        # Ordem fixa em todos os passos: faixa, contexto, ações numeradas, figura, campos, avisos.
        doc.cabecalho_passo(i, passo["titulo"])
        tem_fig = bool(passo.get("figuras"))
        acoes = [a for a in passo.get("acoes") or [] if str(a).strip()]
        if passo.get("texto"):
            tp = d.add_paragraph(passo["texto"])
            tp.paragraph_format.keep_with_next = True
            tp.paragraph_format.space_after = Pt(4)
        doc.acoes(acoes, tem_fig)
        for fig in passo.get("figuras") or []:
            if not fig:
                continue
            tela = localizar_tela(pasta_telas, fig.get("tela"))
            if tela is None:
                if avisos is not None:
                    avisos.append(f"Figura do passo {i} não encontrada: {fig.get('tela')!r}")
                continue
            nfig += 1
            arq = montar_figura(tela, fig, pasta_figuras / f"figura_{nfig:02d}.png")
            doc.figura(arq, f"Figura {nfig} – {fig.get('legenda', '')}")
        if passo.get("campos"):
            doc.tabela(["Campo", "O que informar"], [[c["campo"], c["descricao"]] for c in passo["campos"]],
                       [5, 12])
        for av in passo.get("avisos") or []:
            rot, barra, fundo = AVISOS.get(av.get("tipo"), AVISOS["atencao"])
            titulo = av.get("titulo") or rot.capitalize()
            doc.caixa([[(f"{rot}  ", {"negrito": True, "cor": barra}), (titulo, {"negrito": True})],
                       [(av.get("texto", ""), {})]], barra=barra, fundo=fundo)
        fim = d.add_paragraph(); _simples(fim); fim.paragraph_format.space_after = Pt(10)   # respiro entre passos

    # ---- resultado
    if an.get("resultado"):
        secao("Resultado esperado")
        d.add_paragraph(an["resultado"])

    # ---- problemas
    if an.get("problemas"):
        secao("Problemas comuns e como resolver")
        doc.tabela(["Problema ou mensagem", "Como resolver"],
                   [[x["problema"], x["solucao"]] for x in an["problemas"]], [8, 9])

    # ---- checklist
    if an.get("checklist"):
        secao("Checklist")
        d.add_paragraph("Antes de concluir, confira:").paragraph_format.keep_with_next = True
        doc.caixa([[("☐  ", {"cor": marca.VERMELHO}), (item, {})] for item in an["checklist"]])

    # ---- pendências (só aparece se o manual foi gerado com perguntas em aberto)
    pend = an.get("perguntas") or []
    if pend:
        secao("Pontos em aberto")
        for q in pend:
            p = d.add_paragraph(style="List Bullet")
            r = p.add_run(f"{q['id']} – "); r.bold = True
            p.add_run(q["pergunta"])

    p = d.add_paragraph()
    p.paragraph_format.space_before = Pt(12)
    r = p.add_run("Dúvidas? Fale com o suporte da TID Software.")
    r.italic = True; r.font.size = Pt(9); r.font.color.rgb = _RGB(marca.CINZA_ESCURO)

    destino.parent.mkdir(parents=True, exist_ok=True)
    d.save(destino)
    return destino
