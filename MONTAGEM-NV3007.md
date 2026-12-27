# 16C com Raspberry Pi Pico e TFT GoldenMorning de 2,79″

[Baixar o firmware para Pico](Pico-16C-NV3007.uf2) · [Painel e pinagem em A4](Painel-16C.pdf) · [Desenho vetorial](painel.svg) · [Manual da calculadora](README.md)

O anúncio identifica um **TFT colorido NV3007**, SPI de quatro fios, 142 × 428 pixels. Na horizontal, os 428 × 142 pixels acomodam uma palavra inteira de 64 bits em hexadecimal, os indicadores C e V e o registrador Y.

![Tela de 64 bits reconstruída dos dados SPI simulados](visor-nv3007.png)

A imagem acima vem da saída SPI do firmware emulado. Os indicadores C e V ficam sobre fundo âmbar quando ativos. Para números binários longos, a última linha mostra as posições dos dígitos visíveis, contadas da direita para a esquerda. Use f ENTER e 0, 2, 4 ou 6 para percorrer quatro grupos de 16 bits. O passo da função WINDOW continua sendo de oito dígitos. Use g STO ou g RCL para deslocar um dígito por vez.

## Bateria e recarga

Na versão portátil, siga o [guia de alimentação](BATERIA.md) e o [esquema A4](Alimentacao-16C.pdf). A bateria protegida liga-se ao carregador BQ24074. A saída Load Out chega ao VSYS do Pico por uma chave e um diodo. O TFT continua alimentado pelo pino 36 de 3,3 V. Desconecte a bateria e ambos os cabos USB antes de modificar a fiação.

## Componentes e ligações

Use Pico ou Pico H **RP2040 com 2 MiB**, TFT NV3007 de 2,79″, cabo USB de dados e 39 botões momentâneos normalmente abertos. Faça as conexões sem alimentação. Leia a serigrafia do próprio módulo, pois a ordem visual se inverte ao olhar o verso.

| Pino do TFT | Sinal | Raspberry Pi Pico | Pino físico | Função |
|---|---|---|---|---|
| 1 | GND | GND | 23 | Terra comum |
| 2 | VDD | 3V3 OUT | 36 | Alimentação de 3,3 V |
| 3 | SCL | GP18 | 24 | SPI0 SCK |
| 4 | SDA | GP19 | 25 | SPI0 TX / MOSI |
| 5 | RES | GP21 | 27 | Reset ativo em nível baixo |
| 6 | DC | GP20 | 26 | Seleção de dados ou comando |
| 7 | CS | GP17 | 22 | Seleção do módulo em nível baixo |
| 8 | BL | GP22 via 1 kΩ apenas se for entrada lógica ativa em 3,3 V | 29 | Comando opcional da iluminação |

Embora os pinos se chamem SCL e SDA, o módulo usa **SPI**. Deixe o GP16 sem conexão. Ele está reservado como entrada SPI0 RX e o visor opera apenas com escrita. Comece com fios curtos, preferencialmente até 10 cm. Mantenha a lógica em 3,3 V. A faixa de alimentação de 3 a 5 V do anúncio não garante tolerância a 5 V nos GPIOs do Pico.

### Antes de conectar BL

A foto só informa que BL corresponde à luz de fundo. Peça ao vendedor a especificação de BL, incluindo polaridade, tensão, corrente e presença de driver na placa.

- **Se BL for uma entrada lógica ativa em alto e compatível com 3,3 V**, ligue GP22 a BL por um resistor em série de 1 kΩ. O firmware eleva GP22 depois do primeiro quadro e o desativa em OFF e por inatividade.
- **Se BL alimentar os LEDs diretamente**, use um driver com corrente limitada conforme a ficha do módulo. Ligue GP22 apenas à entrada de habilitação compatível do driver. Verifique o orçamento de corrente da alimentação de 3,3 V do conjunto. O resistor sugerido para sinal lógico não dimensiona a alimentação dos LEDs.
- **Enquanto a função elétrica for desconhecida**, deixe BL desconectado e valide o Pico pela USB. A tela pode permanecer escura. Não aplique 5 V ou a saída de um GPIO diretamente ao BL para tentar acendê-la.

### Teclado

