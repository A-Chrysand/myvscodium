"""Interactive Windows brand manager."""

import difflib
from pathlib import Path

from tools import brands, icons, tui
from tools.table import print_table


class Cancelled(Exception):
    pass


def ask(label, default=None):
    value = input(label + (f' [{default}]' if default else '') + ' > ').strip()
    if value.lower() == ':q':
        raise Cancelled
    return value or default or ''


def select_brand():
    keys = brands.variants()
    for i, key in enumerate(keys, 1):
        print(f'{i}. {key}')
    choice = ask('选择品牌编号或代号')
    if choice.isdecimal() and 1 <= int(choice) <= len(keys):
        return keys[int(choice) - 1]
    if choice not in keys:
        raise ValueError('无效的品牌选择。')
    return choice


def read_icon():
    print('PNG 自动生成多尺寸图标，建议至少 256×256；ICO 原样导入，各品牌图标不能重复。')
    path = Path(ask('输入或拖入 .png 或 .ico 文件路径').strip('"\'')).expanduser()
    if not path.is_file() or path.suffix.lower() not in ('.png', '.ico'):
        raise ValueError('请选择有效的 .png 或 .ico 文件。')
    return icons.render_ico(path) if path.suffix.lower() == '.png' else path.read_bytes()


def review(changes):
    changes = {p: b for p, b in changes.items() if not p.exists() or p.read_bytes() != b}
    if not changes:
        print('没有变化。')
        return
    tui.page('确认变更')
    print('以下为预览，确认后才会写入文件。\n')
    for path, data in changes.items():
        print('修改' if path.exists() else '新建', path.relative_to(brands.ROOT))
        if path.suffix == '.ico':
            print(f'图标：{len(data):,} 字节')
            if widths := icons.layer_widths(data):
                print('图层宽度：' + ' / '.join(map(str, widths)) + ' px')
        elif path.exists():
            before = path.read_text(encoding='utf-8').splitlines()
            print('\n'.join(difflib.unified_diff(before, data.decode().splitlines(), n=0, lineterm='')))
        elif path.suffix == '.json':
            print(data.decode())
    print('\n正在预检品牌配置和工作流…', flush=True)
    brands.validate(changes)
    if ask('预检通过，确认保存？[y/N]').lower() not in ('y', 'yes'):
        print('已取消，未写入。')
        return
    brands.save(changes)
    print('已保存。请检查 Git 差异，提交并推送后，在 GitHub Actions 手动运行对应工作流。')


def show_brands():
    rows = []
    for key in brands.variants():
        p = brands.product(key)
        rows.append((key, p['applicationName'] + '.exe', p['urlProtocol'] + '://', p['dataFolderName']))
    print_table(('品牌代号', '应用程序', 'URL 协议', '扩展根目录'), rows)


def run(choice):
    if choice == '1':
        show_brands()
    elif choice == '2':
        key = brands.identifier(ask('新品牌代号，例如 orbit'), 40)
        name = brands.identifier(ask('应用名（不带 .exe）', f'vscodium-{key}'))
        review(brands.create_brand(key, name, read_icon()))
    elif choice == '3':
        key = select_brand()
        p = brands.product(key)
        print('回车保留原值。应用名、进程名和 CLI 同步修改；不会迁移设置和扩展，也不会重置品牌 GUID。')
        print('只改窗口标题请在编辑器设置中修改 window.title，详见 guide.update-app-info.md。')
        name = ask('应用名（小写英文、数字、连字符，不带 .exe）', p['applicationName'])
        protocol = ask('URL 协议（不含 ://）', p['urlProtocol'])
        folder = ask('扩展根目录名', p['dataFolderName'])
        review(brands.edit_brand(key, name, protocol, folder))
    elif choice == '4':
        key = select_brand()
        review({brands.BRANDS / key / 'app.ico': read_icon()})
    elif choice == '5':
        print('正在检查所有品牌…', flush=True)
        brands.validate({})
        print('所有品牌配置、图标及工作流名称检查通过。')
    elif choice == '6':
        target = brands.BRANDS / select_brand() / 'app.ico'
        print('将以当前 ICO 的最大图层重新生成全部尺寸，原有小图层会被替换。')
        review({target: icons.render_ico(target)})
    else:
        print('请输入菜单中的编号。')


def main():
    while True:
        tui.menu()
        try:
            choice = ask('选择操作')
            if choice == '0':
                return
            if choice in tui.MENU:
                tui.page(tui.MENU[choice][0])
                if choice in ('2', '3', '4', '6'):
                    print('输入 :q 取消操作并返回主菜单。\n')
            run(choice)
        except Cancelled:
            continue
        except (ValueError, OSError, KeyError, TypeError) as exc:
            print(f'操作失败：{exc}')
        tui.pause()


if __name__ == '__main__':
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print('\n已退出。')
