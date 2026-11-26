"""
小鱼 ZZZ Mod - 主程序
功能：
  · 浏览 mod（内置全量缩略图）
  · 搜索 / 筛选
  · 启用 / 禁用（改文件夹名，F10 生效）
  · 启动游戏（独立注入器）
  · 一键去重
"""
import json
import os
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import messagebox

import env_check
import injector

try:
    from PIL import Image, ImageTk
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

APP_NAME = '小鱼 ZZZ Mod'
VERSION = '1.0.0'

# ============ 路径解析（支持 PyInstaller 打包） ============
def res_path(rel):
    """资源路径：打包后在 _MEIPASS，开发时在脚本目录"""
    if getattr(sys, 'frozen', False):
        base = sys._MEIPASS
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, rel)


THUMB_DIR = res_path('assets/thumbs')
DATA_JSON = res_path('data/mods.json')
ICON_PATH = res_path('assets/icon.ico')

CHARACTERS = {
    '安比': ['anby'], '零号安比': ['soldier 0', 'soldier0'],
    '妮可': ['nicole'], '比利': ['billy'], '猫又': ['nekomata'],
    '柯蕾妲': ['koleda'], '本': ['ben bigger'], '可琳': ['corin'],
    '艾莲': ['ellen'], '丽娜': ['rina'], '莱卡恩': ['lycaon'],
    '格莉丝': ['grace'], '朱鸢': ['zhu yuan'], '青衣': ['qingyi'],
    '简': ['jane'], '赛斯': ['seth'], '凯撒': ['caesar'],
    '柏妮思': ['burnice'], '柳': ['yanagi'], '莱特': ['lighter'],
    '雅': ['miyabi'], '悠真': ['harumasa'], '耀嘉音': ['astra'],
    '伊芙琳': ['evelyn'], '薇薇安': ['vivian'], '雨果': ['hugo'],
    '仪玄': ['yixuan'], '橘福福': ['ju fufu'], '潘引壶': ['pan yinhu'],
    '扳机': ['trigger'], '普尔克拉': ['pulchra'], '露西': ['lucy'],
    '派派': ['piper'], '苍角': ['soukaku'], '铃': ['belle'],
    '哲': ['wise'], '柚叶': ['yuzuha'], '爱丽丝': ['alice'],
    '维琳娜': ['velina'], '蕾米艾儿': ['remielle'],
    '叶顺光': ['shunguang'], '黛琳': ['dialyn'],
    '普罗米亚': ['promeia'], '塞维利安': ['severian'],
    '奥菲': ['orphie'], '玛古斯': ['magus'],
}

CATEGORIES = {}


def detect_char(name):
    n = (name or '').lower()
    found = [c for c, kws in CHARACTERS.items() if any(k in n for k in kws)]
    return found[0] if len(found) == 1 else None



# ============ 新手说明书 ============
GUIDE_TEXT = """欢迎使用 小鱼 ZZZ Mod！

【这是什么】
绝区零 mod 管理器。内置 10000+ 个 mod 的预览图，
可以浏览、搜索、下载、启用/禁用，还能一键启动游戏。

━━━━━━━━━━━━━━━━━━━━━━━━━━

【第一次使用，按这个顺序】

1. 点右上角「设置」
   确认游戏目录、ZZMI 目录、Mods 目录都正确

2. 点「▶ 启动游戏」
   软件会把 mod 注入到游戏进程
   （第一次会请求管理员权限，点「是」）

3. 进游戏后，mod 会自动生效


━━━━━━━━━━━━━━━━━━━━━━━━━━

【怎么换 mod】

方法一：在软件里切换
  · 点「已下载」筛选，只看装了哪些
  · 点卡片上的「✓ 已启用」变成「✗ 已禁用」
  · 切回游戏，按 F10 键 → 新 mod 立即生效

方法二：直接下载新的
  · 点卡片上的「⬇ 下载」
  · 软件自动下载、解压、安装到 Mods 目录


━━━━━━━━━━━━━━━━━━━━━━━━━━

【重要提示】

· 修改 mod 后必须按 F10 才会生效（游戏里按）
· 同一个角色只能启用一个 mod，否则模型会破碎
· 点「一键去重」可以自动帮你处理冲突
· mod 的按键说明：大部分 mod 用数字键 5-9 和方向键切换
  有此 mod 按 / 键可以呼出可视化菜单


━━━━━━━━━━━━━━━━━━━━━━━━━━

【常见问题】

Q: mod 没生效？
A: 1. 确认游戏窗口在前台
   2. 按 F10 重新加载
   3. 确认这个 mod 支持当前游戏版本

Q: 角色模型破碎/重叠？
A: 同一个角色启用了多个 mod，点「一键去重」
   或在软件里禁用多余的

Q: 启动游戏失败？
A: 需要管理员权限，右键软件选「以管理员身份运行」

Q: 提示需要 XXMI Launcher？
A: 从 https://github.com/SpectrumQT/XXMI-Launcher/releases 下载安装
"""


