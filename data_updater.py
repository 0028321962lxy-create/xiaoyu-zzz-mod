"""
data_updater.py - 数据热更新模块

功能：
  1. 检查远程 version.json（对比本地 data/version.json）
  2. 下载增量包（只含 mods.json + 新增缩略图）
  3. 解压覆盖到 data/ 和 assets/thumbs/
  4. 无需重新打包 exe

用法：
  from data_updater import DataUpdater
  updater = DataUpdater(base_dir, update_url)
  info = updater.check()       # 返回 {has_update, remote_version, changelog, ...}
  updater.download(progress)   # 下载并安装
"""
import json
import os
import shutil
import subprocess
import tempfile
import time
import urllib.request
import zipfile

UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36')

SEVENZIP_CANDIDATES = [
    r'C:\Program Files\7-Zip\7z.exe',
    r'C:\Program Files (x86)\7-Zip\7z.exe',
    '7z.exe',
]


def find_7z():
    for p in SEVENZIP_CANDIDATES:
        if os.path.exists(p):
            return p
    from shutil import which
    return which('7z') or which('7za')


class DataUpdater:
    def __init__(self, base_dir, update_url=None):
        """
        base_dir: 程序根目录（含 data/ 和 assets/）
        update_url: 远程 version.json 的 URL
        """
        self.base_dir = base_dir
        self.data_dir = os.path.join(base_dir, 'data')
        self.assets_dir = os.path.join(base_dir, 'assets')
        self.version_file = os.path.join(self.data_dir, 'version.json')
        self.update_url = update_url

    def local_version(self):
        """读取本地版本"""
        if not os.path.exists(self.version_file):
            return {'data_version': '0', 'total_mods': 0, 'total_thumbs': 0}
        try:
            return json.load(open(self.version_file, encoding='utf-8'))
        except Exception:
            return {'data_version': '0', 'total_mods': 0, 'total_thumbs': 0}

    def check(self, timeout=15):
        """
        检查更新
        返回:
          {
            'has_update': bool,
            'local': {...},
            'remote': {...} or None,
            'error': str or None
          }
        """
        local = self.local_version()
        result = {
            'has_update': False,
            'local': local,
            'remote': None,
            'error': None,
        }

        if not self.update_url:
            result['error'] = '未配置更新地址'
            return result

        try:
            req = urllib.request.Request(
                self.update_url,
                headers={'User-Agent': UA, 'Accept': 'application/json',
                         'Cache-Control': 'no-cache'})
            raw = urllib.request.urlopen(req, timeout=timeout).read()
            remote = json.loads(raw)
        except Exception as e:
            result['error'] = '检查失败: %s' % str(e)[:80]
            return result

        result['remote'] = remote

        lv = str(local.get('data_version') or '0')
        rv = str(remote.get('data_version') or '0')
        if rv != lv:
            result['has_update'] = True

        return result

    def download_and_apply(self, remote, progress=None, timeout=300):
        """
        下载增量包并应用
        remote: check() 返回的 remote 字段
        progress: callback(pct: int, text: str)
        返回: (ok: bool, msg: str)
        """
        url = remote.get('download_url')
        if not url:
            return False, '远程未提供下载地址'

        def report(pct, txt=''):
            if progress:
                try:
                    progress(pct, txt)
                except Exception:
                    pass

        tmpdir = tempfile.mkdtemp(prefix='xiaoyu_update_')
        archive = os.path.join(tmpdir, 'update.zip')

        # ---- 下载 ----
        report(0, '下载中...')
        try:
            req = urllib.request.Request(url, headers={
                'User-Agent': UA,
                'Referer': 'https://gamebanana.com/',
            })
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                total = int(resp.headers.get('Content-Length') or 0)
                got = 0
                with open(archive, 'wb') as f:
                    while True:
                        chunk = resp.read(262144)
                        if not chunk:
                            break
                        f.write(chunk)
                        got += len(chunk)
                        if total > 0:
                            report(min(70, int(got * 70 / total)),
                                   '下载 %.1f/%.1f MB' % (got / 1048576, total / 1048576))
        except Exception as e:
            shutil.rmtree(tmpdir, ignore_errors=True)
            return False, '下载失败: %s' % str(e)[:100]

        actual = os.path.getsize(archive)
        expect = remote.get('size') or 0
        if expect and actual < expect * 0.95:
            shutil.rmtree(tmpdir, ignore_errors=True)
            return False, '文件不完整 (%d/%d)' % (actual, expect)

        # ---- 解压 ----
        report(72, '解压中...')
        extract = os.path.join(tmpdir, '_x')
        os.makedirs(extract, exist_ok=True)

        ok = False
        sevenz = find_7z()
        if sevenz:
            try:
                r = subprocess.run(
                    [sevenz, 'x', archive, '-o' + extract, '-y', '-bso0', '-bse0'],
                    capture_output=True, timeout=300)
                ok = (r.returncode == 0)
            except Exception:
                pass
        if not ok:
            try:
                with zipfile.ZipFile(archive) as z:
                    z.extractall(extract)
                ok = True
            except Exception as e:
                shutil.rmtree(tmpdir, ignore_errors=True)
                return False, '解压失败: %s' % str(e)[:100]

        # ---- 应用 ----
        report(85, '应用更新...')
        try:
            applied = self._apply(extract)
        except Exception as e:
            shutil.rmtree(tmpdir, ignore_errors=True)
            return False, '应用失败: %s' % str(e)[:100]

        # ---- 写版本 ----
        try:
            remote_clean = dict(remote)
            remote_clean['installed_at'] = time.strftime('%Y-%m-%d %H:%M:%S')
            os.makedirs(self.data_dir, exist_ok=True)
            json.dump(remote_clean,
                      open(self.version_file, 'w', encoding='utf-8'),
                      ensure_ascii=False, indent=2)
        except Exception as e:
            shutil.rmtree(tmpdir, ignore_errors=True)
            return False, '写入版本失败: %s' % str(e)[:80]

        shutil.rmtree(tmpdir, ignore_errors=True)
        report(100, '完成')
        return True, '更新完成（新增 %d 张缩略图，mod 总数 %d）' % (
            applied['thumbs'], remote.get('total_mods') or 0)

    def _apply(self, extract_dir):
        """把解压出来的文件覆盖到程序目录"""
        added_thumbs = 0

        for root, dirs, files in os.walk(extract_dir):
            rel = os.path.relpath(root, extract_dir)
            if rel == '.':
                rel = ''
            for fn in files:
                src = os.path.join(root, fn)
                dst_dir = os.path.join(self.base_dir, rel)
                os.makedirs(dst_dir, exist_ok=True)
                dst = os.path.join(dst_dir, fn)

                # 缩略图只覆盖不存在的（省时间）
                if fn.lower().endswith('.jpg') and os.path.exists(dst):
                    continue

                shutil.copy2(src, dst)
                if fn.lower().endswith('.jpg'):
                    added_thumbs += 1

        return {'thumbs': added_thumbs}
