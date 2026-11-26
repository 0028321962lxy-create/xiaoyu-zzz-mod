"""
独立注入器
用 CreateRemoteThread 把 d3d11.dll 注入到 ZenlessZoneZero.exe
不依赖 XXMI Launcher
"""
import ctypes
import os
import subprocess
import time
from ctypes import wintypes

kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)

CREATE_SUSPENDED = 0x00000004
MEM_COMMIT = 0x1000
MEM_RESERVE = 0x2000
MEM_RELEASE = 0x8000
PAGE_READWRITE = 0x04

# 正确声明 64 位签名
kernel32.VirtualAllocEx.restype = ctypes.c_void_p
kernel32.VirtualAllocEx.argtypes = [wintypes.HANDLE, ctypes.c_void_p,
                                    ctypes.c_size_t, wintypes.DWORD, wintypes.DWORD]
kernel32.WriteProcessMemory.restype = wintypes.BOOL
kernel32.WriteProcessMemory.argtypes = [wintypes.HANDLE, ctypes.c_void_p,
                                        ctypes.c_void_p, ctypes.c_size_t,
                                        ctypes.POINTER(ctypes.c_size_t)]
kernel32.GetModuleHandleW.restype = wintypes.HMODULE
kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
kernel32.GetProcAddress.restype = ctypes.c_void_p
kernel32.GetProcAddress.argtypes = [wintypes.HMODULE, ctypes.c_char_p]
kernel32.CreateRemoteThread.restype = wintypes.HANDLE
kernel32.CreateRemoteThread.argtypes = [wintypes.HANDLE, ctypes.c_void_p,
                                        ctypes.c_size_t, ctypes.c_void_p,
                                        ctypes.c_void_p, wintypes.DWORD,
                                        ctypes.POINTER(wintypes.DWORD)]
kernel32.VirtualFreeEx.restype = wintypes.BOOL
kernel32.VirtualFreeEx.argtypes = [wintypes.HANDLE, ctypes.c_void_p,
                                   ctypes.c_size_t, wintypes.DWORD]
kernel32.ResumeThread.restype = wintypes.DWORD
kernel32.ResumeThread.argtypes = [wintypes.HANDLE]
kernel32.WaitForSingleObject.restype = wintypes.DWORD
kernel32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
kernel32.CloseHandle.restype = wintypes.BOOL
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
kernel32.CreateProcessW.restype = wintypes.BOOL
kernel32.CreateProcessW.argtypes = [
    wintypes.LPCWSTR, wintypes.LPWSTR, ctypes.c_void_p, ctypes.c_void_p,
    wintypes.BOOL, wintypes.DWORD, ctypes.c_void_p, wintypes.LPCWSTR,
    ctypes.c_void_p, ctypes.c_void_p]


class STARTUPINFOW(ctypes.Structure):
    _fields_ = [
        ('cb', wintypes.DWORD), ('lpReserved', wintypes.LPWSTR),
        ('lpDesktop', wintypes.LPWSTR), ('lpTitle', wintypes.LPWSTR),
        ('dwX', wintypes.DWORD), ('dwY', wintypes.DWORD),
        ('dwXSize', wintypes.DWORD), ('dwYSize', wintypes.DWORD),
        ('dwXCountChars', wintypes.DWORD), ('dwYCountChars', wintypes.DWORD),
        ('dwFillAttribute', wintypes.DWORD), ('dwFlags', wintypes.DWORD),
        ('wShowWindow', wintypes.WORD), ('cbReserved2', wintypes.WORD),
        ('lpReserved2', ctypes.c_void_p),
        ('hStdInput', wintypes.HANDLE), ('hStdOutput', wintypes.HANDLE),
        ('hStdError', wintypes.HANDLE),
    ]


class PROCESS_INFORMATION(ctypes.Structure):
    _fields_ = [('hProcess', wintypes.HANDLE), ('hThread', wintypes.HANDLE),
                ('dwProcessId', wintypes.DWORD), ('dwThreadId', wintypes.DWORD)]


def is_admin():
    try:
        return ctypes.windll.shell32.IsUserAnAdmin() != 0
    except Exception:
        return False


