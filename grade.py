import os
import pandas as pd
import numpy as np
import re
from datetime import datetime
from itertools import combinations


def normalize_excel_dataframe(df):
    """
    清洗教务导出 Excel 中的不间断空格等特殊空白。

    教务系统从网页/Word 导出时，单元格和表头常带 ``\\xa0``（不间断空格）。
    在中文 Windows 上默认控制台编码是 GBK，print 这类字符会直接抛
    ``'gbk' codec can't encode character '\\xa0'``；表头带空格时也会导致
    「学号」等必需列匹配失败。

    Args:
        df: 刚读入的 DataFrame

    Returns:
        清洗后的 DataFrame（原对象就地修改列名和字符串列）
    """
    if df is None or df.empty:
        # 空表也要清洗列名，避免后续列校验误判
        if df is not None:
            df.columns = [_normalize_text(str(c)) for c in df.columns]
        return df

    df.columns = [_normalize_text(str(c)) for c in df.columns]
    for col in df.columns:
        if df[col].dtype == object or pd.api.types.is_string_dtype(df[col]):
            df[col] = df[col].map(_normalize_text)
    return df


def _normalize_text(value):
    """把单个单元格里的特殊空白换成普通空格并去掉首尾空白。"""
    if not isinstance(value, str):
        return value
    return value.replace('\xa0', ' ').replace('\u3000', ' ').strip()

# 统一日志格式函数
def format_log_message(message_type, title, content, details=None):
    """
    统一日志格式函数
    
    Args:
        message_type: 消息类型 ('ERROR', 'WARNING', 'INFO', 'SUCCESS')
        title: 标题
        content: 主要内容
        details: 详细信息（可选）
    
    Returns:
        格式化后的日志消息
    """
    # 颜色和格式映射
    type_formats = {
        'ERROR': '🔴 [错误]',
        'WARNING': '🟡 [警告]', 
        'INFO': '🔵 [信息]',
        'SUCCESS': '🟢 [成功]'
    }
    
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    header = f"{type_formats.get(message_type, '📝 [日志]')} {title} - {timestamp}"
    
    # 构建消息
    message = f"{header}\n"
    message += "=" * 60 + "\n"
    message += f"{content}\n"
    
    if details:
        message += "\n详细信息:\n"
        message += "-" * 40 + "\n"
        message += f"{details}\n"
    
    message += "=" * 60 + "\n\n"
    return message

def format_student_table(students, chinese_data, title="学生列表"):
    """
    将学生学号列表格式化为表格形式
    
    Args:
        students: 学生学号集合
        chinese_data: 中方成绩文件DataFrame（用于获取姓名）
        title: 表格标题
    
    Returns:
        格式化的表格字符串
    """
    if not students:
        return f"{title}:\n无数据\n"
    
    # 创建学号到姓名的映射
    student_info = []
    for student_id in sorted(students):
        # 从中方成绩文件中查找姓名
        name = "未知"
        if '姓名' in chinese_data.columns:
            name_row = chinese_data[chinese_data['学号'] == student_id]
            if not name_row.empty:
                name = name_row['姓名'].iloc[0] if pd.notna(name_row['姓名'].iloc[0]) else "未知"
        
        student_info.append((student_id, name))
    
    # 格式化表格
    table = f"{title} ({len(student_info)}名):\n"
    table += "-" * 50 + "\n"
    table += f"{'序号':<4} {'学号':<15} {'姓名':<10}\n"
    table += "-" * 50 + "\n"
    
    for i, (student_id, name) in enumerate(student_info, 1):
        table += f"{i:<4} {student_id:<15} {name:<10}\n"
    
    table += "-" * 50 + "\n"
    return table

def extract_class_from_filename(filename):
    """
    从文件名中提取班级信息
    
    Args:
        filename: 文件名，如 "成绩管理-学生成绩导出 -机自2201.xlsx"
    
    Returns:
        班级名称，如 "机自2201"
    """
    # 提取文件名中的班级信息
    # 格式通常是：成绩管理-学生成绩导出 -班级名.xlsx
    if '-' in filename:
        parts = filename.split('-')
        if len(parts) >= 2:
            class_part = parts[-1].replace('.xlsx', '').strip()
            return class_part
    return filename.replace('.xlsx', '')

def read_us_grades_from_folder(folder_path):
    """
    从美方成绩文件夹中读取所有Excel文件并合并
    
    Args:
        folder_path: 美方成绩文件夹路径
    
    Returns:
        合并后的美方成绩DataFrame，如果文件夹不存在或为空则返回None
    """
    if not folder_path or not os.path.exists(folder_path):
        return None
    
    all_us_data = []
    
    # 遍历文件夹中的所有Excel文件
    for filename in os.listdir(folder_path):
        filename_lower = filename.lower()
        if ((filename_lower.endswith('.xlsx') or filename_lower.endswith('.xls') or 
             filename_lower.endswith('.xlsb') or filename_lower.endswith('.xlsm')) and 
            not filename.startswith('~$') and 
            not filename.startswith('._')):
            
            file_path = os.path.join(folder_path, filename)
            try:
                # 根据文件扩展名选择合适的引擎读取Excel文件
                if filename_lower.endswith('.xlsb'):
                    us_data = pd.read_excel(file_path, engine='pyxlsb', dtype={'id_num': str, 'grade_cde': str})
                    print(f"使用pyxlsb引擎读取美方成绩文件: {filename}")
                elif filename_lower.endswith('.xls'):
                    us_data = pd.read_excel(file_path, engine='xlrd', dtype={'id_num': str, 'grade_cde': str})
                    print(f"使用xlrd引擎读取美方成绩文件: {filename}")
                else:
                    # .xlsx, .xlsm 默认使用openpyxl
                    us_data = pd.read_excel(file_path, engine='openpyxl', dtype={'id_num': str, 'grade_cde': str})
                    print(f"使用openpyxl引擎读取美方成绩文件: {filename}")
                us_data = normalize_excel_dataframe(us_data)
                
                # 校验必需列
                required_cols = {'id_num', 'grade_cde'}
                missing_cols = required_cols - set(us_data.columns)
                if missing_cols:
                    print(f"警告：美方成绩文件 {filename} 缺少必要列: {','.join(missing_cols)}")
                    continue
                
                # 添加学期信息（从文件名推断）
                if 'spring' in filename.lower() or '春季' in filename:
                    us_data['学期'] = '春季'
                elif 'summer' in filename.lower() or '夏季' in filename:
                    us_data['学期'] = '夏季'
                elif 'fall' in filename.lower() or 'autumn' in filename.lower() or '秋季' in filename:
                    us_data['学期'] = '秋季'
                else:
                    us_data['学期'] = '未知'
                
                all_us_data.append(us_data)
                print(f"成功读取美方成绩文件: {filename}，共{len(us_data)}条记录")
                
            except Exception as e:
                print(f"读取美方成绩文件 {filename} 失败: {e}")
                continue
    
    if not all_us_data:
        print("警告：美方成绩文件夹中没有找到有效的Excel文件")
        return None
    
    # 合并所有美方成绩数据
    combined_us_data = pd.concat(all_us_data, ignore_index=True)
    print(f"成功合并美方成绩数据，共{len(combined_us_data)}条记录")
    
    return combined_us_data


