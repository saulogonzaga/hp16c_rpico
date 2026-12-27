# 16C · Calculadora RPN de programador

Calculadora RPN inspirada na HP-16C, com Raspberry Pi Pico RP2040, teclado de 39 teclas, TFT de 2,79″ e recarga USB-C. O simulador e o firmware executam o mesmo [núcleo de cálculo](firmware/calc.py), desenvolvido sem usar a ROM da HP.

![Painel proposto com o TFT NV3007 e o teclado de 39 teclas](painel.png)

| Para começar | Arquivos |
|---|---|
| Testar sem placa | [Simulador offline](16C.html) · Baixe o HTML e abra em um navegador com WebAssembly |
| Montar o Pico com TFT | [Guia NV3007 e teclado](MONTAGEM-NV3007.md) · [Painel A4 em escala real](Painel-16C.pdf) |
| Instalar bateria e carregador | [Componentes e testes](BATERIA.md) · [Esquema de alimentação em PDF](Alimentacao-16C.pdf) |
| Gravar o Pico ou Pico H original | [UF2 para TFT NV3007](Pico-16C-NV3007.uf2) · [UF2 para OLED SSD1306](Pico-16C.uf2) |

No GitHub, use **Download raw file** para baixar arquivos individuais. Faça backup antes de gravar o UF2. Cada imagem substitui os 2 MiB da flash, incluindo o estado salvo da calculadora.

## Alimentação portátil

A bateria protegida de 3,7 V e 2.000 mAh liga-se ao **Adafruit BQ24074 #4755**, configurado para 500 mA. A saída Load Out passa por uma chave e um diodo Schottky 1N5819 até VSYS, pino físico 39. A carga continua com a chave aberta. A porta USB-C do carregador e o micro-USB de programação do Pico são independentes.

Confira a [polaridade e o ajuste dos jumpers](BATERIA.md) antes de ligar a célula. A autonomia e a temperatura em carga ainda precisam ser medidas no protótipo.

## Qual placa usar?

**Para uma calculadora dedicada, escolha o Raspberry Pi Pico original com RP2040.** Ele expõe 26 GPIOs e a versão TFT usa 14 para a matriz e seis para o visor, com GP16 reservado para RX sem conexão. A versão OLED usa 16 GPIOs. A memória é suficiente para a pilha, os registradores, o programa e o buffer de vídeo. A instalação por USB com BOOTSEL facilita a primeira montagem. O Pico H já vem com os pinos soldados.

**O ESP32-S3 é uma boa opção se você pretende integrar Wi-Fi ou Bluetooth LE** para sincronizar programas ou enviá-los pelo celular. O código inclui uma pinagem alternativa para o ESP32-S3-DevKitC-1. Os rádios ficam fora do escopo deste firmware. A designação “ESP32-S” também aparece em módulos com o ESP32 clássico. Confira a identificação impressa no módulo antes de ligar os fios. A pinagem do S3 pode conflitar com a flash de outros ESP32.

A tecla ON salva o estado e apaga o visor. A chave S1 corta a alimentação do módulo para o Pico. Para desligar completamente a calculadora, desconecte também o micro-USB do Pico.

## Instalação no Pico com o OLED SSD1306 opcional

**A imagem [Pico-16C.uf2](Pico-16C.uf2) regrava os 2 MiB de flash, incluindo o sistema de arquivos.** Faça backup de qualquer arquivo que queira preservar. Use a imagem somente no Pico ou Pico H original com RP2040 e 2 MiB.

1. Desconecte a placa. Segure BOOTSEL, conecte um cabo USB de dados e solte o botão.
2. Copie o arquivo UF2 para a unidade RPI-RP2. A placa reinicia automaticamente.
3. O OLED deve mostrar `HEX 16 2C` e `0`. Sem OLED, a interface serial continua disponível. Para detectar um visor conectado depois, reinicie a placa.

### Teste pela USB sem soldar

Abra a porta serial USB do Pico em um terminal a 115200, com envio imediato por caractere. A interface USB CDC do Pico aceita esse ajuste. Digite **`FF 1+d`** com um único espaço e sem pressionar Enter ao final. A saída deve terminar em `DEC 16 2C 256`. O espaço duplica X e prepara a entrada do segundo operando.

| Entrada serial | Tecla |
|---|---|
| 0–9, A–F maiúsculas | Dígitos |
| Espaço ou retorno CR | ENTER |
| + − * / | Operações, usando o hífen ASCII para subtração |
| h d o b | HEX DEC OCT BIN |
| f g | Prefixos laranja e azul |
| s r n p | STO RCL CHS ON |
| Backspace | BSP |

O Pico envia o estado a cada tecla. Ctrl+C interrompe o programa e abre o REPL do MicroPython. Reinicie o Pico para retomar a calculadora.