class GuideWindow:
    """新手说明书窗口"""

    def __init__(self, parent, first_run=False):
        self.win = tk.Toplevel(parent)
        self.win.title('小鱼 ZZZ Mod - 使用说明')
        self.win.geometry('720x760')
        self.win.configure(bg='#13131a')
        self.win.transient(parent)

        # 标题
        title_frame = tk.Frame(self.win, bg='#1e3a5f', height=64)
        title_frame.pack(fill='x')
        title_frame.pack_propagate(False)
        tk.Label(title_frame,
                 text='🐟 小鱼 ZZZ Mod 使用说明' if not first_run else '🐟 欢迎使用 小鱼 ZZZ Mod！',
                 bg='#1e3a5f', fg='#7cd0ff',
                 font=('Microsoft YaHei', 15, 'bold')).pack(pady=14)

        # 正文（可滚动）
        frame = tk.Frame(self.win, bg='#13131a')
        frame.pack(fill='both', expand=True, padx=14, pady=10)

        text = tk.Text(frame, bg='#1a1a24', fg='#c8c8d4',
                       insertbackground='#fff', relief='flat',
                       font=('Microsoft YaHei', 10),
                       wrap='word', padx=18, pady=14,
                       spacing1=2, spacing3=4,
                       selectbackground='#2e5c8a')
        sb = tk.Scrollbar(frame, command=text.yview, bg='#252530')
        text.configure(yscrollcommand=sb.set)
        sb.pack(side='right', fill='y')
        text.pack(side='left', fill='both', expand=True)

        text.insert('1.0', GUIDE_TEXT)

        # 高亮标题行
        for tag, pat, cfg in [
            ('h1', r'^【.*?】$', {'foreground': '#4fc3f7',
                                  'font': ('Microsoft YaHei', 11, 'bold')}),
            ('num', r'^\d+\. ', {'foreground': '#ffb74d'}),
            ('line', r'^━+$', {'foreground': '#3a4a5a'}),
        ]:
            text.tag_configure(tag, **cfg)
            idx = '1.0'
            import re as _re
            content = text.get('1.0', 'end')
            for m in _re.finditer(pat, content, _re.M):
                start = '1.0 + %d chars' % m.start()
                end = '1.0 + %d chars' % m.end()
                text.tag_add(tag, start, end)

        text.configure(state='disabled')

        # 底部按钮
        btnf = tk.Frame(self.win, bg='#13131a')
        btnf.pack(fill='x', pady=12)

        if first_run:
            self.var = tk.IntVar(value=0)
            tk.Checkbutton(btnf, text='下次不再显示', variable=self.var,
                           bg='#13131a', fg='#888', selectcolor='#252530',
                           activebackground='#13131a', activeforeground='#888',
                           font=('Microsoft YaHei', 9)).pack(side='left', padx=20)

        tk.Button(btnf, text='开始使用', width=14,
                  command=lambda: self.close(first_run),
                  bg='#2e7d32', fg='#fff', relief='flat',
                  font=('Microsoft YaHei', 11, 'bold'),
                  cursor='hand2').pack(side='right', padx=20, ipady=6)

        self.win.protocol('WM_DELETE_WINDOW', lambda: self.close(first_run))

    def close(self, first_run):
        if first_run and getattr(self, 'var', None):
            try:
                if self.var.get():
                    _save_setting('skip_guide', True)
            except Exception:
                pass
        try:
            self.win.destroy()
        except Exception:
            pass


def _settings_path():
    d = os.path.join(os.path.expanduser('~'), '.xiaoyu_zzz_mod')
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, 'settings.json')


def _load_settings():
    p = _settings_path()
    if os.path.exists(p):
        try:
            return json.load(open(p, encoding='utf-8'))
        except Exception:
            pass
    return {}


def _save_setting(k, v):
    s = _load_settings()
    s[k] = v
    try:
        json.dump(s, open(_settings_path(), 'w', encoding='utf-8'),
                  ensure_ascii=False, indent=2)
    except Exception:
        pass


