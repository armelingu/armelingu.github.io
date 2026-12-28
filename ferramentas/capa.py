#!/usr/bin/env python3
"""Gera og.png, a imagem que aparece quando alguém compartilha um link do site.

Uso, na raiz do projeto:  python3 ferramentas/capa.py
Precisa do Google Chrome instalado (ou do caminho dele em CHROME) e de internet, por causa das fontes.
"""
import os
import pathlib
import subprocess
import tempfile

from desenhos import RAIZ, Desenho

CHROME = os.environ.get('CHROME', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')


def fluxo():
    d = Desenho(1060, 170, 81, 24)
    d.no('erp', 'banco', 10, 26, 210, 120, 'ERP legado', 'sistema')
    d.no('eu', 'oval', 410, 30, 230, 112, 'eu, no meio', 'passo')
    d.no('emp', 'caixa', 830, 34, 220, 104, 'o resto\nda empresa', 'ok')
    d.seta('erp.d', 'eu.e', 'SOAP')
    d.seta('eu.d', 'emp.e', 'REST')
    return d.svg('fluxo', 'ERP legado, eu no meio, o resto da empresa')


PAGINA = f'''<!DOCTYPE html><html lang="pt-BR"><meta charset="utf-8">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wght@500;600&family=Big+Shoulders+Display:wght@800&family=Shantell+Sans:wght@500;600&display=block">
<style>
*{{box-sizing:border-box;margin:0}}
body{{width:1200px;height:630px;background:#FFC53D;color:#14171F;font-family:Archivo,sans-serif;position:relative;overflow:hidden}}
.logo{{position:absolute;left:70px;top:48px;font:800 52px/1 "Big Shoulders Display"}}
.logo i{{display:inline-block;width:.3em;height:.3em;margin-left:.08em;border-radius:50%;background:#FF5A36}}
.quem{{position:absolute;right:70px;top:58px;font-size:26px;font-weight:600}}
h1{{position:absolute;left:70px;top:158px;width:1100px;font:800 84px/1.08 "Big Shoulders Display"}}
.quadro{{position:absolute;left:0;right:0;bottom:0;height:232px;background:#fff;padding:30px 70px}}
.fluxo{{display:block;width:1060px;height:170px;font-family:"Shantell Sans"}}
</style>
<div class="logo">armelingu<i></i></div><div class="quem">Gustavo Armelin, desenvolvedor backend</div>
<h1>Faço o sistema legado conversar<br>com o resto da empresa</h1>
<div class="quadro">{fluxo()}</div></html>'''


def main():
    with tempfile.TemporaryDirectory() as pasta:
        pagina = pathlib.Path(pasta, 'capa.html')
        pagina.write_text(PAGINA)
        subprocess.run([CHROME, '--headless=new', '--hide-scrollbars', '--force-device-scale-factor=1', '--window-size=1200,630',
                        '--virtual-time-budget=8000', f'--user-data-dir={pasta}/perfil', f'--screenshot={RAIZ / "og.png"}',
                        pagina.as_uri()], check=True, capture_output=True, timeout=90)
    print('og.png pronta')


if __name__ == '__main__':
    main()
