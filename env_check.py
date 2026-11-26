"""
游戏路径与 XXMI 环境检测
"""
import os
import winreg


def find_game_path():
    """自动查找绝区零游戏路径"""
    # 1. 注册表
    reg_paths = [
        (winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\ZenlessZoneZero'),
        (winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\ZenlessZoneZero'),
        (winreg.HKEY_CURRENT_USER, r'SOFTWARE\miHoYo\ZenlessZoneZero'),
        (winreg.HKEY_CURRENT_USER, r'Software\miHoYo\ZenlessZoneZero'),
    ]
    for hkey, sub in reg_paths:
        try:
            with winreg.OpenKey(hkey, sub) as k:
                for name in ('InstallPath', 'InstallLocation', 'GamePath', 'Path'):
                    try:
                        v, _ = winreg.QueryValueEx(k, name)
                        if v and os.path.isdir(v):
                            exe = os.path.join(v, 'ZenlessZoneZero.exe')
                            if os.path.exists(exe):
                                return v
                    except OSError:
                        pass
        except OSError:
            pass

    # 2. 常见路径
    for root in ('C:\\', 'D:\\', 'E:\\', 'F:\\'):
        for name in ('ZenlessZoneZero Game', '绝区零', 'ZenlessZoneZero'):
            p = os.path.join(root, name)
            if os.path.exists(os.path.join(p, 'ZenlessZoneZero.exe')):
                return p

    # 3. TapTap 的 PC Games 目录
    for root in ('C:\\', 'D:\\', 'E:\\', 'F:\\'):
        taptap = os.path.join(root, 'TapTap', 'PC Games')
        if os.path.isdir(taptap):
            try:
                for d in os.listdir(taptap):
                    p = os.path.join(taptap, d)
                    if os.path.exists(os.path.join(p, 'ZenlessZoneZero.exe')):
                        return p
            except OSError:
                pass

    return None


def find_zzmi_dir():
    """查找 XXMI Launcher 的 ZZMI 目录"""
    appdata = os.environ.get('APPDATA', '')
    if not appdata:
        return None
    p = os.path.join(appdata, 'XXMI Launcher', 'ZZMI')
    return p if os.path.isdir(p) else None


def find_mods_dir():
    z = find_zzmi_dir()
    if z:
        m = os.path.join(z, 'Mods')
        if os.path.isdir(m):
            return m
    return None


def find_xxmi_launcher():
    """查找 XXMI Launcher.exe"""
    candidates = []
    appdata = os.environ.get('APPDATA', '')
    if appdata:
        candidates.append(os.path.join(appdata, 'XXMI Launcher',
                                       'Resources', 'Bin', 'XXMI Launcher.exe'))
    for root in ('C:\\', 'D:\\', 'E:\\', 'F:\\'):
        candidates.append(os.path.join(root, 'XXMI', 'Resources', 'Bin',
                                       'XXMI Launcher.exe'))
    candidates.append(os.path.join('C:\\ZZZ_Mods\\XXMI\\Resources\\Bin',
                                   'XXMI Launcher.exe'))
    candidates.append(os.path.join('D:\\ZZZ_Mods\\XXMI\\Resources\\Bin',
                                   'XXMI Launcher.exe'))
    for c in candidates:
        if os.path.exists(c):
            return c
    return None


def check_environment():
    """返回环境检测结果"""
    return {
        'game_path': find_game_path(),
        'zzmi_dir': find_zzmi_dir(),
        'mods_dir': find_mods_dir(),
        'xxmi_launcher': find_xxmi_launcher(),
    }


def is_ready(env):
    """判断是否可以启动游戏注入"""
    return bool(env.get('game_path') and env.get('zzmi_dir')
                and os.path.exists(os.path.join(env['zzmi_dir'], 'd3d11.dll')))


def diagnose(env):
    """生成缺什么的中文说明"""
    problems = []
    if not env.get('game_path'):
        problems.append('未找到绝区零游戏安装目录')
    if not env.get('zzmi_dir'):
        problems.append('未安装 XXMI Launcher（或 ZZMI 包未部署）')
    elif not os.path.exists(os.path.join(env['zzmi_dir'], 'd3d11.dll')):
        problems.append('ZZMI 的注入文件 d3d11.dll 缺失')
    return problems
