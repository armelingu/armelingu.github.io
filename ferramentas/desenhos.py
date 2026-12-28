#!/usr/bin/env python3
"""Gera os fluxogramas com traço à mão e os grava nas páginas.

Uso, na raiz do projeto:  python3 ferramentas/desenhos.py

Cada desenho tem uma versão larga (computador) e uma curta (celular). O SVG entra
na página entre <!-- desenho:nome --> e <!-- /desenho:nome -->, então basta mudar
os dados abaixo e rodar de novo.
"""
import hashlib
import html
import math
import pathlib
import random
import re

RAIZ = pathlib.Path(__file__).resolve().parent.parent
TINTA = '#14171F'
CORES = {
    'sistema': '#2F5FFF', 'passo': '#FF5A36', 'dado': '#F59A23',
    'alerta': '#FFC400', 'ok': '#0E7C5C', 'neutro': '#8A8F9B',
}


class Desenho:
    def __init__(self, largura, altura, semente, fonte):
        self.w, self.h, self.fonte = largura, altura, fonte
        self.r = random.Random(semente)
        self.fundo, self.frente, self.nos = [], [], {}

    # traço
    def j(self, n):
        return self.r.uniform(-n, n)

    def risco(self, a, b, solto=1.0):
        (x1, y1), (x2, y2) = a, b
        d = math.hypot(x2 - x1, y2 - y1) or 1
        f = min(2.4, 0.7 + d * 0.012) * solto
        partes = []
        for _ in range(2):
            t1, t2 = self.r.uniform(.25, .4), self.r.uniform(.6, .75)
            partes.append(
                f'M{x1 + self.j(1):.1f} {y1 + self.j(1):.1f}'
                f'C{x1 + (x2 - x1) * t1 + self.j(f):.1f} {y1 + (y2 - y1) * t1 + self.j(f):.1f} '
                f'{x1 + (x2 - x1) * t2 + self.j(f):.1f} {y1 + (y2 - y1) * t2 + self.j(f):.1f} '
                f'{x2 + self.j(1.4):.1f} {y2 + self.j(1.4):.1f}')
        return ''.join(partes)

    def contorno(self, pontos):
        return ''.join(self.risco(p, pontos[(i + 1) % len(pontos)]) for i, p in enumerate(pontos))

    def hachura(self, pontos, passo=7.5):
        ang = math.radians(-48)
        ux, uy, nx, ny = math.cos(ang), math.sin(ang), -math.sin(ang), math.cos(ang)
        ds = [x * nx + y * ny for x, y in pontos]
        d, fim, saida = min(ds) + passo * .7, max(ds), []
        while d < fim:
            cortes = []
            for i, (x1, y1) in enumerate(pontos):
                x2, y2 = pontos[(i + 1) % len(pontos)]
                a, b = x1 * nx + y1 * ny - d, x2 * nx + y2 * ny - d
                if (a < 0) != (b < 0):
                    t = a / (a - b)
                    x, y = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
                    cortes.append((x * ux + y * uy, x, y))
            cortes.sort()
            for p, q in zip(cortes[::2], cortes[1::2]):
                if q[0] - p[0] > 5:
                    saida.append(f'M{p[1] + self.j(1.2):.1f} {p[2] + self.j(1.2):.1f}'
                                 f'Q{(p[1] + q[1]) / 2 + self.j(1.6):.1f} {(p[2] + q[2]) / 2 + self.j(1.6):.1f} '
                                 f'{q[1] + self.j(1.2):.1f} {q[2] + self.j(1.2):.1f}')
            d += passo + self.j(1)
        return ''.join(saida)

    @staticmethod
    def elipse(cx, cy, rx, ry, ini=0, fim=360, n=28):
        return [(cx + rx * math.cos(math.radians(ini + (fim - ini) * i / n)),
                 cy + ry * math.sin(math.radians(ini + (fim - ini) * i / n))) for i in range(n + 1)]

    def curva(self, pontos, f=.5):
        saida = ''
        for _ in range(2):
            p = [(x + self.j(f), y + self.j(f)) for x, y in pontos]
            saida += f'M{p[0][0]:.1f} {p[0][1]:.1f}'
            for a, b in zip(p[1:], p[2:] + [p[-1]]):
                saida += f'Q{a[0]:.1f} {a[1]:.1f} {(a[0] + b[0]) / 2:.1f} {(a[1] + b[1]) / 2:.1f}'
        return saida

    def tinta(self, d, cor=TINTA, grossura=1.6, destino=None):
        (self.frente if destino is None else destino).append(
            f'<path class="ink" pathLength="1" d="{d}" fill="none" stroke="{cor}" stroke-width="{grossura}" stroke-linecap="round"/>')

    def texto(self, x, y, texto, tam=None, cor=TINTA, peso=500, ancora='middle', giro=0):
        tam = tam or self.fonte
        linhas = texto.split('\n')
        y0 = y - (len(linhas) - 1) * tam * .59 + tam * .34
        g = f' transform="rotate({giro} {x:.0f} {y:.0f})"' if giro else ''
        spans = ''.join(f'<tspan x="{x:.1f}" y="{y0 + i * tam * 1.18:.1f}">{html.escape(l)}</tspan>' for i, l in enumerate(linhas))
        self.frente.append(f'<text font-size="{tam}" font-weight="{peso}" fill="{cor}" text-anchor="{ancora}"{g}>{spans}</text>')

    # peças
    def no(self, nome, forma, x, y, w, h, texto, cor='passo', tam=None):
        self.nos[nome] = (x, y, w, h)
        t = tam or self.fonte
        util = w * (.62 if forma == 'decisao' else 1) - 8
        maior = max(len(l) for l in texto.split('\n')) * t * .56
        if maior > util:
            print(f'  aviso: "{texto!r}" pode não caber em {nome} ({maior:.0f} > {util:.0f})')
        x2, y2, cx, cy = x + w, y + h, x + w / 2, y + h / 2
        if forma == 'banco':
            ry = 9
            base = self.elipse(cx, y2 - ry, w / 2, ry, 0, 180)
            topo = self.elipse(cx, y + ry, w / 2, ry, 180, 360)
            corpo = topo + base
            tr = self.curva(self.elipse(cx, y + ry, w / 2, ry)) + self.risco((x, y + ry), (x, y2 - ry)) + self.risco((x2, y + ry), (x2, y2 - ry)) + self.curva(base)
            cy += ry * .7
        elif forma == 'decisao':
            corpo = [(cx, y), (x2, cy), (cx, y2), (x, cy)]
            tr = self.contorno(corpo)
        elif forma == 'oval':
            corpo = self.elipse(cx, cy, w / 2, h / 2)
            tr = self.curva(corpo, 1.1)
        else:
            corpo = [(x, y), (x2, y), (x2, y2), (x, y2)]
            tr = self.contorno(corpo)
        poli = ' '.join(f'{a:.0f},{b:.0f}' for a, b in corpo)
        self.frente.append(f'<polygon points="{poli}" fill="#fff"/>')
        self.frente.append(f'<path class="hatch" d="{self.hachura(corpo)}" fill="none" stroke="{CORES[cor]}" stroke-width="1.1" opacity=".5"/>')
        self.tinta(tr)
        self.texto(cx, cy, texto, tam)

    def quadro(self, nome, x, y, w, h, titulo):
        self.nos[nome] = (x, y, w, h)
        self.frente.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#fff"/>')
        self.tinta(self.contorno([(x, y), (x + w, y), (x + w, y + h), (x, y + h)]))
        self.texto(x + 14, y + 20, titulo, ancora='start', peso=600)

    def lado(self, ref):
        nome, lado = ref.split('.')
        x, y, w, h = self.nos[nome]
        return {'d': (x + w + 3, y + h / 2), 'e': (x - 3, y + h / 2), 'c': (x + w / 2, y - 3), 'b': (x + w / 2, y + h + 3)}[lado]

    def seta(self, a, b, rotulo='', via=None, tracejada=False, cor=TINTA, em=None):
        p = self.lado(a) if isinstance(a, str) else a
        q = self.lado(b) if isinstance(b, str) else b
        pontos = [p] + (via or []) + [q]
        if via:
            c = pontos
            curva = []
            for i in range(25):
                t, pts = i / 24, c
                while len(pts) > 1:
                    pts = [(m[0] + (n[0] - m[0]) * t, m[1] + (n[1] - m[1]) * t) for m, n in zip(pts, pts[1:])]
                curva.append(pts[0])
            d, antes, meio = self.curva(curva, .4), curva[-4], curva[12]
        else:
            d, antes, meio = self.risco(p, q), p, ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        if tracejada:
            d = d[:d.index('M', 1)]
            self.frente.append(f'<path d="{d}" fill="none" stroke="{cor}" stroke-width="1.7" stroke-dasharray="7 6" stroke-linecap="round"/>')
        else:
            self.tinta(d, cor)
        ang = math.atan2(q[1] - antes[1], q[0] - antes[0])
        for s in (-.45, .45):
            self.tinta(self.risco(q, (q[0] - 12 * math.cos(ang + s), q[1] - 12 * math.sin(ang + s)), .5), cor)
        if rotulo:
            x, y = em or (meio[0], meio[1] - 13)
            self.texto(x, y, rotulo, self.fonte - 2, cor if cor != TINTA else TINTA)

    def nota(self, x, y, texto, cor='#B3200E', giro=-3, ancora='middle'):
        self.texto(x, y, texto, self.fonte - 1, cor, 600, ancora, giro)

    def rodear(self, nome, cor='#FF5A36', folga=9):
        x, y, w, h = self.nos[nome]
        volta = self.elipse(x + w / 2, y + h / 2, w / 2 + folga * 1.5, h / 2 + folga, -70, 310, 36)
        self.tinta(self.curva(volta, 2), cor, 2.2)

    def svg(self, classe, rotulo):
        return (f'<svg class="{classe}" viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{html.escape(rotulo, quote=True)}">'
                + ''.join(self.fundo + self.frente) + '</svg>')


