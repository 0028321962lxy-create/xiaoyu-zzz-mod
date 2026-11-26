# -*- coding: utf-8 -*-
"""
make_update_package.py - 生成热更新增量包

用法：
  python make_update_package.py
自动：
  1. 读取当前 data/mods.json 和 assets/thumbs/
  2. 对比上次发布的版本（记录在 .last_release.json）
  3. 只打包新增/变化的缩略图 + mods.json
  4. 生成 version.json
"""
import json
import os
import time
import zipfile

BASE = r'D:\小鱼ZZZMod'
DATA = os.path.join(BASE, 'data')
THUMBS = os.path.join(BASE, 'assets', 'thumbs')
LAST = os.path.join(BASE, '.last_release.json')
OUT = os.path.join(BASE, 'release')

os.makedirs(OUT, exist_ok=True)


def load_json(p, default=None):
    if os.path.exists(p):
        try:
            return json.load(open(p, encoding='utf-8'))
        except Exception:
            pass
    return default


# 当前数据
mods = load_json(os.path.join(DATA, 'mods.json'), {})
thumbs_now = sorted(f for f in os.listdir(THUMBS) if f.lower().endswith('.jpg'))

# 上次发布
last = load_json(LAST, {}) or {}
last_thumbs = set(last.get('thumbs') or [])

# 新增缩略图
new_thumbs = [t for t in thumbs_now if t not in last_thumbs]

print('mod 总数: %d' % len(mods))
print('缩略图总数: %d' % len(thumbs_now))
print('新增缩略图: %d' % len(new_thumbs))

# 版本号
ver = time.strftime('%Y-%m-%d')
ver_path = os.path.join(DATA, 'version.json')
cur = load_json(ver_path, {}) or {}
# 同日多版递增
same_day = (cur.get('data_version') or '').startswith(ver)
seq = 2 if same_day else 1
data_version = '%s.%d' % (ver, seq)

# 打包
pkg_name = 'update_%s.zip' % data_version.replace('.', '_')
pkg_path = os.path.join(OUT, pkg_name)

with zipfile.ZipFile(pkg_path, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    # 1. mods.json
    z.write(os.path.join(DATA, 'mods.json'), 'data/mods.json')
    # 2. 新缩略图
    for t in new_thumbs:
        z.write(os.path.join(THUMBS, t), 'assets/thumbs/' + t)

size = os.path.getsize(pkg_path)
print('已打包: %s  (%.1f MB)' % (pkg_path, size / 1048576))

# 远程 version.json
remote = {
    'data_version': data_version,
    'total_mods': len(mods),
    'total_thumbs': len(thumbs_now),
    'updated_at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
    'app_version': '1.0.0',
    'download_url': 'https://your-host/' + pkg_name,
    'size': size,
    'changelog': '新增 %d 个 mod，%d 张缩略图' % (len(mods) - (last.get('total_mods') or 0), len(new_thumbs)),
}

remote_path = os.path.join(OUT, 'version.json')
json.dump(remote, open(remote_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print('已生成: %s' % remote_path)
print(json.dumps(remote, ensure_ascii=False, indent=2))

# 更新本地版本
local = dict(remote)
local.pop('download_url', None)
json.dump(local, open(ver_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)

# 记录本次发布
json.dump({
    'thumbs': thumbs_now,
    'total_mods': len(mods),
    'data_version': data_version,
    'released_at': time.strftime('%Y-%m-%d %H:%M:%S'),
}, open(LAST, 'w', encoding='utf-8'), ensure_ascii=False)

print()
print('完成！把这两个文件上传到服务器：')
print('  1. %s' % pkg_path)
print('  2. %s' % remote_path)
print()
print('然后修改 remote 里的 download_url 为真实地址。')