### Atualização por arquivos e alternativa ESP32-S3

Para atualizar o OLED em uma placa com MicroPython 1.27, selecione `SCREEN = "SSD1306"` em firmware/main.py e copie os três arquivos abaixo com Thonny ou mpremote. Para o TFT use o [guia próprio](MONTAGEM-NV3007.md). Isso substitui os arquivos de mesmo nome. Faça backup deles e feche o terminal serial antes de copiar. No ESP32-S3, instale primeiro o [MicroPython para sua placa](https://micropython.org/download/ESP32_GENERIC_S3/). A imagem UF2 deste projeto é exclusiva do Pico.

```sh
python3 -m pip install mpremote
mpremote fs cp firmware/calc.py :calc.py + fs cp firmware/ssd1306.py :ssd1306.py + fs cp firmware/main.py :main.py + reset
```

## Montagem elétrica com OLED SSD1306

Use uma placa, um OLED **SSD1306 I²C 128×64** compatível com 3,3 V, 39 botões momentâneos normalmente abertos, fios, placa de ensaio e cabo USB de dados. Use os **números de GPIO**, que diferem dos números físicos do conector. Faça as ligações sem alimentação.

| Sinal | Pico RP2040 | Pino físico no Pico | ESP32-S3-DevKitC-1 |
|---|---|---|---|
| VCC do OLED | 3V3 OUT | 36 | 3V3 |
| GND do OLED | GND | 38 | GND |
| SDA | GP16 | 21 | GPIO8 |
| SCL | GP17 | 22 | GPIO9 |
| L0 a L3 em ordem | GP2, 3, 4, 5 | 4, 5, 6, 7 | GPIO4, 5, 6, 7 |
| C0 a C4 em ordem | GP6, 7, 8, 9, 10 | 9, 10, 11, 12, 14 | GPIO10, 11, 12, 13, 14 |
| C5 a C9 em ordem | GP11, 12, 13, 14, 15 | 15, 16, 17, 19, 20 | GPIO15, 16, 17, 18, 21 |

O endereço I²C padrão é `0x3C`. Para um módulo em `0x3D`, altere `ADDRESS` em [ssd1306.py](firmware/ssd1306.py) e instale por arquivos. Se o módulo não tiver resistores de pull-up, ligue SDA e SCL a 3,3 V com um resistor de 4,7 kΩ por sinal. Mantenha todos os GPIOs em 3,3 V.

### Matriz de 4 × 10

Cada botão fecha contato entre a linha e a coluna indicadas. Por exemplo, ligue o botão **ENTER entre GP4 e GP11** no Pico. Ele ocupa duas alturas no painel e usa um único contato. Deixe a posição L3/C5 aberta.

| | C0 | C1 | C2 | C3 | C4 | C5 | C6 | C7 | C8 | C9 |
|---|---|---|---|---|---|---|---|---|---|---|
| L0 | A | B | C | D | E | F | 7 | 8 | 9 | ÷ |
| L1 | GSB | GTO | HEX | DEC | OCT | BIN | 4 | 5 | 6 | × |
| L2 | R/S | SST | R↓ | x⇄y | BSP | ENTER | 1 | 2 | 3 | − |
| L3 | ON | f | g | STO | RCL | livre | 0 | . | CHS | + |

As colunas usam pull-ups internos. A varredura ativa uma linha em nível baixo por vez e mantém as outras como entradas. A filtragem exige 20 ms de estabilidade e a liberação das teclas entre comandos. Pressione e solte o prefixo f ou g antes da segunda tecla.

## Guia de uso

![Simulador após calcular FF + 1 e mudar para decimal](simulador.png)

A ordem da pilha é X, Y, Z, T. X aparece no visor. ENTER duplica X e permite sobrescrever a cópia ao digitar o próximo número. Operações binárias calculam Y operador X. A tecla f seleciona a legenda laranja e g seleciona a azul. No navegador, toque e solte Shift para f ou Ctrl para g. Esc limpa X. Use o botão Pilha para consultar os quatro níveis e o último X.

Cada exemplo parte do estado inicial HEX, 16 bits, complemento de dois.

| Sequência de teclas | Resultado |
|---|---|
| `F F ENTER 1 + DEC` | 256 |
| `8 f STO F F DEC` | −1 em 8 bits |
| `8 f STO F F DEC f 3` | 255 sem sinal |
| `8 f STO 7 F ENTER 1 + DEC` | −128 e indicador V |
| `F 0 ENTER 3 C f ×` | 30 hexadecimal, operação AND |
| `0 f STO 0 f − g 7 DEC` | 64 bits ligados, contados por #B |
| `A STO 2 5 RCL 2 +` | F hexadecimal |
| `f RCL 4 2 g OCT` | Raiz de 2 em FLOAT, com quatro casas |

- **Largura.** Digite o tamanho na base atual e pressione f STO (WSIZE). Zero seleciona 64 bits. Selecione DEC antes de digitar uma largura em decimal. A mudança de largura consome X, descarta bits excedentes e preenche novos bits com zeros.
- **Sinal.** f 1 ativa complemento de um, f 2 ativa complemento de dois e f 3 ativa o modo sem sinal. A troca reinterpreta os mesmos bits.
- **Janelas.** O OLED mostra oito dígitos grandes. Use f ENTER e um dígito de 0 a 7 para trocar o grupo de oito, ou g STO e g RCL para deslocar um dígito. A janela 0 contém os bits menos significativos.
- **Flags.** g 4, g 5 e g 6 seguidos do índice ligam, desligam ou testam uma flag. As flags 0–2 são livres, 3 exibe zeros à esquerda, 4 é C e 5 é V. Em soma e subtração, C indica transporte ou empréstimo. V indica resultado fora da faixa.
- **Persistência.** No hardware, pressione ON para salvar pilha, programa, registradores, flags e configuração em `16c-state.json` antes de tirar a alimentação. Aguarde o visor apagar. O apagamento automático após três minutos preserva a RAM sem gravar a flash. ON volta a acender o visor. No navegador, fechar ou reiniciar a página descarta a sessão.

### Programa para elevar ao quadrado

1. Pressione `g R/S` para entrar em programação. Se quiser apagar o programa anterior, use `f R↓` nesse modo.
2. Grave `ENTER ×`. Pressione `g R/S` para voltar ao cálculo.
3. Digite `DEC 7 R/S`. O visor deve mostrar 49.

SST avança um passo. No editor, g SST volta um passo e BSP remove a instrução atual. Use g GTO seguido de 0–F para inserir um rótulo, GTO para saltar e GSB para chamar uma sub-rotina. g GSB retorna. Testes falsos pulam uma instrução. Qualquer tecla interrompe um programa em execução.

## Escopo e validação

Esta versão implementa o conjunto principal de operações RPN, lógicas, rotações com e sem carry, máscaras, aritmética de palavra dupla, registradores, testes e programação. Há diferenças em relação à HP-16C histórica.

- A memória tem 16 registradores diretos, um índice e 203 passos independentes. A original dividia a memória entre dados e programa.
- FLOAT usa o ponto flutuante nativo do MicroPython. A volta ao modo inteiro trunca em direção a zero. As conversões especiais de mantissa e expoente da HP, a precisão decimal original e todas as convenções de flags e erros não foram reproduzidas integralmente.
- As imagens do Pico foram executadas no RP2040js. O teste do OLED inclui I²C, teclado, USB e escrita de flash. O teste do TFT inclui SPI, teclado, USB e o padrão de cores. A versão web passou por testes offline no Chromium. Ainda falta validação elétrica em placas reais. A opção ESP32-S3 é uma pinagem alternativa sem teste em hardware ou emulador.

## Testes e reconstrução

Execute no diretório do projeto. O uso dos arquivos prontos dispensa estas dependências.

```sh
python3 -m unittest discover -s tests
python3 -m pip install littlefs-python==0.19.2 playwright
npm install --no-save @micropython/micropython-webassembly-pyscript@1.27.0 rp2040js@1.4.4
python3 tools/uf2.py
python3 tools/web.py
python3 -m playwright install chromium
python3 tests/browser.py
curl -fsSL https://raw.githubusercontent.com/wokwi/rp2040js/main/demo/bootrom.ts -o bootrom.mjs
node tests/pico.mjs ./bootrom.mjs
node tests/tft.mjs ./bootrom.mjs
```

O gerador de UF2 verifica o SHA-256 do firmware base e relê os arquivos da partição LittleFS. Também aceita um caminho local para o [UF2 oficial 1.27.0](https://micropython.org/resources/firmware/RPI_PICO-20251209-v1.27.0.uf2). O arquivo bootrom.mjs é usado somente no teste com RP2040js. O teste do navegador gera a captura de tela.

Para gerar novamente a folha de alimentação no Linux com DejaVu Sans, execute `python3 -m pip install reportlab`, `python3 tools/alimentacao_pdf.py` e `pdftoppm -png -scale-to 1120 -singlefile Alimentacao-16C.pdf alimentacao`.

## Referências

[HP-16C no Museum of HP Calculators](https://www.hpmuseum.org/hp16.htm) · [Raspberry Pi Pico](https://www.raspberrypi.com/products/raspberry-pi-pico/) · [ESP32-S3-DevKitC-1](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32s3/esp32-s3-devkitc-1/user_guide.html) · [MicroPython para Pico](https://micropython.org/download/RPI_PICO/)

O interpretador MicroPython é redistribuído sob a [licença MIT](LICENSE-MicroPython.txt). Consulte também os [avisos dos componentes](licencas/).