# ---------------------------------------------------------------- desenhos

def pedidos():
    a = Desenho(1000, 330, 11, 17)
    a.no('os', 'caixa', 12, 60, 150, 74, 'Sistema de\nmanutenção', 'sistema')
    a.no('cl', 'caixa', 204, 60, 176, 74, 'Classificação\ncontábil e fiscal')
    a.no('pv', 'oval', 422, 56, 150, 82, 'Preview:\nalguém confere', 'alerta', 16)
    a.no('fi', 'caixa', 622, 60, 140, 74, 'Fila com lock')
    a.no('er', 'banco', 836, 52, 140, 90, 'Protheus', 'sistema')
    a.no('nf', 'caixa', 806, 230, 184, 66, 'NF e nota\nde débito', 'ok')
    a.no('ch', 'decisao', 540, 196, 210, 116, 'A chave\njá existe?', 'alerta', 16)
    a.no('nr', 'caixa', 290, 220, 176, 68, 'Devolve o pedido\nque já existe', 'ok')
    a.seta('os.d', 'cl.e'); a.seta('cl.d', 'pv.e'); a.seta('pv.d', 'fi.e')
    a.seta('fi.d', 'er.e', 'SOAP', em=(800, 78)); a.seta('er.b', 'nf.c')
    a.seta((842, 146), 'ch.d', via=[(812, 226)], tracejada=True, cor='#B3200E')
    a.nota(752, 178, 'timeout!', giro=-8)
    a.seta('ch.e', 'nr.d', 'sim', em=(503, 238)); a.seta('ch.c', 'fi.b', 'não', em=(652, 160))
    b = Desenho(360, 830, 12, 16)
    b.no('os', 'caixa', 80, 8, 200, 52, 'Sistema de manutenção', 'sistema')
    b.no('cl', 'caixa', 80, 98, 200, 62, 'Classificação\ncontábil e fiscal')
    b.no('pv', 'oval', 80, 198, 200, 72, 'Preview:\nalguém confere', 'alerta')
    b.no('fi', 'caixa', 80, 314, 200, 52, 'Fila com lock')
    b.no('er', 'banco', 100, 412, 160, 80, 'Protheus', 'sistema')
    b.no('nf', 'caixa', 186, 548, 166, 62, 'NF e nota\nde débito', 'ok')
    b.no('ch', 'decisao', 4, 580, 176, 110, 'A chave\njá existe?', 'alerta', 15)
    b.no('nr', 'caixa', 6, 744, 172, 64, 'Devolve o pedido\nque já existe', 'ok')
    for p, q in (('os', 'cl'), ('cl', 'pv'), ('pv', 'fi')):
        b.seta(p + '.b', q + '.c')
    b.seta('fi.b', 'er.c', 'SOAP', em=(212, 390)); b.seta((220, 496), 'nf.c')
    b.seta((130, 496), 'ch.c', tracejada=True, cor='#B3200E'); b.nota(66, 530, 'timeout!', giro=-6)
    b.seta('ch.b', 'nr.c', 'sim', em=(114, 716))
    b.seta((28, 612), 'fi.e', 'não', via=[(-6, 460), (30, 360)], em=(34, 440))
    return a, b, 'Fluxo do pedido de venda: sistema de manutenção, classificação, preview, fila com lock, Protheus e nota. Se houver timeout, o sistema consulta a chave antes de reenviar.', 'Do pedido à nota. O caminho vermelho é o que costuma ficar de fora do desenho.'


