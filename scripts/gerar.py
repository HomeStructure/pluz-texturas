#!/usr/bin/env python3
"""PLUZ のテクスチャを作る（GitHub Actions で動かす）。

1. Hestia の目録（catalogo.json）から、テクスチャの id・名前・分類の一覧を取る（PLUZ で保存したマテリアルの
   `catalogo:<id>` がそのまま使えるように、同じ id をそろえる）。画像は Hestia の置き場からは取らない。
2. 画像は元の配布元 ambientCG（CC0）から 1K の JPG を取り、色・凹凸（DirectX）・ざらつきの 3 枚だけを残す。
   大きさを抑えるため、色 q82・凹凸 q85・ざらつき（白黒）q75 で保存し直す。
3. 目録（textures/_catalogo/catalogo.json）とサムネイルの一覧画像（miniaturas.<hash>.jpg）を作る。

出力：site/（GitHub Pages にそのまま載せる）
"""
import hashlib, io, json, os, sys, time, urllib.request, zipfile
from datetime import datetime, timezone
from PIL import Image

HESTIA = 'https://engdennylsonsantos-cloud.github.io/Hestia/texturas/catalogo.json'
AMBIENT = 'https://ambientcg.com/get?file={id}_1K-JPG.zip'
OUT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else 'site')
TMP = os.environ.get('RUNNER_TEMP', '/tmp')  # zip の置き場（メモリに全部持たない）
LIMITE = int(os.environ.get('LIMITE', '0'))  # 試しに少しだけ作る時の数（0＝全部）
UA = {'User-Agent': 'PLUZ-texturas/1.0 (+https://github.com/HomeStructure/pluz-texturas)'}
LADO, COLUNAS = 128, 16  # サムネイルの大きさと並べる数


def baixar(url, tentativas=6):
    for t in range(tentativas):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001
            if t == tentativas - 1:
                raise
            print(f'  やり直し（{e}）', flush=True)
            time.sleep(10 * (t + 1))


def salvar(img, caminho, q):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    img.save(caminho, 'JPEG', quality=q, optimize=True, progressive=True)
    with open(caminho, 'rb') as f:
        dados = f.read()
    return len(dados), hashlib.md5(dados).hexdigest()


def main():
    hestia = json.loads(baixar(HESTIA))
    itens_h = hestia['itens'][: LIMITE or None]
    print(f'目録：{len(itens_h)} 種類', flush=True)
    itens, faltas, miniaturas = [], [], []
    zips = {}
    pendentes = [h['id'] for h in itens_h]
    for rodada in range(3):  # 取れなかった物は、少し待ってから最後にもう一度
        falhou = []
        for tid in pendentes:
            try:
                dados = baixar(AMBIENT.format(id=tid))
                zips[tid] = os.path.join(TMP, f'{tid}.zip')
                with open(zips[tid], 'wb') as f:
                    f.write(dados)
                print(f'取った {tid}（{len(dados) // 1024} KB）', flush=True)
            except Exception as e:  # noqa: BLE001
                falhou.append(tid)
                print(f'取れない {tid}（{e}）', flush=True)
            time.sleep(0.5)  # ambientCG にやさしく
        pendentes = falhou
        if not pendentes:
            break
        time.sleep(60)
    for tid in pendentes:
        faltas.append(f'{tid}: zip が取れない')
    for n, h in enumerate(itens_h, 1):
        tid = h['id']
        if tid not in zips:
            continue
        z = zipfile.ZipFile(zips.pop(tid))
        nomes = {x.lower(): x for x in z.namelist()}
        def achar(fim):
            for k, v in nomes.items():
                if k.endswith(fim):
                    return v
            return None
        arq = {'cor': achar('_color.jpg'), 'normal': achar('_normaldx.jpg'), 'rugosidade': achar('_roughness.jpg')}
        if not arq['cor']:
            faltas.append(f'{tid}: 色の画像が無い')
            print(f'[{n}] {tid}：色の画像が無い', flush=True)
            continue
        mapas, hashes, total = {}, {}, 0
        for chave, nome_zip, arquivo, modo, q in (
            ('cor', arq['cor'], 'Color.jpg', 'RGB', 82),
            ('normal', arq['normal'], 'NormalDX.jpg', 'RGB', 85),
            ('rugosidade', arq['rugosidade'], 'Roughness.jpg', 'L', 75),
        ):
            if not nome_zip:
                continue
            img = Image.open(io.BytesIO(z.read(nome_zip))).convert(modo)
            caminho = f'textures/{tid}/{arquivo}'
            tamanho, md5 = salvar(img, os.path.join(OUT, caminho), q)
            mapas[chave], hashes[chave] = caminho, md5
            total += tamanho
            if chave == 'cor':
                miniaturas.append(img.resize((LADO, LADO), Image.LANCZOS))
        item = {'id': tid, 'nome': h.get('nome', tid), 'categoria': h.get('categoria', ''), 'bytes': total, 'mapas': mapas, 'hashes': hashes, 'icone': len(miniaturas) - 1}
        itens.append(item)
        print(f'[{n}/{len(itens_h)}] {tid} {total // 1024} KB', flush=True)

    # サムネイルの一覧画像
    linhas = (len(miniaturas) + COLUNAS - 1) // COLUNAS
    atlas = Image.new('RGB', (LADO * COLUNAS, LADO * max(1, linhas)), (128, 128, 128))
    for i, m in enumerate(miniaturas):
        atlas.paste(m, ((i % COLUNAS) * LADO, (i // COLUNAS) * LADO))
    buf = io.BytesIO()
    atlas.save(buf, 'JPEG', quality=80, optimize=True)
    h8 = hashlib.md5(buf.getvalue()).hexdigest()[:12]
    pasta = os.path.join(OUT, 'textures/_catalogo')
    os.makedirs(pasta, exist_ok=True)
    with open(os.path.join(pasta, f'miniaturas.{h8}.jpg'), 'wb') as f:
        f.write(buf.getvalue())
    catalogo = {
        'versao': 1,
        'gerado': datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'miniaturas': {'arquivo': f'miniaturas.{h8}.jpg', 'lado': LADO, 'colunas': COLUNAS},
        'itens': itens,
    }
    with open(os.path.join(pasta, 'catalogo.json'), 'w', encoding='utf-8') as f:
        json.dump(catalogo, f, ensure_ascii=False, separators=(',', ':'))
    with open(os.path.join(OUT, 'faltas.txt'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(faltas) + '\n')
    soma = sum(i['bytes'] for i in itens)
    with open(os.path.join(OUT, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(f'<!doctype html><meta charset="utf-8"><title>PLUZ texturas</title><p>PLUZ のテクスチャ：{len(itens)} 種類・{soma // 1048576} MB（ambientCG、CC0）。'
                f'<a href="textures/_catalogo/catalogo.json">catalogo.json</a></p>')
    print(f'できた：{len(itens)} 種類・{soma // 1048576} MB・入らなかった {len(faltas)}', flush=True)
    if soma > 950 * 1048576:
        sys.exit('合計が 950 MB を超えた（GitHub Pages の上限 1 GB）。品質か数を下げる')


if __name__ == '__main__':
    main()
