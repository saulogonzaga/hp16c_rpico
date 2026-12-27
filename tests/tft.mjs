// Reconstrói as janelas RGB565 escritas pelo UF2 real via SPI0.
import { Simulator, USBCDC, ConsoleLogger, LogLevel } from 'rp2040js';
import { pathToFileURL } from 'node:url';
import { readFileSync, writeFileSync } from 'node:fs';
import assert from 'node:assert/strict';

const { bootromB1 } = await import(pathToFileURL(process.argv[2]));
const image = readFileSync(new URL('../Pico-16C-NV3007.uf2', import.meta.url));
const sim = new Simulator(), rp = sim.rp2040;
rp.loadBootrom(bootromB1);
rp.logger = new ConsoleLogger(LogLevel.Error);
for (let i = 0; i < image.length; i += 512) {
  rp.flash.set(image.subarray(i + 32, i + 288), image.readUInt32LE(i + 12) - 0x10000000);
}
const serial = new USBCDC(rp.usbCtrl);
let text = '', start = 0, step = 0;
serial.onSerialData = data => {
  process.stdout.write(data);
  text += Buffer.from(data).toString();
  assert(!/Falha|Traceback|INVALIDO/.test(text));
};
const spi = rp.spi[0];
const pixels = Buffer.alloc(428 * 142 * 2);
let cmd, data = [], row, limit, strips = 0;
const regs = new Map();
const transferred = sim.clock.createAlarm(() => spi.completeTransmit(0));
spi.onTransmit = byte => {
  assert.equal(rp.gpio[17].value, 0);
  if (rp.gpio[20].value === 0) {
    cmd = byte;
    data = [];
  } else data.push(byte);
  transferred.schedule(8e9 / spi.clockFrequency);
};
rp.gpio[17].addListener(state => {
  if (state !== 1 || cmd === undefined) return;
  if (cmd === 0x2a) assert.deepEqual(data, [0, 0, 1, 171]);
  if (cmd === 0x2b) {
    row = (data[0] << 8 | data[1]) - 14;
    limit = (data[2] << 8 | data[3]) - 14;
    assert.equal(new Map([[0, 35], [36, 105], [106, 141]]).get(row), limit);
  }
  if (cmd === 0x2c) {
    assert.equal(data.length, (limit - row + 1) * 856);
    pixels.set(data, row * 856);
    strips++;
  } else regs.set(cmd, data);
  cmd = undefined;
});
function save(name) {
  const out = Buffer.alloc(428 * 142 * 3);
  for (let k = 0; k < pixels.length / 2; k++) {
    const v = pixels.readUInt16BE(2 * k);
    out[3*k] = (v >> 11) * 255 / 31;
    out[3*k+1] = ((v >> 5) & 63) * 255 / 63;
    out[3*k+2] = (v & 31) * 255 / 31;
  }
  if (process.argv[3]) writeFileSync(process.argv[3] + name + '.ppm',
    Buffer.concat([Buffer.from('P6\n428 142\n255\n'), out]));
}
rp.gpio[22].addListener(state => {
  if (state !== 1 || start) return;
  assert.equal(strips, 3);
  assert.equal(spi.spiMode, 0);
  assert.equal(spi.dataBits, 8);
  assert.deepEqual(regs.get(0x36), [0x60]);
  assert.deepEqual(regs.get(0x3a), [5]);
  assert.deepEqual(regs.get(0xa0), [43, 36, 0]);
  assert(regs.has(0x11) && regs.has(0x29));
  save('reset');
  start = sim.clock.nanos;
});
for (let i = 6; i <= 15; i++) rp.gpio[i].setInputValue(true);
// O primeiro F vem da matriz. O restante vem da interface USB.
const actions = [
  ['Fd', 'DEC 16 2C 255', 'decimal'],
  ['h0fs', 'HEX 64 2C', 'largura'],
  ['1234567890ABCDEF', '1234567890ABCDEF', 'hex'],
  ['b', 'BIN 64 2C', 'bin'],
  ['!', null, 'teste'],
];
rp.gpio[2].addListener(state => {
  if (!start) return;
  const elapsed = (sim.clock.nanos - start) / 1e6;
  rp.gpio[11].setInputValue(!(elapsed < 100 && state === 0));
  if (state !== 0 || elapsed < 200) return;
  if (step === 0) assert(text.includes('HEX 16 2C F '));
  if (step > 0) {
    const [, match, name] = actions[step - 1];
    if (match && !text.includes(match)) return;
    save(name);
  }
  if (step === actions.length) {
    assert.equal(pixels.readUInt16BE(0), 0xef9e);
    for (const [x, color] of [[50, 0xf800], [200, 0x07e0], [400, 0x001f]]) {
      assert.equal(pixels.readUInt16BE((70 * 428 + x) * 2), color);
    }
    console.log('SPI OK', strips, 'faixas');
    process.exit(0);
  }
  for (const ch of actions[step++][0]) serial.sendSerialByte(ch.charCodeAt(0));
});
setTimeout(() => { throw Error('Tempo limite. Faixas enviadas ' + strips); }, 120000);
rp.core.PC = 0x10000000;
sim.execute();
