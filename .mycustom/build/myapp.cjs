const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { spawnSync } = require('node:child_process');

const repoRoot = path.resolve(__dirname, '../..');
const brandsRoot = path.resolve(__dirname, '../brands');
const pngSignature = Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]);

function readJson(file) {
  return JSON.parse(fs.readFileSync(file, 'utf8'));
}

function pngFromIcon(icon) {
  assert.ok(icon.length >= 6, 'Truncated ICO header');
  assert.equal(icon.readUInt16LE(0), 0, 'Invalid ICO header');
  assert.equal(icon.readUInt16LE(2), 1, 'Expected an ICO file');
  const count = icon.readUInt16LE(4);
  assert.ok(count > 0 && icon.length >= 6 + count * 16, 'Invalid ICO directory');
  const images = [];
  for (let i = 0; i < count; i++) {
    const entry = 6 + i * 16;
    const size = icon.readUInt32LE(entry + 8);
    const offset = icon.readUInt32LE(entry + 12);
    assert.ok(offset >= 6 + count * 16 && size > 0 && offset + size <= icon.length, 'Truncated ICO image');
    const data = icon.subarray(offset, offset + size);
    if (data.subarray(0, 8).equals(pngSignature)) {
      images.push({ data, width: icon[entry] || 256 });
    }
  }
  assert.ok(images.length > 0, 'The ICO must contain a PNG image for the title bar');
  return images.sort((a, b) => b.width - a.width)[0].data;
}

function listVariants() {
  return fs.readdirSync(brandsRoot, { withFileTypes: true })
    .filter(entry => entry.isDirectory() && !entry.name.startsWith('.'))
    .map(entry => entry.name).sort();
}

function loadProfile(variant) {
  assert.ok(typeof variant === 'string' && /^[a-z][a-z0-9-]{0,39}$/.test(variant) && listVariants().includes(variant), 'Unknown MYAPP_VARIANT');
  const directory = path.join(brandsRoot, variant);
  const product = readJson(path.join(directory, 'product-overrides.json'));
  const name = product.applicationName;
  assert.ok(typeof name === 'string' && /^[a-z][a-z0-9-]{0,63}$/.test(name) && !/^(con|prn|aux|nul|com\d|lpt\d)$/.test(name), 'Invalid applicationName');
  for (const key of ['nameShort', 'nameLong', 'applicationName']) {
    assert.equal(product[key], name, `Unexpected ${key} for ${variant}`);
  }
  assert.equal(product.quality, 'stable');
  assert.equal(product.win32VersionedUpdate, false);
  const icon = fs.readFileSync(path.join(directory, 'app.ico'));
  return { variant, name, product, icon, png: pngFromIcon(icon) };
}

function validateEnvironment(profile, env = process.env) {
  for (const [key, expected] of Object.entries({
    APP_NAME: profile.name,
    BINARY_NAME: profile.name,
    OS_NAME: 'windows',
    VSCODE_ARCH: 'x64',
    VSCODE_QUALITY: 'stable',
    DISABLE_UPDATE: 'yes'
  })) {
    assert.equal(env[key], expected, `${key} must be ${expected}`);
  }
}

function mergeProduct(base, overrides) {
  const merged = { ...base };
  for (const [key, value] of Object.entries(overrides)) {
    merged[key] = value && typeof value === 'object' && !Array.isArray(value)
      ? mergeProduct(base[key] || {}, value)
      : value;
  }
  return merged;
}

function applyBranding(sourceRoot, profile) {
  const productPath = path.join(sourceRoot, 'product.json');
  const iconPaths = ['code.ico', 'sessions.ico'].map(file => path.join(sourceRoot, 'resources/win32', file));
  const titleIcon = path.join(sourceRoot, 'src/vs/workbench/browser/media/code-icon.svg');
  // Check upstream paths before changing anything; fail clearly on upstream layout changes.
  for (const file of [productPath, ...iconPaths, titleIcon]) {
    assert.ok(fs.statSync(file).isFile(), `Missing upstream file: ${file}`);
  }
  const product = mergeProduct(readJson(productPath), profile.product);
  delete product.updateUrl;
  delete product.downloadUrl;
  fs.writeFileSync(productPath, `${JSON.stringify(product, null, 2)}\n`);
  for (const file of iconPaths) {
    fs.writeFileSync(file, profile.icon);
  }
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 256 256"><image width="256" height="256" href="data:image/png;base64,${profile.png.toString('base64')}"/></svg>`;
  fs.writeFileSync(titleIcon, svg);
}

