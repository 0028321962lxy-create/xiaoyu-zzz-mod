"""
ZZMI 环境检查 + mod 状态诊断
"""
import os
import re

ZZMI_DIR = os.path.expandvars(r'%APPDATA%\XXMI Launcher\ZZMI')


def check_zzmi():
    """检查 ZZMI 环境是否完整"""
    result = {
        'ok': False,
        'errors': [],
        'warnings': [],
        'info': {},
    }

    if not os.path.isdir(ZZMI_DIR):
        result['errors'].append('ZZMI 目录不存在: %s' % ZZMI_DIR)
        return result

    # 关键文件
    required = {
        'd3dx.ini': os.path.join(ZZMI_DIR, 'd3dx.ini'),
        'd3d11.dll': os.path.join(ZZMI_DIR, 'd3d11.dll'),
        'Core/ZZMI/main.ini': os.path.join(ZZMI_DIR, 'Core', 'ZZMI', 'main.ini'),
        'Mods': os.path.join(ZZMI_DIR, 'Mods'),
    }
    for name, path in required.items():
        if os.path.exists(path):
            result['info'][name] = 'OK'
        else:
            result['errors'].append('缺少 %s' % name)

    if result['errors']:
        return result

    # 检查 d3dx.ini 配置
    try:
        d3dx = open(required['d3dx.ini'], encoding='utf-8', errors='replace').read()
        result['info']['include_mods'] = 'include_recursive = Mods' in d3dx
        if not result['info']['include_mods']:
            result['errors'].append('d3dx.ini 缺少 include_recursive = Mods')
    except Exception as e:
        result['errors'].append('读取 d3dx.ini 失败')

    # 检查 main.ini 里 costume_mods
    try:
        main = open(required['Core/ZZMI/main.ini'], encoding='utf-8', errors='replace').read()
        m = re.search(r'global\s+\$costume_mods\s*=\s*(\d+)', main)
        if m:
            result['info']['costume_mods_default'] = int(m.group(1))
            if int(m.group(1)) == 0:
                result['warnings'].append(
                    'costume_mods 默认是 0，需要在游戏里按 F6 开启')
        else:
            result['warnings'].append(
                'main.ini 里没有 $costume_mods 默认值，可能需要在游戏里按 F6')
    except Exception:
        pass

    # 统计启用的 mod
    mods_dir = required['Mods']
    try:
        entries = os.listdir(mods_dir)
        enabled = [d for d in entries
                   if os.path.isdir(os.path.join(mods_dir, d))
                   and not d.startswith('DISABLED')]
        result['info']['mods_total'] = len(entries)
        result['info']['mods_enabled'] = len(enabled)
        if len(enabled) == 0:
            result['warnings'].append('当前没有启用任何 mod')
    except Exception:
        result['warnings'].append('无法读取 Mods 目录')

    result['ok'] = len(result['errors']) == 0
    return result


def check_mod_ini(mod_path):
    """检查单个 mod 的 ini 是否正常"""
    info = {'has_ini': False, 'hash_count': 0, 'has_present': False}
    try:
        for root, dirs, fs in os.walk(mod_path):
            for f in fs:
                if f.lower().endswith('.ini'):
                    info['has_ini'] = True
                    try:
                        txt = open(os.path.join(root, f),
                                   encoding='utf-8', errors='replace').read()
                        info['hash_count'] += len(re.findall(r'^\s*hash\s*=', txt, re.M))
                        if '[Present]' in txt:
                            info['has_present'] = True
                    except Exception:
                        pass
    except Exception:
        pass
    return info
