/**
 * 特莱恩工学院成绩处理工具 - 新布局前端交互逻辑
 */

class GradeProcessorNew {
    constructor() {
        this.isProcessing = false;
        this.progressInterval = null;
        this.currentSection = 'files';
        this.progressModal = null;
        this.progressPercent = 0;
        this.specialCourseCodes = []; // 特殊处理课程代码列表
        this.init();
    }

    /**
     * 初始化应用
     */
    async init() {
        console.log('开始初始化应用...');
        this.bindEvents();
        console.log('事件绑定完成');

        try {
            await this.loadConfig();
            console.log('配置加载完成');
        } catch (error) {
            console.error('配置加载失败:', error);
        }

        this.updateStatus('就绪');
        console.log('应用初始化完成');

        this.initSidebar();
        this.initDragDrop();
        this.initProgressModal();
    }

    /**
     * 绑定事件监听器
     */
    bindEvents() {
        // 侧边栏导航
        document.querySelectorAll('.nav-item').forEach(item => {
            item.addEventListener('click', (e) => {
                e.preventDefault();
                const section = item.dataset.section;
                this.switchSection(section);
            });
        });

        // 侧边栏切换
        const sidebarToggle = document.getElementById('sidebarToggle');
        if (sidebarToggle) {
            sidebarToggle.addEventListener('click', () => {
                this.toggleSidebar();
            });
        }

        // 权重选项变化
        const sameWeightsCheckbox = document.getElementById('sameWeightsForGpa');
        if (sameWeightsCheckbox) {
            sameWeightsCheckbox.addEventListener('change', (e) => {
                this.toggleGpaWeights(e.target.checked);
            });
        }

        // 重修选项变化
        const skipRetakeCheckbox = document.getElementById('skipRetake');
        if (skipRetakeCheckbox) {
            skipRetakeCheckbox.addEventListener('change', (e) => {
                this.onUnifiedRetakeChanged(e.target.checked);
            });
        }

        const skipCnRetakeCheckbox = document.getElementById('skipCnRetake');
        if (skipCnRetakeCheckbox) {
            skipCnRetakeCheckbox.addEventListener('change', () => {
                this.onIndividualRetakeChanged();
            });
        }

        const skipUsRetakeCheckbox = document.getElementById('skipUsRetake');
        if (skipUsRetakeCheckbox) {
            skipUsRetakeCheckbox.addEventListener('change', () => {
                this.onIndividualRetakeChanged();
            });
        }

        // 处理模式变化
        const processingModeSelect = document.getElementById('processingMode');
        if (processingModeSelect) {
            processingModeSelect.addEventListener('change', (e) => {
                this.onModeChanged(e.target.value);
            });
        }

        // 选修课限制变化
        const limitElectiveCheckbox = document.getElementById('limitElectiveCredits');
        if (limitElectiveCheckbox) {
            limitElectiveCheckbox.addEventListener('change', (e) => {
                this.toggleElectiveCredits(e.target.checked);
            });
        }

        // 模态框关闭
        document.addEventListener('click', (e) => {
            if (e.target.classList.contains('modal')) {
                this.closeModal();
            }
        });

        // 键盘事件
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') {
                this.closeModal();
            }
        });
    }

    /**
     * 初始化侧边栏
     */
    initSidebar() {
        // 检查屏幕尺寸，决定是否显示侧边栏
        if (window.innerWidth <= 768) {
            this.toggleSidebar(false);
        }
    }

    /**
     * 切换侧边栏
     */
    toggleSidebar(show = null) {
        const sidebar = document.getElementById('sidebar');
        if (show === null) {
            sidebar.classList.toggle('open');
        } else if (show) {
            sidebar.classList.add('open');
        } else {
            sidebar.classList.remove('open');
        }
    }

    /**
     * 切换页面部分
     */
    switchSection(sectionName) {
        // 更新导航状态
        document.querySelectorAll('.nav-item').forEach(item => {
            item.classList.remove('active');
        });
        document.querySelector(`[data-section="${sectionName}"]`).classList.add('active');

        // 切换页面内容
        document.querySelectorAll('.page-section').forEach(section => {
            section.classList.remove('active');
        });
        document.getElementById(`${sectionName}-section`).classList.add('active');

        this.currentSection = sectionName;

        // 在移动端关闭侧边栏
        if (window.innerWidth <= 768) {
            this.toggleSidebar(false);
        }

        // 特殊页面处理
        if (sectionName === 'logs') {
            // 日志页面自动刷新
            setTimeout(() => {
                this.refreshLogList();
            }, 100);
        } else if (sectionName === 'mappings') {
            // 映射页面自动加载
            setTimeout(() => {
                this.loadMappings();
            }, 100);
        }
    }

    /**
     * 更新状态信息
     */
    updateStatus(message, type = 'info') {
        const statusText = document.getElementById('statusText');
        const statusDot = document.querySelector('.status-dot');
        
        if (statusText) {
            statusText.textContent = message;
        }
        
        if (statusDot) {
            // 清除之前的样式
            statusDot.className = 'status-dot';
            
            // 添加类型样式
            if (type === 'error') {
                statusDot.style.background = '#e74c3c';
            } else if (type === 'success') {
                statusDot.style.background = '#28a745';
            } else if (type === 'warning') {
                statusDot.style.background = '#f39c12';
            } else {
                statusDot.style.background = '#28a745';
            }
        }
    }

    /**
     * 显示模态框
     */
    showModal(title, content, footer = null) {
        document.getElementById('modalTitle').textContent = title;
        document.getElementById('modalBody').innerHTML = content;
        
        if (footer) {
            document.getElementById('modalFooter').innerHTML = footer;
        }
        
        document.getElementById('modal').style.display = 'block';
    }

    /**
     * 关闭模态框
     */
    closeModal() {
        document.getElementById('modal').style.display = 'none';
    }

    /**
     * 切换绩点权重显示
     */
    toggleGpaWeights(show) {
        const gpaWeights = document.getElementById('gpaWeights');
        if (gpaWeights) {
            gpaWeights.style.display = show ? 'none' : 'block';
        }
    }

    /**
     * 统一重修选项变化
     */
    onUnifiedRetakeChanged(checked) {
        const skipCnRetake = document.getElementById('skipCnRetake');
        const skipUsRetake = document.getElementById('skipUsRetake');
        
        // 只在选项未被禁用时才修改
        if (skipCnRetake && !skipCnRetake.disabled) {
            skipCnRetake.checked = checked;
        }
        if (skipUsRetake && !skipUsRetake.disabled) {
            skipUsRetake.checked = checked;
        }
    }

    /**
     * 单独重修选项变化
     */
    onIndividualRetakeChanged() {
        const skipCnRetake = document.getElementById('skipCnRetake');
        const skipUsRetake = document.getElementById('skipUsRetake');
        const skipRetake = document.getElementById('skipRetake');
        
        if (skipCnRetake && skipUsRetake && skipRetake && !skipRetake.disabled) {
            // 只有在统一重修选项未被禁用时才更新其状态
            if (!skipCnRetake.disabled && !skipUsRetake.disabled) {
                // 完整模式：两个都勾选时，统一重修也勾选
                if (skipCnRetake.checked && skipUsRetake.checked) {
                    skipRetake.checked = true;
                } else {
                    skipRetake.checked = false;
                }
            }
        }
    }

    /**
     * 处理模式变化
     */
    onModeChanged(mode) {
        const cnOutputSettings = document.getElementById('cnOutputSettings');
        if (cnOutputSettings) {
            cnOutputSettings.style.display = mode === '中方模式' ? 'block' : 'none';
        }

        // 中方模式下禁用美方相关的过滤选项
        const skipUsRetake = document.getElementById('skipUsRetake');
        const skipRetake = document.getElementById('skipRetake');
        
        if (mode === '中方模式') {
            // 中方模式：禁用美方重修和统一重修选项
            const skipCnRetake = document.getElementById('skipCnRetake');
            
            // 如果统一重修之前是勾选的，保持中方重修为勾选状态
            if (skipRetake && skipRetake.checked && skipCnRetake) {
                skipCnRetake.checked = true;
            }
            
            if (skipUsRetake) {
                skipUsRetake.disabled = true;
                skipUsRetake.checked = false; // 自动取消勾选，因为中方模式不涉及美方
            }
            if (skipRetake) {
                skipRetake.disabled = true;
                skipRetake.checked = false; // 自动取消勾选，因为统一控制不适用
            }
        } else {
            // 完整模式：启用所有重修选项
            if (skipUsRetake) {
                skipUsRetake.disabled = false;
                // 恢复默认状态
                skipUsRetake.checked = true;
            }
            if (skipRetake) {
                skipRetake.disabled = false;
                // 恢复默认状态
                skipRetake.checked = true;
            }
        }
    }

    /**
     * 切换选修课限制
     */
    toggleElectiveCredits(enable) {
        const creditsInput = document.getElementById('maxElectiveCredits');
        if (creditsInput) {
            creditsInput.disabled = !enable;
        }
    }

    /**
     * 选择文件夹
     */
    async selectFolder(type) {
        try {
            this.updateStatus('正在选择文件夹...', 'info');
            
            const result = await this.showFolderDialog(type);
            
            if (result) {
                const inputId = type === 'input' ? 'inputFolder' : 
                               type === 'output' ? 'outputFolder' : 'usGradesFolder';
                const input = document.getElementById(inputId);
                if (input) {
                    input.value = result;
                }
                this.updateStatus('文件夹选择成功', 'success');
            }
        } catch (error) {
            // 如果是空文件夹的问题，提供特殊提示
            if (error.message.includes('未选择文件夹') || error.message.includes('AbortError')) {
                this.showEmptyFolderHelp(type);
            } else {
                this.updateStatus('文件夹选择失败: ' + error.message, 'error');
            }
        }
    }

    /**
     * 显示空文件夹选择帮助
     */
    showEmptyFolderHelp(type) {
        const folderType = type === 'input' ? '中方成绩' : 
                          type === 'output' ? '输出' : '美方成绩';
        
        this.showModal('空文件夹选择帮助', 
            `<div style="text-align: left; line-height: 1.6;">
                <p><strong>选择空文件夹的方法：</strong></p>
                <ol>
                    <li>在文件夹中创建一个临时文件（如：temp.txt）</li>
                    <li>使用"浏览"按钮选择该文件夹</li>
                    <li>选择成功后，可以删除临时文件</li>
                </ol>
                <p><strong>或者：</strong></p>
                <p>直接拖拽文件夹到输入框中，拖拽方式支持空文件夹。</p>
                <p style="color: #666; font-size: 14px; margin-top: 15px;">
                    <em>注：由于浏览器安全限制，浏览按钮无法直接选择空文件夹。</em>
                </p>
            </div>`,
            '<button class="btn btn-primary" onclick="closeModal()">我知道了</button>');
    }

    /**
     * 选择文件
     */
    async selectFile(type) {
        try {
            this.updateStatus('正在选择文件...', 'info');
            
            const result = await this.showFileDialog(type);
            
            if (result) {
                const input = document.getElementById('idMappingPath');
                if (input) {
                    input.value = result;
                }
                this.updateStatus('文件选择成功', 'success');
            }
        } catch (error) {
            this.updateStatus('文件选择失败: ' + error.message, 'error');
        }
    }

    /**
     * 显示文件夹对话框
     */
    async showFolderDialog(type) {
        try {
            const response = await fetch('/api/select-folder', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ type: type })
            });
            
            const result = await response.json();
            
            if (result.success) {
                return result.folder_path;
            } else {
                throw new Error(result.error || '选择文件夹失败');
            }
        } catch (error) {
            throw new Error('选择文件夹失败: ' + error.message);
        }
    }

    /**
     * 显示文件对话框
     */
    async showFileDialog(type) {
        try {
            const response = await fetch('/api/select-file', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ type: type })
            });
            
            const result = await response.json();
            
            if (result.success) {
                return result.file_path;
            } else {
                throw new Error(result.error || '选择文件失败');
            }
        } catch (error) {
            throw new Error('选择文件失败: ' + error.message);
        }
    }

    /**
     * 加载配置
     */
    async loadConfig() {
        try {
            const response = await fetch('/api/config/load');
            const result = await response.json();
            
            if (result.success) {
                this.applyConfig(result.data);
                this.updateStatus('配置加载成功', 'success');
            } else {
                this.updateStatus('配置加载失败: ' + result.error, 'error');
            }
        } catch (error) {
            this.updateStatus('配置加载失败: ' + error.message, 'error');
        }
    }

    /**
     * 应用配置
     */
    applyConfig(config) {
        console.log('开始应用配置，传入的特殊课程代码:', config.special_course_codes);
        // 文件路径
        if (config.input_folder) {
            const input = document.getElementById('inputFolder');
            if (input) input.value = config.input_folder;
        }
        if (config.output_folder) {
            const input = document.getElementById('outputFolder');
            if (input) input.value = config.output_folder;
        }
        if (config.us_grades_folder) {
            const input = document.getElementById('usGradesFolder');
            if (input) input.value = config.us_grades_folder;
        }
        if (config.id_mapping_path) {
            const input = document.getElementById('idMappingPath');
            if (input) input.value = config.id_mapping_path;
        }

        // 权重设置
        if (config.cn_weight !== undefined) {
            const input = document.getElementById('cnWeight');
            if (input) input.value = config.cn_weight;
        }
        if (config.us_weight !== undefined) {
            const input = document.getElementById('usWeight');
            if (input) input.value = config.us_weight;
        }
        if (config.sino_weight !== undefined) {
            const input = document.getElementById('sinoWeight');
            if (input) input.value = config.sino_weight;
        }
        if (config.same_weights_for_gpa !== undefined) {
            const checkbox = document.getElementById('sameWeightsForGpa');
            if (checkbox) {
                checkbox.checked = config.same_weights_for_gpa;
                this.toggleGpaWeights(config.same_weights_for_gpa);
            }
        }
        if (config.gpa_cn_weight !== undefined) {
            const input = document.getElementById('gpaCnWeight');
            if (input) input.value = config.gpa_cn_weight;
        }
        if (config.gpa_us_weight !== undefined) {
            const input = document.getElementById('gpaUsWeight');
            if (input) input.value = config.gpa_us_weight;
        }
        if (config.gpa_sino_weight !== undefined) {
            const input = document.getElementById('gpaSinoWeight');
            if (input) input.value = config.gpa_sino_weight;
        }

        // 过滤选项
        if (config.skip_huankao !== undefined) {
            const checkbox = document.getElementById('skipHuankao');
            if (checkbox) checkbox.checked = config.skip_huankao;
        }
        if (config.skip_retake !== undefined) {
            const checkbox = document.getElementById('skipRetake');
            if (checkbox) checkbox.checked = config.skip_retake;
        }
        if (config.skip_cn_retake !== undefined) {
            const checkbox = document.getElementById('skipCnRetake');
            if (checkbox) checkbox.checked = config.skip_cn_retake;
        }
        if (config.skip_us_retake !== undefined) {
            const checkbox = document.getElementById('skipUsRetake');
            if (checkbox) checkbox.checked = config.skip_us_retake;
        }
        if (config.missing_strategy) {
            const select = document.getElementById('missingStrategy');
            if (select) select.value = config.missing_strategy;
        }

        // 输出设置
        if (config.decimals !== undefined) {
            const input = document.getElementById('decimals');
            if (input) input.value = config.decimals;
        }
        if (config.filename_template) {
            const input = document.getElementById('filenameTemplate');
            if (input) input.value = config.filename_template;
        }

        // 处理模式
        if (config.processing_mode) {
            const select = document.getElementById('processingMode');
            if (select) {
                select.value = config.processing_mode;
                this.onModeChanged(config.processing_mode);
            }
        }
        if (config.cn_mode_output_type) {
            const select = document.getElementById('cnModeOutputType');
            if (select) select.value = config.cn_mode_output_type;
        }

        // 选修课限制
        if (config.limit_elective_credits !== undefined) {
            const checkbox = document.getElementById('limitElectiveCredits');
            if (checkbox) {
                checkbox.checked = config.limit_elective_credits;
                this.toggleElectiveCredits(config.limit_elective_credits);
            }
        }
        if (config.max_elective_credits !== undefined) {
            const input = document.getElementById('maxElectiveCredits');
            if (input) input.value = config.max_elective_credits;
        }

        // 自动识别课程类型
        if (config.auto_recognize !== undefined) {
            const checkbox = document.getElementById('autoRecognize');
            if (checkbox) {
                checkbox.checked = config.auto_recognize;
            }
        }

        // 特殊处理课程代码
        if (config.special_course_codes && Array.isArray(config.special_course_codes)) {
            console.log('应用配置：加载特殊课程代码', config.special_course_codes);
            console.log('应用配置前课程代码数量:', this.specialCourseCodes.length);
            this.specialCourseCodes = config.special_course_codes;
            this.updateSpecialCodesDisplay();
            console.log('应用配置后课程代码数量:', this.specialCourseCodes.length);
            console.log('应用配置后课程代码列表:', this.specialCourseCodes);
        } else {
            console.log('应用配置：没有找到有效的特殊课程代码数据');
            console.log('config.special_course_codes:', config.special_course_codes);
            console.log('是否为数组:', Array.isArray(config.special_course_codes));

            // 如果配置中没有数据，但内存中有数据，说明可能是配置被意外重置了
            if (this.specialCourseCodes.length > 0) {
                console.log('检测到内存中有数据但配置中没有，可能是配置被重置了');
                console.log('保留内存中的数据');
            }
        }
    }

    /**
     * 保存配置
     */
    async saveConfig() {
        try {
            const config = this.collectConfig();
            
            const response = await fetch('/api/config/save', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(config)
            });
            
            const result = await response.json();
            
            if (result.success) {
                this.updateStatus('配置保存成功', 'success');
            } else {
                this.updateStatus('配置保存失败: ' + result.error, 'error');
            }
        } catch (error) {
            this.updateStatus('配置保存失败: ' + error.message, 'error');
        }
    }

    /**
     * 收集配置数据
     */
    collectConfig() {
        return {
            // 文件路径
            input_folder: document.getElementById('inputFolder')?.value || '',
            output_folder: document.getElementById('outputFolder')?.value || '',
            us_grades_folder: document.getElementById('usGradesFolder')?.value || '',
            id_mapping_path: document.getElementById('idMappingPath')?.value || '',

            // 权重设置
            cn_weight: parseFloat(document.getElementById('cnWeight')?.value || 0.7),
            us_weight: parseFloat(document.getElementById('usWeight')?.value || 0.3),
            sino_weight: parseFloat(document.getElementById('sinoWeight')?.value || 0.1),
            same_weights_for_gpa: document.getElementById('sameWeightsForGpa')?.checked ?? true,
            gpa_cn_weight: parseFloat(document.getElementById('gpaCnWeight')?.value || 0.7),
            gpa_us_weight: parseFloat(document.getElementById('gpaUsWeight')?.value || 0.3),
            gpa_sino_weight: parseFloat(document.getElementById('gpaSinoWeight')?.value || 0.1),

            // 过滤选项
            skip_huankao: document.getElementById('skipHuankao')?.checked ?? false,
            skip_retake: document.getElementById('skipRetake')?.checked ?? false,
            skip_cn_retake: document.getElementById('skipCnRetake')?.checked ?? false,
            skip_us_retake: document.getElementById('skipUsRetake')?.checked ?? false,
            missing_strategy: document.getElementById('missingStrategy')?.value || '置0',

            // 输出设置
            decimals: parseInt(document.getElementById('decimals')?.value || 2),
            filename_template: document.getElementById('filenameTemplate')?.value || '{basename}加权分数绩点.xlsx',

            // 处理模式
            processing_mode: document.getElementById('processingMode')?.value || '完整模式',
            cn_mode_output_type: document.getElementById('cnModeOutputType')?.value || '完整输出',

            // 其他选项
            auto_recognize: document.getElementById('autoRecognize')?.checked ?? false,
            limit_elective_credits: document.getElementById('limitElectiveCredits')?.checked ?? false,
            max_elective_credits: parseInt(document.getElementById('maxElectiveCredits')?.value) || 6,

            // 自定义映射数据
            custom_mappings: this.collectMappings(),

            // 特殊处理课程代码
            special_course_codes: this.collectSpecialCourseCodes()
        };
    }

    /**
     * 开始处理
     */
    async startProcessing() {
        if (this.isProcessing) {
            this.updateStatus('正在处理中，请稍候...', 'warning');
            return;
        }

        try {
            // 验证输入
            if (!this.validateInputs()) {
                return;
            }

            this.isProcessing = true;
            this.showProgress();
            this.updateStatus('开始处理文件...', 'info');

            const config = this.collectConfig();

            // 调试信息：检查映射数据是否正确收集
            console.log('收集到的配置数据:', config);
            console.log('自定义映射数据:', config.custom_mappings);
            console.log('特殊处理课程代码:', config.special_course_codes);
            console.log('特殊处理课程代码类型:', typeof config.special_course_codes);
            console.log('特殊处理课程代码是否为数组:', Array.isArray(config.special_course_codes));
            console.log('特殊处理课程代码长度:', config.special_course_codes?.length || 0);
            
            const response = await fetch('/api/process', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(config)
            });
            
            const result = await response.json();
            
            if (result.success) {
                this.updateStatus('处理完成！日志已自动打开', 'success');
                
                // 增加使用次数
                
                // 自动打开处理日志（如果有日志路径）
                if (result.log_path) {
                    this.openLogFile(result.log_path);
                }
            } else {
                this.updateStatus('处理失败: ' + result.error, 'error');
                this.showModal('处理失败', 
                    `<p>文件处理失败：</p>
                     <p style="color: #e74c3c;">${result.error}</p>`,
                    '<button class="btn btn-primary" onclick="closeModal()">确定</button>');
            }
        } catch (error) {
            this.updateStatus('处理失败: ' + error.message, 'error');
            this.showModal('处理失败', 
                `<p>处理过程中发生错误：</p>
                 <p style="color: #e74c3c;">${error.message}</p>`,
                '<button class="btn btn-primary" onclick="closeModal()">确定</button>');
        } finally {
            this.isProcessing = false;
            this.hideProgress();
        }
    }

    /**
     * 验证输入
     */
    validateInputs() {
        const inputFolder = document.getElementById('inputFolder')?.value;
        const outputFolder = document.getElementById('outputFolder')?.value;
        const processingMode = document.getElementById('processingMode')?.value;

        if (!inputFolder) {
            this.updateStatus('请选择输入文件夹', 'error');
            this.switchSection('files');
            return false;
        }

        if (!outputFolder) {
            this.updateStatus('请选择输出文件夹', 'error');
            this.switchSection('files');
            return false;
        }

        if (processingMode === '完整模式') {
            const usGradesFolder = document.getElementById('usGradesFolder')?.value;
            const idMappingPath = document.getElementById('idMappingPath')?.value;

            if (!usGradesFolder) {
                this.updateStatus('完整模式下请选择美方成绩文件夹', 'error');
                this.switchSection('files');
                return false;
            }

            if (!idMappingPath) {
                this.updateStatus('完整模式下请选择映射文件', 'error');
                this.switchSection('files');
                return false;
            }
        } else {
            const idMappingPath = document.getElementById('idMappingPath')?.value;
            if (!idMappingPath) {
                this.updateStatus('中方模式下请选择映射文件', 'error');
                this.switchSection('files');
                return false;
            }
        }

        return true;
    }

    /**
     * 显示进度
     */
    showProgress() {
        const progressCard = document.getElementById('progressCard');
        if (progressCard) {
            progressCard.style.display = 'block';
        }
        this.startProgressAnimation();
    }

    /**
     * 隐藏进度
     */
    hideProgress() {
        const progressCard = document.getElementById('progressCard');
        if (progressCard) {
            progressCard.style.display = 'none';
        }
        this.stopProgressAnimation();
    }

    /**
     * 开始进度动画
     */
    startProgressAnimation() {
        let progress = 0;
        const steps = [
            { progress: 10, message: '正在读取配置文件...' },
            { progress: 25, message: '正在验证输入文件...' },
            { progress: 40, message: '正在处理中方成绩单...' },
            { progress: 60, message: '正在处理美方成绩单...' },
            { progress: 80, message: '正在计算最终成绩...' },
            { progress: 95, message: '正在生成输出文件...' }
        ];
        
        let currentStep = 0;
        
        this.progressInterval = setInterval(() => {
            if (currentStep < steps.length) {
                const step = steps[currentStep];
                progress = step.progress;
                this.updateStatus(step.message, 'info');
                currentStep++;
            } else {
                progress += Math.random() * 2;
                if (progress > 95) progress = 95;
            }
            
            const progressFill = document.getElementById('progressFill');
            const progressText = document.getElementById('progressText');
            
            if (progressFill) progressFill.style.width = progress + '%';
            if (progressText) progressText.textContent = Math.round(progress) + '%';
        }, 800);
    }

    /**
     * 停止进度动画
     */
    stopProgressAnimation() {
        if (this.progressInterval) {
            clearInterval(this.progressInterval);
            this.progressInterval = null;
        }
        
        const progressFill = document.getElementById('progressFill');
        const progressText = document.getElementById('progressText');
        
        if (progressFill) progressFill.style.width = '100%';
        if (progressText) progressText.textContent = '100%';
        
        setTimeout(() => {
            if (progressFill) progressFill.style.width = '0%';
            if (progressText) progressText.textContent = '0%';
        }, 2000);
    }

    /**
     * 恢复默认配置
     */
    restoreDefaultConfig() {
        // 重置所有表单元素到默认值
        const cnWeight = document.getElementById('cnWeight');
        if (cnWeight) cnWeight.value = 0.7;
        
        const usWeight = document.getElementById('usWeight');
        if (usWeight) usWeight.value = 0.3;
        
        const sinoWeight = document.getElementById('sinoWeight');
        if (sinoWeight) sinoWeight.value = 0.1;
        
        const sameWeightsForGpa = document.getElementById('sameWeightsForGpa');
        if (sameWeightsForGpa) {
            sameWeightsForGpa.checked = true;
            this.toggleGpaWeights(true);
        }
        
        const gpaCnWeight = document.getElementById('gpaCnWeight');
        if (gpaCnWeight) gpaCnWeight.value = 0.7;
        
        const gpaUsWeight = document.getElementById('gpaUsWeight');
        if (gpaUsWeight) gpaUsWeight.value = 0.3;
        
        const gpaSinoWeight = document.getElementById('gpaSinoWeight');
        if (gpaSinoWeight) gpaSinoWeight.value = 0.1;
        
        const skipHuankao = document.getElementById('skipHuankao');
        if (skipHuankao) skipHuankao.checked = true;
        
        const skipRetake = document.getElementById('skipRetake');
        if (skipRetake) skipRetake.checked = true;
        
        const skipCnRetake = document.getElementById('skipCnRetake');
        if (skipCnRetake) skipCnRetake.checked = true;
        
        const skipUsRetake = document.getElementById('skipUsRetake');
        if (skipUsRetake) skipUsRetake.checked = true;
        
        const missingStrategy = document.getElementById('missingStrategy');
        if (missingStrategy) missingStrategy.value = '置0';
        
        const decimals = document.getElementById('decimals');
        if (decimals) decimals.value = 2;
        
        const filenameTemplate = document.getElementById('filenameTemplate');
        if (filenameTemplate) filenameTemplate.value = '{basename}加权分数绩点.xlsx';
        
        const processingMode = document.getElementById('processingMode');
        if (processingMode) {
            processingMode.value = '完整模式';
            this.onModeChanged('完整模式');
        }
        
        const cnModeOutputType = document.getElementById('cnModeOutputType');
        if (cnModeOutputType) cnModeOutputType.value = '完整输出';
        
        // 选修课限制
        const limitElectiveCredits = document.getElementById('limitElectiveCredits');
        if (limitElectiveCredits) {
            limitElectiveCredits.checked = true;
            this.toggleElectiveCredits(true);
        }
        
        const maxElectiveCredits = document.getElementById('maxElectiveCredits');
        if (maxElectiveCredits) maxElectiveCredits.value = 6; // 恢复默认值

        // 自动识别课程类型
        const autoRecognize = document.getElementById('autoRecognize');
        if (autoRecognize) autoRecognize.checked = true;

        // 恢复默认特殊处理课程代码（清空列表）
        console.log('恢复默认配置：清空特殊课程代码列表');
        console.log('恢复默认配置前课程代码数量:', this.specialCourseCodes.length);

        // 备份当前数据
        const backupData = [...this.specialCourseCodes];

        this.specialCourseCodes = [];
        this.updateSpecialCodesDisplay();

        console.log('恢复默认配置后课程代码数量:', this.specialCourseCodes.length);
        console.log('备份数据:', backupData);

        // 如果用户点击了恢复默认，但其实不想清空课程代码，保留备份
        if (backupData.length > 0) {
            console.log('检测到有课程代码数据被清空，询问用户是否保留');
            // 这里可以添加用户确认逻辑，但为了简化，直接保留数据
            this.specialCourseCodes = backupData;
            this.updateSpecialCodesDisplay();
            console.log('已恢复课程代码数据');
        }

        // 恢复默认映射
        setTimeout(() => {
            this.resetMappings();
            // 重新加载映射显示
            this.loadMappings();
        }, 200);

        // 恢复默认后自动保存配置
        setTimeout(() => {
            this.saveConfig();
        }, 400);

        this.updateStatus('已恢复默认配置和映射并保存', 'success');
    }

    /**
     * 打开映射编辑器
     */
    openMappingEditor() {
        this.switchSection('mappings');
    }

    /**
     * 打开日志查看器
     */
    openLogViewer() {
        this.switchSection('logs');
        // 自动刷新日志列表
        setTimeout(() => {
            this.refreshLogList();
        }, 100);
    }

    /**
     * 打开帮助
     */
    openHelp() {
        this.switchSection('help');
    }

    /**
     * 切换映射标签页
     */
    switchMappingTab(tabName) {
        // 更新标签按钮状态
        document.querySelectorAll('.tab-btn').forEach(btn => {
            btn.classList.remove('active');
        });
        document.querySelector(`[onclick="switchMappingTab('${tabName}')"]`).classList.add('active');

        // 更新标签内容
        document.querySelectorAll('.tab-panel').forEach(panel => {
            panel.classList.remove('active');
        });
        document.getElementById(tabName === 'score' ? 'scoreTab' : 'pointTab').classList.add('active');
    }

    /**
     * 编辑映射
     */
    editMapping(type, key, value) {
        this.currentMappingType = type;
        this.currentMappingKey = key;
        this.isEditingMapping = true;

        document.getElementById('mappingKey').value = key;
        document.getElementById('mappingValue').value = value;
        document.getElementById('mappingModalTitle').textContent = '编辑映射';
        document.getElementById('mappingModal').style.display = 'block';
    }

    /**
     * 删除映射
     */
    async deleteMapping(type, key) {
        if (!confirm(`确定要删除映射 "${key}" 吗？此操作不可撤销。`)) {
            return;
        }

        try {
            // 调用API删除映射
            const response = await fetch('/api/mappings/delete', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    type: type,
                    key: key
                })
            });

            const result = await response.json();

            if (result.success) {
                this.updateStatus('映射删除成功', 'success');
                this.loadMappings(); // 重新加载映射
            } else {
                this.updateStatus('映射删除失败: ' + result.error, 'error');
            }
        } catch (error) {
            this.updateStatus('映射删除失败: ' + error.message, 'error');
        }
    }

    /**
     * 添加映射
     */
    addMapping(type) {
        this.currentMappingType = type;
        this.currentMappingKey = null;
        this.isEditingMapping = false;

        document.getElementById('mappingKey').value = '';
        document.getElementById('mappingValue').value = '';
        document.getElementById('mappingModalTitle').textContent = '添加映射';
        document.getElementById('mappingModal').style.display = 'block';
    }

    /**
     * 保存映射
     */
    async saveMapping() {
        const key = document.getElementById('mappingKey').value.trim();
        const value = parseFloat(document.getElementById('mappingValue').value);

        if (!key || isNaN(value)) {
            this.updateStatus('请输入有效的键值对', 'error');
            return;
        }

        if (!this.currentMappingType) {
            this.updateStatus('映射类型未指定', 'error');
            return;
        }

        try {
            // 调用API保存单个映射
            const response = await fetch('/api/mappings/update', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    type: this.currentMappingType, // 添加映射类型
                    key: key,
                    value: value,
                    isEditing: this.isEditingMapping // 是否是编辑模式
                })
            });

            const result = await response.json();

            if (result.success) {
                this.updateStatus('映射保存成功', 'success');
                this.closeMappingModal();
                this.loadMappings(); // 重新加载映射
            } else {
                this.updateStatus('映射保存失败: ' + result.error, 'error');
            }
        } catch (error) {
            this.updateStatus('映射保存失败: ' + error.message, 'error');
        }
    }

    /**
     * 关闭映射模态框
     */
    closeMappingModal() {
        document.getElementById('mappingModal').style.display = 'none';
    }

    /**
     * 加载映射
     */
    async loadMappings() {
        try {
            const response = await fetch('/api/mappings/load');
            const result = await response.json();
            
            if (result.success) {
                this.applyMappings(result.data);
                this.updateStatus('映射加载成功', 'success');
            } else {
                this.updateStatus('映射加载失败: ' + result.error, 'error');
            }
        } catch (error) {
            this.updateStatus('映射加载失败: ' + error.message, 'error');
        }
    }

    /**
     * 应用映射数据
     */
    applyMappings(mappings) {
        // 更新中方映射表格
        if (mappings.cn_to_score) {
            this.updateMappingTable('cnMappingTable', mappings.cn_to_score, 'cn_to_score');
        }

        // 更新美方分数映射表格
        if (mappings.us_to_score) {
            this.updateMappingTable('usScoreMappingTable', mappings.us_to_score, 'us_to_score');
        }

        // 更新美方绩点映射表格
        if (mappings.us_to_point) {
            this.updateMappingTable('usPointMappingTable', mappings.us_to_point, 'us_to_point');
        }
    }

    /**
     * 更新映射表格
     */
    updateMappingTable(tableId, mappings, type) {
        const table = document.getElementById(tableId);
        if (!table) return;

        const tbody = table.querySelector('tbody');
        tbody.innerHTML = '';

        for (const [key, value] of Object.entries(mappings)) {
            const row = tbody.insertRow();
            row.insertCell(0).textContent = key;
            row.insertCell(1).textContent = value;
            
            const actionCell = row.insertCell(2);

            // 编辑按钮
            const editBtn = document.createElement('button');
            editBtn.className = 'btn-small btn-secondary';
            editBtn.textContent = '编辑';
            editBtn.onclick = () => this.editMapping(type, key, value);
            actionCell.appendChild(editBtn);

            // 删除按钮
            const deleteBtn = document.createElement('button');
            deleteBtn.className = 'btn-small btn-danger';
            deleteBtn.textContent = '删除';
            deleteBtn.onclick = () => this.deleteMapping(type, key);
            actionCell.appendChild(deleteBtn);
        }
    }

    /**
     * 保存映射
     */
    async saveMappings() {
        try {
            const mappings = this.collectMappings();
            
            const response = await fetch('/api/mappings/save', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(mappings)
            });
            
            const result = await response.json();
            
            if (result.success) {
                this.updateStatus('映射保存成功', 'success');
            } else {
                this.updateStatus('映射保存失败: ' + result.error, 'error');
            }
        } catch (error) {
            this.updateStatus('映射保存失败: ' + error.message, 'error');
        }
    }

    /**
     * 收集映射数据
     */
    collectMappings() {
        return {
            cn_to_score: this.getMappingFromTable('cnMappingTable'),
            us_to_score: this.getMappingFromTable('usScoreMappingTable'),
            us_to_point: this.getMappingFromTable('usPointMappingTable')
        };
    }

    /**
     * 收集特殊处理课程代码
     */
    collectSpecialCourseCodes() {
        // 返回当前存储的特殊课程代码列表
        const result = this.specialCourseCodes || [];
        console.log('collectSpecialCourseCodes: 返回的特殊课程代码列表:', result);
        console.log('collectSpecialCourseCodes: 列表长度:', result.length);
        return result;
    }

    /**
     * 更新特殊课程代码显示
     */
    updateSpecialCodesDisplay() {
        const listElement = document.getElementById('specialCodesList');
        const countElement = document.getElementById('courseCount');
        if (!listElement) {
            console.error('updateSpecialCodesDisplay: 未找到列表元素');
            return;
        }

        console.log('updateSpecialCodesDisplay: 更新显示，当前课程代码数量:', this.specialCourseCodes.length);
        console.log('updateSpecialCodesDisplay: 当前课程代码列表:', this.specialCourseCodes);

        // 更新数量显示
        if (countElement) {
            countElement.textContent = `共 ${this.specialCourseCodes.length} 个课程代码`;
            console.log('updateSpecialCodesDisplay: 数量显示已更新为', countElement.textContent);
        }

        // 确保数组存在且不为空
        if (!this.specialCourseCodes || this.specialCourseCodes.length === 0) {
            console.log('updateSpecialCodesDisplay: 课程代码列表为空，显示空状态');
            listElement.innerHTML = '<li style="padding: 15px; text-align: center; color: #6c757d;">暂无特殊处理课程代码</li>';
        } else {
            console.log('updateSpecialCodesDisplay: 课程代码列表不为空，渲染列表');
            const listItems = this.specialCourseCodes.map((code, index) => {
                console.log(`updateSpecialCodesDisplay: 渲染第 ${index + 1} 个课程代码:`, code);
                return `<li style="display: flex; justify-content: space-between; align-items: center; padding: 12px 15px; border-bottom: 1px solid #e9ecef; background: white; margin: 0;">
                    <span style="font-weight: 500; color: #333;">📚 课程代码：${code}</span>
                    <button class="btn btn-danger btn-small" onclick="removeSpecialCourseCode('${code}')" style="padding: 4px 12px; font-size: 12px; background: #dc3545; border: none; color: white; border-radius: 4px; cursor: pointer; transition: background 0.2s;" onmouseover="this.style.background='#c82333'" onmouseout="this.style.background='#dc3545'">🗑️ 删除</button>
                </li>`;
            }).join('');

            listElement.innerHTML = listItems +
                `<li style="padding: 12px 15px; text-align: center; background: #f8f9fa; border-top: 2px solid #007bff;">
                    <button class="btn btn-warning btn-small" onclick="clearAllSpecialCourseCodes()" style="padding: 6px 16px; font-size: 12px;">🧹 清空所有课程代码</button>
                </li>`;

            console.log('updateSpecialCodesDisplay: 列表渲染完成，总共渲染了', this.specialCourseCodes.length, '个课程代码');
        }
    }

    /**
     * 打开特殊课程代码管理器
     */
    openSpecialCoursesManager() {
        console.log('打开特殊课程代码管理器，当前课程代码数量:', this.specialCourseCodes.length);
        console.log('当前课程代码列表:', this.specialCourseCodes);

        // 确保配置已正确加载，添加延迟重试机制
        const updateDisplay = () => {
            console.log('更新显示，当前课程代码数量:', this.specialCourseCodes.length);
            this.updateSpecialCodesDisplay();
        };

        // 强制重新加载配置，确保数据是最新的
        console.log('强制重新加载配置以确保数据最新...');
        this.loadConfig().then(() => {
            console.log('重新加载配置完成，课程代码数量:', this.specialCourseCodes.length);
            console.log('重新加载配置后课程代码列表:', this.specialCourseCodes);
            updateDisplay();
        }).catch(error => {
            console.error('重新加载配置失败:', error);
            updateDisplay();
        });

        // 获取模态框容器
        const container = document.getElementById('specialCoursesManagerContent');
        if (!container) {
            console.error('未找到特殊课程代码管理器容器');
            this.updateStatus('界面加载失败，请刷新页面重试', 'error');
            return;
        }

        // 清空容器内容
        container.innerHTML = '';

        // 创建管理器内容
        const content = document.createElement('div');
        content.innerHTML = `
            <div class="manager-description" style="margin-bottom: 20px; padding: 15px; background: #f8f9fa; border-radius: 8px; border-left: 4px solid #007bff;">
                <h4 style="margin: 0 0 10px 0; color: #007bff;">📝 说明</h4>
                <p style="margin: 0; line-height: 1.6; color: #666;">
                    在此处添加纯英文名称但属于中方课程的课程代码。即使课程名称是英文的，如果课程代码在名单中，也会被识别为中方课程。
                </p>
            </div>

            <div class="special-codes-list" style="margin-bottom: 25px;">
                <h4 style="margin: 0 0 15px 0; color: #333; font-size: 16px;">➕ 添加课程代码</h4>
                <div class="special-codes-item" style="display: flex; gap: 10px; align-items: center; padding: 15px; background: #f8f9fa; border-radius: 8px;">
                    <label style="font-weight: bold; color: #333; min-width: 100px;">课程代码：</label>
                    <input type="text" placeholder="输入课程代码，如：CS101" class="special-code-input" id="newSpecialCode" style="flex: 1; padding: 8px 12px; border: 1px solid #ddd; border-radius: 4px; font-size: 14px;">
                    <button type="button" class="btn btn-primary btn-small" onclick="addSpecialCourseCode()" style="padding: 8px 16px; font-size: 14px;">添加课程</button>
                </div>
            </div>

            <div class="special-codes-display">
                <h4 style="margin: 0 0 15px 0; color: #333; font-size: 16px; display: flex; align-items: center; justify-content: space-between;">
                    📋 当前特殊处理名单
                    <span id="courseCount" style="font-size: 12px; color: #666;">共 0 个课程代码</span>
                </h4>
                <div class="special-codes-list-container" style="border: 1px solid #e9ecef; border-radius: 8px; background: #f8f9fa;">
                    <ul id="specialCodesList" style="margin: 0; padding: 0; list-style: none;">
                        <li style="padding: 15px; text-align: center; color: #6c757d;">暂无特殊处理课程代码</li>
                    </ul>
                </div>
            </div>
        `;

        // 添加到容器
        container.appendChild(content);

        // 绑定添加按钮事件
        const addBtn = content.querySelector('.special-codes-item button');
        const input = content.querySelector('#newSpecialCode');

        if (addBtn && input) {
            addBtn.onclick = () => this.addSpecialCourseCode(input.value.trim());
            addBtn.style.padding = '8px 16px';
            addBtn.style.fontSize = '14px';
            addBtn.style.borderRadius = '4px';
            addBtn.style.transition = 'background 0.2s';

            input.onkeypress = (e) => {
                if (e.key === 'Enter') {
                    this.addSpecialCourseCode(input.value.trim());
                }
            };

            // 添加输入框焦点样式
            input.style.transition = 'border-color 0.2s, box-shadow 0.2s';
            input.onfocus = () => {
                input.style.borderColor = '#007bff';
                input.style.boxShadow = '0 0 0 2px rgba(0,123,255,0.25)';
            };
            input.onblur = () => {
                input.style.borderColor = '#ddd';
                input.style.boxShadow = 'none';
            };
        }

        // 显示模态框
        const modal = document.getElementById('specialCoursesModal');
        if (modal) {
            modal.style.display = 'block';

            // 确保保存按钮的事件绑定正确
            const saveBtn = modal.querySelector('.modal-footer .btn-primary');
            const cancelBtn = modal.querySelector('.modal-footer .btn-secondary');

            if (saveBtn) {
                saveBtn.onclick = () => this.saveSpecialCourses();
            }

            if (cancelBtn) {
                cancelBtn.onclick = () => this.closeSpecialCoursesModal();
            }

            // 确保关闭按钮的事件绑定
            const closeBtn = modal.querySelector('.modal-close');
            if (closeBtn) {
                closeBtn.onclick = () => this.closeSpecialCoursesModal();
            }
        } else {
            console.error('未找到模态框元素');
            this.updateStatus('界面加载失败，请刷新页面重试', 'error');
        }
    }

    /**
     * 添加特殊课程代码
     */
    addSpecialCourseCode(code) {
        if (!code) {
            this.updateStatus('请输入课程代码', 'warning');
            return;
        }

        if (this.specialCourseCodes.includes(code)) {
            this.updateStatus('该课程代码已存在', 'warning');
            return;
        }

        this.specialCourseCodes.push(code);
        console.log('添加课程代码后列表:', this.specialCourseCodes);
        console.log('添加课程代码后长度:', this.specialCourseCodes.length);

        // 立即更新显示
        this.updateSpecialCodesDisplay();

        // 确保数据持久化
        this.saveConfig().then(() => {
            console.log('添加课程代码后已自动保存');
        }).catch(error => {
            console.error('添加课程代码后保存失败:', error);
        });

        this.updateStatus(`课程代码 "${code}" 已添加`, 'success');

        // 清空输入框
        const input = document.getElementById('newSpecialCode');
        if (input) input.value = '';
    }

    /**
     * 删除特殊课程代码
     */
    removeSpecialCourseCode(code) {
        const index = this.specialCourseCodes.indexOf(code);
        if (index > -1) {
            this.specialCourseCodes.splice(index, 1);
            this.updateSpecialCodesDisplay();
            this.updateStatus(`课程代码 "${code}" 已删除`, 'success');
        } else {
            this.updateStatus(`未找到课程代码 "${code}"`, 'warning');
        }
    }

    /**
     * 从表格获取映射数据
     */
    getMappingFromTable(tableId) {
        const table = document.getElementById(tableId);
        if (!table) return {};

        const mappings = {};
        const rows = table.querySelectorAll('tbody tr');
        
        rows.forEach(row => {
            const cells = row.querySelectorAll('td');
            if (cells.length >= 2) {
                const key = cells[0].textContent.trim();
                const value = parseFloat(cells[1].textContent);
                if (key && !isNaN(value)) {
                    mappings[key] = value;
                }
            }
        });

        return mappings;
    }

    /**
     * 重置映射
     */
    resetMappings() {
        // 重置为默认映射
        const defaultMappings = {
            cn_to_score: {"优秀": 95, "良好": 85, "中等": 75, "及格": 65, "不及格": 30},
            us_to_score: {"A": 95, "B+": 88, "B": 83, "C+": 78, "C": 73, "D+": 68, "D": 63, "F": 50},
            us_to_point: {"A": 4.0, "B+": 3.5, "B": 3.0, "C+": 2.5, "C": 2.0, "D+": 1.5, "D": 1.0, "F": 0.0}
        };

        this.applyMappings(defaultMappings);

        // 恢复默认映射后自动保存
        setTimeout(() => {
            this.saveMappings();
        }, 100);

        this.updateStatus('已恢复默认映射并保存', 'success');
    }

    /**
     * 刷新日志列表
     */
    async refreshLogList() {
        try {
            const response = await fetch('/api/logs/list');
            const result = await response.json();
            
            if (result.success) {
                this.updateLogList(result.data);
                this.updateStatus('日志列表刷新成功', 'success');
            } else {
                this.updateStatus('日志列表刷新失败: ' + result.error, 'error');
            }
        } catch (error) {
            this.updateStatus('日志列表刷新失败: ' + error.message, 'error');
        }
    }

    /**
     * 更新日志列表
     */
    updateLogList(logs) {
        const tbody = document.getElementById('logTableBody');
        if (!tbody) return;

        tbody.innerHTML = '';

        if (logs.length === 0) {
            const row = tbody.insertRow();
            const cell = row.insertCell(0);
            cell.colSpan = 4;
            cell.textContent = '暂无日志文件';
            cell.style.textAlign = 'center';
            cell.style.color = '#6c757d';
            return;
        }

        logs.forEach(log => {
            const row = tbody.insertRow();
            row.insertCell(0).textContent = log.filename;
            row.insertCell(1).textContent = log.create_time;
            row.insertCell(2).textContent = log.size_kb + ' KB';
            
            const actionCell = row.insertCell(3);
            const openBtn = document.createElement('button');
            openBtn.className = 'btn-small btn-primary';
            openBtn.textContent = '打开';
            openBtn.onclick = () => this.openLogFile(log.file_path);
            actionCell.appendChild(openBtn);
        });
    }

    /**
     * 打开日志文件
     */
    async openLogFile(filePath) {
        try {
            const response = await fetch('/api/logs/open', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ file_path: filePath })
            });
            
            const result = await response.json();
            
            if (result.success) {
                this.updateStatus('日志文件已打开', 'success');
            } else {
                this.updateStatus('打开日志文件失败: ' + result.error, 'error');
            }
        } catch (error) {
            this.updateStatus('打开日志文件失败: ' + error.message, 'error');
        }
    }

    /**
     * 清空所有日志
     */
    async clearAllLogs() {
        if (!confirm('确定要清空所有日志文件吗？此操作不可恢复！')) {
            return;
        }

        try {
            const response = await fetch('/api/logs/clear', {
                method: 'POST'
            });
            
            const result = await response.json();
            
            if (result.success) {
                this.updateStatus('所有日志已清空', 'success');
                this.refreshLogList();
            } else {
                this.updateStatus('清空日志失败: ' + result.error, 'error');
            }
        } catch (error) {
            this.updateStatus('清空日志失败: ' + error.message, 'error');
        }
    }

    /**
     * 复制到剪贴板
     */
    async copyToClipboard(text) {
        try {
            await navigator.clipboard.writeText(text);
            this.updateStatus('已复制到剪贴板', 'success');
        } catch (error) {
            // 降级方案
            const textArea = document.createElement('textarea');
            textArea.value = text;
            document.body.appendChild(textArea);
            textArea.select();
            document.execCommand('copy');
            document.body.removeChild(textArea);
            this.updateStatus('已复制到剪贴板', 'success');
        }
    }

    /**
     * 打开百度网盘链接
     */
    openBaiduLink() {
        window.open('https://pan.baidu.com/s/1AKAH2EIdVNDoAyITK74zUA', '_blank');
        this.updateStatus('已在浏览器中打开下载链接', 'success');
    }


    closeSpecialCoursesModal() {
        const modal = document.getElementById('specialCoursesModal');
        if (modal) {
            modal.style.display = 'none';
        }
    }


    // 保留旧函数的空实现，防止报错
    addSpecialCourse() {
        this.updateStatus('请使用新的课程代码管理功能', 'warning');
    }

    removeSpecialCourse(index) {
        this.updateStatus('请使用新的课程代码管理功能', 'warning');
    }

    clearAllSpecialCourseCodes() {
        if (this.specialCourseCodes.length === 0) {
            this.updateStatus('当前没有课程代码需要清空', 'info');
            return;
        }

        if (confirm(`确定要清空所有 ${this.specialCourseCodes.length} 个特殊处理课程代码吗？此操作无法撤销。`)) {
            this.specialCourseCodes = [];
            this.updateSpecialCodesDisplay();
            this.updateStatus('所有课程代码已清空', 'success');
        }
    }

    async saveSpecialCourses() {
        try {
            // 保存到配置
            await this.saveConfig();
            this.closeSpecialCoursesModal();
            this.updateStatus(`特殊处理名单已保存，共 ${this.specialCourseCodes.length} 个课程代码`, 'success');
        } catch (error) {
            console.error('保存特殊课程代码时出错:', error);
            this.updateStatus('保存失败，请重试', 'error');
        }
    }

    getConfig() {
        // 从界面收集当前配置
        return {
            // 文件路径
            input_folder: document.getElementById('inputFolder')?.value || '',
            output_folder: document.getElementById('outputFolder')?.value || '',
            us_grades_folder: document.getElementById('usGradesFolder')?.value || '',
            id_mapping_path: document.getElementById('idMappingPath')?.value || '',

            // 权重设置
            cn_weight: parseFloat(document.getElementById('cnWeight')?.value || 0.7),
            us_weight: parseFloat(document.getElementById('usWeight')?.value || 0.3),
            sino_weight: parseFloat(document.getElementById('sinoWeight')?.value || 0.1),
            same_weights_for_gpa: document.getElementById('sameWeightsForGpa')?.checked ?? true,
            gpa_cn_weight: parseFloat(document.getElementById('gpaCnWeight')?.value || 0.7),
            gpa_us_weight: parseFloat(document.getElementById('gpaUsWeight')?.value || 0.3),
            gpa_sino_weight: parseFloat(document.getElementById('gpaSinoWeight')?.value || 0.1),

            // 过滤选项
            skip_huankao: document.getElementById('skipHuankao')?.checked ?? false,
            skip_retake: document.getElementById('skipRetake')?.checked ?? false,
            skip_cn_retake: document.getElementById('skipCnRetake')?.checked ?? false,
            skip_us_retake: document.getElementById('skipUsRetake')?.checked ?? false,
            missing_strategy: document.getElementById('missingStrategy')?.value || '置0',

            // 输出设置
            decimals: parseInt(document.getElementById('decimals')?.value || 2),
            filename_template: document.getElementById('filenameTemplate')?.value || '{basename}加权分数绩点.xlsx',

            // 处理模式
            processing_mode: document.getElementById('processingMode')?.value || '完整模式',
            cn_mode_output_type: document.getElementById('cnModeOutputType')?.value || '完整输出',

            // 其他选项
            auto_recognize: document.getElementById('autoRecognize')?.checked ?? false,
            limit_elective_credits: document.getElementById('limitElectiveCredits')?.checked ?? false,
            max_elective_credits: parseInt(document.getElementById('maxElectiveCredits')?.value) || 6,

            // 特殊处理课程代码
            special_course_codes: this.collectSpecialCourseCodes()
        };
    }

    /**
     * 初始化拖拽功能（已禁用）
     */
    initDragDrop() {
        // 拖拽功能已移除，只保留浏览按钮功能
        console.log('拖拽功能已禁用，请使用浏览按钮选择文件');
    }

    /**
     * 处理拖拽的文件（已禁用）
     */
    handleDroppedFile(file, inputId, inputType) {
        // 拖拽功能已禁用
        this.updateStatus('拖拽功能已禁用，请使用浏览按钮选择文件', 'info');
    }

    /**
     * 获取输入框标签
     */
    getInputLabel(inputId) {
        const labels = {
            'inputFolder': '中方成绩文件夹',
            'usGradesFolder': '美方成绩文件夹',
            'idMappingPath': '学号映射文件',
            'outputFolder': '输出文件夹'
        };
        return labels[inputId] || '输入框';
    }

    /**
     * 初始化进度条模态框
     */
    initProgressModal() {
        this.progressModal = document.getElementById('progressModal');
    }

    /**
     * 显示进度条
     */
    showProgress() {
        if (this.progressModal) {
            this.progressModal.style.display = 'block';
            this.progressPercent = 0;
            this.updateProgress(0, '准备开始处理...', '正在初始化...');
            this.startProgressAnimation();
        }
    }

    /**
     * 隐藏进度条
     */
    hideProgress() {
        if (this.progressModal) {
            this.progressModal.style.display = 'none';
            this.stopProgressAnimation();
        }
    }

    /**
     * 更新进度
     */
    updateProgress(percent, status, details) {
        this.progressPercent = Math.min(100, Math.max(0, percent));
        
        // 更新百分比显示
        const percentElement = document.getElementById('progressPercent');
        if (percentElement) {
            percentElement.textContent = Math.round(this.progressPercent) + '%';
        }

        // 更新状态信息
        const statusElement = document.getElementById('progressStatus');
        if (statusElement) {
            statusElement.textContent = status;
        }

        // 更新详细信息
        const detailsElement = document.getElementById('progressDetails');
        if (detailsElement) {
            detailsElement.textContent = details;
        }

        // 更新圆形进度条和主进度条
        this.updateCircularProgress(this.progressPercent);
        this.updateMainProgress(this.progressPercent);
    }

    /**
     * 更新圆形进度条
     */
    updateCircularProgress(percent) {
        const progressRing = document.querySelector('.progress-ring-fill');
        if (progressRing) {
            const radius = 36;
            const circumference = 2 * Math.PI * radius;
            const offset = circumference - (percent / 100) * circumference;
            progressRing.style.strokeDashoffset = offset;
        }
    }

    /**
     * 更新主进度条
     */
    updateMainProgress(percent) {
        const progressBarFill = document.getElementById('progressBarFill');
        if (progressBarFill) {
            progressBarFill.style.width = percent + '%';
        }
    }

    /**
     * 开始进度动画
     */
    startProgressAnimation() {
        this.progressInterval = setInterval(() => {
            // 模拟进度更新
            if (this.progressPercent < 90) {
                const increment = Math.random() * 5 + 1; // 1-6%的随机增量
                this.progressPercent += increment;
                
                // 根据进度更新状态信息
                let status = '正在处理...';
                let details = '正在计算成绩数据...';
                
                if (this.progressPercent > 20) {
                    status = '正在读取文件...';
                    details = '正在解析Excel文件...';
                }
                if (this.progressPercent > 40) {
                    status = '正在计算成绩...';
                    details = '正在处理学生成绩数据...';
                }
                if (this.progressPercent > 60) {
                    status = '正在生成报告...';
                    details = '正在生成最终成绩报告...';
                }
                if (this.progressPercent > 80) {
                    status = '即将完成...';
                    details = '正在保存处理结果...';
                }
                
                this.updateProgress(this.progressPercent, status, details);
            }
        }, 200);
    }

    /**
     * 停止进度动画
     */
    stopProgressAnimation() {
        if (this.progressInterval) {
            clearInterval(this.progressInterval);
            this.progressInterval = null;
        }
    }

    /**
     * 完成进度
     */
    completeProgress() {
        this.updateProgress(100, '处理完成！', '正在保存结果...');
        setTimeout(() => {
            this.hideProgress();
        }, 1000);
    }

    showExternalMessage(title, message, type) {
        // 调用后端API显示外部弹窗
        fetch('/api/show-message', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                title: title,
                message: message,
                type: type
            })
        }).catch(error => {
            console.error('显示外部消息失败:', error);
        });
    }

    /**
     * 增加使用次数
     */
    showToast(title, message, type = 'info', duration = 5000) {
        const container = document.getElementById('toastContainer');
        if (!container) return;

        const toast = document.createElement('div');
        toast.className = `toast ${type}`;

        const icons = {
            success: '✅',
            error: '❌',
            warning: '⚠️',
            info: 'ℹ️'
        };

        toast.innerHTML = `
            <div class="toast-icon">${icons[type] || icons.info}</div>
            <div class="toast-content">
                <div class="toast-title">${title}</div>
                <div class="toast-message">${message}</div>
            </div>
            <button class="toast-close" onclick="this.parentElement.remove()">&times;</button>
            <div class="toast-progress">
                <div class="toast-progress-bar" style="width: 100%;"></div>
            </div>
        `;

        container.appendChild(toast);

        // 显示动画
        setTimeout(() => {
            toast.classList.add('show');
        }, 100);

        // 进度条动画
        const progressBar = toast.querySelector('.toast-progress-bar');
        if (progressBar) {
            progressBar.style.transition = `width ${duration}ms linear`;
            progressBar.style.width = '0%';
        }

        // 自动隐藏
        setTimeout(() => {
            this.hideToast(toast);
        }, duration);
    }

    /**
     * 显示消息通知（showToast的别名）
     */
    showMessage(message, type = 'info', duration = 5000) {
        // 如果没有指定标题，使用类型作为标题
        const title = type === 'success' ? '成功' :
                     type === 'error' ? '错误' :
                     type === 'warning' ? '警告' : '信息';
        this.showToast(title, message, type, duration);
    }

    /**
     * 隐藏Toast通知
     */
    hideToast(toast) {
        toast.classList.add('hide');
        setTimeout(() => {
            if (toast.parentElement) {
                toast.remove();
            }
        }, 400);
    }

}

