import sys
import os
import time

def get_workdir():
    if getattr(sys, "frozen", False):
        workdir = os.path.dirname(os.path.abspath(sys.argv[0]))
    else:
        workdir = os.path.dirname(os.path.abspath(__file__))
    return workdir

_bbdown_override = None

def default_bbdowndir():
    return os.path.join(get_workdir(), "BBDown.exe")

def set_bbdowndir(path):
    """记录用户在界面上选择的自定义 BBDown.exe 路径；为空或等于默认路径时清除。"""
    global _bbdown_override
    path = (path or "").strip().strip('"')
    if not path:
        _bbdown_override = None
        return
    try:
        same = os.path.normcase(os.path.abspath(path)) == os.path.normcase(os.path.abspath(default_bbdowndir()))
    except Exception:
        same = False
    _bbdown_override = None if same else path

def get_bbdowndir():
    if _bbdown_override:
        return _bbdown_override
    return default_bbdowndir()

# 显示图标
# 单文件打包引入外部资源
def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except:
        base_path = get_workdir()
    return os.path.join(base_path, relative_path)

def decode_bytes(data):
    """按常见编码顺序解码子进程字节输出，避免 GBK/UTF-8 混用时崩溃。"""
    if not data:
        return ""
    for enc in ("utf-8", "gbk", "mbcs"):
        try:
            return data.decode(enc)
        except (UnicodeDecodeError, LookupError):
            continue
    return data.decode("utf-8", errors="replace")


def log(message=''):
    t = time.time()
    return f'[{time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(t))}.{int(t * 1000) % 1000:03d}] - {message}'
