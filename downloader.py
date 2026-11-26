# -*- coding: utf-8 -*-
"""
内置下载器模块
- 从 GameBanana 获取 mod 的文件列表
- 下载并解压到 Mods 目录
- 显示进度
"""
import json
import os
import shutil
import subprocess
import tempfile
import threading
import time
import tkinter as tk
import urllib.request
from tkinter import ttk, messagebox

try:
    from PIL import Image
except ImportError:
    Image = None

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
        # 尝试 PATH
    from shutil import which
    return which('7z') or which('7za') or None


class DownloadWindow:
    """下载进度窗口"""

    def __init__(self, parent, mod, mods_dir, on_done=None):
        self.mod = mod
        self.mods_dir = mods_dir
        self.on_done = on_done
        self.cancelled = False

        self.win = tk.Toplevel(parent)
        self.win.title('下载 mod - %s' % (mod.get('name') or '')[:40])
        self.win.geometry('520x260')
        self.win.configure(bg='#17171d')
        self.win.transient(parent)

        tk.Label(self.win, text=mod.get('name') or '', bg='#17171d', fg='#fff',
                 font=('Microsoft YaHei', 11, 'bold'),
                 wraplength=480, justify='left').pack(pady=(16, 8), padx=16)

        self.status_label = tk.Label(self.win, text='正在获取文件列表...',
                                     bg='#17171d', fg='#8ab',
                                     font=('Microsoft YaHei', 9))
        self.status_label.pack(pady=4)

        self.progress = ttk.Progressbar(self.win, length=480, mode='determinate')
        self.progress.pack(pady=8)

        self.detail = tk.Label(self.win, text='', bg='#17171d', fg='#666',
                               font=('Microsoft YaHei', 8))
        self.detail.pack(pady=2)

        btnf = tk.Frame(self.win, bg='#17171d')
        btnf.pack(pady=10)
        self.cancel_btn = tk.Button(btnf, text='取消', width=10,
                                    command=self.cancel,
                                    bg='#3a2a2a', fg='#ccc', relief='flat',
                                    font=('Microsoft YaHei', 9), cursor='hand2')
        self.cancel_btn.pack(ipady=4)

        self.thread = threading.Thread(target=self.run, daemon=True)
        self.thread.start()

    def cancel(self):
        self.cancelled = True
        self.status_label.configure(text='已取消', fg='#f88')
        self.win.after(500, self.win.destroy)

    def set_status(self, text, color='#8ab'):
        self.win.after(0, lambda: self.status_label.configure(text=text, fg=color))

    def set_progress(self, value):
        self.win.after(0, lambda: self.progress.configure(value=value))

    def set_detail(self, text):
        self.win.after(0, lambda: self.detail.configure(text=text))

    def run(self):
        try:
            self.do_download()
        except Exception as e:
            self.set_status('错误: %s' % str(e)[:80], '#f66')
            print('download error:', e)

    def do_download(self):
        import re

        mod_id = self.mod.get('id')
        if not mod_id:
            self.set_status('无效的 mod ID', '#f66')
            return

        # 1. 获取 mod 详情
        self.set_status('获取 mod 信息...')
        url = 'https://gamebanana.com/apiv11/Mod/%d/ProfilePage' % mod_id
        try:
            req = urllib.request.Request(url, headers={
                'User-Agent': UA, 'Accept': 'application/json'})
            data = json.loads(urllib.request.urlopen(req, timeout=20).read())
        except Exception as e:
            self.set_status('获取失败: %s' % str(e)[:60], '#f66')
            return

        if self.cancelled:
            return

        files = data.get('_aFiles') or []
        if not files:
            self.set_status('这个 mod 没有可下载的文件', '#f66')
            return

        # 选最小的文件（主文件）
        files.sort(key=lambda x: x.get('_nFilesize') or 0)
        target = files[0]
        dl_url = target.get('_sDownloadUrl')
        fname = target.get('_sFile') or 'mod.zip'
        fsize = target.get('_nFilesize') or 0

        self.set_status('下载中: %s (%.1f MB)' % (fname[:30], fsize / 1024 / 1024))

        # 2. 下载
        tmpdir = tempfile.mkdtemp(prefix='xiaoyu_mod_')
        archive = os.path.join(tmpdir, fname)

        # 下载（带重试和完整性校验）
        max_retries = 3
        download_ok = False
        got = 0
        total = fsize

        for attempt in range(max_retries):
            got = 0
            try:
                req = urllib.request.Request(dl_url, headers={
                    'User-Agent': UA,
                    'Referer': 'https://gamebanana.com/',
                })
                with urllib.request.urlopen(req, timeout=180) as resp:
                    clen = int(resp.headers.get('Content-Length') or 0)
                    if clen > 0:
                        total = clen
                    with open(archive, 'wb') as f:
                        while True:
                            if self.cancelled:
                                return
                            chunk = resp.read(131072)
                            if not chunk:
                                break
                            f.write(chunk)
                            got += len(chunk)
                            pct = min(100, int(got * 100 / max(total, 1)))
                            self.set_progress(pct)
                            self.set_detail('%.1f / %.1f MB' % (
                                got / 1024 / 1024, total / 1024 / 1024))

                actual = os.path.getsize(archive)
                if total > 0 and actual >= total * 0.98:
                    download_ok = True
                    break
                else:
                    self.set_detail('不完整 (%d/%d)，重试 %d/%d' % (
                        actual, total, attempt + 1, max_retries))
                    time.sleep(1)
            except Exception as e:
                self.set_detail('重试 %d/%d: %s' % (
                    attempt + 1, max_retries, str(e)[:40]))
                time.sleep(2)

        if not download_ok:
            actual = os.path.getsize(archive) if os.path.exists(archive) else 0
            self.set_status('下载不完整 (%d/%d 字节)' % (actual, total), '#f66')
            shutil.rmtree(tmpdir, ignore_errors=True)
            return

        if self.cancelled:
            shutil.rmtree(tmpdir, ignore_errors=True)
            return

        # 3. 解压
        self.set_status('解压中...')
        self.set_progress(100)
        sevenz = find_7z()

        extract_dir = os.path.join(tmpdir, '_x')
        os.makedirs(extract_dir, exist_ok=True)

        ok = False
        if sevenz:
            try:
                r = subprocess.run([sevenz, 'x', archive, '-o' + extract_dir,
                                    '-y', '-bso0', '-bse0'],
                                   capture_output=True, timeout=180)
                ok = (r.returncode == 0)
            except Exception:
                pass

        if not ok:
            # 尝试 zipfile
            try:
                import zipfile
                with zipfile.ZipFile(archive) as z:
                    z.extractall(extract_dir)
                ok = True
            except Exception:
                pass

        if not ok:
            self.set_status('解压失败（可能缺少 7-Zip）', '#f66')
            return

        # 4. 复制到 Mods
        self.set_status('安装中...')
        safe = re.sub(r'[<>:"/\\|?*]', '_', self.mod.get('name') or 'mod')[:80]
        target_dir = os.path.join(self.mods_dir, '%s_%d' % (safe, mod_id))

        if os.path.exists(target_dir):
            try:
                shutil.rmtree(target_dir)
            except OSError:
                pass

        # 如果解压结果只有一个子目录，直接用它
        items = [x for x in os.listdir(extract_dir) if not x.startswith('__MACOSX')]
        if len(items) == 1 and os.path.isdir(os.path.join(extract_dir, items[0])):
            shutil.copytree(os.path.join(extract_dir, items[0]), target_dir)
        else:
            shutil.copytree(extract_dir, target_dir)

        shutil.rmtree(tmpdir, ignore_errors=True)

        self.set_status('✓ 安装完成！', '#8f8')
        self.set_detail('文件夹: %s' % os.path.basename(target_dir))

        if self.on_done:
            self.win.after(800, self.on_done)

        self.win.after(1500, self.win.destroy)
