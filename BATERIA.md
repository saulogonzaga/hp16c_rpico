# Bateria e recarga USB-C

[Esquema A4 para impressão](Alimentacao-16C.pdf) · [Montagem do TFT e teclado](MONTAGEM-NV3007.md) · [Início](README.md)

O módulo BQ24074 alimenta a calculadora pela saída **Load Out** e gerencia a carga de uma célula protegida. Com uma fonte USB-C adequada, a calculadora pode funcionar durante a carga. A chave física S1 desliga o ramo do Pico sem interromper a recarga da bateria.

![Esquema de alimentação, ajuste de corrente e polaridade do diodo](alimentacao.png)

## Componentes da versão portátil

| Ref. | Quantidade | Especificação |
|---|---:|---|
| B1 | 1 | [Adafruit #2011](https://www.adafruit.com/product/2011), bateria protegida 1S de 3,7 V nominais, 4,2 V em carga plena, 2.000 mAh, JST-PH de duas vias |
| U1 | 1 | [Adafruit #4755](https://www.adafruit.com/product/4755), carregador BQ24074 com USB-C e gerenciamento do caminho de alimentação |
| S1 | 1 | Chave deslizante SPST de retenção, capacidade mínima de 1 A em 5 V CC |
| D1 | 1 | Schottky 1N5819 de 1 A, externo ao Pico, com faixa do cátodo voltada para VSYS |
| J1 | 1 | Chicote JST-PH de duas vias para a saída Load Out, com contatos isolados |
| Fonte | 1 | Fonte USB-C de 5 V com capacidade de 2 A e cabo compatível |
| Fixação | 1 conjunto | Espaçadores para o módulo, fios flexíveis, isolamento termorretrátil e suporte sem compressão para a bateria |

Este projeto usa os dois conectores USB em funções distintas. O USB-C de U1 recarrega B1. O micro-USB do Pico serve para programação, console e alimentação de bancada. A ligação de alimentação não exige GPIOs adicionais ou alterações nos arquivos UF2.

## Configuração de U1

1. Retire a bateria e todos os cabos. Identifique os jumpers de **corrente de carga** pelos valores impressos na placa #4755. Os jumpers EN1 e EN2 ajustam o limite de entrada e permanecem de fábrica.
2. Abra a trilha do jumper de **1,0 A** e feche somente o de **0,5 A** com solda. Deixe o de **1,5 A** aberto. Verifique visualmente e com multímetro se não há curto ou duas pontes simultâneas. Se a serigrafia diferir, consulte o [guia da revisão](https://learn.adafruit.com/adafruit-bq24074-universal-usb-dc-solar-charger-breakout/pinouts) antes de prosseguir.
3. Com 500 mA, a taxa nominal da bateria selecionada é 0,25 C. O quociente 2.000 mAh / 500 mA dá 4 h. A recarga completa de uma célula descarregada costuma levar mais tempo devido à fase final de tensão constante, à temperatura e ao consumo da carga. A autonomia precisa ser medida com o TFT e o brilho definitivos.

## Fiação

| Origem | Destino |
|---|---|
| B1, conector original | **LiPo Batt** de U1, verificando positivo e negativo |
| U1, **Load Out +** | Entrada de S1 |
| Saída de S1 | Ânodo de D1, lado sem faixa |
| Cátodo de D1, lado com faixa | **VSYS**, pino físico **39** do Pico |
| U1, **Load Out −** | **GND**, pino físico **38** do Pico |
| Pico, 3V3 OUT, pino 36 | VDD do TFT de 3,3 V |
| Pico, GND, pino 23 | GND do TFT |

A saída de U1 acompanha a bateria quando a fonte externa está ausente e chega a aproximadamente 4,4 V quando há alimentação externa. O regulador do Pico recebe essa energia em VSYS, descontada a queda de D1. O diodo externo e o diodo da placa separam as duas fontes de acordo com a [seção 4.5 do datasheet do Pico, figura 16](https://datasheets.raspberrypi.com/pico/pico-datasheet.pdf).

**Não una VBUS a VSYS. Nunca injete a saída do carregador ou a bateria em 3V3 OUT, VBUS ou nos GPIOs.** Evite trocar os conectores JST de carga e bateria. Confirme a polaridade com multímetro antes de encaixar a célula. Conectores mecanicamente iguais podem ter polaridade invertida.

## Caixa e temperatura

A referência B1 mede cerca de 60 × 36 × 7 mm, sem contar a folga para o cabo. Reserve um compartimento próprio atrás do teclado e posicione U1 junto à borda, com o USB-C acessível e os LEDs visíveis. Mantenha o carregador separado da célula e ventilado. Use espaçadores isolantes para afastar a bateria das soldas, parafusos e bordas. Não dobre, aperte nem perfure a célula. Verifique a espessura real com fios, conectores e chaves antes de fechar a caixa. O [painel em escala](Painel-16C.pdf) dimensiona somente a frente.

A referência #2011 não traz termistor integrado. O circuito de proteção da bateria não monitora a temperatura de carga. Para monitoramento térmico, a placa #4755 aceita um NTC de 10 kΩ conforme a documentação do fabricante. Não carregue sem supervisão. Pare imediatamente diante de calor anormal, odor, inchaço ou dano no isolamento.

## Verificação em bancada

- [ ] Com tudo desligado, conferir polaridade do JST, orientação de D1, chave aberta e ausência de curto entre positivo e terra.
- [ ] Com o Pico desconectado, ligar U1 ao USB-C e medir OUT em relação a GND. Confirmar tensão de até cerca de 4,4 V. Desconectar a fonte.
- [ ] Conectar B1 ao módulo. Com S1 fechada e sem o Pico, conferir a polaridade da tensão após D1. Desconectar B1 antes de finalizar a fiação.
- [ ] Conectar o Pico, usar apenas B1 e fechar S1. Conferir 3,3 V no pino 36 antes de ligar o TFT. Desligar tudo para conectar o visor. Verificar o [circuito BL](MONTAGEM-NV3007.md#antes-de-conectar-bl) e manter a carga externa total no 3V3 OUT abaixo de 300 mA, conforme o manual do Pico.
- [ ] Com a calculadora funcionando, conectar e retirar o USB-C de U1. Conferir se a pilha RPN é preservada e se não há reinicialização. Observar tensão, corrente e temperatura durante uma carga supervisionada.
- [ ] Verificar os LEDs de U1. PGOOD indica entrada válida e CHG aceso indica carga em curso. CHG apagado também pode indicar carga desativada.
- [ ] Pressionar ON para salvar o estado, aguardar o visor apagar e abrir S1 com o micro-USB do Pico desconectado. Verificar que o Pico desliga e que a bateria ainda pode ser carregada via USB-C.

O apagamento automático do visor depois de três minutos mantém o Pico alimentado e o estado em RAM. Para guardar a calculadora, salve com ON enquanto o visor estiver aceso e desligue pela chave. Com o micro-USB conectado ao Pico, S1 sozinha não o desliga.

**Estado de validação:** projeto elétrico revisado com base nas fichas técnicas. A montagem, o comportamento térmico, a autonomia e a transição entre fontes ainda precisam de ensaio físico.
