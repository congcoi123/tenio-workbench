import { strict as assert } from 'node:assert';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { materialize, recipes, slugify } from '../assets/materialize.js';
import { createZip } from '../assets/zip.js';

const output = process.argv[2];
const manifest = JSON.parse(await readFile(new URL('../templates/manifest.json', import.meta.url), 'utf8'));
const desired = new Map([
    ['standalone', 'tenio-runtime'], ['spring-boot', 'tenio-spring-boot-starter'],
    ['micronaut', 'tenio-micronaut'], ['quarkus', 'tenio-quarkus'], ['vertx', 'tenio-vertx']
]);
assert.deepEqual(Object.keys(manifest.runtimes), [...desired.keys()]);
if (output) { await mkdir(output, { recursive: true }); }
let count = 0;
for (const mode of Object.keys(recipes)) {
    for (const [runtime, artifact] of desired) {
        const title = `${recipes[mode].title} ${runtime}`;
        const javaPackage = `${recipes[mode].packageName}.verify`;
        const slug = slugify(title);
        const files = materialize(manifest, mode, runtime, title, javaPackage);
        const root = `${slug}/`;
        const file = (name) => files[root + name];
        const pom = file('server/pom.xml');
        assert.ok(pom.includes(`<artifactId>${artifact}</artifactId>`));
        assert.ok(pom.includes('<version>${tenio.version}</version>'));
        assert.ok(file('pom.xml').includes('<tenio.version>2.0.0</tenio.version>'));
        assert.ok(file('pom.xml').includes('<tenio.sdk.version>1.0.1</tenio.sdk.version>'));
        assert.ok(file('client-desktop/pom.xml').includes('<version>${tenio.sdk.version}</version>'));
        const config = file('config/server.xml');
        assert.ok(config.includes('<Server schemaVersion="2">'));
        assert.ok(config.includes('provider="nio-tcp"') && config.includes('provider="netty-websocket"'));
        assert.ok(!config.includes('<Sockets>') && !config.includes('<Workers>'));
        const handler = file(`server/src/main/java/${javaPackage.replaceAll('.', '/')}/server/ConnectionHandler.java`);
        assert.ok(handler.includes('ConnectionAdmission<DataCollection>') && handler.includes('admission.isRefused()'));
        assert.ok(handler.includes('api().login(identity, connection)'));
        for (const [name, content] of Object.entries(files)) {
            assert.ok(!name.includes('@PACKAGE_PATH@'));
            assert.ok(!name.startsWith(root + 'desktop/') && !name.startsWith(root + 'web/'));
            if (!name.endsWith('msgpack.min.js')) {
                assert.ok(!/@[A-Z_]{2,}@/.test(content) || name.includes('/guides/') || name.includes('/references/') || name.includes('/.agents/'), `Unresolved template token: ${name}`);
            }
        }
        const zip = createZip(files);
        assert.ok(zip.size > 0);
        if (output) { await writeFile(resolve(output, slug + '.zip'), Buffer.from(await zip.arrayBuffer())); }
        count++;
    }
}
console.log(`Verified ${count} actual starter ZIPs (3 recipes × 5 server modes).`);
