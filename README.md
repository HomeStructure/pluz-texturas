# pluz-texturas

PLUZ（ブラウザ版 BIM）で使うテクスチャ（マテリアルの画像）の置き場です。GitHub Pages で配ります。

- 画像：[ambientCG](https://ambientcg.com/)（CC0 1.0。自由に使える）。1K の JPG から、色・凹凸（DirectX）・ざらつきの 3 枚を残して保存し直した物
- id・名前・分類は Hestia のテクスチャ目録に合わせています（PLUZ のマテリアルの `catalogo:<id>` がそのまま使えるように）。画像は Hestia の置き場からは取っていません
- 作り方：`scripts/gerar.py` を GitHub Actions（`.github/workflows/publicar.yml`）で動かす。出来た物は Pages に載るだけで、このリポジトリには入りません
- 目録：`https://homestructure.github.io/pluz-texturas/textures/_catalogo/catalogo.json`

Textures: ambientCG.com, licensed under CC0 1.0 Universal.
