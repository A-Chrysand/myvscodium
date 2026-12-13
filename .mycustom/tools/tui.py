"""Small terminal views without a full-screen UI dependency."""

import os
import shutil
import sys

from .table import display_width


MENU = {
    '1': ('查看品牌', '查看应用名、协议和扩展目录'),
    '2': ('创建品牌', '生成配置、图标和构建工作流'),
    '3': ('修改 APP 信息', '编辑应用名、协议和扩展目录'),
    '4': ('更换图标', '导入 PNG 或 ICO 文件'),
    '5': ('检查全部', '检查品牌配置和工作流'),
    '6': ('重建图标', '从现有 ICO 生成多尺寸图标'),
}


def interactive():
    return sys.stdin.isatty() and sys.stdout.isatty() and os.getenv('TERM') != 'dumb'


def page(title=None):
    if interactive():
        if os.name == 'nt':
            os.system('cls')
        else:
            print('\033[2J\033[H', end='')
    width = min(74, shutil.get_terminal_size().columns - 1)
    suffix = f' > {title}' if title else ''
    print(f'MyVSCodium - Windows 品牌管理  |  主菜单{suffix}')
    print('-' * width)


def menu():
    page()
    width = max(display_width(title) for title, _ in MENU.values())
    for number, (title, description) in MENU.items():
        padding = ' ' * (width - display_width(title))
        print(f'[{number}]  {title}{padding}    {description}')
    print('[0]  退出\n')


def pause():
    if interactive():
        input('\n按 Enter 返回主菜单…')