function assertProduct(actual, expected, prefix = 'product') {
  for (const [key, value] of Object.entries(expected)) {
    if (value && typeof value === 'object' && !Array.isArray(value)) {
      assertProduct(actual[key] || {}, value, `${prefix}.${key}`);
    } else {
      assert.equal(actual[key], value, `${prefix}.${key}`);
    }
  }
  assert.ok(!Object.hasOwn(actual, 'updateUrl'), 'Official updates must be disabled');
  assert.ok(!Object.hasOwn(actual, 'downloadUrl'), 'Official downloads must be disabled');
}

function assertWindowsX64(executable) {
  assert.ok(executable.length >= 64 && executable.toString('ascii', 0, 2) === 'MZ', 'Expected a Windows executable');
  const peOffset = executable.readUInt32LE(0x3c);
  assert.ok(peOffset + 6 <= executable.length, 'Truncated PE header');
  assert.equal(executable.toString('ascii', peOffset, peOffset + 4), 'PE\u0000\u0000', 'Invalid PE signature');
  assert.equal(executable.readUInt16LE(peOffset + 4), 0x8664, 'The executable must be AMD64');
}

function verifyBuild(outputRoot, profile) {
  const appRoot = path.join(outputRoot, 'resources/app');
  assertProduct(readJson(path.join(appRoot, 'product.json')), profile.product);
  for (const name of ['code.ico', 'sessions.ico']) {
    assert.ok(fs.readFileSync(path.join(appRoot, 'resources/win32', name)).equals(profile.icon), `Wrong ${name}`);
  }
  const executablePath = path.join(outputRoot, `${profile.name}.exe`);
  const executable = fs.readFileSync(executablePath);
  assertWindowsX64(executable);
  assert.ok(executable.includes(profile.png), 'The executable does not embed the custom icon');
  const launcher = fs.readFileSync(path.join(outputRoot, 'bin', `${profile.name}.cmd`), 'utf8');
  assert.ok(launcher.includes(`${profile.name}.exe`), 'CLI launcher points at the wrong executable');
  const result = spawnSync(executablePath, [path.join(appRoot, 'out/cli.js'), '--version'], {
    env: { ...process.env, ELECTRON_RUN_AS_NODE: '1' },
    encoding: 'utf8',
    timeout: 60000,
    windowsHide: true
  });
  if (result.error) {
    throw result.error;
  }
  assert.equal(result.status, 0, `CLI smoke test failed: ${result.stderr}`);
  assert.equal(result.stdout.trim().split(/\r?\n/).at(-1), 'x64', 'Unexpected CLI architecture');
  console.log(result.stdout.trim());
  console.log(`Verified ${profile.name}: AMD64 executable, embedded icon, product identity and CLI startup.`);
}

function main() {
  const command = process.argv[2];
  assert.ok(['check', 'apply', 'verify'].includes(command), 'Usage: node .mycustom/build/myapp.cjs check|apply|verify');
  const profile = loadProfile(process.env.MYAPP_VARIANT);
  validateEnvironment(profile);
  if (command === 'apply') {
    applyBranding(path.join(repoRoot, 'vscode'), profile);
  } else if (command === 'verify') {
    verifyBuild(path.join(repoRoot, 'VSCode-win32-x64'), profile);
  }
  console.log(`MyApp ${command}: ${profile.name}`);
}

module.exports = { listVariants, loadProfile, validateEnvironment, applyBranding, assertProduct, assertWindowsX64, pngFromIcon };

if (require.main === module) {
  try {
    main();
  } catch (error) {
    console.error(`MyApp: ${error.message}`);
    process.exitCode = 1;
  }
}