def filter_students_by_class(students, data_chinese, target_class=None):
    """
    根据班级过滤学生
    
    Args:
        students: 学生学号集合
        data_chinese: 中方成绩文件DataFrame
        target_class: 目标班级名称（可选）
    
    Returns:
        过滤后的学生学号集合
    """
    if not target_class:
        return students
    
    # 如果中方数据中有行政班列，根据班级过滤
    if '行政班' in data_chinese.columns:
        # 获取该班级的所有学生
        class_students = set(data_chinese[data_chinese['行政班'].str.contains(target_class, na=False)]['学号'].unique())
        # 返回交集
        return students.intersection(class_students)
    
    return students

def optimize_elective_courses(student_data, max_credits=6):
    """
    优化通识选修课选择，限制学分并最大化最终平均分
    
    Args:
        student_data: 单个学生的所有课程数据DataFrame
        max_credits: 最大允许的选修课学分（默认6）
    
    Returns:
        (优化后的学生课程数据DataFrame, 优化信息字符串)
    """
    # 检查必要的列是否存在
    required_cols = ['课程类别', '课程学分', '最终成绩', '绩点']
    missing_cols = [col for col in required_cols if col not in student_data.columns]
    if missing_cols:
        return student_data, None  # 没有优化信息
    
    # 只筛选"通识选修课"，必须完全匹配
    elective_mask = student_data['课程类别'] == '通识选修课'
    elective_courses = student_data[elective_mask].copy()
    
    if len(elective_courses) == 0:
        return student_data, None  # 没有通识选修课，直接返回
    
    # 确保学分是数值类型
    elective_courses['课程学分'] = pd.to_numeric(elective_courses['课程学分'], errors='coerce')
    elective_courses['最终成绩'] = pd.to_numeric(elective_courses['最终成绩'], errors='coerce')
    elective_courses['绩点'] = pd.to_numeric(elective_courses['绩点'], errors='coerce')
    
    # 移除无效数据
    elective_courses = elective_courses.dropna(subset=['课程学分', '最终成绩', '绩点'])
    
    if len(elective_courses) == 0:
        return student_data, None
    
    # 计算总学分
    total_credits = elective_courses['课程学分'].sum()
    
    # 如果总学分 <= 6，不做任何处理
    if total_credits <= max_credits:
        return student_data, None
    
    # 总学分 > 6，需要进行优化
    # 找到最优组合（优先选择总学分=6的组合，如果无法达到则向下取整）
    best_combination, optimization_info = find_optimal_combination_for_average_score(
        elective_courses, max_credits, student_data
    )
    
    if best_combination is None or len(best_combination) == 0:
        return student_data, None
    
    # 获取要保留的选修课索引
    keep_indices = set(best_combination.index)
    
    # 创建结果DataFrame
    result_data = student_data.copy()
    
    # 标记要排除的选修课
    elective_indices = set(elective_courses.index)
    exclude_indices = elective_indices - keep_indices
    
    # 从结果中移除要排除的选修课
    result_data = result_data.drop(index=exclude_indices)
    
    return result_data, optimization_info

def find_optimal_combination_for_average_score(elective_courses, max_credits, student_data):
    """
    找到能最大化最终平均绩点的通识选修课组合
    
    Args:
        elective_courses: 通识选修课数据DataFrame
        max_credits: 最大学分限制
        student_data: 学生所有课程数据DataFrame
    
    Returns:
        (最优组合的DataFrame, 优化信息字符串)
    """
    if len(elective_courses) == 0:
        return None, None
    
    best_combination = None
    best_final_gpa = 0
    best_total_credits = 0
    best_elective_gpa = 0  # 用于平局处理
    optimization_info = ""
    
    # 获取学生所有课程的基础信息
    all_courses = student_data.copy()
    original_course_count = len(all_courses)
    original_total_gpa = all_courses['绩点'].sum()
    
    # 尝试所有可能的组合
    for r in range(1, len(elective_courses) + 1):
        for combo_indices in combinations(elective_courses.index, r):
            combo = elective_courses.loc[list(combo_indices)]
            total_credits = combo['课程学分'].sum()
            
            # 检查学分限制
            if total_credits > max_credits:
                continue
            
            # 计算这个组合下的最终平均绩点
            final_gpa, elective_gpa = calculate_final_gpa_with_combo(all_courses, combo)
            
            # 选择最优组合
            is_better = False
            
            if total_credits == max_credits:
                # 优先考虑总学分=6的组合
                if best_total_credits != max_credits:
                    # 之前没有6学分的组合，这个更好
                    is_better = True
                elif final_gpa > best_final_gpa:
                    # 都是6学分，但最终平均绩点更高
                    is_better = True
                elif final_gpa == best_final_gpa and elective_gpa > best_elective_gpa:
                    # 最终平均绩点相同，但选修课总绩点更高（平局处理）
                    is_better = True
            else:
                # 总学分<6的组合，只有在没有=6的组合时才考虑
                if best_total_credits != max_credits:
                    if total_credits > best_total_credits:
                        # 更接近6学分
                        is_better = True
                    elif total_credits == best_total_credits:
                        if final_gpa > best_final_gpa:
                            # 学分相同，但最终平均绩点更高
                            is_better = True
                        elif final_gpa == best_final_gpa and elective_gpa > best_elective_gpa:
                            # 最终平均绩点相同，但选修课总绩点更高
                            is_better = True
            
            if is_better:
                best_combination = combo
                best_final_gpa = final_gpa
                best_total_credits = total_credits
                best_elective_gpa = elective_gpa
    
    # 生成优化信息
    # 只有无法达到6学分（向下取整）的情况才记录日志
    if best_combination is not None and best_total_credits < max_credits:
        original_total = elective_courses['课程学分'].sum()
        excluded_count = len(elective_courses) - len(best_combination)
        optimization_info = f"通识选修课向下取整: 原{original_total}学分→{best_total_credits}学分, 排除{excluded_count}门课程, 最终平均绩点{best_final_gpa:.2f}"
    else:
        optimization_info = None  # 达到6学分的情况不记录
    
    return best_combination, optimization_info