def protheusdata():
    a = Desenho(1000, 300, 21, 17)
    a.no('er', 'banco', 14, 84, 144, 96, 'Protheus', 'sistema')
    a.quadro('etl', 234, 40, 232, 186, 'ETL agendado')
    a.no('ha', 'caixa', 254, 82, 192, 54, 'Hash: só grava\no que mudou', tam=16)
    a.no('ks', 'caixa', 254, 154, 192, 54, 'Tabela grande:\npagina por chave', tam=16)
    a.no('re', 'banco', 540, 84, 136, 96, 'Banco de\nréplica', 'dado')
    a.no('ap', 'caixa', 736, 94, 110, 76, 'REST e\nOData v4')
    a.no('bi', 'caixa', 890, 94, 98, 76, 'Power BI', 'ok', 16)
    a.no('al', 'caixa', 520, 238, 176, 50, 'Alerta', 'alerta', 16)
    a.seta('er.d', 'etl.e'); a.nota(172, 52, 'só leitura!', '#0B6B4B', -7); a.seta((184, 66), (194, 118), cor='#0B6B4B')
    a.seta('etl.d', 're.e'); a.seta('re.d', 'ap.e'); a.seta('ap.d', 'bi.e')
    a.seta((400, 230), 'al.e', 'suspeito?', via=[(416, 266)], tracejada=True, cor='#B3200E', em=(446, 282))
    a.nota(938, 206, '13 relatórios', '#0B6B4B', -4)
    b = Desenho(360, 800, 22, 16)
    b.no('er', 'banco', 100, 8, 160, 84, 'Protheus', 'sistema')
    b.quadro('etl', 44, 142, 272, 190, 'ETL agendado')
    b.no('ha', 'caixa', 72, 184, 216, 56, 'Hash: só grava\no que mudou')
    b.no('ks', 'caixa', 72, 260, 216, 56, 'Tabela grande:\npagina por chave')
    b.no('al', 'caixa', 216, 394, 136, 58, 'Alerta', 'alerta')
    b.no('re', 'banco', 34, 392, 150, 84, 'Banco de\nréplica', 'dado')
    b.no('ap', 'caixa', 24, 530, 170, 54, 'REST e OData v4')
    b.no('bi', 'caixa', 24, 640, 170, 54, 'Power BI', 'ok')
    b.seta('er.b', 'etl.c'); b.nota(276, 116, 'só leitura!', '#0B6B4B', -5)
    b.seta((109, 336), 're.c'); b.seta((284, 336), 'al.c', 'suspeito?', tracejada=True, cor='#B3200E', em=(320, 364))
    b.seta('re.b', 'ap.c'); b.seta('ap.b', 'bi.c'); b.nota(270, 668, '13 relatórios', '#0B6B4B', -5)
    b.h = 712
    return a, b, 'Arquitetura do ProtheusData: o ETL lê o Protheus, grava em um banco de réplica e a API entrega os dados ao Power BI. Uma carga suspeita dispara um alerta.', 'O Power BI nunca encosta no ERP. Ele lê a réplica.'


