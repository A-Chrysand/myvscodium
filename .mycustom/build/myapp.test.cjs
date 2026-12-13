const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { test } = require('node:test');
const { loadProfile, validateEnvironment, applyBranding, assertProduct, assertWindowsX64, pngFromIcon } = require('./myapp.cjs');

function sourceFixture(t) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'myvscodium-test-'));
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));
  const original = {
    nameShort: 'VSCodium',
    nameLong: 'VSCodium',
    applicationName: 'codium',
    updateUrl: 'https://example.invalid/official-updates',
    downloadUrl: 'https://example.invalid/official-downloads',
    win32VersionedUpdate: true,
    extensionsGallery: { serviceUrl: 'https://open-vsx.org/vscode/gallery' },
    extensionEnabledApiProposals: { example: ['terminalDataWriteEvent'] },
    win32ContextMenu: { x64: { clsid: 'upstream', preserved: true }, arm64: { clsid: 'unchanged' } }
  };
  fs.writeFileSync(path.join(root, 'product.json'), JSON.stringify(original));
  const iconRoot = path.join(root, 'resources/win32');
  fs.mkdirSync(iconRoot, { recursive: true });
  for (const name of ['code.ico', 'sessions.ico']) {
    fs.writeFileSync(path.join(iconRoot, name), 'original icon');
  }
  const titleRoot = path.join(root, 'src/vs/workbench/browser/media');
  fs.mkdirSync(titleRoot, { recursive: true });
  fs.writeFileSync(path.join(titleRoot, 'code-icon.svg'), '<svg/>');
  return { root, original, iconRoot, titleRoot };
}

const variants = require('./myapp.cjs').listVariants();
for (const variant of variants) {
  test(`${variant}: preserve upstream settings, replace all app icons and remove official updates`, t => {
    const fixture = sourceFixture(t);
    const profile = loadProfile(variant);
    const workflow = fs.readFileSync(path.join(__dirname, '../../.github/workflows', `ci-build-windows-myapp-${variant}.yml`), 'utf8');
    for (const [key, value] of Object.entries({ MYAPP_VARIANT: variant, APP_NAME: profile.name, BINARY_NAME: profile.name })) {
      assert.ok(workflow.split(/\r?\n/).includes(`  ${key}: ${value}`), `Workflow mismatch: ${variant} ${key}`);
    }
    applyBranding(fixture.root, profile);
    const actual = JSON.parse(fs.readFileSync(path.join(fixture.root, 'product.json'), 'utf8'));
    assertProduct(actual, profile.product);
    assert.deepEqual(actual.extensionsGallery, fixture.original.extensionsGallery);
    assert.deepEqual(actual.extensionEnabledApiProposals, fixture.original.extensionEnabledApiProposals);
    assert.equal(actual.win32ContextMenu.x64.preserved, true);
    assert.deepEqual(actual.win32ContextMenu.arm64, fixture.original.win32ContextMenu.arm64);
    for (const name of ['code.ico', 'sessions.ico']) {
      assert.ok(fs.readFileSync(path.join(fixture.iconRoot, name)).equals(profile.icon));
    }
    const svg = fs.readFileSync(path.join(fixture.titleRoot, 'code-icon.svg'), 'utf8');
    assert.match(svg, /^<svg xmlns="http:\/\/www\.w3\.org\/2000\/svg"/);
    const embedded = svg.match(/href="data:image\/png;base64,([^"]+)"/)[1];
    assert.ok(Buffer.from(embedded, 'base64').equals(profile.png));
    const firstProduct = fs.readFileSync(path.join(fixture.root, 'product.json'));
    applyBranding(fixture.root, profile);
    assert.ok(firstProduct.equals(fs.readFileSync(path.join(fixture.root, 'product.json'))));
  });
}