class App:
    CW, CH = 214, 350
    PAGE_SIZE = 24

    def __init__(self, root):
        self.root = root
        self.root.title('%s  v%s' % (APP_NAME, VERSION))
        self.root.geometry('1480x950')

        # 窗口图标
        try:
            if os.path.exists(ICON_PATH):
                self.root.iconbitmap(default=ICON_PATH)
        except Exception:
            pass
        try:
            if HAS_PIL and os.path.exists(ICON_PATH):
                from PIL import ImageTk as _ITk
                _icon_img = Image.open(ICON_PATH)
                self._icon_photo = _ITk.PhotoImage(_icon_img)
                self.root.iconphoto(True, self._icon_photo)
        except Exception:
            pass

        self.root.minsize(900, 600)
        self.root.configure(bg='#101014')

        self.env = env_check.check_environment()
        self.mods = []
        self.images = {}
        self._card_buttons = {}
        self._page_cache = {}
        self._view_state = {}
        self.filter_state = 'all'
        self.search = ''
        self.changed = False

        self.load_mods()
        self.build_ui()

    # ---------- 数据 ----------
    def load_mods(self):
        if os.path.exists(DATA_JSON):
            try:
                raw = json.load(open(DATA_JSON, encoding='utf-8'))
                # raw: {mod_id: {name, cat, likes, views, has_thumb}}
                mods_dir = self.env.get('mods_dir')
                installed = {}
                if mods_dir and os.path.isdir(mods_dir):
                    for d in os.listdir(mods_dir):
                        installed[d] = True

                self.mods = []
                for mid, info in raw.items():
                    mid = int(mid)
                    t = os.path.join(THUMB_DIR, '%d.jpg' % mid)
                    self.mods.append({
                        'id': mid,
                        'name': info.get('name') or '',
                        'cat': info.get('cat') or '',
                        'likes': info.get('likes') or 0,
                        'views': info.get('views') or 0,
                        'thumb': t if os.path.exists(t) else None,
                    })
            except Exception as e:
                print('load mods failed:', e)

    # ---------- UI ----------
    def build_ui(self):
        # 顶栏
        bar = tk.Frame(self.root, bg='#17171d', height=56)
        bar.pack(fill='x')
        bar.pack_propagate(False)

        tk.Label(bar, text='🐟 小鱼 ZZZ Mod', font=('Microsoft YaHei', 15, 'bold'),
                 bg='#17171d', fg='#4fc3f7').pack(side='left', padx=14)

        tk.Label(bar, text='搜索:', bg='#17171d', fg='#777',
                 font=('Microsoft YaHei', 10)).pack(side='left', padx=(10, 4))
        self.sv = tk.StringVar()
        self.sv.trace('w', lambda *a: self.apply_filter())
        tk.Entry(bar, textvariable=self.sv, width=18, bg='#25252d', fg='#fff',
                 insertbackground='#fff', relief='flat',
                 font=('Microsoft YaHei', 10)).pack(side='left', ipady=5)

        self.fbtns = {}
        FILTERS = [
            ('all',      '全部'),
            ('downloaded', '已下载'),
            ('notdl',    '未下载'),
            ('on',       '已启用'),
            ('off',      '已禁用'),
        ]
        for key, txt in FILTERS:
            b = tk.Button(bar, text=txt, width=7,
                          command=lambda k=key: self.set_filter(k),
                          bg='#25252d', fg='#aaa', relief='flat',
                          font=('Microsoft YaHei', 9), cursor='hand2')
            b.pack(side='left', padx=2, ipady=4)
            self.fbtns[key] = b

        # 右侧操作
        self.launch_btn = tk.Button(
            bar, text='▶ 启动游戏', width=11, command=self.do_launch,
            bg='#2e7d32', fg='#fff', relief='flat',
            font=('Microsoft YaHei', 10, 'bold'), cursor='hand2')
        self.launch_btn.pack(side='right', padx=6, ipady=5)

        tk.Button(bar, text='检查更新', width=8, command=self.check_update,
                  bg='#25252d', fg='#7cb8ff', relief='flat',
                  font=('Microsoft YaHei', 9), cursor='hand2').pack(side='right', padx=2, ipady=4)
        tk.Button(bar, text='说明', width=6,
                  command=lambda: GuideWindow(self.root),
                  bg='#25252d', fg='#7cb8ff', relief='flat',
                  font=('Microsoft YaHei', 9), cursor='hand2').pack(side='right', padx=2, ipady=4)
        tk.Button(bar, text='刷新', width=6, command=self.refresh,
                  bg='#25252d', fg='#aaa', relief='flat',
                  font=('Microsoft YaHei', 9), cursor='hand2').pack(side='right', padx=2, ipady=4)
        tk.Button(bar, text='一键去重', width=9, command=self.dedup,
                  bg='#ef6c00', fg='#fff', relief='flat',
                  font=('Microsoft YaHei', 9), cursor='hand2').pack(side='right', padx=2, ipady=4)
        tk.Button(bar, text='打开目录', width=8, command=self.open_mods,
                  bg='#25252d', fg='#aaa', relief='flat',
                  font=('Microsoft YaHei', 9), cursor='hand2').pack(side='right', padx=2, ipady=4)
        tk.Button(bar, text='设置', width=6, command=self.open_settings,
                  bg='#25252d', fg='#aaa', relief='flat',
                  font=('Microsoft YaHei', 9), cursor='hand2').pack(side='right', padx=2, ipady=4)

        # F10 提示条
        self.tip = tk.Label(
            self.root,
            text='💡 修改 mod 后，切回游戏按 F10 键即可生效（无需重启）',
            bg='#16324f', fg='#6cb6ff', anchor='w', padx=14, pady=6,
            font=('Microsoft YaHei', 10))
        self.tip.pack(fill='x')

        # 状态栏
        self.status = tk.Label(self.root, text='', bg='#0a0a0c', fg='#666',
                               anchor='w', font=('Microsoft YaHei', 9))
        self.status.pack(side='bottom', fill='x', ipady=5, padx=8)

        # 滚动区
        wrap = tk.Frame(self.root, bg='#101014')
        wrap.pack(fill='both', expand=True)
        self.canvas = tk.Canvas(wrap, bg='#101014', highlightthickness=0)
        vsb = tk.Scrollbar(wrap, orient='vertical', command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=vsb.set)
        vsb.pack(side='right', fill='y')
        self.canvas.pack(side='left', fill='both', expand=True)

        self.grid_frame = tk.Frame(self.canvas, bg='#101014')
        self._win = self.canvas.create_window((8, 8), window=self.grid_frame, anchor='nw')
        self.grid_frame.bind('<Configure>',
                             lambda e: self.canvas.configure(scrollregion=self.canvas.bbox('all')))
        self.canvas.bind('<Configure>', self.on_resize)
        self.canvas.bind_all('<MouseWheel>',
                             lambda e: self.canvas.yview_scroll(int(-e.delta / 120), 'units'))

        self.set_filter('all')
        # 延迟渲染，等窗口完全显示
        self.root.after(100, self.render)

        # 首次启动显示说明书
        try:
            s = _load_settings()
            if not s.get('skip_guide'):
                self.root.after(400, lambda: GuideWindow(self.root, first_run=True))
        except Exception:
            pass
        self.root.bind('<Configure>', self.on_window_config)

    def on_window_config(self, e):
        """只在窗口尺寸真正变化时重绘，位置变化不触发"""
        if e.widget is not self.root:
            return
        size = (e.width, e.height)
        if size == getattr(self, '_last_size', None):
            return
        self._last_size = size
        # 防抖：250ms 后才重绘
        if getattr(self, '_resize_job', None):
            try:
                self.root.after_cancel(self._resize_job)
            except Exception:
                pass
        self._resize_job = self.root.after(250, self._do_resize_render)

    def _do_resize_render(self):
        self._resize_job = None
        try:
            w = self.canvas.winfo_width()
            self.canvas.itemconfig(self._win, width=max(200, w - 16))
        except Exception:
            pass
        self.render()

    def on_resize(self, e):
        """Canvas 尺寸变化（内部调用）"""
        w = (e.width, e.height)
        if w == getattr(self, '_last_canvas_size', None):
            return
        self._last_canvas_size = w
        self.canvas.itemconfig(self._win, width=max(200, e.width - 16))

    def _save_view_state(self):
        """保存当前筛选的滚动位置和已加载数量"""
        key = (self.filter_state, self.search)
        try:
            y = self.canvas.yview()[0]
        except Exception:
            y = 0.0
        self._view_state[key] = {
            'scroll': y,
            'loaded': getattr(self, '_render_target', self.PAGE_SIZE),
        }

    def set_filter(self, f):
        # 先保存当前筛选的滚动位置
        self._save_view_state()
        self.filter_state = f
        for k, b in self.fbtns.items():
            b.configure(bg='#4fc3f7' if k == f else '#25252d',
                        fg='#000' if k == f else '#aaa')
        self.render()

    def apply_filter(self):
        new_search = self.sv.get().lower().strip()
        if new_search == self.search:
            return
        self._save_view_state()
        self.search = new_search
        self.render()

    # ---------- 热更新 ----------
    def check_update(self):
        """检查数据更新"""
        import data_updater

        # 更新地址可以放在 data/update_url.txt 里方便修改
        url_file = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                'data', 'update_url.txt')
        update_url = ''
        if os.path.exists(url_file):
            update_url = open(url_file, encoding='utf-8').read().strip()

        base = os.path.dirname(os.path.abspath(__file__))
        if getattr(sys, 'frozen', False):
            base = os.path.dirname(sys.executable)

        updater = data_updater.DataUpdater(base, update_url)

        if not update_url:
            local = updater.local_version()
            messagebox.showinfo(
                '检查更新',
                '当前数据版本：%s\nmod 总数：%d\n缩略图：%d 张\n\n'
                '尚未配置更新服务器。\n\n'
                '配置方法：在 data 目录下创建 update_url.txt，\n'
                '内容写远程 version.json 的地址。'
                % (local.get('data_version'), local.get('total_mods') or 0,
                   local.get('total_thumbs') or 0))
            return

        # 显示检查中
        self.status.configure(text='正在检查更新...')

        def work():
            info = updater.check()
            self.root.after(0, lambda: self._on_check_done(updater, info))

        threading.Thread(target=work, daemon=True).start()

    def _on_check_done(self, updater, info):
        if info.get('error'):
            messagebox.showwarning('检查更新', info['error'])
            self.refresh()
            return

        local = info['local']
        remote = info.get('remote') or {}

        if not info.get('has_update'):
            messagebox.showinfo(
                '检查更新',
                '已是最新数据版本\n\n'
                '版本：%s\nmod 总数：%d\n缩略图：%d 张'
                % (local.get('data_version'), local.get('total_mods') or 0,
                   local.get('total_thumbs') or 0))
            self.refresh()
            return

        changelog = remote.get('changelog') or ''
        msg = ('发现新数据版本！\n\n'
               '本地版本：%s\n远程版本：%s\n\n'
               'mod 总数：%d → %d\n缩略图：%d → %d\n'
               % (local.get('data_version'), remote.get('data_version'),
                  local.get('total_mods') or 0, remote.get('total_mods') or 0,
                  local.get('total_thumbs') or 0, remote.get('total_thumbs') or 0))
        if changelog:
            msg += '\n更新内容：\n' + changelog + '\n'
        msg += '\n现在下载更新？（大小约 %.1f MB）' % (
            (remote.get('size') or 0) / 1048576)

        if not messagebox.askyesno('发现更新', msg):
            self.refresh()
            return

        # 下载窗口
        win = tk.Toplevel(self.root)
        win.title('下载更新')
        win.geometry('480x180')
        win.configure(bg='#17171d')
        win.transient(self.root)

        tk.Label(win, text='正在下载数据更新...', bg='#17171d', fg='#6cb6ff',
                 font=('Microsoft YaHei', 11, 'bold')).pack(pady=(20, 8))

        from tkinter import ttk
        pb = ttk.Progressbar(win, length=420, mode='determinate')
        pb.pack(pady=6)

        lbl = tk.Label(win, text='', bg='#17171d', fg='#888',
                       font=('Microsoft YaHei', 9))
        lbl.pack()

        def progress(pct, text):
            def _ui():
                pb['value'] = pct
                lbl.configure(text=text)
            try:
                self.root.after(0, _ui)
            except Exception:
                pass

        def work():
            ok, msg = updater.download_and_apply(remote, progress=progress)

            def done():
                try:
                    win.destroy()
                except Exception:
                    pass
                if ok:
                    messagebox.showinfo('更新完成', msg + '\n\n即将刷新列表。')
                    self.refresh()
                else:
                    messagebox.showerror('更新失败', msg)
                    self.refresh()

            self.root.after(0, done)

        threading.Thread(target=work, daemon=True).start()

    def refresh(self):
        self.env = env_check.check_environment()
        self._folder_index = {}
        self.load_mods()
        self.changed = False
        self.tip.configure(bg='#16324f', fg='#6cb6ff',
                           text='💡 修改 mod 后，切回游戏按 F10 键即可生效（无需重启）')
        self.render()

    # ---------- 渲染 ----------
    def _match_filter(self, m):
        f = self.filter_state
        if f == 'all':
            return True
        installed = self.is_installed(m['id'], m['name'])
        if f == 'downloaded':
            return installed
        if f == 'notdl':
            return not installed
        if f == 'on':
            return installed and self.is_enabled(m['id'], m['name'])
        if f == 'off':
            return installed and not self.is_enabled(m['id'], m['name'])
        return True

    def render(self, keep_scroll=True, reset_scroll=False):
        self._scan_mods_dir()
        # 记住滚动位置
        old_y = 0.0
        if not reset_scroll:
            try:
                old_y = self.canvas.yview()[0]
            except Exception:
                pass

        for w in self.grid_frame.winfo_children():
            w.destroy()
        self.images.clear()
        self._card_buttons.clear()
        self._shown = []
        self._render_idx = 0

        shown = []
        for m in self.mods:
            if self.search and self.search not in m['name'].lower():
                continue
            if not self._match_filter(m):
                continue
            shown.append(m)
        shown.sort(key=lambda x: -x['likes'])
        self._shown = shown

        # 恢复该筛选键对应的已加载数量
        cache_key = (self.filter_state, self.search)
        state = self._view_state.get(cache_key, {})
        loaded = state.get('loaded', self.PAGE_SIZE)
        self._render_target = min(loaded, len(shown))
        self._render_batch()

        ready = env_check.is_ready(self.env)
        n_dl = sum(1 for m in self.mods if self.is_installed(m['id'], m['name']))
        self.status.configure(
            text='共 %d 个 | 已下载 %d 个 | 显示 %d 个 | 游戏: %s | %s'
                 % (len(self.mods), n_dl, len(shown),
                    self.env.get('game_path') or '未找到',
                    '环境就绪' if ready else '环境不完整'))

        # 恢复该筛选自己的滚动位置
        target_y = state.get('scroll', 0.0)
        if reset_scroll:
            target_y = 0.0

        def _restore():
            try:
                self.canvas.yview_moveto(max(0.0, min(1.0, target_y)))
            except Exception:
                pass

        self.root.after(80, _restore)

    def _render_batch(self):
        if not hasattr(self, '_shown'):
            return
        total = len(self._shown)
        start = self._render_idx
        target = getattr(self, '_render_target', total)
        end = min(start + self.PAGE_SIZE, target, total)

        avail = max(self.canvas.winfo_width() - 24, 400)
        cols = max(1, avail // (self.CW + 10))

        for i in range(start, end):
            m = self._shown[i]
            self.card(m, i // cols, i % cols)

        self._render_idx = end

        if end < total:
            r = end // cols + 1
            btn = tk.Button(self.grid_frame,
                            text='▼ 加载更多 (已显示 %d / %d)' % (end, total),
                            command=self._load_more,
                            bg='#2a3a5a', fg='#7cb8ff',
                            relief='flat', font=('Microsoft YaHei', 11, 'bold'),
                            cursor='hand2')
            btn.grid(row=r, column=0, columnspan=cols,
                     pady=16, padx=8, sticky='ew')

    def _load_more(self):
        for w in list(self.grid_frame.winfo_children()):
            if isinstance(w, tk.Button):
                w.destroy()
        self._render_target = getattr(self, '_render_target', 0) + self.PAGE_SIZE
        self._render_batch()

    def card(self, m, r, c):
        W, H = self.CW, self.CH
        IMG_H = 158

        f = tk.Frame(self.grid_frame, bg='#1b1b22', width=W, height=H,
                     highlightthickness=1, highlightbackground='#2a2a33')
        f.grid(row=r, column=c, padx=4, pady=4)
        f.grid_propagate(False)
        f.pack_propagate(False)

        hold = tk.Frame(f, bg='#08080a', width=W - 2, height=IMG_H)
        hold.place(x=0, y=0, width=W - 2, height=IMG_H)
        lbl = tk.Label(hold, bg='#08080a')
        lbl.place(relx=0.5, rely=0.5, anchor='center')

        if m['thumb'] and HAS_PIL:
            key = m['id']
            ph = self.images.get(key)
            if ph is None:
                try:
                    im = Image.open(m['thumb'])
                    if im.mode != 'RGB':
                        im = im.convert('RGB')
                    ph = ImageTk.PhotoImage(im)
                    self.images[key] = ph
                except Exception:
                    ph = None
            if ph is not None:
                lbl.configure(image=ph)
            else:
                lbl.configure(text='X', fg='#444')
        else:
            lbl.configure(text='NO', fg='#2a2a2a')

        tk.Label(f, text=(m['name'] or '')[:60], bg='#1b1b22', fg='#ddd',
                 wraplength=W - 18, justify='left', anchor='nw',
                 font=('Microsoft YaHei', 9)).place(
            x=8, y=IMG_H + 4, width=W - 16, height=42)

        ch = detect_char(m['name'])
        if ch:
            tk.Label(f, text=ch, bg='#1b1b22', fg='#ffb74d',
                     font=('Microsoft YaHei', 8)).place(x=8, y=IMG_H + 50)

        tk.Label(f, text='+%d' % m['likes'], bg='#1b1b22', fg='#666',
                 font=('Microsoft YaHei', 8)).place(x=W - 8, y=IMG_H + 50, anchor='ne')

        installed = self.is_installed(m['id'], m['name'])
        enabled = self.is_enabled(m['id'], m['name'])

        if installed:
            # 已安装 → 显示启用/禁用按钮
            btn = tk.Button(f,
                            text='✓ 已启用' if enabled else '✗ 已禁用',
                            command=lambda: self.toggle_mod(m),
                            bg='#2a3f2a' if enabled else '#5a2a2a',
                            fg='#8f8' if enabled else '#f88',
                            activebackground='#2e7d32' if enabled else '#7d2e2e',
                            activeforeground='#ffffff',
                            relief='flat', bd=0,
                            font=('Microsoft YaHei', 9, 'bold'),
                            cursor='hand2')
            btn.place(x=8, y=IMG_H + 68, width=W - 16, height=30)
            btn.lift()
            self._card_buttons[m['id']] = btn
        else:
            # 未安装 → 显示下载按钮
            btn = tk.Button(f,
                            text='⬇ 下载',
                            command=lambda: self.download_mod(m),
                            bg='#1a5a9a', fg='#ffffff',
                            activebackground='#1565c0',
                            activeforeground='#ffffff',
                            relief='flat', bd=0,
                            font=('Microsoft YaHei', 9, 'bold'),
                            cursor='hand2')
            btn.place(x=8, y=IMG_H + 68, width=W - 16, height=30)
            btn.lift()
            self._card_buttons[m['id']] = btn

    def _scan_mods_dir(self):
        """扫描 Mods 目录，建立 name → [folders] 索引（只扫一次）"""
        import re as _re
        mods_dir = self.env.get('mods_dir')
        self._folder_index = {}
        if not mods_dir or not os.path.isdir(mods_dir):
            return
        try:
            entries = os.listdir(mods_dir)
        except OSError:
            return
        for d in entries:
            real = d[9:] if d.startswith('DISABLED_') else d
            mm = _re.match(r'^(.*)_(\d+)$', real)
            base = mm.group(1) if mm else real
            k = _re.sub(r'[^\w\s]', ' ', base.lower())
            k = _re.sub(r'\s+', ' ', k).strip()
            if not k:
                continue
            self._folder_index.setdefault(k, []).append(d)

    def _find_folders(self, m):
        """用 mod 名称匹配 Mods 里的文件夹（用索引，不重复扫描）"""
        import re as _re
        if not hasattr(self, '_folder_index'):
            self._scan_mods_dir()
        name = m.get('name') or ''
        if not name:
            return []
        key = _re.sub(r'[^\w\s]', ' ', name.lower())
        key = _re.sub(r'\s+', ' ', key).strip()
        if not key:
            return []
        return list(self._folder_index.get(key, []))

    def is_installed(self, mid, name=None):
        """检查 mod 是否已安装"""
        if name is None:
            return False
        return len(self._find_folders({'name': name})) > 0

    def is_enabled(self, mid, name=None):
        """检查 mod 是否启用"""
        if name is None:
            return False
        for d in self._find_folders({'name': name}):
            if not d.startswith('DISABLED_'):
                return True
        return False

    def toggle_mod(self, m):
        """切换 mod 启用/禁用（只更新单张卡片，不重绘页面）"""
        import os as _os
        mods_dir = self.env.get('mods_dir')
        if not mods_dir:
            messagebox.showerror('错误', '未找到 Mods 目录')
            return

        folders = self._find_folders(m)
        if not folders:
            messagebox.showwarning('未找到',
                                   '没有找到这个 mod 的安装文件夹。\n\n'
                                   '请确认它已经安装到 Mods 目录。')
            return

        enabled = [d for d in folders if not d.startswith('DISABLED_')]
        want_enable = (len(enabled) == 0)

        changed = 0
        errors = []
        for d in folders:
            full = _os.path.join(mods_dir, d)
            if want_enable:
                if not d.startswith('DISABLED_'):
                    continue
                target = d[9:]
            else:
                if d.startswith('DISABLED_'):
                    continue
                target = 'DISABLED_' + d

            dst = _os.path.join(mods_dir, target)
            if _os.path.exists(dst):
                errors.append('%s -> 目标已存在' % d[:40])
                continue
            try:
                _os.rename(full, dst)
                changed += 1
            except OSError as e:
                errors.append('%s -> %s' % (d[:30], str(e)[:40]))

        if not changed:
            msg = '没有发生任何改变。'
            if errors:
                msg += '\n\n原因:\n' + '\n'.join(errors[:5])
            messagebox.showwarning('切换失败', msg)
            return

        self._scan_mods_dir()
        self.set_changed_tip()

        # 只更新这张卡片的按钮，不重绘
        btn = self._card_buttons.get(m['id'])
        if btn is not None:
            try:
                now_enabled = self.is_enabled(m['id'], m['name'])
                btn.configure(
                    text='[ON] 已启用' if now_enabled else '[OFF] 已禁用',
                    bg='#2a3f2a' if now_enabled else '#5a2a2a',
                    fg='#8f8' if now_enabled else '#f88',
                    activebackground='#2e7d32' if now_enabled else '#7d2e2e')
            except Exception:
                pass
        else:
            self.render()

    def set_changed_tip(self):
        """显示「按 F10 生效」的提示"""
        try:
            self.tip.configure(bg='#5f3a1e', fg='#ffc107',
                               text='⚠ 修改已完成！请切回游戏窗口，按 F10 键生效')
        except Exception:
            pass

    def do_launch(self):
        """启动游戏并注入 mod"""
        if not self.env.get('game_path'):
            messagebox.showerror('无法启动', '未找到绝区零游戏安装目录。\n请确认游戏已安装。')
            return
        if not self.env.get('zzmi_dir'):
            messagebox.showerror(
                '需要 XXMI Launcher',
                '检测到未安装 XXMI Launcher。\n\n'
                '小鱼 ZZZ Mod 依赖 XXMI 的 ZZMI 组件来加载 mod。\n\n'
                '请先安装 XXMI Launcher：\n'
                'https://github.com/SpectrumQT/XXMI-Launcher/releases\n\n'
                '安装后在 XXMI Launcher 里选择 ZZMI 并完成部署。')
            return

        dll = os.path.join(self.env['zzmi_dir'], 'd3d11.dll')
        if not os.path.exists(dll):
            messagebox.showerror('文件缺失',
                                 'ZZMI 的注入文件缺失：\n%s\n\n'
                                 '请打开 XXMI Launcher 重新部署 ZZMI。' % dll)
            return

        if not injector.is_admin():
            if messagebox.askyesno('需要管理员权限',
                                   '注入 mod 需要管理员权限。\n\n现在以管理员身份重启软件？'):
                if not injector.elevate_and_run():
                    messagebox.showerror('失败', '提权失败，请手动右键「以管理员身份运行」')
            return

        game_dir = self.env['game_path']
        self.launch_btn.configure(text='启动中...', state='disabled', bg='#555')

        def work():
            try:
                ok, msg = injector.launch_and_inject(game_dir, dll, log=print)
                if ok:
                    self.root.after(0, lambda: messagebox.showinfo(
                        '启动成功',
                        '游戏已启动，mod 已注入！\n\n'
                        '· 进入游戏后按 F10 可重载 mod\n'
                        '· 同一个角色只能启用一个 mod'))
                else:
                    self.root.after(0, lambda: messagebox.showerror('启动失败', msg))
            finally:
                self.root.after(0, lambda: self.launch_btn.configure(
                    text='▶ 启动游戏', state='normal', bg='#2e7d32'))

        threading.Thread(target=work, daemon=True).start()

    def open_settings(self):
        import settings
        settings.SettingsWindow(self.root, self.env, self.on_settings_saved)

    def on_settings_saved(self, env):
        self.env = env
        self.refresh()

    def open_mods(self):
        d = self.env.get('mods_dir')
        if d and os.path.isdir(d):
            subprocess.Popen(['explorer', d])
        else:
            messagebox.showerror('错误', '未找到 Mods 目录')

    def download_mod(self, m):
        """下载并安装 mod（内置下载器）"""
        mods_dir = self.env.get('mods_dir')
        if not mods_dir:
            messagebox.showerror('错误', '未找到 Mods 目录\n请在「设置」里指定')
            return
        if not os.path.isdir(mods_dir):
            messagebox.showerror('错误', 'Mods 目录不存在:\n' + mods_dir)
            return

        import downloader

        def on_done():
            try:
                self.render()
            except Exception:
                pass

        downloader.DownloadWindow(self.root, m, mods_dir, on_done=on_done)

    def dedup(self):
        """一键去重：同角色只保留点赞最高的 mod"""
        mods_dir = self.env.get('mods_dir')
        if not mods_dir or not os.path.isdir(mods_dir):
            messagebox.showerror('错误', '未找到 Mods 目录')
            return

        # 按角色分组已安装的 mod
        groups = {}
        try:
            entries = os.listdir(mods_dir)
        except OSError:
            return

        for d in entries:
            p = os.path.join(mods_dir, d)
            if not os.path.isdir(p):
                continue
            real = d[9:] if d.startswith('DISABLED_') else d
            # 从文件夹名提取 mod_id
            import re
            mm = re.search(r'_(\d+)$', real)
            if not mm:
                continue
            mid = int(mm.group(1))
            ch = detect_char(real)
            if not ch:
                continue
            groups.setdefault(ch, []).append({
                'folder': d, 'id': mid, 'char': ch,
                'likes': self.get_likes(mid),
            })

        if not groups:
            messagebox.showinfo('一键去重',
                                '未找到已安装的角色 mod。\n\n'
                                '请先下载并安装一些 mod。')
            return

        disabled = 0
        detail = []
        for ch, lst in groups.items():
            if len(lst) < 2:
                continue
            lst.sort(key=lambda x: -x['likes'])
            keep = lst[0]
            # 确保保留者启用
            if keep['folder'].startswith('DISABLED_'):
                try:
                    os.rename(os.path.join(mods_dir, keep['folder']),
                              os.path.join(mods_dir, keep['folder'][9:]))
                except OSError:
                    pass
            for it in lst[1:]:
                if not it['folder'].startswith('DISABLED_'):
                    try:
                        os.rename(os.path.join(mods_dir, it['folder']),
                                  os.path.join(mods_dir, 'DISABLED_' + it['folder']))
                        disabled += 1
                    except OSError:
                        pass
            detail.append('%s: 保留 %d 赞，禁用 %d 个' % (ch, keep['likes'], len(lst) - 1))

        msg = '已禁用 %d 个重复 mod\n\n' % disabled
        msg += '\n'.join(detail[:10])
        if len(detail) > 10:
            msg += '\n... 共 %d 个角色' % len(detail)
        msg += '\n\n回到游戏按 F10 生效'
        messagebox.showinfo('一键去重完成', msg)
        self.refresh()

    def get_likes(self, mid):
        """查 mod 的点赞数"""
        for m in self.mods:
            if m['id'] == mid:
                return m['likes']
        return 0

    def focus_game(self):
        """切回游戏窗口"""
        try:
            import ctypes
            hwnd = ctypes.windll.user32.FindWindowW(None, '绝区零')
            if hwnd:
                ctypes.windll.user32.SetForegroundWindow(hwnd)
                return True
        except Exception:
            pass
        return False


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == '__main__':
    main()