def intranet():
    a = Desenho(1000, 300, 31, 17)
    a.no('na', 'oval', 10, 132, 130, 84, 'Navegador', 'neutro')
    a.no('ng', 'caixa', 196, 140, 104, 68, 'Nginx', 'sistema')
    a.quadro('mo', 360, 74, 346, 202, 'Módulos em Flask')
    a.no('hd', 'caixa', 382, 122, 142, 56, 'Helpdesk')
    a.no('kb', 'caixa', 538, 122, 142, 56, 'Kanban', 'alerta')
    a.no('ou', 'caixa', 382, 204, 298, 50, 'e mais de uma dúzia de outros')
    a.no('my', 'banco', 810, 58, 150, 88, 'MySQL', 'dado')
    a.no('rd', 'banco', 810, 196, 150, 88, 'Redis e\nCelery', 'dado')
    a.seta('na.d', 'ng.e'); a.seta('ng.d', 'mo.e')
    a.seta((710, 140), 'my.e'); a.seta((710, 210), 'rd.e')
    a.rodear('kb'); a.nota(690, 22, 'este aposentou o Trello', giro=-3)
    a.seta((672, 40), (640, 106), cor='#B3200E')
    b = Desenho(360, 610, 32, 16)
    b.no('na', 'oval', 100, 8, 160, 62, 'Navegador', 'neutro')
    b.no('ng', 'caixa', 110, 110, 140, 50, 'Nginx', 'sistema')
    b.quadro('mo', 14, 204, 332, 192, 'Módulos em Flask')
    b.no('hd', 'caixa', 32, 252, 138, 50, 'Helpdesk')
    b.no('kb', 'caixa', 186, 252, 138, 50, 'Kanban', 'alerta')
    b.no('ou', 'caixa', 32, 326, 292, 48, 'e mais de uma dúzia de outros')
    b.no('my', 'banco', 34, 484, 130, 82, 'MySQL', 'dado')
    b.no('rd', 'banco', 196, 484, 130, 82, 'Redis e\nCelery', 'dado')
    b.seta('na.b', 'ng.c'); b.seta('ng.b', 'mo.c')
    b.seta((99, 400), 'my.c'); b.seta((261, 400), 'rd.c')
    b.rodear('kb', folga=7); b.nota(296, 176, 'este aposentou\no Trello', giro=-4)
    b.seta((318, 200), (298, 240), cor='#B3200E')
    b.h = 580
    return a, b, 'Arquitetura da intranet: navegador, Nginx e os módulos em Flask, ligados a MySQL, Redis e Celery. O módulo de Kanban está circulado.', 'A intranet por dentro. O Kanban é só uma das caixinhas, mas foi a que pagou a conta.'


