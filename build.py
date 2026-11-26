"""
构建脚本：把小鱼 ZZZ Mod 打包成单文件 exe
用法：python build.py
"""
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
THUMB_SRC = r'D:\ZZZ_Mods\thumbs'          # 抓取好的缩略图
META_SRC = r'D:\ZZZ_Mods\thumbs_meta.json'  # 元数据
OUT_THUMBS = os.path.join(HERE, 'assets', 'thumbs')
OUT_DATA = os.path.join(HERE, 'data')


def prepare_assets():
    print('[1/4] 准备资源...')
    os.makedirs(OUT_THUMBS, exist_ok=True)
    os.makedirs(OUT_DATA, exist_ok=True)

    # 复制缩略图
    if os.path.isdir(THUMB_SRC):
        files = [f for f in os.listdir(THUMB_SRC) if f.endswith('.jpg')]
        print('   缩略图: %d 张' % len(files))
        for f in files:
            src = os.path.join(THUMB_SRC, f)
            dst = os.path.join(OUT_THUMBS, f)
            if not os.path.exists(dst) or os.path.getsize(dst) != os.path.getsize(src):
                shutil.copy2(src, dst)
    else:
        print('   ⚠ 未找到缩略图目录: ' + THUMB_SRC)

    # 复制元数据
    if os.path.exists(META_SRC):
        dst = os.path.join(OUT_DATA, 'mods.json')
        shutil.copy2(META_SRC, dst)
        n = len(json.load(open(dst, encoding='utf-8')))
        print('   元数据: %d 条' % n)
    else:
        print('   ⚠ 未找到元数据: ' + META_SRC)

    # 统计体积
    total = 0
    for root, dirs, fs in os.walk(OUT_THUMBS):
        for f in fs:
            total += os.path.getsize(os.path.join(root, f))
    print('   缩略图总体积: %.1f MB' % (total / 1024 / 1024))


def build():
    print('[2/4] 检查依赖...')
    try:
        import PyInstaller
        print('   PyInstaller: OK')
    except ImportError:
        print('   安装 PyInstaller...')
        subprocess.run([sys.executable, '-m', 'pip', 'install',
                        '-i', 'https://pypi.tuna.tsinghua.edu.cn/simple',
                        'pyinstaller'], check=True)

    print('[3/4] 打包中（约需 2-5 分钟）...')
    sep = ';' if os.name == 'nt' else ':'

    cmd = [
        sys.executable, '-m', 'PyInstaller',
        '--noconfirm',
        '--clean',
        '--onedir',
        '--windowed',
        '--name', '小鱼ZZZMod',
        '--add-data', 'assets%sassets' % sep,
        '--add-data', 'data%sdata' % sep,
        '--hidden-import', 'PIL._tkinter_finder',
        '--collect-submodules', 'PIL',
        'app.py',
    ]

    # 图标
    icon = os.path.join(HERE, 'assets', 'icon.ico')
    if os.path.exists(icon):
        cmd.extend(['--icon', icon])
        print('   图标: assets/icon.ico')

    print('   命令: ' + ' '.join(cmd))
    r = subprocess.run(cmd, cwd=HERE)
    if r.returncode != 0:
        print('   ✗ 打包失败')
        return False

    print('[4/4] 检查产物...')
    dist = os.path.join(HERE, 'dist')
    exe = os.path.join(dist, '小鱼ZZZMod', '小鱼ZZZMod.exe')
    if not os.path.exists(exe):
        exe = os.path.join(dist, '小鱼ZZZMod.exe')
    if os.path.exists(exe):
        size = os.path.getsize(exe) / 1024 / 1024
        print('   ✓ 成功: %s (%.1f MB)' % (exe, size))
        # 统计整个 dist 体积
        total = 0
        for root, dirs, fs in os.walk(dist):
            for f in fs:
                total += os.path.getsize(os.path.join(root, f))
        print('   总体积: %.1f MB' % (total / 1024 / 1024))
        return True
    else:
        print('   ✗ 未找到 exe')
        return False


if __name__ == '__main__':
    prepare_assets()
    ok = build()
    sys.exit(0 if ok else 1)
