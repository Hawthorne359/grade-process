#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
特莱恩工学院成绩处理工具 - 桌面应用版本
使用内嵌浏览器创建真正的桌面应用
"""

import os
import sys
import json
import threading
import time
import webbrowser
from datetime import datetime
from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
import webview

# EXE环境适配 - 资源路径处理
def get_resource_path(relative_path):
    """获取资源文件的绝对路径，兼容IDE和EXE环境"""
    if getattr(sys, 'frozen', False):
        # 运行在PyInstaller打包的EXE中
        base_path = sys._MEIPASS
    else:
        # 运行在IDE中
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)

def get_user_data_path(filename):
    """获取用户数据文件的可写路径，兼容IDE和EXE环境"""
    if getattr(sys, 'frozen', False):
        # 运行在PyInstaller打包的EXE中
        # 使用用户文档目录作为数据存储位置
        appdata = os.getenv('APPDATA') or os.path.expanduser('~')
        app_data_dir = os.path.join(appdata, 'GradeTool')
        os.makedirs(app_data_dir, exist_ok=True)
        return os.path.join(app_data_dir, filename)
    else:
        # 运行在IDE中
        return filename

# 导入现有的业务逻辑
from grade import process_multiple_files

class DesktopGradeApp:
    def __init__(self):
        # 使用资源路径适配
        template_folder = get_resource_path('templates')
        static_folder = get_resource_path('static')
        
        self.app = Flask(__name__, 
                        template_folder=template_folder,
                        static_folder=static_folder)
        CORS(self.app)
        self.setup_routes()
        self.flask_thread = None
        
        self.port = 5000
        
    def setup_routes(self):
        """设置路由"""
        
        @self.app.route('/')
        def index():
            """主页面"""
            return render_template('index_new.html')
        
        @self.app.route('/api/show-message', methods=['POST'])
        def show_message():
            """显示外部弹窗消息"""
            try:
                data = request.json
                title = data.get('title', '提示')
                message = data.get('message', '')
                msg_type = data.get('type', 'info')
                
                # 使用Tkinter显示外部弹窗
                self.show_external_message(title, message, msg_type)
                
                return jsonify({
                    'success': True,
                    'message': '消息已显示'
                })
            except Exception as e:
                return jsonify({
                    'success': False,
                    'error': str(e)
                })
        
        @self.app.route('/api/config/load', methods=['GET'])
        def load_config():
            """加载配置"""
            try:
                # 首先尝试从用户数据目录加载（EXE环境）
                config_file = get_user_data_path('config.json')
                if os.path.exists(config_file):
                    with open(config_file, 'r', encoding='utf-8') as f:
                        config = json.load(f)
                    return jsonify({'success': True, 'data': config})
                else:
                    # 如果用户数据目录没有配置，尝试从资源目录加载（兼容旧版本）
                    config_file = get_resource_path('config.json')
                    if os.path.exists(config_file):
                        with open(config_file, 'r', encoding='utf-8') as f:
                            config = json.load(f)
                        return jsonify({'success': True, 'data': config})
                    return jsonify({'success': True, 'data': {}})
            except Exception as e:
                return jsonify({'success': False, 'error': str(e)})

        @self.app.route('/api/config/save', methods=['POST'])
        def save_config():
            """保存配置"""
            try:
                config = request.json
                config_file = get_user_data_path('config.json')
                with open(config_file, 'w', encoding='utf-8') as f:
                    json.dump(config, f, ensure_ascii=False, indent=2)
                return jsonify({'success': True})
            except Exception as e:
                return jsonify({'success': False, 'error': str(e)})
        
        @self.app.route('/api/mappings/load', methods=['GET'])
        def load_mappings():
            """加载成绩映射"""
            try:
                # 优先从用户数据目录加载
                mappings_file = get_user_data_path('mappings.json')
                if os.path.exists(mappings_file):
                    with open(mappings_file, 'r', encoding='utf-8') as f:
                        mappings = json.load(f)
                    return jsonify({'success': True, 'data': mappings})
                else:
                    # 如果用户数据目录没有，尝试从资源目录加载（兼容旧版本）
                    mappings_file = get_resource_path('mappings.json')
                    if os.path.exists(mappings_file):
                        with open(mappings_file, 'r', encoding='utf-8') as f:
                            mappings = json.load(f)
                        return jsonify({'success': True, 'data': mappings})
                    else:
                        # 返回默认映射
                        default_mappings = {
                            'cn_to_score': {"优秀": 95, "良好": 85, "中等": 75, "及格": 65, "不及格": 30},
                            'us_to_score': {"A": 95, "B+": 88, "B": 83, "C+": 78, "C": 73, "D+": 68, "D": 63, "F": 50},
                            'us_to_point': {"A": 4.0, "B+": 3.5, "B": 3.0, "C+": 2.5, "C": 2.0, "D+": 1.5, "D": 1.0, "F": 0.0}
                        }
                        return jsonify({'success': True, 'data': default_mappings})
            except Exception as e:
                return jsonify({'success': False, 'error': str(e)})

        @self.app.route('/api/mappings/save', methods=['POST'])
        def save_mappings():
            """保存成绩映射"""
            try:
                mappings = request.json
                mappings_file = get_user_data_path('mappings.json')
                with open(mappings_file, 'w', encoding='utf-8') as f:
                    json.dump(mappings, f, ensure_ascii=False, indent=2)
                return jsonify({'success': True})
            except Exception as e:
                return jsonify({'success': False, 'error': str(e)})

        @self.app.route('/api/mappings/update', methods=['POST'])
        def update_mapping():
            """更新单个映射"""
            try:
                data = request.json
                mapping_type = data.get('type')
                key = data.get('key')
                value = data.get('value')

                if not key or value is None:
                    return jsonify({'success': False, 'error': '键值对不能为空'})

                if not mapping_type:
                    return jsonify({'success': False, 'error': '映射类型不能为空'})

                # 加载现有映射
                mappings_file = get_user_data_path('mappings.json')
                if os.path.exists(mappings_file):
                    with open(mappings_file, 'r', encoding='utf-8') as f:
                        mappings = json.load(f)
                else:
                    # 如果文件不存在，创建默认映射
                    mappings = {
                        "cn_to_score": {"优秀": 95, "良好": 85, "中等": 75, "及格": 65, "不及格": 30},
                        "us_to_score": {"A": 95, "B+": 88, "B": 83, "C+": 78, "C": 73, "D+": 68, "D": 63, "F": 50},
                        "us_to_point": {"A": 4.0, "B+": 3.5, "B": 3.0, "C+": 2.5, "C": 2.0, "D+": 1.5, "D": 1.0, "F": 0.0}
                    }

                # 确保映射类型存在
                if mapping_type not in mappings:
                    mappings[mapping_type] = {}

                # 检查是否是编辑模式
                is_editing = data.get('isEditing', False)

                if is_editing:
                    # 编辑模式：更新现有键的值
                    if key in mappings[mapping_type]:
                        mappings[mapping_type][key] = value
                    else:
                        return jsonify({'success': False, 'error': f'映射键 "{key}" 在 "{mapping_type}" 中不存在'})
                else:
                    # 添加模式：添加新键值对
                    if key in mappings[mapping_type]:
                        return jsonify({'success': False, 'error': f'映射键 "{key}" 在 "{mapping_type}" 中已存在'})
                    else:
                        mappings[mapping_type][key] = value

                # 保存更新后的映射
                with open(mappings_file, 'w', encoding='utf-8') as f:
                    json.dump(mappings, f, ensure_ascii=False, indent=2)

                return jsonify({'success': True})
            except Exception as e:
                return jsonify({'success': False, 'error': str(e)})

        @self.app.route('/api/mappings/delete', methods=['POST'])
        def delete_mapping():
            """删除单个映射"""
            try:
                data = request.json
                mapping_type = data.get('type')
                key = data.get('key')

                if not key or not mapping_type:
                    return jsonify({'success': False, 'error': '映射类型和键不能为空'})

                # 加载现有映射
                mappings_file = get_user_data_path('mappings.json')
                if os.path.exists(mappings_file):
                    with open(mappings_file, 'r', encoding='utf-8') as f:
                        mappings = json.load(f)
                else:
                    # 如果文件不存在，创建默认映射
                    mappings = {
                        "cn_to_score": {"优秀": 95, "良好": 85, "中等": 75, "及格": 65, "不及格": 30},
                        "us_to_score": {"A": 95, "B+": 88, "B": 83, "C+": 78, "C": 73, "D+": 68, "D": 63, "F": 50},
                        "us_to_point": {"A": 4.0, "B+": 3.5, "B": 3.0, "C+": 2.5, "C": 2.0, "D+": 1.5, "D": 1.0, "F": 0.0}
                    }

                # 检查映射类型是否存在
                if mapping_type not in mappings:
                    return jsonify({'success': False, 'error': f'映射类型 "{mapping_type}" 不存在'})

                # 删除映射键
                if key in mappings[mapping_type]:
                    del mappings[mapping_type][key]
                    # 保存更新后的映射
                    with open(mappings_file, 'w', encoding='utf-8') as f:
                        json.dump(mappings, f, ensure_ascii=False, indent=2)
                    return jsonify({'success': True})
                else:
                    return jsonify({'success': False, 'error': f'映射键 "{key}" 在 "{mapping_type}" 中不存在'})

            except Exception as e:
                return jsonify({'success': False, 'error': str(e)})

        @self.app.route('/api/select-folder', methods=['POST'])
        def select_folder():
            """选择文件夹（使用原生对话框）"""
            try:
                data = request.json
                folder_type = data.get('type', 'input')
                
                # 使用pywebview的原生文件对话框
                import webview
                
                # 获取当前窗口
                windows = webview.windows
                if not windows:
                    return jsonify({'success': False, 'error': '无法获取窗口实例'})
                
                current_window = windows[0]
                
                # 显示文件夹选择对话框
                folder_paths = current_window.create_file_dialog(
                    webview.FileDialog.FOLDER,
                    allow_multiple=False,
                    directory=''
                )
                
                if folder_paths and len(folder_paths) > 0:
                    # pywebview返回的可能是tuple或list，需要安全处理
                    folder_path = folder_paths[0] if isinstance(folder_paths, (list, tuple)) else folder_paths
                    
                    # 确保folder_path是字符串，如果是tuple则再次取第一个元素
                    if isinstance(folder_path, (list, tuple)):
                        folder_path = folder_path[0]
                    
                    # 转换为字符串路径
                    folder_path_str = str(folder_path).strip()
                    
                    # 移除可能的tuple字符串格式，例如 "('path',)" -> "path"
                    if folder_path_str.startswith("('") and folder_path_str.endswith("',)"):
                        folder_path_str = folder_path_str[2:-3]
                    elif folder_path_str.startswith('("') and folder_path_str.endswith('",)'):
                        folder_path_str = folder_path_str[2:-3]
                    
                    return jsonify({
                        'success': True, 
                        'folder_path': folder_path_str
                    })
                else:
                    return jsonify({'success': False, 'error': '用户取消选择'})
                
            except Exception as e:
                return jsonify({'success': False, 'error': str(e)})
        
        @self.app.route('/api/select-file', methods=['POST'])
        def select_file():
            """选择文件（使用原生对话框）"""
            try:
                data = request.json
                file_type = data.get('type', 'mapping')
                
                print(f"[DEBUG] 文件选择请求: type={file_type}")
                
                # 使用pywebview的原生文件对话框
                import webview
                
                # 获取当前窗口
                windows = webview.windows
                if not windows:
                    return jsonify({'success': False, 'error': '无法获取窗口实例'})
                
                current_window = windows[0]
                
                # 设置文件过滤器 - 使用简单格式避免tuple错误
                # 暂时不使用文件过滤器，以确保功能正常工作
                
                # 显示文件选择对话框
                file_paths = current_window.create_file_dialog(
                    webview.FileDialog.OPEN,
                    allow_multiple=False
                    # 暂时移除file_types参数以避免tuple错误
                )
                
                if file_paths and len(file_paths) > 0:
                    print(f"[DEBUG] 原始返回值: {file_paths}, 类型: {type(file_paths)}")
                    
                    # pywebview返回的可能是tuple或list，需要安全处理
                    file_path = file_paths[0] if isinstance(file_paths, (list, tuple)) else file_paths
                    print(f"[DEBUG] 第一次处理后: {file_path}, 类型: {type(file_path)}")
                    
                    # 确保file_path是字符串，如果是tuple则再次取第一个元素
                    if isinstance(file_path, (list, tuple)):
                        file_path = file_path[0]
                        print(f"[DEBUG] 第二次处理后: {file_path}, 类型: {type(file_path)}")
                    
                    # 转换为字符串路径
                    file_path_str = str(file_path).strip()
                    print(f"[DEBUG] 字符串转换后: {file_path_str}")
                    
                    # 移除可能的tuple字符串格式，例如 "('path',)" -> "path"
                    if file_path_str.startswith("('") and file_path_str.endswith("',)"):
                        file_path_str = file_path_str[2:-3]
                        print(f"[DEBUG] 移除单引号tuple格式后: {file_path_str}")
                    elif file_path_str.startswith('("') and file_path_str.endswith('",)'):
                        file_path_str = file_path_str[2:-3]
                        print(f"[DEBUG] 移除双引号tuple格式后: {file_path_str}")
                    
                    print(f"[DEBUG] 最终返回路径: {file_path_str}")
                    return jsonify({
                        'success': True, 
                        'file_path': file_path_str
                    })
                else:
                    print(f"[DEBUG] 用户取消选择文件")
                    return jsonify({'success': False, 'error': '用户取消选择'})
                
            except Exception as e:
                print(f"[DEBUG] 选择文件异常: {e}")
                import traceback
                traceback.print_exc()
                return jsonify({'success': False, 'error': str(e)})
        
        @self.app.route('/api/process', methods=['POST'])
        def process_files():
            """处理文件"""
            try:
                data = request.json
                
                print(f"[DEBUG] 收到的处理请求数据: {data}")
                
                # 提取参数
                input_folder = data.get('input_folder')
                output_folder = data.get('output_folder')
                us_grades_folder = data.get('us_grades_folder')
                id_mapping_path = data.get('id_mapping_path')
                
                print(f"[DEBUG] 解析后的路径参数:")
                print(f"  input_folder: {input_folder}")
                print(f"  output_folder: {output_folder}")
                print(f"  us_grades_folder: {us_grades_folder}")
                print(f"  id_mapping_path: {id_mapping_path}")
                
                # 处理文件夹路径 - 如果是相对路径或只有文件夹名，尝试在项目目录中查找
                if us_grades_folder:
                    if not os.path.isabs(us_grades_folder) and not os.path.exists(us_grades_folder):
                        # 尝试在项目目录中查找文件夹
                        project_dir = os.path.dirname(os.path.abspath(__file__))
                        possible_paths = [
                            os.path.join(project_dir, us_grades_folder),
                            os.path.join(project_dir, '班级', us_grades_folder),
                            os.path.join(project_dir, '美方成绩', us_grades_folder)
                        ]
                        
                        for path in possible_paths:
                            if os.path.exists(path) and os.path.isdir(path):
                                us_grades_folder = path
                                break
                        else:
                            # 如果都找不到，返回错误
                            return jsonify({
                                'success': False, 
                                'error': f'找不到美方成绩文件夹: {us_grades_folder}。请确保文件夹存在或使用浏览按钮选择文件夹。'
                            })
                
                # 处理输入文件夹路径
                if input_folder:
                    if not os.path.isabs(input_folder) and not os.path.exists(input_folder):
                        # 尝试在项目目录中查找文件夹
                        project_dir = os.path.dirname(os.path.abspath(__file__))
                        possible_paths = [
                            os.path.join(project_dir, input_folder),
                            os.path.join(project_dir, '班级', input_folder),
                            os.path.join(project_dir, '中方成绩', input_folder)
                        ]
                        
                        for path in possible_paths:
                            if os.path.exists(path) and os.path.isdir(path):
                                input_folder = path
                                break
                        else:
                            # 如果都找不到，返回错误
                            return jsonify({
                                'success': False, 
                                'error': f'找不到中方成绩文件夹: {input_folder}。请确保文件夹存在或使用浏览按钮选择文件夹。'
                            })
                
                # 处理输出文件夹路径
                if output_folder:
                    if not os.path.isabs(output_folder) and not os.path.exists(output_folder):
                        # 尝试在项目目录中查找文件夹
                        project_dir = os.path.dirname(os.path.abspath(__file__))
                        possible_paths = [
                            os.path.join(project_dir, output_folder),
                            os.path.join(project_dir, '输出', output_folder),
                            os.path.join(project_dir, '结果', output_folder)
                        ]
                        
                        for path in possible_paths:
                            if os.path.exists(path) and os.path.isdir(path):
                                output_folder = path
                                break
                        else:
                            # 如果都找不到，返回错误
                            return jsonify({
                                'success': False, 
                                'error': f'找不到输出文件夹: {output_folder}。请确保文件夹存在或使用浏览按钮选择文件夹。'
                            })
                
                # 处理文件路径 - 如果是相对路径或只有文件名，尝试在项目目录中查找
                if id_mapping_path:
                    if not os.path.isabs(id_mapping_path) and not os.path.exists(id_mapping_path):
                        # 尝试在项目目录中查找文件
                        project_dir = os.path.dirname(os.path.abspath(__file__))
                        possible_paths = [
                            os.path.join(project_dir, id_mapping_path),
                            os.path.join(project_dir, '2022级映射关系.xlsx'),
                            os.path.join(project_dir, '对应关系.xlsx')
                        ]
                        
                        for path in possible_paths:
                            if os.path.exists(path):
                                id_mapping_path = path
                                break
                        else:
                            # 如果都找不到，返回错误
                            return jsonify({
                                'success': False, 
                                'error': f'找不到映射文件: {id_mapping_path}。请确保文件存在或使用浏览按钮选择文件。'
                            })
                
                # 权重参数
                cn_weight = float(data.get('cn_weight', 0.7))
                us_weight = float(data.get('us_weight', 0.3))
                sino_weight = float(data.get('sino_weight', 0.1))
                same_weights_for_gpa = bool(data.get('same_weights_for_gpa', True))
                gpa_cn_weight = float(data.get('gpa_cn_weight', 0.7)) if not same_weights_for_gpa else None
                gpa_us_weight = float(data.get('gpa_us_weight', 0.3)) if not same_weights_for_gpa else None
                gpa_sino_weight = float(data.get('gpa_sino_weight', 0.1)) if not same_weights_for_gpa else None
                
                # 过滤参数
                skip_huankao = bool(data.get('skip_huankao', True))
                skip_retake = bool(data.get('skip_retake', True))
                skip_cn_retake = bool(data.get('skip_cn_retake', True))
                skip_us_retake = bool(data.get('skip_us_retake', True))
                
                # 其他参数
                decimals = int(data.get('decimals', 2))
                filename_template = data.get('filename_template', '{basename}加权分数绩点.xlsx')
                missing_strategy = data.get('missing_strategy', '置0')
                auto_recognize = bool(data.get('auto_recognize', True))
                processing_mode = data.get('processing_mode', '完整模式')
                cn_mode_output_type = data.get('cn_mode_output_type', '完整输出')
                limit_elective_credits = bool(data.get('limit_elective_credits', True))
                max_elective_credits = int(data.get('max_elective_credits', 6))
                
                # 自定义映射
                custom_mappings = data.get('custom_mappings', {})

                # 特殊处理课程代码
                special_course_codes = data.get('special_course_codes', [])

                print(f"[DEBUG] 收到的映射数据: {custom_mappings}")
                print(f"[DEBUG] 特殊处理课程代码: {special_course_codes}")

                print(f"[DEBUG] 调用处理函数，参数:")
                print(f"  processing_mode: {processing_mode}")
                print(f"  cn_mode_output_type: {cn_mode_output_type}")
                print(f"  limit_elective_credits: {limit_elective_credits}")
                print(f"  max_elective_credits: {max_elective_credits}")
                print(f"  input_folder: {input_folder}")
                print(f"  output_folder: {output_folder}")
                
                # 调用现有的处理函数
                log_path = process_multiple_files(
                    input_folder=input_folder,
                    output_folder=output_folder,
                    us_grades_folder=us_grades_folder,
                    file_path_id_mapping=id_mapping_path,
                    cn_weight=cn_weight,
                    us_weight=us_weight,
                    sino_weight=sino_weight,
                    same_weights_for_gpa=same_weights_for_gpa,
                    gpa_cn_weight=gpa_cn_weight,
                    gpa_us_weight=gpa_us_weight,
                    gpa_sino_weight=gpa_sino_weight,
                    skip_huankao=skip_huankao,
                    skip_retake=skip_retake,
                    skip_cn_retake=skip_cn_retake,
                    skip_us_retake=skip_us_retake,
                    decimals=decimals,
                    filename_template=filename_template,
                    missing_strategy=missing_strategy,
                    auto_recognize=auto_recognize,
                    custom_mappings=custom_mappings,
                    processing_mode=processing_mode,
                    cn_mode_output_type=cn_mode_output_type,
                    limit_elective_credits=limit_elective_credits,
                    max_elective_credits=max_elective_credits,
                    special_course_codes=special_course_codes
                )
                
                return jsonify({
                    'success': True, 
                    'message': '处理完成',
                    'log_path': log_path
                })
                
            except Exception as e:
                return jsonify({
                    'success': False, 
                    'error': str(e)
                })
        
        @self.app.route('/api/status', methods=['GET'])
        def get_status():
            """获取系统状态"""
            return jsonify({
                'success': True,
                'data': {
                    'version': '5.2.0',
                    'timestamp': datetime.now().isoformat()
                }
            })

        @self.app.route('/api/logs/list', methods=['GET'])
        def list_logs():
            """获取日志文件列表"""
            try:
                logs = []

                # 首先尝试项目目录的logs文件夹（开发环境）
                log_dir = get_resource_path('logs')
                if os.path.exists(log_dir):
                    try:
                        for filename in os.listdir(log_dir):
                            if filename.startswith('处理日志-') and filename.endswith('.txt'):
                                file_path = os.path.join(log_dir, filename)
                                try:
                                    stat = os.stat(file_path)
                                    create_time = datetime.fromtimestamp(stat.st_ctime).strftime('%Y-%m-%d %H:%M:%S')
                                    size_kb = round(stat.st_size / 1024, 1)
                                    logs.append({
                                        'filename': filename,
                                        'create_time': create_time,
                                        'size_kb': size_kb,
                                        'file_path': file_path
                                    })
                                except Exception:
                                    continue
                    except Exception:
                        pass

                # 然后尝试用户应用数据目录的logs文件夹（打包后环境）
                if getattr(sys, 'frozen', False):
                    appdata = os.getenv('APPDATA') or os.path.expanduser('~')
                    app_log_dir = os.path.join(appdata, 'GradeTool', 'logs')
                    if os.path.exists(app_log_dir):
                        try:
                            for filename in os.listdir(app_log_dir):
                                if filename.startswith('处理日志-') and filename.endswith('.txt'):
                                    file_path = os.path.join(app_log_dir, filename)
                                    try:
                                        stat = os.stat(file_path)
                                        create_time = datetime.fromtimestamp(stat.st_ctime).strftime('%Y-%m-%d %H:%M:%S')
                                        size_kb = round(stat.st_size / 1024, 1)
                                        logs.append({
                                            'filename': filename,
                                            'create_time': create_time,
                                            'size_kb': size_kb,
                                            'file_path': file_path
                                        })
                                    except Exception:
                                        continue
                        except Exception:
                            pass

                # 按创建时间倒序排列
                logs.sort(key=lambda x: x['create_time'], reverse=True)
                return jsonify({'success': True, 'data': logs})
            except Exception as e:
                return jsonify({'success': False, 'error': str(e)})

        @self.app.route('/api/logs/open', methods=['POST'])
        def open_log():
            """打开指定的日志文件"""
            try:
                data = request.json
                file_path = data.get('file_path')
                
                if not file_path or not os.path.exists(file_path):
                    return jsonify({'success': False, 'error': '日志文件不存在'})
                
                # 使用subprocess避免黑框弹出
                import subprocess
                if sys.platform == 'win32':
                    subprocess.run(['cmd', '/c', 'start', '', file_path], 
                                 creationflags=subprocess.CREATE_NO_WINDOW)
                elif sys.platform == 'darwin':
                    subprocess.run(['open', file_path])
                else:
                    subprocess.run(['xdg-open', file_path])
                return jsonify({'success': True})
            except Exception as e:
                return jsonify({'success': False, 'error': str(e)})

        @self.app.route('/api/logs/clear', methods=['POST'])
        def clear_logs():
            """清空所有日志文件"""
            try:
                cleared_count = 0

                # 首先清空项目目录的logs文件夹（开发环境）
                log_dir = get_resource_path('logs')
                if os.path.exists(log_dir):
                    try:
                        for filename in os.listdir(log_dir):
                            if filename.startswith('处理日志-') and filename.endswith('.txt'):
                                file_path = os.path.join(log_dir, filename)
                                try:
                                    os.remove(file_path)
                                    cleared_count += 1
                                except Exception:
                                    continue
                    except Exception:
                        pass

                # 然后清空用户应用数据目录的logs文件夹（打包后环境）
                if getattr(sys, 'frozen', False):
                    appdata = os.getenv('APPDATA') or os.path.expanduser('~')
                    app_log_dir = os.path.join(appdata, 'GradeTool', 'logs')
                    if os.path.exists(app_log_dir):
                        try:
                            for filename in os.listdir(app_log_dir):
                                if filename.startswith('处理日志-') and filename.endswith('.txt'):
                                    file_path = os.path.join(app_log_dir, filename)
                                    try:
                                        os.remove(file_path)
                                        cleared_count += 1
                                    except Exception:
                                        continue
                        except Exception:
                            pass

                return jsonify({'success': True, 'cleared_count': cleared_count})
            except Exception as e:
                return jsonify({'success': False, 'error': str(e)})
    
    def show_external_message(self, title, message, msg_type):
        """显示外部Tkinter弹窗消息"""
        try:
            import tkinter as tk
            from tkinter import messagebox
            
            # 创建根窗口（隐藏）
            root = tk.Tk()
            root.withdraw()  # 隐藏主窗口
            
            # 根据消息类型选择图标
            if msg_type == 'success':
                messagebox.showinfo(title, message)
            elif msg_type == 'error':
                messagebox.showerror(title, message)
            elif msg_type == 'warning':
                messagebox.showwarning(title, message)
            else:
                messagebox.showinfo(title, message)
            
            # 销毁根窗口
            root.destroy()
            
        except Exception as e:
            print(f"显示外部消息失败: {e}")

    def find_free_port(self, start_port=5000):
        """寻找可用的本地端口，避免与系统服务（如 macOS 的 5000 端口）冲突"""
        import socket
        for port in range(start_port, start_port + 20):
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                try:
                    sock.bind(('127.0.0.1', port))
                    return port
                except OSError:
                    continue
        return start_port

    def start_flask_server(self):
        """启动Flask服务器"""
        try:
            self.app.run(host='127.0.0.1', port=self.port, debug=False, use_reloader=False, threaded=True)
        except Exception as e:
            print(f"Flask服务器启动失败: {e}")
    
    def run(self):
        """运行桌面应用"""
        print("[特莱恩] 特莱恩工学院成绩处理工具 v5.2.2 - 桌面应用")
        
        print("正在启动内嵌浏览器...")
        self.port = self.find_free_port(5000)
        app_url = f'http://127.0.0.1:{self.port}'
        print(f"本地服务地址: {app_url}")
        
        # 在后台线程启动Flask服务器
        self.flask_thread = threading.Thread(target=self.start_flask_server, daemon=True)
        self.flask_thread.start()
        
        # 等待Flask服务器启动
        print("等待服务器启动...")
        time.sleep(3)
        
        try:
            # 创建内嵌浏览器窗口
            webview.create_window(
                title='特莱恩工学院成绩处理工具 v5.2.2',
                url=app_url,
                width=1400,
                height=1000,
                min_size=(1200, 900),
                resizable=True,
                fullscreen=False,
                on_top=False,
                shadow=True,
                focus=True
            )
            
            print("启动内嵌浏览器窗口...")
            icon_path = get_resource_path('logo.ico')
            webview.start(debug=False, icon=icon_path if os.path.exists(icon_path) else None)
            
        except Exception as e:
            print(f"内嵌浏览器启动失败: {e}")
            print("尝试在系统浏览器中打开...")
            webbrowser.open(app_url)
            
            # 保持Flask服务器运行
            try:
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                print("\n应用已退出")

def main():
    """主函数"""
    try:
        app = DesktopGradeApp()
        app.run()
    except KeyboardInterrupt:
        print("\n[再见] 应用已退出")
    except Exception as e:
        print(f"[错误] 应用启动失败: {e}")
        print("请确保已安装所有依赖包:")
        print("pip install flask flask-cors pywebview")

if __name__ == '__main__':
    main()