def retry():
    a = Desenho(1000, 340, 41, 17)
    a.no('pe', 'oval', 8, 60, 130, 76, 'Chega o\npedido', 'neutro')
    a.no('lo', 'caixa', 188, 64, 132, 68, 'Pega o lock\nda chave')
    a.no('ex', 'decisao', 372, 36, 200, 124, 'A chave\njá existe?', 'alerta')
    a.no('in', 'caixa', 636, 64, 140, 68, 'Inclui no ERP', 'sistema')
    a.no('re', 'decisao', 806, 36, 188, 124, 'Respondeu?', 'alerta', 16)
    a.no('dv', 'caixa', 386, 244, 172, 68, 'Devolve o número\nque já existe', 'ok')
    a.no('gr', 'caixa', 814, 244, 172, 68, 'Grava o número\ne solta o lock', 'ok')
    a.seta('pe.d', 'lo.e'); a.seta('lo.d', 'ex.e'); a.seta('ex.d', 'in.e', 'não'); a.seta('in.d', 're.e')
    a.seta('ex.b', 'dv.c', 'sim', em=(500, 200)); a.seta('re.b', 'gr.c', 'sim', em=(928, 200))
    a.seta((850, 130), (530, 128), via=[(780, 236), (600, 236)], tracejada=True, cor='#B3200E')
    a.nota(690, 226, '“não sei”: consulta de novo', giro=-2)
    b = Desenho(360, 830, 42, 16)
    b.no('pe', 'oval', 110, 8, 150, 62, 'Chega o\npedido', 'neutro')
    b.no('lo', 'caixa', 100, 110, 170, 60, 'Pega o lock\nda chave')
    b.no('ex', 'decisao', 90, 212, 190, 116, 'A chave\njá existe?', 'alerta')
    b.no('dv', 'caixa', 4, 378, 142, 78, 'Devolve\no número que\njá existe', 'ok')
    b.no('in', 'caixa', 180, 384, 140, 60, 'Inclui no ERP', 'sistema')
    b.no('re', 'decisao', 160, 490, 180, 112, 'Respondeu?', 'alerta', 15)
    b.no('gr', 'caixa', 166, 660, 168, 62, 'Grava o número\ne solta o lock', 'ok')
    b.seta('pe.b', 'lo.c'); b.seta('lo.b', 'ex.c')
    b.seta((150, 306), (90, 372), 'sim', em=(96, 330)); b.seta((222, 306), (246, 378), 'não', em=(258, 336))
    b.seta('in.b', 're.c'); b.seta('re.b', 'gr.c', 'sim', em=(276, 632))
    b.seta('re.d', 'ex.d', via=[(376, 480), (366, 290)], tracejada=True, cor='#B3200E')
    b.nota(78, 566, '“não sei”:\nconsulta de novo', giro=-4)
    b.h = 736
    return a, b, 'Processo de inclusão com idempotência: pega o lock, verifica se a chave existe, inclui no ERP e, se não houver resposta, consulta a chave de novo.', 'O fluxo que eu carrego hoje. Timeout volta para a pergunta, não para a inclusão.'