def calculate_final_gpa_with_combo(all_courses, elective_combo):
    """
    计算在给定通识选修课组合下的最终平均绩点
    
    Args:
        all_courses: 学生所有课程数据DataFrame
        elective_combo: 选中的通识选修课组合DataFrame
    
    Returns:
        (最终平均绩点, 选修课总绩点)
    """
    # 计算原有课程的总绩点
    original_total_gpa = all_courses['绩点'].sum()
    original_course_count = len(all_courses)
    
    # 计算选中选修课的总绩点
    elective_total_gpa = elective_combo['绩点'].sum()
    elective_course_count = len(elective_combo)
    
    # 计算最终平均绩点：(原有课程总绩点 + 选中选修课总绩点) / (原有课程总门数 + 选中选修课总门数)
    final_total_gpa = original_total_gpa + elective_total_gpa
    final_course_count = original_course_count + elective_course_count
    
    if final_course_count > 0:
        final_gpa = final_total_gpa / final_course_count
    else:
        final_gpa = 0
    
    return final_gpa, elective_total_gpa

# 定义成绩转换函数，用于将汉字描述的成绩转换为具体分数
def convert_grade(x, grade_mapping):
    if isinstance(x, str):
        x = x.strip()
        if x in grade_mapping:
            return grade_mapping[x]
        try:
            return float(x)
        except ValueError:
            return None
    else:
        return x

# 自动识别课程类型函数
def auto_recognize_course_type(course_name, course_code=None, special_course_codes=None):
    """
    根据课程名称和课程代码自动识别课程类型
    参数:
    - course_name: 课程名称
    - course_code: 课程代码
    - special_course_codes: 特殊处理名单（需要被识别为中方课程的课程代码列表）
    返回: 1=中美融合课程(纯英文), 2=中方课程(含中文或在特殊名单中)
    """
    # 安全处理参数
    if special_course_codes is None:
        special_course_codes = []

    if not isinstance(course_name, str):
        return 2  # 默认为中方课程

    course_name = course_name.strip()
    if not course_name:
        return 2  # 空名称默认为中方课程

    # 优先检查课程代码是否在特殊处理名单中
    if course_code and course_code.strip():
        course_code = course_code.strip()
        if course_code in special_course_codes:
            print(f"课程代码 '{course_code}' 在特殊处理名单中，识别为中方课程")
            return 2  # 在特殊处理名单中 -> 中方课程

    # 如果没有课程代码，但有特殊课程代码列表，尝试从课程名称中提取可能的代码
    # 这是一个备用方案，用于没有课程代码列的情况
    if not course_code and special_course_codes:
        # 尝试从课程名称中提取可能的课程代码（通常在课程名称开头或结尾）
        # 匹配常见的课程代码格式：字母+数字组合
        code_patterns = [
            r'^([A-Z]{2,4}\d{3,4})',  # 开头：CS101, MATH201, PHYS1001
            r'([A-Z]{2,4}\d{3,4})$',  # 结尾：Course CS101
            r'\b([A-Z]{2,4}\d{3,4})\b',  # 中间：Introduction to CS101 Programming
        ]
        
        for pattern in code_patterns:
            match = re.search(pattern, course_name.upper())
            if match:
                extracted_code = match.group(1)
                if extracted_code in special_course_codes:
                    print(f"从课程名称 '{course_name}' 中提取到课程代码 '{extracted_code}'，在特殊处理名单中，识别为中方课程")
                    return 2

    # 检查是否包含中文字符
    has_chinese = bool(re.search(r'[\u4e00-\u9fff]', course_name))

    if has_chinese:
        return 2  # 包含中文 -> 中方课程
    else:
        return 1  # 纯英文 -> 中美融合课程

