"""
设置窗口
"""
import json
import os
import tkinter as tk
from tkinter import filedialog, messagebox


class SettingsWindow:
    def __init__(self, parent, env, on_save):
        self.env = dict(env)
        self.on_save = on_save

        self.win = tk.Toplevel(parent)
        self.win.title('设置 - 小鱼 ZZZ Mod')
        self.win.geometry('680x400')
        self.win.configure(bg='#17171d')
        self.win.transient(parent)
        self.win.grab_set()

        tk.Label(self.win, text='路径设置', bg='#17171d', fg='#4fc3f7',
                 font=('Microsoft YaHei', 13, 'bold')).pack(anchor='w', padx=20, pady=(18, 10))

        self.rows = {}
        for key, label in (('game_path', '游戏目录'),
                           ('zzmi_dir', 'ZZMI 目录'),
                           ('mods_dir', 'Mods 目录')):
            self.make_row(key, label)

        # 说明
        tk.Label(self.win,
                 text='说明：\n'
                      '· 游戏目录 = 包含 ZenlessZoneZero.exe 的文件夹\n'
                      '· ZZMI 目录 = XXMI Launcher 部署的 ZZMI 文件夹\n'
                      '  （通常在 %APPDATA%\\XXMI Launcher\\ZZMI）\n'
                      '· 若检测不到，请确认已安装 XXMI Launcher',
                 bg='#17171d', fg='#777', justify='left',
                 font=('Microsoft YaHei', 9)).pack(anchor='w', padx=20, pady=10)

        # 按钮
        btnf = tk.Frame(self.win, bg='#17171d')
        btnf.pack(fill='x', padx=20, pady=(6, 16))

        tk.Button(btnf, text='自动检测', width=10, command=self.auto_detect,
                  bg='#25252d', fg='#ccc', relief='flat',
                  font=('Microsoft YaHei', 10), cursor='hand2').pack(side='left', ipady=5)
        tk.Button(btnf, text='保存', width=10, command=self.save,
                  bg='#2e7d32', fg='#fff', relief='flat',
                  font=('Microsoft YaHei', 10, 'bold'), cursor='hand2').pack(side='right', ipady=5)
        tk.Button(btnf, text='取消', width=10, command=self.win.destroy,
                  bg='#25252d', fg='#ccc', relief='flat',
                  font=('Microsoft YaHei', 10), cursor='hand2').pack(side='right', padx=8, ipady=5)

    def make_row(self, key, label):
        f = tk.Frame(self.win, bg='#17171d')
        f.pack(fill='x', padx=20, pady=5)

        tk.Label(f, text=label, bg='#17171d', fg='#aaa', width=10,
                 anchor='w', font=('Microsoft YaHei', 10)).pack(side='left')

        sv = tk.StringVar(value=self.env.get(key) or '')
        self.rows[key] = sv
        tk.Entry(f, textvariable=sv, bg='#25252d', fg='#fff',
                 insertbackground='#fff', relief='flat',
                 font=('Microsoft YaHei', 9)).pack(side='left', fill='x',
                                                   expand=True, ipady=5)

        tk.Button(f, text='浏览', width=6,
                  command=lambda k=key, s=sv: self.browse(k, s),
                  bg='#25252d', fg='#ccc', relief='flat',
                  font=('Microsoft YaHei', 9), cursor='hand2').pack(side='left', padx=(6, 0), ipady=4)

    def browse(self, key, sv):
        d = filedialog.askdirectory(title='选择目录', initialdir=sv.get() or 'C:\\')
        if d:
            sv.set(d.replace('/', '\\'))

    def auto_detect(self):
        import env_check
        e = env_check.check_environment()
        for k, sv in self.rows.items():
            if e.get(k):
                sv.set(e[k])
        messagebox.showinfo('完成', '已自动检测')

    def save(self):
        for k, sv in self.rows.items():
            self.env[k] = sv.get().strip()
        # 确保 mods_dir 从 zzmi_dir 推导
        if self.env.get('zzmi_dir') and not self.env.get('mods_dir'):
            self.env['mods_dir'] = os.path.join(self.env['zzmi_dir'], 'Mods')
        self.on_save(self.env)
        self.win.destroy()