def etl():
    a = Desenho(1000, 320, 51, 17)
    a.no('sy', 'caixa', 10, 60, 140, 68, 'Sync roda', 'sistema')
    a.no('co', 'caixa', 204, 60, 160, 68, 'Conta o que\nmudou')
    a.no('cp', 'caixa', 418, 60, 170, 68, 'Compara com\na média')
    a.no('z', 'decisao', 646, 32, 176, 124, '|z| > 3?', 'alerta')
    a.no('al', 'caixa', 876, 64, 98, 60, 'Alerta', 'passo')
    a.no('hi', 'banco', 418, 214, 170, 88, 'Histórico do\nmesmo período', 'dado', 16)
    a.no('ok', 'caixa', 654, 232, 160, 60, 'Segue o jogo', 'ok')
    a.seta('sy.d', 'co.e'); a.seta('co.d', 'cp.e'); a.seta('cp.d', 'z.e'); a.seta('z.d', 'al.e', 'sim', em=(838, 72))
    a.seta('hi.c', 'cp.b'); a.seta('z.b', 'ok.c', 'não', em=(762, 194))
    a.seta((284, 134), 'hi.e', 'guarda', via=[(290, 256)], tracejada=True, em=(328, 226))
    a.nota(84, 164, '“sucesso”,\nsegundo o log', giro=-4); a.rodear('al')
    b = Desenho(360, 700, 52, 16)
    b.no('sy', 'caixa', 20, 8, 150, 52, 'Sync roda', 'sistema')
    b.no('co', 'caixa', 20, 104, 150, 60, 'Conta o que\nmudou')
    b.no('cp', 'caixa', 20, 208, 150, 60, 'Compara com\na média')
    b.no('hi', 'banco', 216, 192, 138, 92, 'Histórico\ndo mesmo\nperíodo', 'dado', 15)
    b.no('z', 'decisao', 10, 316, 170, 112, '|z| > 3?', 'alerta')
    b.no('al', 'caixa', 236, 344, 104, 56, 'Alerta', 'passo')
    b.no('ok', 'caixa', 20, 484, 150, 54, 'Segue o jogo', 'ok')
    b.seta('sy.b', 'co.c'); b.seta('co.b', 'cp.c'); b.seta('cp.b', 'z.c'); b.seta('hi.e', 'cp.d')
    b.seta('z.d', 'al.e', 'sim'); b.seta('z.b', 'ok.c', 'não', em=(124, 456))
    b.seta('co.d', 'hi.c', 'guarda', via=[(284, 130)], tracejada=True, em=(292, 122))
    b.nota(262, 34, '“sucesso”,\nsegundo o log', giro=-4); b.rodear('al', folga=7)
    b.h = 552
    return a, b, 'Processo do alerta: o sync roda, conta o que mudou, compara com o histórico do mesmo período e alerta quando o z-score passa de 3.', 'O log dizia “sucesso”. Quem desconfiou foi a média.'