# 批量处理多个中方成绩单
def process_multiple_files(
    input_folder,
    output_folder,
    us_grades_folder,
    file_path_id_mapping,
    *,
    cn_weight: float = 0.7,
    us_weight: float = 0.3,
    sino_weight: float = 0.1,
    same_weights_for_gpa: bool = True,
    gpa_cn_weight: float | None = None,
    gpa_us_weight: float | None = None,
    gpa_sino_weight: float | None = None,
    skip_huankao: bool = True,
    skip_retake: bool = False,
    skip_cn_retake: bool = True,  # 新增：是否剔除中方重修
    skip_us_retake: bool = True,  # 新增：是否剔除美方重修
    decimals: int = 2,
    filename_template: str = "{basename}加权分数绩点.xlsx",
    missing_strategy: str = "置0",  # 可选："报错" | "置0" | "跳过"
    auto_recognize: bool = True,
    custom_mappings: dict | None = None,
    processing_mode: str = "完整模式",  # 新增：处理模式
    cn_mode_output_type: str = "完整输出",  # 新增：中方模式输出类型
    limit_elective_credits: bool = True,  # 新增：是否限制选修课学分
    max_elective_credits: int = 6,  # 新增：选修课最大学分限制
    special_course_codes: list = None  # 新增：特殊处理名单（需要被识别为中方课程的课程代码列表）
) -> str | None:
    # 定义成绩映射，将文字成绩映射为具体分数和绩点（可被自定义映射覆盖）
    default_cn = {'优秀': 95, '良好': 85, '中等': 75, '及格': 65, '不及格': 30}
    default_us_score = {'A': 95, 'B+': 88, 'B': 83, 'C+': 78, 'C': 73, 'D+': 68, 'D': 63, 'F': 50}
    default_us_point = {
        'A': 4.0, 'B+': 3.5, 'B': 3.0, 'C+': 2.5, 'C': 2.0, 'D+': 1.5, 'D': 1.0, 'F': 0.0
    }
    custom_mappings = custom_mappings or {}
    special_course_codes = special_course_codes or []

    print(f"[DEBUG] 自定义映射数据: {custom_mappings}")
    print(f"[DEBUG] 特殊处理课程代码: {special_course_codes}")

    grade_mapping = dict(custom_mappings.get('cn_to_score', default_cn))
    us_grade_mapping = {str(k).upper(): v for k, v in custom_mappings.get('us_to_score', default_us_score).items()}
    us_grade_to_point = {str(k).upper(): v for k, v in custom_mappings.get('us_to_point', default_us_point).items()}

    print(f"[DEBUG] 实际使用的映射:")
    print(f"  中方映射: {grade_mapping}")
    print(f"  美方成绩映射: {us_grade_mapping}")
    print(f"  美方绩点映射: {us_grade_to_point}")

    # 读取学号映射文件（学号按字符串，避免前导零丢失）
    mapping_file_lower = file_path_id_mapping.lower()
    if mapping_file_lower.endswith('.xlsb'):
        id_mapping = pd.read_excel(file_path_id_mapping, engine='pyxlsb', dtype={'学号': str, 'ID': str})
        print(f"使用pyxlsb引擎读取映射文件")
    elif mapping_file_lower.endswith('.xls'):
        id_mapping = pd.read_excel(file_path_id_mapping, engine='xlrd', dtype={'学号': str, 'ID': str})
        print(f"使用xlrd引擎读取映射文件")
    else:
        # .xlsx, .xlsm 默认使用openpyxl
        id_mapping = pd.read_excel(file_path_id_mapping, engine='openpyxl', dtype={'学号': str, 'ID': str})
        print(f"使用openpyxl引擎读取映射文件")
    id_mapping = normalize_excel_dataframe(id_mapping)
    
    # 校验映射文件必需列存在
    required_map_cols = {'学号', 'ID'}
    missing_map = required_map_cols - set(id_mapping.columns)
    if missing_map:
        raise ValueError(f"映射文件缺少必要列: {','.join(missing_map)}")

    # 根据处理模式决定是否读取美方成绩
    data_us = None
    print(f"处理模式: {processing_mode}")
    print(f"美方成绩文件夹路径: {us_grades_folder}")
    
    if us_grades_folder and os.path.exists(us_grades_folder):
        # 从美方成绩文件夹读取所有文件
        data_us = read_us_grades_from_folder(us_grades_folder)
        
        if data_us is not None:
            # 校验美方成绩文件必需列存在
            required_us_cols = {'id_num', 'grade_cde'}
            missing_us = required_us_cols - set(data_us.columns)
            if missing_us:
                raise ValueError(f"美方成绩文件缺少必要列: {','.join(missing_us)}")

            # 处理美方成绩，先通过ID映射找到对应的学号
            # 规范化美方成绩代码
            data_us['grade_cde'] = data_us['grade_cde'].astype(str).str.strip().str.upper()
            data_us['学号'] = data_us['id_num'].map(id_mapping.set_index('ID')['学号'])
            data_us['美国成绩'] = data_us['grade_cde'].map(us_grade_mapping)  # 确保映射后的列为美国成绩
            
            # 处理Repeat Flag列（如果存在）
            if 'repeat flag' in data_us.columns:
                print(f"检测到Repeat Flag列，开始处理重修标记...")
                print(f"skip_us_retake参数值: {skip_us_retake}")
                # 如果启用了美方重修过滤，则过滤掉repeat flag为'Repeat'的记录
                if skip_us_retake:
                    before_count = len(data_us)
                    # 处理大小写不敏感的比较，过滤掉非空的repeat flag值
                    data_us = data_us[data_us['repeat flag'].fillna('').str.strip().str.lower() != 'repeat']
                    after_count = len(data_us)
                    filtered_count = before_count - after_count
                    if filtered_count > 0:
                        print(f"美方重修过滤：过滤掉{filtered_count}条重修记录，剩余{after_count}条记录")
                    else:
                        print("美方重修过滤：没有找到需要过滤的重修记录")
                else:
                    print("美方重修过滤已禁用，保留所有记录")
            else:
                print("未检测到Repeat Flag列，跳过重修处理")
                
            print(f"成功处理美方成绩数据，共{len(data_us)}条记录")
    else:
        print("未提供美方成绩文件夹或文件夹不存在")

    # 处理日志列表
    error_messages = []

    # 遍历输入文件夹中的所有中方成绩单文件
    for file_name in os.listdir(input_folder):
        # 跳过 Office 临时文件与 macOS 资源派生文件
        file_lower = file_name.lower()
        if (not (file_lower.endswith('.xlsx') or file_lower.endswith('.xls') or file_lower.endswith('.xlsb') or file_lower.endswith('.xlsm'))
            or file_name.startswith('~$')
            or file_name.startswith('._')):
            continue

        input_file_path = os.path.join(input_folder, file_name)

        try:
            # 根据文件扩展名选择合适的引擎读取Excel文件
            if file_lower.endswith('.xlsb'):
                data_chinese = pd.read_excel(input_file_path, engine='pyxlsb', dtype={'学号': str})
                print(f"使用pyxlsb引擎读取文件: {file_name}")
            elif file_lower.endswith('.xls'):
                data_chinese = pd.read_excel(input_file_path, engine='xlrd', dtype={'学号': str})
                print(f"使用xlrd引擎读取文件: {file_name}")
            else:
                # .xlsx, .xlsm 默认使用openpyxl
                data_chinese = pd.read_excel(input_file_path, engine='openpyxl', dtype={'学号': str})
                print(f"使用openpyxl引擎读取文件: {file_name}")
            data_chinese = normalize_excel_dataframe(data_chinese)

            # 校验中方必需列（新分类列可选）
            required_cn_cols = {'学号', '姓名', '最终成绩', '考试情况', '绩点'}
            missing_cn = required_cn_cols - set(data_chinese.columns)
            if missing_cn:
                raise ValueError(f"中方成绩文件 {file_name} 缺少必要列: {','.join(missing_cn)}")
            
            # 检查是否存在"新分类"列，如果不存在且启用自动识别，则自动添加
            if '新分类' not in data_chinese.columns:
                if auto_recognize and '课程名称' in data_chinese.columns:
                    print(f"文件 {file_name} 缺少'新分类'列，正在根据课程名称和课程代码自动识别...")

                    # 尝试获取课程代码列（可能的列名）
                    course_code_col = None
                    for col in data_chinese.columns:
                        if '课程代码' in col or 'course_code' in col.lower() or 'code' in col.lower():
                            course_code_col = col
                            break

                    if course_code_col:
                        print(f"找到课程代码列: {course_code_col}")
                        # 使用课程名称和课程代码进行识别
                        data_chinese['新分类'] = data_chinese.apply(
                            lambda row: auto_recognize_course_type(
                                row['课程名称'],
                                row.get(course_code_col, None),
                                special_course_codes or []
                            ),
                            axis=1
                        )
                    else:
                        print("未找到课程代码列，仅根据课程名称识别")
                        print(f"特殊处理课程代码列表: {special_course_codes}")
                        # 仅使用课程名称进行识别，但仍然传递特殊课程代码列表
                        # 注意：由于没有课程代码列，特殊课程代码功能将无法生效
                        # 建议在Excel文件中添加"课程代码"列以使用此功能
                        data_chinese['新分类'] = data_chinese['课程名称'].apply(
                            lambda x: auto_recognize_course_type(x, None, special_course_codes or [])
                        )
                        
                        if special_course_codes:
                            print(f"警告：检测到 {len(special_course_codes)} 个特殊处理课程代码，但Excel文件中缺少课程代码列")
                            print("特殊课程代码功能将无法生效，建议在Excel文件中添加包含以下关键词的列：")
                            print("  - '课程代码'")
                            print("  - 'course_code'") 
                            print("  - 'code'")
                            print(f"配置的特殊课程代码: {special_course_codes}")

                    print(f"自动识别完成: 中美融合课程(1)={len(data_chinese[data_chinese['新分类']==1])}门, 中方课程(2)={len(data_chinese[data_chinese['新分类']==2])}门")
                elif auto_recognize:
                    raise ValueError(f"中方成绩文件 {file_name} 缺少'新分类'列且无'课程名称'列，无法自动识别课程类型")
                else:
                    raise ValueError(f"中方成绩文件 {file_name} 缺少必要列: 新分类")

            # 过滤：缓考、重修（按修读类别）
            if skip_huankao:
                data_chinese = data_chinese[data_chinese['考试情况'] != '缓考']
            
            # 处理中方重修过滤
            if skip_cn_retake or skip_retake:
                # 缺列时给出明确提示
                if '修读类别' not in data_chinese.columns:
                    raise ValueError(f"中方成绩文件 {file_name} 缺少必要列: 修读类别 (启用了剔除中方重修)")
                before_count = len(data_chinese)
                data_chinese = data_chinese[data_chinese['修读类别'] != '重修']
                after_count = len(data_chinese)
                filtered_count = before_count - after_count
                if filtered_count > 0:
                    print(f"中方重修过滤：过滤掉{filtered_count}条重修记录，剩余{after_count}条记录")
            data_chinese['最终成绩'] = data_chinese['最终成绩'].apply(lambda x: convert_grade(x, grade_mapping))
            
            # 通识选修课学分限制优化
            if limit_elective_credits:
                print(f"文件 {file_name}：开始通识选修课学分限制优化...")
                optimized_data = []
                elective_optimization_log = []
                
                for student_id in data_chinese['学号'].unique():
                    student_data = data_chinese[data_chinese['学号'] == student_id].copy()
                    
                    # 优化通识选修课选择
                    optimized_student_data, optimization_info = optimize_elective_courses(student_data, max_elective_credits)
                    
                    # 只有进行了优化才记录日志
                    if optimization_info:
                        elective_optimization_log.append(f"学生 {student_id}: {optimization_info}")
                    
                    optimized_data.append(optimized_student_data)
                
                # 合并优化后的数据
                data_chinese = pd.concat(optimized_data, ignore_index=True)
                
                if elective_optimization_log:
                    print(f"通识选修课优化完成，共处理 {len(elective_optimization_log)} 名学生")
                    for log_entry in elective_optimization_log[:5]:  # 只显示前5条
                        print(f"  {log_entry}")
                    if len(elective_optimization_log) > 5:
                        print(f"  ... 还有 {len(elective_optimization_log) - 5} 名学生")
                else:
                    print("没有学生需要通识选修课优化")

            # 计算中方课程和中美融合课程的平均成绩
            chinese_avg_scores = data_chinese[data_chinese['新分类'] == 2].groupby('学号')['最终成绩'].mean().reset_index()
            chinese_avg_scores.columns = ['学号', '中方平均成绩']
            
            # 中方模式下，需要先识别上过美方课的学生，然后排除他们的中美融合课程
            sino_us_data_for_calc = data_chinese[data_chinese['新分类'] == 1].copy()
            if processing_mode == "中方模式":
                # 中方模式：排除上过美方课的学生的中美融合课程
                students_with_us_grades = set(id_mapping['学号'].dropna().unique())
                sino_us_data_for_calc = sino_us_data_for_calc[~sino_us_data_for_calc['学号'].isin(students_with_us_grades)]
                print(f"中方模式：排除{len(students_with_us_grades)}名上过美方课学生的中美融合课程计算")
            
            sino_us_avg_scores = sino_us_data_for_calc.groupby('学号')['最终成绩'].mean().reset_index()
            sino_us_avg_scores.columns = ['学号', '中美融合平均成绩']

            # 计算美方课程的平均成绩（仅在有美方数据时）
            us_avg_scores = pd.DataFrame(columns=['学号', '美方平均成绩'])
            if data_us is not None:
                us_avg_scores = data_us.groupby('学号')['美国成绩'].mean().reset_index()
                us_avg_scores.columns = ['学号', '美方平均成绩']

            # 合并中方、美方和中美融合成绩，保留中方成绩必须存在的记录，其他可缺失
            merged_scores = pd.merge(chinese_avg_scores, sino_us_avg_scores, on='学号', how='left')
            merged_scores = pd.merge(merged_scores, us_avg_scores, on='学号', how='left')
            merged_scores = pd.merge(merged_scores, data_chinese[['学号', '姓名']].drop_duplicates(), on='学号', how='left')

            # 计算每个学生的平均绩点：中方、美方和中美融合的
            # 计算中方课程的平均绩点（新分类 == 2）
            chinese_avg_scores = data_chinese[data_chinese['新分类'] == 2].groupby('学号')['绩点'].mean().reset_index()
            chinese_avg_scores.columns = ['学号', '中方平均绩点']

            # 计算中美融合课程的平均绩点（新分类 == 1）
            # 使用相同的数据过滤逻辑
            sino_us_data_for_gpa = data_chinese[data_chinese['新分类'] == 1].copy()
            if processing_mode == "中方模式":
                # 中方模式：排除上过美方课的学生的中美融合课程
                students_with_us_grades = set(id_mapping['学号'].dropna().unique())
                sino_us_data_for_gpa = sino_us_data_for_gpa[~sino_us_data_for_gpa['学号'].isin(students_with_us_grades)]
            
            sino_us_avg_scores = sino_us_data_for_gpa.groupby('学号')['绩点'].mean().reset_index()
            sino_us_avg_scores.columns = ['学号', '中美融合平均绩点']

            # 将这两者合并到 merged_scores 中
            merged_scores = pd.merge(merged_scores, chinese_avg_scores, on='学号', how='left')
            merged_scores = pd.merge(merged_scores, sino_us_avg_scores, on='学号', how='left')

            # 计算美方课程的平均绩点（仅在有美方数据时）
            us_avg_points = pd.DataFrame(columns=['学号', '美方平均绩点'])
            if data_us is not None:
                data_us['美方绩点'] = data_us['grade_cde'].map(us_grade_to_point)
                us_avg_points = data_us.groupby('学号')['美方绩点'].mean().reset_index()
                us_avg_points.columns = ['学号', '美方平均绩点']
            merged_scores = pd.merge(merged_scores, us_avg_points, on='学号', how='left')

            # 学生识别逻辑（完整模式和中方模式）
            students_with_us_grades = set()
            if processing_mode == "中方模式":
                print(f"中方模式输出类型: {cn_mode_output_type}")
                
                # 通过映射文件识别有美方成绩的学生（映射文件中有对应关系的学生）
                students_with_us_grades = set(id_mapping['学号'].dropna().unique())
                print(f"中方模式：通过映射文件识别到{len(students_with_us_grades)}名有美方成绩的学生")
                print(f"有美方成绩的学生学号: {list(students_with_us_grades)[:5]}...")  # 显示前5个
            elif processing_mode == "完整模式" and data_us is not None:
                # 完整模式：双重验证机制
                print("完整模式：开始双重验证学生识别...")
                
                # 1. 从映射文件获取理论上上过美方课的学生
                students_from_mapping = set(id_mapping['学号'].dropna().unique())
                print(f"映射文件中识别到{len(students_from_mapping)}名理论上上过美方课的学生")
                
                # 2. 从美方成绩单获取实际上有美方成绩的学生
                # 美方成绩单中只有美方ID，需要通过映射转换为中方学号
                us_ids_with_grades = set(data_us['id_num'].dropna().unique())
                # 通过映射文件将美方ID转换为中方学号
                students_from_us_grades = set()
                for us_id in us_ids_with_grades:
                    cn_id = id_mapping[id_mapping['ID'] == us_id]['学号'].values
                    if len(cn_id) > 0:
                        students_from_us_grades.add(cn_id[0])
                print(f"美方成绩单中识别到{len(students_from_us_grades)}名实际上有美方成绩的学生")
                
                # 3. 一致性检查
                only_in_mapping = students_from_mapping - students_from_us_grades
                only_in_us_grades = students_from_us_grades - students_from_mapping
                
                if only_in_mapping or only_in_us_grades:
                    # 提取当前文件的班级信息
                    current_class = extract_class_from_filename(file_name)
                    print(f"当前处理班级: {current_class}")
                    
                    # 过滤出本班的学生
                    only_in_mapping_class = filter_students_by_class(only_in_mapping, data_chinese, current_class)
                    only_in_us_grades_class = filter_students_by_class(only_in_us_grades, data_chinese, current_class)
                    
                    # 只有本班有不一致情况时才记录日志
                    if only_in_mapping_class or only_in_us_grades_class:
                        content = f"处理文件: {file_name}\n"
                        content += f"发现数据不一致情况，已采用以美方成绩单为准的处理策略\n"
                        content += f"本班映射文件独有学生: {len(only_in_mapping_class)}名\n"
                        content += f"本班美方成绩单独有学生: {len(only_in_us_grades_class)}名"
                        
                        # 构建详细信息
                        details = ""
                        if only_in_mapping_class:
                            details += format_student_table(only_in_mapping_class, data_chinese, f"本班({current_class})映射文件中有但美方成绩单中没有的学生")
                            details += "\n"
                        if only_in_us_grades_class:
                            details += format_student_table(only_in_us_grades_class, data_chinese, f"本班({current_class})美方成绩单中有但映射文件中没有的学生")
                            details += "\n"
                        
                        details += "处理策略说明:\n"
                        details += "• 以美方成绩单为准，有美方成绩记录的学生视为上过美方课\n"
                        details += "• 建议检查映射文件或美方成绩单的数据完整性"
                        
                        inconsistency_msg = format_log_message('WARNING', '完整模式双重验证不一致', content, details)
                        error_messages.append(inconsistency_msg)
                        print(f"警告：{current_class}班发现不一致情况，已记录到日志")
                        print(f"本班映射文件独有: {len(only_in_mapping_class)}名, 本班美方成绩单独有: {len(only_in_us_grades_class)}名")
                
                # 4. 以美方成绩单为准（主要依据）
                students_with_us_grades = students_from_us_grades
                print(f"完整模式：最终确定{len(students_with_us_grades)}名上过美方课的学生（以美方成绩单为准）")
                
                # 完整模式下，对有美方成绩的学生，在中美融合相关列显示横线
                for student_id in students_with_us_grades:
                    mask = merged_scores['学号'] == student_id
                    # 有美方成绩的学生：中美融合相关列显示横线
                    merged_scores.loc[mask, '中美融合平均成绩'] = "—"
                    merged_scores.loc[mask, '中美融合平均绩点'] = "—"
                print(f"完整模式：为{len(students_with_us_grades)}名有美方成绩的学生在中美融合相关列显示横线")
            elif processing_mode == "中方模式":
                # 中方模式：使用映射文件识别上过美方课的学生
                students_with_us_grades = set(id_mapping['学号'].dropna().unique())
                print(f"中方模式：根据映射文件识别{len(students_with_us_grades)}名上过美方课的学生")
                
                # 中方模式下，对有美方成绩的学生，在相关列显示横线
                for student_id in students_with_us_grades:
                    mask = merged_scores['学号'] == student_id
                    # 有美方成绩的学生：中美融合相关列显示横线
                    merged_scores.loc[mask, '中美融合平均成绩'] = "—"
                    merged_scores.loc[mask, '中美融合平均绩点'] = "—"
                    # 美方相关列也显示横线
                    merged_scores.loc[mask, '美方平均成绩'] = "—"
                    merged_scores.loc[mask, '美方平均绩点'] = "—"
                print(f"中方模式：为{len(students_with_us_grades)}名有美方成绩的学生在相关列显示横线")
                
                # 对没有美方成绩的学生，美方相关列显示横线
                students_without_us_grades = set(merged_scores['学号']) - students_with_us_grades
                for student_id in students_without_us_grades:
                    mask = merged_scores['学号'] == student_id
                    merged_scores.loc[mask, '美方平均成绩'] = "—"
                    merged_scores.loc[mask, '美方平均绩点'] = "—"
                print(f"中方模式：为{len(students_without_us_grades)}名没有美方成绩的学生在美方相关列显示横线")
                
                if cn_mode_output_type == "筛选输出":
                    # 筛选输出：只保留没有美方成绩的学生
                    before_count = len(merged_scores)
                    merged_scores = merged_scores[~merged_scores['学号'].isin(students_with_us_grades)]
                    after_count = len(merged_scores)
                    print(f"筛选输出：过滤掉{len(students_with_us_grades)}名有美方成绩的学生，从{before_count}名减少到{after_count}名学生")

            # 根据权重与缺失策略计算最终成绩/绩点
            def _mix_values(a, b, wa, wb, context_label):
                # a、b 可能为 NaN 或横杠字符串，根据策略处理
                if missing_strategy == '报错' and (pd.isna(a) or pd.isna(b) or a == "—" or b == "—"):
                    raise ValueError(f"{context_label} 缺失且缺失策略为'报错'")
                if missing_strategy == '跳过' and (pd.isna(a) or pd.isna(b) or a == "—" or b == "—"):
                    return None
                if pd.isna(a) or a == "—":
                    a = 0 if missing_strategy == '置0' else a
                if pd.isna(b) or b == "—":
                    b = 0 if missing_strategy == '置0' else b
                if pd.isna(a) or pd.isna(b) or a == "—" or b == "—":
                    return None
                return a * wa + b * wb

            def _final_score(row):
                # 中方模式下，只使用中方和中美融合成绩
                if processing_mode == "中方模式":
                    # 检查该学生是否有美方成绩（通过映射文件识别）
                    student_id = row['学号']
                    if student_id in students_with_us_grades:
                        # 有美方成绩的学生，返回特殊标记
                        return "因美方成绩未到，最终结果不可用"
                    else:
                        # 没有美方成绩的学生，使用中方和中美融合成绩计算
                        sino_val = row['中美融合平均成绩'] if not pd.isna(row['中美融合平均成绩']) else (0 if missing_strategy == '置0' else None)
                        return _mix_values(row['中方平均成绩'], sino_val, cn_weight, sino_weight, '中方/中美融合平均成绩')
                else:
                    # 完整模式：优先使用美方成绩
                    if not pd.isna(row['美方平均成绩']):
                        return _mix_values(row['中方平均成绩'], row['美方平均成绩'], cn_weight, us_weight, '中方/美方平均成绩')
                    # 无美方时，用中方与中美融合
                    sino_val = row['中美融合平均成绩'] if not pd.isna(row['中美融合平均成绩']) else (0 if missing_strategy == '置0' else None)
                    return _mix_values(row['中方平均成绩'], sino_val, cn_weight, sino_weight, '中方/中美融合平均成绩')

            def _final_gpa(row):
                # GPA 权重：与成绩同或使用同一套权重（当前仅一套）
                w_cn = cn_weight if (same_weights_for_gpa or gpa_cn_weight is None) else gpa_cn_weight
                w_us = us_weight if (same_weights_for_gpa or gpa_us_weight is None) else gpa_us_weight
                w_sino = sino_weight if (same_weights_for_gpa or gpa_sino_weight is None) else gpa_sino_weight
                
                # 中方模式下，只使用中方和中美融合绩点
                if processing_mode == "中方模式":
                    # 检查该学生是否有美方成绩（通过映射文件识别）
                    student_id = row['学号']
                    if student_id in students_with_us_grades:
                        # 有美方成绩的学生，返回特殊标记
                        return "因美方成绩未到，最终结果不可用"
                    else:
                        # 没有美方成绩的学生，使用中方和中美融合绩点计算
                        sino_val = row['中美融合平均绩点'] if not pd.isna(row['中美融合平均绩点']) else (0 if missing_strategy == '置0' else None)
                        return _mix_values(row['中方平均绩点'], sino_val, w_cn, w_sino, '中方/中美融合平均绩点')
                else:
                    # 完整模式：优先使用美方绩点
                    if not pd.isna(row['美方平均成绩']):
                        return _mix_values(row['中方平均绩点'], row['美方平均绩点'], w_cn, w_us, '中方/美方平均绩点')
                    sino_val = row['中美融合平均绩点'] if not pd.isna(row['中美融合平均绩点']) else (0 if missing_strategy == '置0' else None)
                    return _mix_values(row['中方平均绩点'], sino_val, w_cn, w_sino, '中方/中美融合平均绩点')

            merged_scores['最终成绩'] = merged_scores.apply(_final_score, axis=1)
            merged_scores['最终绩点'] = merged_scores.apply(_final_gpa, axis=1)

            # 缺失策略为跳过时，移除无法计算最终值的行
            if missing_strategy == '跳过':
                # 中方模式下，有美方成绩的学生最终成绩是字符串，需要特殊处理
                if processing_mode == "中方模式":
                    # 只保留最终成绩和最终绩点都是数值的行
                    merged_scores = merged_scores[
                        (merged_scores['最终成绩'].apply(lambda x: isinstance(x, (int, float)) and not pd.isna(x))) &
                        (merged_scores['最终绩点'].apply(lambda x: isinstance(x, (int, float)) and not pd.isna(x)))
                    ]
                else:
                    merged_scores = merged_scores[~(merged_scores['最终成绩'].isna() | merged_scores['最终绩点'].isna())]

            # 保证所有数值保留指定位小数（跳过字符串列）
            try:
                # 只对数值列进行四舍五入
                numeric_columns = merged_scores.select_dtypes(include=[np.number]).columns
                merged_scores[numeric_columns] = merged_scores[numeric_columns].round(int(decimals))
                
                # 特殊处理所有成绩相关列，只对数值进行四舍五入，保持字符串不变
                score_columns = ['中方平均成绩', '中方平均绩点', '中美融合平均成绩', '中美融合平均绩点', 
                               '美方平均成绩', '美方平均绩点', '最终成绩', '最终绩点']
                for col in score_columns:
                    if col in merged_scores.columns:
                        merged_scores[col] = merged_scores[col].apply(
                            lambda x: round(x, int(decimals)) if isinstance(x, (int, float)) and not pd.isna(x) else x
                        )
            except Exception:
                try:
                    numeric_columns = merged_scores.select_dtypes(include=[np.number]).columns
                    merged_scores[numeric_columns] = merged_scores[numeric_columns].round(2)
                    
                    # 特殊处理所有成绩相关列，只对数值进行四舍五入，保持字符串不变
                    score_columns = ['中方平均成绩', '中方平均绩点', '中美融合平均成绩', '中美融合平均绩点', 
                                   '美方平均成绩', '美方平均绩点', '最终成绩', '最终绩点']
                    for col in score_columns:
                        if col in merged_scores.columns:
                            merged_scores[col] = merged_scores[col].apply(
                                lambda x: round(x, 2) if isinstance(x, (int, float)) and not pd.isna(x) else x
                            )
                except Exception:
                    pass


            # 调整列的顺序，确保中方成绩和绩点放在一起，美方成绩和绩点放在一起，中美融合成绩和绩点放在一起
            merged_scores = merged_scores[['学号', '姓名', '中方平均成绩', '中方平均绩点',
                                           '中美融合平均成绩', '中美融合平均绩点',
                                           '美方平均成绩', '美方平均绩点', '最终成绩', '最终绩点']]

            # 输出文件夹存在性，若不存在则创建
            if output_folder and not os.path.isdir(output_folder):
                os.makedirs(output_folder, exist_ok=True)

            # 输出文件名：保留原班级名关键词，默认退化为原名加后缀
            base_name = os.path.splitext(file_name)[0]
            tail = base_name.split('-')[-1].strip() if '-' in base_name else base_name
            safe_tail = tail if tail else base_name
            # 基于模板生成文件名
            try:
                output_file_name = filename_template.format(basename=safe_tail)
            except Exception:
                output_file_name = f"{safe_tail}加权分数绩点.xlsx"
            output_file_path = os.path.join(output_folder, output_file_name)

            # 学号列转字符串，避免科学计数法
            if '学号' in merged_scores.columns:
                merged_scores['学号'] = merged_scores['学号'].astype(str)

            # 用5个星号替换长文本
            merged_scores_copy = merged_scores.copy()
            if processing_mode == "中方模式":
                # 替换最终成绩和最终绩点中的长文本
                merged_scores_copy['最终成绩'] = merged_scores_copy['最终成绩'].apply(
                    lambda x: "*****" if x == "因美方成绩未到，最终结果不可用" else x
                )
                merged_scores_copy['最终绩点'] = merged_scores_copy['最终绩点'].apply(
                    lambda x: "*****" if x == "因美方成绩未到，最终结果不可用" else x
                )
            
            # 清理NaN和INF值，替换为"—"
            for col in merged_scores_copy.columns:
                merged_scores_copy[col] = merged_scores_copy[col].apply(
                    lambda x: "—" if (pd.isna(x) or (isinstance(x, float) and (np.isnan(x) or np.isinf(x)))) else x
                )

            with pd.ExcelWriter(output_file_path, engine='xlsxwriter', 
                               engine_kwargs={'options': {'nan_inf_to_errors': True}}) as writer:
                merged_scores_copy.to_excel(writer, index=False)
                workbook = writer.book
                worksheet = writer.sheets['Sheet1']
                
                # 创建格式
                text_format = workbook.add_format({'num_format': '@', 'align': 'center', 'valign': 'vcenter'})
                center_format = workbook.add_format({'align': 'center', 'valign': 'vcenter'})
                header_format = workbook.add_format({
                    'align': 'center', 
                    'valign': 'vcenter', 
                    'bold': True,
                    'border': 1,
                    'border_color': '#000000'
                })
                comment_format = workbook.add_format({
                    'align': 'center', 
                    'valign': 'vcenter', 
                    'italic': True,
                    'font_color': 'red'
                })
                
                # 设置表头格式
                for col_num, col_name in enumerate(merged_scores_copy.columns):
                    worksheet.write(0, col_num, col_name, header_format)
                
                # 设置数据行格式和自动列宽
                columns = ['学号', '姓名', '中方平均成绩', '中方平均绩点', 
                          '中美融合平均成绩', '中美融合平均绩点', 
                          '美方平均成绩', '美方平均绩点', '最终成绩', '最终绩点']
                
                # 为所有数据行设置居中对齐格式
                for row_num in range(1, len(merged_scores_copy) + 1):  # 从第2行开始（跳过表头）
                    for col_num, col_name in enumerate(columns):
                        if col_name in merged_scores_copy.columns:
                            value = merged_scores_copy.iloc[row_num - 1][col_name]
                            if col_name == '学号':
                                worksheet.write(row_num, col_num, value, text_format)
                            else:
                                worksheet.write(row_num, col_num, value, center_format)
                
                # 设置列宽
                for i, col_name in enumerate(columns):
                    col_letter = chr(65 + i)  # A, B, C, ...
                    
                    # 自动调整列宽
                    if col_name in merged_scores_copy.columns:
                        # 计算该列的最大字符长度
                        max_length = 0
                        for value in merged_scores_copy[col_name]:
                            if pd.notna(value):
                                # 计算字符串长度，中文字符按2个字符计算
                                str_value = str(value)
                                length = sum(2 if ord(char) > 127 else 1 for char in str_value)
                                max_length = max(max_length, length)
                        
                        # 设置列宽，最小8，最大50，并考虑列名长度
                        col_name_length = sum(2 if ord(char) > 127 else 1 for char in col_name)
                        column_width = max(8, min(50, max(max_length, col_name_length) + 2))
                        worksheet.set_column(f'{col_letter}:{col_letter}', column_width)
                
                # 添加注释行（如果有*****标记）
                if processing_mode == "完整模式" or (processing_mode == "中方模式" and cn_mode_output_type == "完整输出"):
                    # 检查是否真的有"*****"需要注释
                    has_stars = False
                    for col in ['最终成绩', '最终绩点']:
                        if col in merged_scores_copy.columns:
                            if (merged_scores_copy[col] == "*****").any():
                                has_stars = True
                                break
                    
                    if has_stars:
                        # 在数据行之后添加注释
                        last_row = len(merged_scores_copy) + 2  # +2 因为表头占一行，注释在数据行之后
                        comment_text = "注：***** 表示因美方成绩未到，最终结果不可用"
                        
                        # 合并注释行的所有列并写入注释
                        worksheet.merge_range(f'A{last_row}:{chr(64 + len(columns))}{last_row}', 
                                            comment_text, comment_format)

        except Exception as e:
            # 收集错误信息但不中断其他文件处理
            error_msg = format_log_message('ERROR', f'文件处理失败: {file_name}', 
                                         f"处理文件时发生异常: {str(e)}")
            error_messages.append(error_msg)
            print(f"错误: {file_name} - {str(e)}")
            
            # 如果是关键错误（缺少必要列），立即返回错误
            if "缺少必要列" in str(e) or "缺少'新分类'列" in str(e):
                print(f"检测到关键错误，停止处理: {str(e)}")
                # 立即写入错误日志并返回None表示失败
                if output_folder:
                    try:
                        import sys
                        if getattr(sys, 'frozen', False):
                            appdata = os.getenv('APPDATA') or os.path.expanduser('~')
                            log_dir = os.path.join(appdata, 'GradeTool', 'logs')
                        else:
                            log_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logs')
                        
                        os.makedirs(log_dir, exist_ok=True)
                        timestamp = time.strftime('%Y%m%d_%H%M%S_%f')[:-3]
                        log_path = os.path.join(log_dir, f'处理日志-{timestamp}.txt')
                        
                        log_header = format_log_message('ERROR', '处理失败', 
                                                      f"输入文件夹: {input_folder}\n"
                                                      f"输出文件夹: {output_folder}\n"
                                                      f"关键错误: {str(e)}")
                        
                        with open(log_path, 'w', encoding='utf-8') as f:
                            f.write(log_header)
                            f.write('\n'.join(error_messages))
                    except:
                        pass
                raise e  # 重新抛出错误，让上层处理

    # 写处理日志
    if output_folder:
        try:
            # 使用与config相同的目录结构
            import sys
            if getattr(sys, 'frozen', False):
                # 打包后的环境
                appdata = os.getenv('APPDATA') or os.path.expanduser('~')
                log_dir = os.path.join(appdata, 'GradeTool', 'logs')
            else:
                # 开发环境
                log_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logs')
            
            os.makedirs(log_dir, exist_ok=True)
            
            # 生成带时间戳的日志文件名
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')[:-3]  # 精确到毫秒
            log_filename = f"处理日志-{timestamp}.txt"
            log_path = os.path.join(log_dir, log_filename)
            
            # 创建日志头部
            log_header = format_log_message('INFO', '成绩处理系统日志', 
                                          f"处理时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
                                          f"处理模式: {processing_mode}\n"
                                          f"输入文件夹: {input_folder}\n"
                                          f"输出文件夹: {output_folder}\n"
                                          f"发现 {len(error_messages)} 个问题需要关注")
            
            with open(log_path, 'w', encoding='utf-8') as f:
                f.write(log_header)
                f.write('\n'.join(error_messages))
                
            # 如果没有错误，创建成功日志
            if not error_messages:
                # 计算实际处理的Excel文件数量
                excel_files = [f for f in os.listdir(input_folder) 
                              if (f.lower().endswith('.xlsx') or f.lower().endswith('.xls') or 
                                  f.lower().endswith('.xlsb') or f.lower().endswith('.xlsm'))
                              and not f.startswith('~$') and not f.startswith('._')]
                success_msg = format_log_message('SUCCESS', '处理完成', 
                                               f"所有文件处理成功，共处理 {len(excel_files)} 个文件")
                with open(log_path, 'w', encoding='utf-8') as f:
                    f.write(success_msg)
            
            # 返回日志路径，供GUI使用
            return log_path
                    
        except Exception:
            # 忽略日志写入失败
            return None

