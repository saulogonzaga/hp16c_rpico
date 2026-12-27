// node tests/pico.mjs ./bootrom.mjs  (rp2040js 1.4.4)
import { Simulator, USBCDC, ConsoleLogger, LogLevel } from 'rp2040js';
import { pathToFileURL } from 'node:url';
import { readFileSync } from 'node:fs';
import assert from 'node:assert/strict';

const { bootromB1 } = await import(pathToFileURL(process.argv[2]));
const image = readFileSync(new URL('../Pico-16C.uf2', import.meta.url));
const flash = new Uint8Array(2 * 1024 * 1024);
for (let i = 0; i < image.length; i += 512) {
  flash.set(image.subarray(i + 32, i + 288), image.readUInt32LE(i + 12) - 0x10000000);
}

// O simulador lê a flash por XIP, mas não implementa gravação por SSI.
// Modelamos o nível da FIFO RX, a seleção do chip e os comandos de escrita.
function modelFlash(rp) {
  const ssi = rp.peripherals[0x18000], io = rp.peripherals[0x40018];
  const ioRead = io.readUint32.bind(io);
  const read = ssi.readUint32.bind(ssi), write = ssi.writeUint32.bind(ssi);
  let rx = 0, bytes = [];
  io.readUint32 = off => off === 28 ? 0 : ioRead(off);
  ssi.readUint32 = off => {
    if (off === 36) return rx;
    if (off === 96 && rx) rx--;
    return read(off);
  };
  ssi.writeUint32 = (off, v) => {
    if (off === 96) { rx++; bytes.push(v & 255); }
    write(off, v);
  };
  io.writeUint32 = off => {
    if (off !== 12) return;
    if (bytes.length >= 4) {
      const [cmd, a, b, c, ...data] = bytes;
      const addr = (a << 16) | (b << 8) | c;
      if (cmd === 0x20) rp.flash.fill(255, addr, addr + 4096);
      if (cmd === 0x02) {
        assert.equal(data.length, 256);
        data.forEach((v, i) => rp.flash[addr + i] &= v);
      }
    }
    rx = 0;
    bytes = [];
  };
}

function boot(restoring) {
  const sim = new Simulator(), rp = sim.rp2040;
  rp.loadBootrom(bootromB1);
  rp.logger = new ConsoleLogger(LogLevel.Error);
  rp.flash.set(flash);
  modelFlash(rp);
  const serial = new USBCDC(rp.usbCtrl);
  let text = '', start = 0, frames = 0, bytes = 0;
  serial.onSerialData = data => {
    text += Buffer.from(data).toString();
    process.stdout.write(data);
    assert(!/Falha|Traceback|INVALIDO/.test(text));
    if (restoring && text.includes('DEC 08 UNS 255   ON')) process.exit(0);
    if (!restoring && text.includes('DEC 08 UNS 255   OFF')) {
      assert(text.includes('DEC 16 2C 5   ON'));
      assert(text.includes('DEC 08 2C -1   ON'));
      flash.set(rp.flash.subarray(0, flash.length));
      setImmediate(() => { sim.stop(); boot(true); });
    }
  };
  const bus = rp.i2c[0];
  bus.onConnect = addr => { bytes = 0; bus.completeConnect(addr === 0x3c); };
  bus.onWriteByte = () => { bytes++; bus.completeWrite(true); };
  bus.onStop = () => {
    if (bytes === 1025) {
      if (!start) start = sim.clock.nanos;
      if (++frames === 6) {
        for (const ch of '8fshFFdf3p') serial.sendSerialByte(ch.charCodeAt(0));
      }
    }
    bus.completeStop();
  };
  const keys = [27, 25, 28, 39, 13]; // 2 ENTER 3 + DEC
  for (let i = 6; i <= 15; i++) rp.gpio[i].setInputValue(true);
  for (let row = 0; row < 4; row++) {
    rp.gpio[2 + row].addListener(state => {
      if (!start || restoring) return;
      const dt = (sim.clock.nanos - start) / 1e6;
      const key = keys[Math.floor(dt / 220)];
      for (let col = 0; col < 10; col++) {
        const down = key === row * 10 + col && state === 0 && dt % 220 < 110;
        rp.gpio[6 + col].setInputValue(!down);
      }
    });
  }
  rp.core.PC = 0x10000000;
  sim.execute();
}
setTimeout(() => { throw Error('Tempo limite de simulação'); }, 90000);
boot(false);