def rag():
    a = Desenho(1000, 330, 61, 17)
    a.no('pe', 'oval', 8, 58, 130, 76, 'Pergunta', 'neutro')
    a.no('bu', 'caixa', 194, 62, 160, 68, 'Busca por\nsimilaridade')
    a.no('tr', 'caixa', 412, 62, 150, 68, 'Trechos mais\nparecidos', 'dado')
    a.no('mo', 'caixa', 620, 62, 140, 68, 'Modelo de\nlinguagem', 'sistema')
    a.no('rs', 'oval', 838, 58, 150, 76, 'Resposta', 'ok')
    a.no('ix', 'banco', 194, 208, 160, 100, 'Índice: SX3,\nrelações\ne anotações', 'dado', 16)
    a.no('gr', 'caixa', 600, 222, 180, 68, 'Grafo de\ntabelas', 'alerta')
    a.seta('pe.d', 'bu.e'); a.seta('bu.d', 'tr.e'); a.seta('tr.d', 'mo.e'); a.seta('mo.d', 'rs.e')
    a.seta('ix.c', 'bu.b'); a.seta('gr.c', 'mo.b', tracejada=True)
    a.nota(488, 176, 'pedaços soltos', giro=-4); a.nota(890, 256, 'faltava isto\npara ligar as tabelas', '#0B6B4B', -3)
    a.rodear('gr', '#0B6B4B')
    b = Desenho(360, 720, 62, 16)
    b.no('pe', 'oval', 14, 8, 160, 58, 'Pergunta', 'neutro')
    b.no('bu', 'caixa', 14, 108, 160, 60, 'Busca por\nsimilaridade')
    b.no('ix', 'banco', 220, 90, 134, 98, 'Índice: SX3,\nrelações\ne anotações', 'dado', 15)
    b.no('tr', 'caixa', 14, 214, 160, 60, 'Trechos mais\nparecidos', 'dado')
    b.no('mo', 'caixa', 14, 322, 160, 60, 'Modelo de\nlinguagem', 'sistema')
    b.no('gr', 'caixa', 232, 322, 110, 60, 'Grafo de\ntabelas', 'alerta')
    b.no('rs', 'oval', 14, 430, 160, 58, 'Resposta', 'ok')
    b.seta('pe.b', 'bu.c'); b.seta('ix.e', 'bu.d'); b.seta('bu.b', 'tr.c'); b.seta('tr.b', 'mo.c'); b.seta('mo.b', 'rs.c')
    b.seta('gr.e', 'mo.d', tracejada=True); b.nota(260, 246, 'pedaços soltos', giro=-4)
    b.rodear('gr', '#0B6B4B', 7); b.nota(272, 426, 'faltava isto para\nligar as tabelas', '#0B6B4B', -3)
    b.h = 502
    return a, b, 'Processo do RAG: a pergunta vira uma busca no índice, os trechos vão para o modelo e ele responde. Um grafo de tabelas, tracejado, completaria as relações.', 'O tracejado ainda não existia. Foi o que faltou quando a pergunta cruzava tabelas.'


