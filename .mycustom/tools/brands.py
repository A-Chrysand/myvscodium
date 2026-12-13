"""Brand files and workflow changes. All paths are independent of the caller's cwd."""

import json
import re
import shutil
import subprocess
import tempfile
import uuid
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
CUSTOM = ROOT / '.mycustom'
BRANDS = CUSTOM / 'brands'
BUILD = CUSTOM / 'build'
WORKFLOWS = ROOT / '.github/workflows'
PRODUCT = 'product-overrides.json'


def variants():
    return sorted(p.name for p in BRANDS.iterdir() if p.is_dir() and not p.name.startswith('.') and not p.is_symlink())


def identifier(value, limit=64):
    if not re.fullmatch('[a-z][a-z0-9-]*', value) or len(value) > limit:
        raise ValueError(f'请输入小写字母开头的英文代号，只允许小写字母、数字、连字符，最多 {limit} 个字符。')
    if re.fullmatch(r'con|prn|aux|nul|com\d|lpt\d', value):
        raise ValueError('不能使用 Windows 保留名称。')
    return value


def workflow(key):
    return WORKFLOWS / f'ci-build-windows-myapp-{identifier(key, 40)}.yml'


def product(key):
    return json.loads((BRANDS / identifier(key, 40) / PRODUCT).read_text(encoding='utf-8'))


def encode(data):
    return (json.dumps(data, indent=2, ensure_ascii=False) + '\n').encode()


def update_workflow(source, key, name, *, create=False):
    text = source.read_bytes().decode()
    fields = {'  APP_NAME': name, '  BINARY_NAME': name}
    if create:
        fields['name'] = f'CI - Build - Windows - MyApp {key}'
        fields['  MYAPP_VARIANT'] = key
    for field, value in fields.items():
        text, count = re.subn(rf'^{field}: [^\r\n]+', f'{field}: {value}', text, flags=re.M)
        if count != 1:
            raise ValueError(f'工作流模板不匹配：{field.strip()}，请检查 {source.name}')
    text = re.sub(r'^    name: Build [^\r\n]+ for Windows AMD64',
                  f'    name: Build {name} for Windows AMD64', text, flags=re.M)
    return text.encode()


def set_name(data, name):
    for field in ('applicationName', 'nameShort', 'nameLong', 'win32NameVersion', 'win32ShellNameShort'):
        data[field] = identifier(name)


def create_brand(key, name, icon):
    target = workflow(key)
    if (BRANDS / key).exists() or target.exists():
        raise ValueError('品牌或工作流已存在，不会覆盖。')
    data = product('js')
    set_name(data, name)
    for field in ('win32DirName', 'win32MutexName', 'win32RegValueName', 'urlProtocol'):
        data[field] = name
    data.update(dataFolderName=f'.{name}', serverApplicationName=f'{name}-server',
                serverDataFolderName=f'.{name}-server', win32AppUserModelId=f'MyVSCodium.{key}',
                tunnelApplicationName=f'{name}-tunnel', win32TunnelMutex=f'{name}-tunnel',
                win32TunnelServiceMutex=f'{name}-tunnelservice')
    for prefix in ('', 'User'):
        app_id = '{{' + str(uuid.uuid4()).upper() + '}'
        data[f'win32{prefix}AppId'] = data[f'win32x64{prefix}AppId'] = app_id
    data['win32ContextMenu']['x64']['clsid'] = str(uuid.uuid4()).upper()
    return {BRANDS / key / PRODUCT: encode(data), BRANDS / key / 'app.ico': icon,
            target: update_workflow(workflow('js'), key, name, create=True)}


def edit_brand(key, name, protocol, folder):
    data = product(key)
    changes = {}
    if name != data['applicationName']:
        set_name(data, name)
        changes[workflow(key)] = update_workflow(workflow(key), key, name)
    data['urlProtocol'] = identifier(protocol)
    if not folder.startswith('.'):
        raise ValueError('扩展目录应以点开头，例如 .vscodium-js')
    identifier(folder[1:])
    data['dataFolderName'] = folder
    changes[BRANDS / key / PRODUCT] = encode(data)
    return changes


def validate(changes):
    """Run the same Node tests as CI without changing the working tree."""
    if not shutil.which('node'):
        raise ValueError('未找到 Node.js，请先安装仓库 .nvmrc 指定的版本。')
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        for directory in (BRANDS, WORKFLOWS):
            (root / directory.relative_to(ROOT)).mkdir(parents=True)
        sources = [BUILD / 'myapp.cjs', BUILD / 'myapp.test.cjs']
        for key in variants():
            sources.extend([BRANDS / key / PRODUCT, BRANDS / key / 'app.ico', workflow(key)])
        for source in sources:
            if source not in changes:
                dest = root / source.relative_to(ROOT)
                dest.parent.mkdir(exist_ok=True)
                shutil.copyfile(source, dest)
        for path, content in changes.items():
            dest = root / path.relative_to(ROOT)
            dest.parent.mkdir(exist_ok=True)
            dest.write_bytes(content)
        check = subprocess.run(
            ['node', '--test', (BUILD / 'myapp.test.cjs').relative_to(ROOT)],
            cwd=root, capture_output=True, encoding='utf-8', errors='replace'
        )
        if check.returncode:
            raise ValueError('验证失败，未写入。请检查图标、名称及身份是否重复。\n' + check.stdout + check.stderr)


def save(changes):
    originals = {}
    new_dirs = set()
    try:
        for path, content in changes.items():
            if path.is_symlink() or path.resolve() != path:
                raise ValueError(f'拒绝写入链接路径：{path}')
            if not path.parent.exists():
                path.parent.mkdir()
                new_dirs.add(path.parent)
            originals[path] = path.read_bytes() if path.exists() else None
            path.write_bytes(content)
    except BaseException:
        for path, content in originals.items():
            if content is None:
                path.unlink(missing_ok=True)
            else:
                path.write_bytes(content)
        for directory in new_dirs:
            directory.rmdir()
        raise
