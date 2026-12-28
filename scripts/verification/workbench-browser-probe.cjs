const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const { createRequire } = require('node:module');
const dir = process.argv[2];
const endpoint = { value: '', form: { addEventListener() {} } };
const status = {};
const MessagePack = createRequire(__filename)(path.join(dir, 'msgpack.min.js'));
const window = { main() {} };
const context = {window, MessagePack, location: {protocol: 'http:', hostname:'127.0.0.1', search:''},
    document:{querySelector: id => id === '#endpoint' ? endpoint : status},
    URLSearchParams, URL, Uint8Array, Int8Array, Number, console};
vm.runInNewContext(fs.readFileSync(path.join(dir, 'browser.js'), 'utf8'), context);
const codec = window.tenioMessagePack;
const ws = new WebSocket('ws://127.0.0.1:'+ process.argv[3] + '/');
ws.binaryType = 'arraybuffer';
let sent = false; let done = false;
const timeout = setTimeout(() => { console.error('Browser protocol timeout'); process.exit(1); }, 20000);
ws.onopen = () => ws.send(codec.login(1, 'action', 'login'));
ws.onerror = e => { console.error('WebSocket failure', e); process.exit(1); };
ws.onclose = () => { if (!done) { console.error('Unexpected WebSocket close'); process.exit(1); } };
ws.onmessage = event => {
    const frame = new Int8Array(event.data);
    if(frame[0] !== 1) { console.error('Incorrect MessagePack frame'); process.exit(1); }
    const state = codec.snapshot(frame,'revision','cells','error',48);
    if (!state || state.error) { console.error('Invalid snapshot', state); process.exit(1); }
    if (!sent) {
        if (state.revision !== 0) { console.error('Incorrect initial revision'); process.exit(1); }
        sent = true; ws.send(codec.update(1,'op',1,'cell',0));
    } else if (state.revision === 2) {
        if (state.cells[0] !== 1 || state.cells[1] !== 1) { console.error('Incorrect final state'); process.exit(1); }
        done = true; clearTimeout(timeout); console.log('WEB_MESSAGEPACK_PASS revision=2'); ws.close();
    }
};