def gateway():
    a = Desenho(1000, 330, 71, 17)
    a.no('si', 'caixa', 8, 96, 144, 84, 'Sistema\nmoderno', 'sistema')
    a.quadro('gw', 254, 34, 478, 210, 'Gateway')
    a.no('va', 'caixa', 276, 96, 122, 84, 'Recebe\no JSON')
    a.no('tr', 'caixa', 432, 96, 122, 84, 'Traduz\npara XML')
    a.no('en', 'caixa', 588, 96, 122, 84, 'Envia e\ntrata erro')
    a.no('er', 'banco', 842, 88, 146, 100, 'ERP legado', 'dado')
    a.seta('si.d', 'gw.e', 'JSON', em=(200, 122)); a.seta('va.d', 'tr.e'); a.seta('tr.d', 'en.e'); a.seta('gw.d', 'er.e', 'SOAP', em=(786, 122))
    a.nota(440, 284, '1. data no\nformato errado', giro=-3); a.seta((462, 262), (486, 186), cor='#B3200E')
    a.nota(640, 292, '2. timeout virando\n“sucesso”', giro=-2); a.seta((646, 268), (648, 186), cor='#B3200E')
    a.nota(842, 262, '3. várias conexões\nde uma vez', giro=-3); a.seta((812, 238), (788, 152), cor='#B3200E')
    b = Desenho(360, 700, 72, 16)
    b.no('si', 'caixa', 24, 8, 170, 52, 'Sistema moderno', 'sistema')
    b.quadro('gw', 6, 116, 206, 310, 'Gateway')
    b.no('va', 'caixa', 34, 158, 150, 58, 'Recebe\no JSON')
    b.no('tr', 'caixa', 34, 252, 150, 58, 'Traduz\npara XML')
    b.no('en', 'caixa', 34, 346, 150, 58, 'Envia e\ntrata erro')
    b.no('er', 'banco', 34, 486, 150, 84, 'ERP legado', 'dado')
    b.seta('si.b', 'gw.c', 'JSON', em=(142, 90)); b.seta('va.b', 'tr.c'); b.seta('tr.b', 'en.c'); b.seta('gw.b', 'er.c', 'SOAP', em=(142, 458))
    b.nota(288, 272, '1. data no\nformato errado', giro=-3); b.seta((222, 282), (190, 282), cor='#B3200E')
    b.nota(288, 366, '2. timeout\nvirando “sucesso”', giro=-3); b.seta((218, 376), (190, 376), cor='#B3200E')
    b.nota(278, 480, '3. várias conexões\nde uma vez', giro=-3); b.seta((208, 474), (172, 460), cor='#B3200E')
    b.h = 584
    return a, b, 'Arquitetura do gateway: recebe JSON, traduz para XML e envia por SOAP ao ERP. Três setas vermelhas mostram onde a IA errou.', 'O desenho parece simples. As setas vermelhas são os três erros da IA.'


ONDE = [
    ('pedidos', pedidos, 'index.html'), ('protheusdata', protheusdata, 'index.html'), ('intranet', intranet, 'index.html'),
    ('retry', retry, 'artigos/retry-idempotencia-soap.html'), ('etl', etl, 'artigos/deteccao-anomalias-etl.html'),
    ('rag', rag, 'artigos/rag-erp-legado.html'), ('gateway', gateway, 'artigos/ia-gateway-integracao.html'),
]


def main():
    for nome, faz, pagina in ONDE:
        largo, curto, rotulo, legenda = faz()
        figura = (f'<figure class="diagram sketch">{largo.svg("d-largo", rotulo)}{curto.svg("d-curto", rotulo)}'
                  f'<figcaption>{legenda}</figcaption></figure>')
        arq = RAIZ / pagina
        texto = arq.read_text()
        texto, n = re.subn(rf'(<!-- desenho:{nome} -->).*?(<!-- /desenho:{nome} -->)', lambda m: m[1] + figura + m[2], texto, flags=re.S)
        assert n == 1, f'marcador desenho:{nome} não encontrado em {pagina}'
        arq.write_text(texto)
        print(f'{nome}: {len(figura) // 1024} KB em {pagina}')


if __name__ == '__main__':
    main()