def kill_game():
    """结束已运行的游戏"""
    subprocess.run(['taskkill', '/F', '/IM', 'ZenlessZoneZero.exe'],
                   capture_output=True)


def is_game_running():
    r = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq ZenlessZoneZero.exe'],
                       capture_output=True, text=True, encoding='gbk', errors='replace')
    return 'ZenlessZoneZero.exe' in (r.stdout or '')


def launch_and_inject(game_dir, dll_path, log=None):
    """
    启动游戏并注入 dll
    返回 (成功?, 消息)
    """
    def L(m):
        if log:
            log(m)

    exe = os.path.join(game_dir, 'ZenlessZoneZero.exe')
    if not os.path.exists(exe):
        return False, '找不到游戏主程序: %s' % exe
    if not os.path.exists(dll_path):
        return False, '找不到注入文件: %s' % dll_path

    if is_game_running():
        L('游戏正在运行，先关闭...')
        kill_game()
        time.sleep(3)

    L('以挂起模式启动游戏...')
    si = STARTUPINFOW()
    si.cb = ctypes.sizeof(STARTUPINFOW)
    pi = PROCESS_INFORMATION()
    cmdline = ctypes.create_unicode_buffer('"%s"' % exe)

    ok = kernel32.CreateProcessW(
        exe, cmdline, None, None, False, CREATE_SUSPENDED,
        None, game_dir, ctypes.byref(si), ctypes.byref(pi))
    if not ok:
        return False, '启动游戏失败（错误码 %d）' % ctypes.get_last_error()

    L('游戏进程已创建 PID=%d' % pi.dwProcessId)

    try:
        # 写入 DLL 路径
        dll_bytes = (dll_path + '\x00').encode('utf-16-le')
        size = len(dll_bytes)
        addr = kernel32.VirtualAllocEx(pi.hProcess, None, size,
                                       MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE)
        if not addr:
            kernel32.ResumeThread(pi.hThread)
            return False, '内存分配失败'

        written = ctypes.c_size_t(0)
        buf = ctypes.create_string_buffer(dll_bytes, len(dll_bytes))
        ok = kernel32.WriteProcessMemory(pi.hProcess, ctypes.c_void_p(addr), buf,
                                         size, ctypes.byref(written))
        if not ok:
            kernel32.VirtualFreeEx(pi.hProcess, ctypes.c_void_p(addr), 0, MEM_RELEASE)
            kernel32.ResumeThread(pi.hThread)
            return False, '写入进程内存失败'

        k32 = kernel32.GetModuleHandleW('kernel32.dll')
        loadlib = kernel32.GetProcAddress(k32, b'LoadLibraryW')

        tid = wintypes.DWORD(0)
        hRemote = kernel32.CreateRemoteThread(
            pi.hProcess, None, 0, ctypes.c_void_p(loadlib),
            ctypes.c_void_p(addr), 0, ctypes.byref(tid))
        if not hRemote:
            kernel32.VirtualFreeEx(pi.hProcess, ctypes.c_void_p(addr), 0, MEM_RELEASE)
            kernel32.ResumeThread(pi.hThread)
            return False, '创建注入线程失败'

        L('等待 DLL 加载...')
        kernel32.WaitForSingleObject(hRemote, 15000)

        kernel32.ResumeThread(pi.hThread)
        L('游戏已启动，注入完成')

        kernel32.VirtualFreeEx(pi.hProcess, ctypes.c_void_p(addr), 0, MEM_RELEASE)
        kernel32.CloseHandle(hRemote)
        return True, '启动成功'
    finally:
        kernel32.CloseHandle(pi.hThread)
        kernel32.CloseHandle(pi.hProcess)


def elevate_and_run(args=None):
    """申请管理员权限重新运行自己"""
    if args is None:
        import sys
        args = sys.argv
    try:
        params = ' '.join('"%s"' % a for a in args[1:])
        ctypes.windll.shell32.ShellExecuteW(
            None, 'runas', args[0], params, None, 1)
        return True
    except Exception:
        return False
