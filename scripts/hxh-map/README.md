# Hunter World: como o mapa é gerado

Os continentes reais (Natural Earth 1:50m) são encaixados no mapa de Hunter x Hunter por rotação, espelhamento, escala e translação. Cada continente é projetado como num mapa-múndi comum (Mercator ou Miller) antes do encaixe.

1. `seg.py 200 9`: extrai a máscara de terra da imagem de referência e gera `landmask.png`. O caminho da imagem está dentro do script.
2. `fit2d.py countries.geojson landmask.png`: busca a transformação de cada continente que maximiza a sobreposição (IoU) com o desenho e gera `fit2d.json`.
3. `build_world.py countries50.geojson fit2d.json landmask.png ../../docs/world.json`: aplica as transformações e converte o mapa para o globo (Mercator inverso).
4. `../render-preview.sh`: regrava `assets/hunter-world.webp` a partir de `docs/` (usa `capture-preview.mjs`, Chrome, Playwright e ffmpeg). O workflow `update-stats.yml` roda isso toda semana.

| Mapa HxH | Continente real | Transformação |
|---|---|---|
| Padokia | África | girada ~46° anti-horário |
| Triângulo a oeste | América do Sul | espelhada N–S |
| Arco de ilhas | Japão | sem rotação |
| Yorbian | América do Norte (sem México/Caribe, Ártico cortado em 76°) | girada ~220° |
| Azian | Eurásia | girada ~103° horário |
| Begerosse | Austrália + Nova Guiné | girada ~188° (de cabeça para baixo) |
