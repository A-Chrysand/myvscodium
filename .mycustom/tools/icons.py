"""Generate Windows icons in memory so the CLI can preview before saving."""

from io import BytesIO

SIZES = (16, 20, 24, 32, 40, 48, 64, 96, 128, 256)


def layer_widths(data):
    count = int.from_bytes(data[4:6], 'little')
    if data[:4] != b'\x00\x00\x01\x00' or not 0 < count <= 32 or len(data) < 6 + 16 * count:
        return []
    return [data[6 + 16 * i] or 256 for i in range(count)]


def render_ico(path):
    try:
        from PIL import Image, ImageOps
    except ImportError as exc:
        raise ValueError('请在仓库根目录运行 python -m pip install -r .mycustom/requirements.txt') from exc

    try:
        with Image.open(path, formats=[path.suffix[1:].upper()]) as image:
            if image.width * image.height > 4096 * 4096:
                raise ValueError('图像过大，请使用不超过 1600 万像素的图像。')
            source = ImageOps.exif_transpose(image).convert('RGBA')
    except (OSError, SyntaxError, Image.DecompressionBombError) as exc:
        raise ValueError(f'无法解码图标，请检查文件格式和完整性：{path.name}') from exc

    if not source.getbbox():
        raise ValueError('图像完全透明，请选择可见图案。')
    # Pad rather than crop non-square artwork. Pillow writes PNG-backed ICO entries.
    canvas = ImageOps.pad(source, (256, 256), method=Image.Resampling.LANCZOS, color=(0, 0, 0, 0))
    output = BytesIO()
    sizes = [(n, n) for n in SIZES]
    canvas.save(output, format='ICO', sizes=sizes)
    with Image.open(output, formats=['ICO']) as icon:
        if icon.ico.sizes() != set(sizes):
            raise ValueError('生成的 ICO 缺少目标尺寸。')
        for size in sizes:
            frame = icon.ico.getimage(size)
            if frame.size != size or not frame.getbbox():
                raise ValueError(f'生成的 {size[0]} 像素图层无效。')
    return output.getvalue()