O teclado mantém todas as conexões do [projeto inicial](README.md#matriz-de-4--10). Cada botão conecta uma linha a uma coluna. A placa deve permanecer sem alimentação durante a montagem.

| Linha | GP6 | GP7 | GP8 | GP9 | GP10 | GP11 | GP12 | GP13 | GP14 | GP15 |
|---|---|---|---|---|---|---|---|---|---|---|
| GP2 | A | B | C | D | E | F | 7 | 8 | 9 | ÷ |
| GP3 | GSB | GTO | HEX | DEC | OCT | BIN | 4 | 5 | 6 | × |
| GP4 | R/S | SST | R↓ | x⇄y | BSP | ENTER | 1 | 2 | 3 | − |
| GP5 | ON | f | g | STO | RCL | livre | 0 | . | CHS | + |

## Instalação e teste de bancada

1. **Faça backup antes de instalar o UF2.** A imagem substitui toda a flash, inclusive os arquivos e a memória salva. Abra S1 para cortar a alimentação externa. Com o Pico desconectado, segure BOOTSEL, conecte o cabo USB e solte o botão. Copie apenas [Pico-16C-NV3007.uf2](Pico-16C-NV3007.uf2) para RPI-RP2. A imagem Pico-16C.uf2 é para o OLED antigo.
2. Em uma instalação nova, espere ver HEX 16 2C e 0. Sem visor ou sem teclado, abra a porta serial USB com envio imediato por caractere. Digite `FFd` sem Enter para ver 255 na base decimal. A saída USB funciona sem retorno do display.
3. Envie `!` pela serial, sem Enter, para testar a tela. Deve aparecer uma moldura clara de um pixel em todos os lados, com faixas vermelha, verde e azul, nessa ordem. A próxima tecla volta à calculadora e executa sua função.
4. Se o painel estiver invertido, defina `FLIP = True` em [nv3007.py](firmware/nv3007.py). Se vermelho e azul estiverem trocados, defina `BGR = True`. Se houver ruído ou falhas, encurte os fios e reduza `SPI_HZ` para `8_000_000`. Copie os arquivos da forma descrita abaixo. Se faltarem linhas, confira o deslocamento e a sequência de inicialização com o fornecedor.

### Atualização sem regravar a flash inteira

Em um Pico que já use MicroPython 1.27, feche o terminal serial e execute no diretório do projeto. Faça backup dos três arquivos de mesmo nome antes de substituí-los. O comando mantém o arquivo de estado da calculadora.

```sh
python3 -m pip install mpremote
mpremote fs cp firmware/calc.py :calc.py + fs cp firmware/nv3007.py :nv3007.py + fs cp firmware/main.py :main.py + reset
```

## Caixa e dimensões

O [desenho A4](Painel-16C.pdf) propõe uma frente de **174 × 106 mm**. Imprima em tamanho real, sem ajuste à página, e confira a barra de 50 mm com uma régua antes de usar o desenho para posicionamento.

| Elemento | Dimensões horizontais em mm |
|---|---|
| Placa do TFT, segundo o anúncio | 78 × 25,9 × 6 |
| Área ativa do TFT | 64,14 × 21,28 |
| Abertura preliminar sugerida | 66 × 23, com a tela centralizada na abertura |
| Botões comuns no estudo | 13,2 × 11,5 |
| Distância entre centros das teclas | 16,4 na horizontal e 16,6 na vertical |

O desenho centraliza a área ativa por aproximação. Confirme sua posição em relação às bordas e meça os centros dos dois furos na peça real. Reserve espaço extra para a solda, os oito contatos, o cabo USB e o raio de curvatura dos fios. A espessura anunciada de 6 mm por si só não determina a profundidade da caixa. Apoie a placa pelas bordas ou por espaçadores, evitando pressão sobre o vidro e o cabo flexível.

## Implementação e validação

O driver atualiza separadamente o cabeçalho, X e o rodapé. Um buffer RGB565 de 59.920 bytes atende às três regiões. O modo inicial é SPI0, modo 0, até 20 MHz. A memória interna do controlador é maior que a área visível. O perfil padrão usa MADCTL 0x60 e deslocamento vertical de 14 pixels. A orientação oposta usa 0xA0 e 12 pixels.

O teste [tft.mjs](tests/tft.mjs) inicializa o UF2 no RP2040js, injeta uma tecla pela matriz e as demais pela serial, verifica comandos, endereços, volumes de dados e cores e permite reconstruir as telas. Execute após instalar as dependências de teste do [README](README.md).

```sh
node tests/tft.mjs ./bootrom.mjs ./visor-
convert visor-hex.ppm visor-nv3007.png
python3 tools/painel.py
python3 -m pip install reportlab
python3 tools/painel_pdf.py
```

O gerador de PDF usa as fontes DejaVu Sans em Linux. A simulação verifica os dados transmitidos pelo Pico. Ainda é preciso confirmar a orientação, o circuito BL e a inicialização com a revisão física vendida pela GoldenMorning.

**Fontes técnicas.** As dimensões e a numeração do conector vêm das fotos fornecidas. Os valores dos registradores foram confrontados com o [perfil NV3007_PANEL_279 para o Pico](https://github.com/gavinlyonsrepo/displaylib_16bit_PICO/blob/ab7bb1318635d2b37b057196b81443d15ba21a4a/src/displaylib_16/nv3007.cpp), a [tabela de rotações e deslocamentos](https://github.com/gavinlyonsrepo/displaylib_16bit_PICO/blob/ab7bb1318635d2b37b057196b81443d15ba21a4a/extra/doc/nv3007/README.md) e outra [implementação MicroPython](https://github.com/fangtimmy/micropython_nv3007/blob/main/nv3007.py).
