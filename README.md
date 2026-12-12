# Pousada Bella Geribá

Abra [index.html](index.html) em um navegador atual. Os arquivos da página, mapas, fontes, fotos e vídeos ficam no próprio projeto. Abrir o Google Maps e consultar o Booking.com exige internet.

## Publicação

O arquivo `bella-geriba-site.zip` contém somente o necessário para hospedar a página. Extraia-o na pasta pública de um servidor estático que aceite solicitações de intervalos de bytes para os vídeos. Mantenha a pasta `assets` ao lado de `index.html`, `creditos.html`, `estilo.css`, `site.js` e `rotas.js`. O modelo fornecido foi mantido separado.

Antes de publicar, confirme a autorização para uso comercial das fotos da pousada nas galerias de terceiros e confira se representam as acomodações atuais. O número da Rua Vieira Câmara aparece como 9 no Google e 08 no Booking.com. A página usa a rua sem número e as coordenadas da ficha do Google. Confira o telefone e o endereço com a administração.

## Conteúdo

- Edite textos, comentários, notas e o endereço da página do Booking.com em `index.html`. As avaliações são trechos fixos e as notas são de dezembro de 2026. Preços, cancelamentos e disponibilidade ficam no Booking.com.
- A galeria e as capas estão na lista de fotos em `site.js`. A foto de abertura também aparece na marcação e no pré-carregamento do HTML. As fotos da hospedagem vieram do Pousada.biz, com as duas fotos horizontais da piscina durante o dia do Melhores Pousadas.
- Os cinco destinos e os pontos de acesso estão em `site.js`. A origem é o ponto do Google Maps fornecido. O mapa animado usa trilhas calculadas pelo OSRM. Mantenha o mapa e os destinos em sincronia ao mudar os percursos.
- [Créditos e fontes](creditos.html) identifica autores, dados e licenças. Ao compartilhar o filme separadamente, inclua os créditos das imagens e dos mapas.
- O vídeo tem 42,5 segundos, 24 quadros por segundo, som estéreo e duas versões em MP4. A animação mostra o relevo e as ruas da região. As cenas dentro da pousada usam fotos reais.

## Produção do vídeo e testes

A página funciona sem instalar nada. Para editar e renderizar novamente o vídeo, use Python 3.12 com OpenGL 3.3 disponível e execute os comandos abaixo na raiz do projeto. A renderização substitui os vídeos do site.

```powershell
python -m pip install -r scripts/requirements.txt
python scripts/terreno.py
python scripts/filme.py --preview
python scripts/filme.py
```

A pasta `scripts/insumos` guarda os dados de relevo Terrarium, os mosaicos vetoriais do OpenFreeMap, os trajetos e as quatro imagens de Búzios do Wikimedia Commons. Os arquivos 110, 111, 112 e 114 correspondem à Ferradurinha, à Orla Bardot, a Manguinhos e a Geribá. Os arquivos intermediários e os quadros de prévia são gravados em `.work`.

Para repetir os testes, inicie `python -m http.server 8258 --bind 127.0.0.1` e execute `python scripts/teste.py` em outro terminal com o Chrome instalado. O teste intercepta a saída para o Booking.com e confere os parâmetros sem realizar uma reserva.
