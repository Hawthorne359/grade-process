#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
特莱恩工学院成绩处理工具 - 主启动文件
一键启动内嵌浏览器版本
"""

import sys
import os

# EXE环境适配 - 屏蔽控制台输出
if getattr(sys, 'frozen', False):
    # 运行在PyInstaller打包的EXE中
    import subprocess
    import ctypes
    
    # 隐藏控制台窗口（Windows）
    if sys.platform == 'win32':
        try:
            ctypes.windll.user32.ShowWindow(ctypes.windll.kernel32.GetConsoleWindow(), 0)
        except:
            pass
        # 避免教务 Excel 里的 \\xa0 等字符把 GBK 控制台打崩
        try:
            sys.stdout.reconfigure(encoding='utf-8', errors='replace')
            sys.stderr.reconfigure(encoding='utf-8', errors='replace')
        except Exception:
            pass
    
    # 关闭第三方库日志输出
    import logging

    logging.getLogger('werkzeug').setLevel(logging.ERROR)
    logging.getLogger('urllib3').setLevel(logging.ERROR)
    logging.getLogger('requests').setLevel(logging.ERROR)
    
    # 重定向标准输出到空设备（可选）
    # sys.stdout = open(os.devnull, 'w')
    # sys.stderr = open(os.devnull, 'w')

def main():
    """主启动函数"""
    print("[特莱恩] 特莱恩工学院成绩处理工具 v5.2.2")
    print("=" * 50)
    print("正在启动应用...")
    
    try:
        # 导入并运行桌面应用
        from desktop_app import DesktopGradeApp
        app = DesktopGradeApp()
        app.run()
    except ImportError as e:
        print(f"[错误] 导入错误: {e}")
        print("请确保已安装所有依赖包:")
        print("pip install flask flask-cors pywebview pandas openpyxl xlrd")
        input("按回车键退出...")
    except Exception as e:
        print(f"[错误] 启动失败: {e}")
        input("按回车键退出...")

if __name__ == '__main__':
    main()
