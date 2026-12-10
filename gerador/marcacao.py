"""Conferência das marcações das figuras.

Na primeira análise a IA marca os destaques olhando a tela inteira, que ela enxerga reduzida: as caixas
podem sair deslocadas. Aqui cada figura ganha uma imagem ampliada da região do recorte, com uma régua
fina em coordenadas da tela original e os destaques atuais desenhados, para a IA conferir e corrigir.
"""
from pathlib import Path

from PIL import Image, ImageDraw

from .documento import localizar_tela
from .video import _fonte

LADO_ZOOM = 1500          # maior lado da imagem ampliada (a IA enxerga até ~1500 px sem reduzir)
MARGEM = 40               # px da tela original em volta do recorte
LARANJA = (255, 140, 0)


def _passo_regua(escala: float) -> int:
    """Espaçamento da régua, em px da tela original, para as linhas ficarem a ~60-120 px na imagem ampliada."""
    for p in (10, 20, 25, 50, 100, 200):
        if p * escala >= 60:
            return p
    return 200


def _tracejado(d: ImageDraw.ImageDraw, caixa, cor, larg=3, traco=12):
    x1, y1, x2, y2 = caixa
    for (a, b, c, e) in ((x1, y1, x2, y1), (x1, y2, x2, y2), (x1, y1, x1, y2), (x2, y1, x2, y2)):
        tam = max(abs(c - a), abs(e - b))
        n = max(1, int(tam // traco))
        for i in range(0, n, 2):
            t0, t1 = i / n, min(1, (i + 1) / n)
            d.line([(a + (c - a) * t0, b + (e - b) * t0), (a + (c - a) * t1, b + (e - b) * t1)], fill=cor, width=larg)


def _limitar(r, w, h):
    x1, y1, x2, y2 = (int(round(v)) for v in r)
    x1, x2 = sorted((max(0, min(w, x1)), max(0, min(w, x2))))
    y1, y2 = sorted((max(0, min(h, y1)), max(0, min(h, y2))))
    return [x1, y1, x2, y2]


def ampliar(tela: Path, figura: dict, destino: Path) -> dict:
    """Gera a imagem ampliada da figura. Devolve a região mostrada e o tamanho da tela original."""
    with Image.open(tela) as im:
        im = im.convert("RGB")
    w, h = im.size
    rec = figura.get("recorte")
    if rec and len(rec) == 4:
        x1, y1, x2, y2 = _limitar(rec, w, h)
        if x2 - x1 < 50 or y2 - y1 < 50:
            x1, y1, x2, y2 = 0, 0, w, h
    else:
        x1, y1, x2, y2 = 0, 0, w, h
    x1, y1 = max(0, x1 - MARGEM), max(0, y1 - MARGEM)
    x2, y2 = min(w, x2 + MARGEM), min(h, y2 + MARGEM)
    escala = min(3.0, LADO_ZOOM / max(x2 - x1, y2 - y1))
    reg = im.crop((x1, y1, x2, y2))
    reg = reg.resize((max(1, int((x2 - x1) * escala)), max(1, int((y2 - y1) * escala))), Image.LANCZOS)

    # régua: margem branca em cima e à esquerda com os números em px da tela original
    borda = 46
    out = Image.new("RGB", (reg.width + borda, reg.height + borda), "white")
    out.paste(reg, (borda, borda))
    d = ImageDraw.Draw(out, "RGBA")
    f = _fonte(13)
    passo = _passo_regua(escala)
    conv_x = lambda x: borda + (x - x1) * escala
    conv_y = lambda y: borda + (y - y1) * escala
    for x in range((x1 // passo + 1) * passo, x2, passo):
        forte = x % (passo * 5) == 0
        d.line([(conv_x(x), borda), (conv_x(x), out.height)], fill=(90, 90, 90, 150 if forte else 80), width=1)
        d.text((conv_x(x) + 2, 4 if forte else 24), str(x), fill=(40, 40, 40), font=f)
    for y in range((y1 // passo + 1) * passo, y2, passo):
        forte = y % (passo * 5) == 0
        d.line([(borda, conv_y(y)), (out.width, conv_y(y))], fill=(90, 90, 90, 150 if forte else 80), width=1)
        d.text((2, conv_y(y) + 2), str(y), fill=(40, 40, 40), font=f)
    for i, r in enumerate(figura.get("destaques") or [], 1):
        if len(r) != 4:
            continue
        a, b, c, e = _limitar(r, w, h)
        _tracejado(d, (conv_x(a), conv_y(b), conv_x(c), conv_y(e)), LARANJA)
        d.rectangle((conv_x(a), conv_y(b) - 20, conv_x(a) + 18, conv_y(b)), fill=LARANJA)
        d.text((conv_x(a) + 5, conv_y(b) - 18), str(i), fill="white", font=f)
    destino.parent.mkdir(parents=True, exist_ok=True)
    out.save(destino)
    return {"regiao": [x1, y1, x2, y2], "largura": w, "altura": h}


def preparar(an: dict, pasta: Path) -> list[dict]:
    """Gera as imagens ampliadas (pasta/zoom) e a lista de figuras para o prompt."""
    figs = []
    for i, passo in enumerate(an.get("passos") or [], 1):
        for k, fig in enumerate(passo.get("figuras") or [], 1):
            tela = localizar_tela(pasta / "telas", fig.get("tela")) if fig else None
            if tela is None:
                continue
            fid = f"P{i:02d}F{k}"
            info = ampliar(tela, fig, pasta / "zoom" / f"{fid}.png")
            figs.append({"id": fid, "passo": i, "titulo": passo.get("titulo", ""), "acoes": passo.get("acoes") or [],
                         "legenda": fig.get("legenda", ""), "recorte": fig.get("recorte"),
                         "destaques": fig.get("destaques") or [], "zoom": f"zoom/{fid}.png",
                         "largura": info["largura"], "altura": info["altura"]})
    return figs


def aplicar(an: dict, figs: list[dict], resposta: dict) -> int:
    """Aplica as marcações conferidas. Valores inválidos mantêm o que já havia. Devolve quantas mudaram."""
    por_id = {f["id"]: f for f in figs}
    mudou = 0
    for r in (resposta or {}).get("figuras") or []:
        f = por_id.get(str(r.get("id", "")).strip())
        if not f:
            continue
        fig = an["passos"][f["passo"] - 1]["figuras"][int(f["id"].split("F")[1]) - 1]
        w, h = f["largura"], f["altura"]
        novos = []
        for d in r.get("destaques") or []:
            if isinstance(d, list) and len(d) == 4 and all(isinstance(v, (int, float)) for v in d):
                c = _limitar(d, w, h)
                if c[2] - c[0] >= 6 and c[3] - c[1] >= 6:
                    novos.append(c)
        if not novos:                 # nada aproveitável: fica o que a primeira análise marcou
            novos = [list(d) for d in fig.get("destaques") or []]
        rec = r.get("recorte")
        if isinstance(rec, list) and len(rec) == 4 and all(isinstance(v, (int, float)) for v in rec):
            rec = _limitar(rec, w, h)
            if rec[2] - rec[0] < 80 or rec[3] - rec[1] < 60:
                rec = fig.get("recorte")
            elif novos:   # o recorte precisa conter os destaques
                rec = [min(rec[0], *(n[0] for n in novos)), min(rec[1], *(n[1] for n in novos)),
                       max(rec[2], *(n[2] for n in novos)), max(rec[3], *(n[3] for n in novos))]
        elif rec is not None:
            rec = fig.get("recorte")
        if novos != (fig.get("destaques") or []) or rec != fig.get("recorte"):
            mudou += 1
        fig["destaques"] = novos
        fig["recorte"] = rec
    return mudou