test('variants have independent Windows identities, data folders and assets', () => {
  const profiles = variants.map(loadProfile);
  function unique(values, key) {
    assert.equal(new Set(values).size, values.length, `Duplicate ${key}`);
  }
  for (const key of [
    'nameShort', 'nameLong', 'applicationName', 'dataFolderName', 'urlProtocol',
    'win32AppUserModelId', 'win32MutexName', 'win32DirName', 'win32RegValueName',
    'win32x64AppId', 'win32x64UserAppId', 'serverDataFolderName',
    'tunnelApplicationName', 'win32TunnelMutex', 'win32TunnelServiceMutex'
  ]) {
    unique(profiles.map(p => p.product[key].toLowerCase()), key);
  }
  unique(profiles.map(p => p.product.win32ContextMenu.x64.clsid.toLowerCase()), 'CLSID');
  unique(profiles.map(p => p.icon.toString('base64')), 'app.ico');
  const appIds = profiles.flatMap(profile => [profile.product.win32x64AppId, profile.product.win32x64UserAppId]);
  unique(appIds, 'AppId');
  for (const id of appIds) {
    assert.match(id, /^\{\{[0-9A-F]{8}(?:-[0-9A-F]{4}){3}-[0-9A-F]{12}\}$/);
  }
});

test('reject invalid variants and mismatched build environments before building', () => {
  for (const variant of [undefined, '', 'arm64', '../js']) {
    assert.throws(() => loadProfile(variant), /MYAPP_VARIANT/);
  }
  const profile = loadProfile('clang');
  const env = {
    APP_NAME: profile.name,
    BINARY_NAME: profile.name,
    OS_NAME: 'windows',
    VSCODE_ARCH: 'x64',
    VSCODE_QUALITY: 'stable',
    DISABLE_UPDATE: 'yes'
  };
  validateEnvironment(profile, env);
  for (const key of Object.keys(env)) {
    assert.throws(() => validateEnvironment(profile, { ...env, [key]: 'wrong' }), new RegExp(key));
  }
});

test('an upstream resource layout change fails before changing the product', t => {
  const fixture = sourceFixture(t);
  const before = fs.readFileSync(path.join(fixture.root, 'product.json'));
  fs.unlinkSync(path.join(fixture.iconRoot, 'sessions.ico'));
  assert.throws(() => applyBranding(fixture.root, loadProfile('js')), /ENOENT|Missing upstream/);
  assert.ok(before.equals(fs.readFileSync(path.join(fixture.root, 'product.json'))));
  assert.equal(fs.readFileSync(path.join(fixture.iconRoot, 'code.ico'), 'utf8'), 'original icon');
});

test('reject corrupt ICO data', () => {
  assert.throws(() => pngFromIcon(Buffer.alloc(0)), /header/);
  const truncated = Buffer.from(loadProfile('clang').icon);
  truncated.writeUInt32LE(truncated.length, 18);
  assert.throws(() => pngFromIcon(truncated), /Truncated ICO image/);
});

test('verification rejects a different brand and re-enabled official updates', () => {
  const profile = loadProfile('clang');
  assertProduct(profile.product, profile.product);
  assert.throws(() => assertProduct(loadProfile('js').product, profile.product), /nameShort/);
  assert.throws(() => assertProduct({ ...profile.product, updateUrl: 'https://example.invalid' }, profile.product), /updates must be disabled/);
});

test('verification rejects ARM64, x86 and corrupt executables', () => {
  const executable = Buffer.alloc(128);
  executable.write('MZ');
  executable.writeUInt32LE(64, 0x3c);
  executable.write('PE\u0000\u0000', 64);
  executable.writeUInt16LE(0x8664, 68);
  assertWindowsX64(executable);
  for (const machine of [0xaa64, 0x14c]) {
    executable.writeUInt16LE(machine, 68);
    assert.throws(() => assertWindowsX64(executable), /AMD64/);
  }
  executable.writeUInt32LE(127, 0x3c);
  assert.throws(() => assertWindowsX64(executable), /Truncated PE/);
  assert.throws(() => assertWindowsX64(Buffer.from('not an exe')), /Windows executable/);
});