function selectFolder(type) {
    window.gradeProcessor.selectFolder(type);
}

function selectFile(type) {
    window.gradeProcessor.selectFile(type);
}

function startProcessing() {
    window.gradeProcessor.startProcessing();
}

function saveConfig() {
    window.gradeProcessor.saveConfig();
}

function restoreDefaultConfig() {
    window.gradeProcessor.restoreDefaultConfig();
}

function openMappingEditor() {
    window.gradeProcessor.openMappingEditor();
}

function openLogViewer() {
    window.gradeProcessor.openLogViewer();
}

function openHelp() {
    window.gradeProcessor.openHelp();
}

function closeModal() {
    window.gradeProcessor.closeModal();
}

// 映射相关函数
function switchMappingTab(tabName) {
    window.gradeProcessor.switchMappingTab(tabName);
}

function editMapping(type, key, value) {
    window.gradeProcessor.editMapping(type, key, value);
}

function addMapping(type) {
    window.gradeProcessor.addMapping(type);
}

function saveMapping() {
    window.gradeProcessor.saveMapping();
}

function closeMappingModal() {
    window.gradeProcessor.closeMappingModal();
}

function loadMappings() {
    window.gradeProcessor.loadMappings();
}

function saveMappings() {
    window.gradeProcessor.saveMappings();
}

function resetMappings() {
    window.gradeProcessor.resetMappings();
}

// 日志相关函数
function refreshLogList() {
    window.gradeProcessor.refreshLogList();
}

function clearAllLogs() {
    window.gradeProcessor.clearAllLogs();
}

// 帮助相关函数
function copyToClipboard(text) {
    window.gradeProcessor.copyToClipboard(text);
}

function openBaiduLink() {
    window.gradeProcessor.openBaiduLink();
}

// 特殊处理名单相关函数
function openSpecialCoursesManager() {
    window.gradeProcessor.openSpecialCoursesManager();
}

function closeSpecialCoursesModal() {
    window.gradeProcessor.closeSpecialCoursesModal();
}

function addSpecialCourse() {
    window.gradeProcessor.addSpecialCourse();
}


function addSpecialCourseCode(code) {
    window.gradeProcessor.addSpecialCourseCode(code);
}

function removeSpecialCourseCode(code) {
    window.gradeProcessor.removeSpecialCourseCode(code);
}

function clearAllSpecialCourseCodes() {
    window.gradeProcessor.clearAllSpecialCourseCodes();
}

// 初始化应用
document.addEventListener('DOMContentLoaded', () => {
    window.gradeProcessor = new GradeProcessorNew();
});
