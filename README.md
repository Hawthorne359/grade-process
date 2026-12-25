# 特莱恩工学院成绩处理工具

Grade processing tool for Trine Institute, Shaanxi University of Technology.

把中方成绩单、美方成绩单和学号映射表合成一张班级加权分数绩点表。本仓库是可直接运行的公开版本，**不需要激活码**。

作者：[张邵涵](https://github.com/Hawthorne359)（陕西理工大学特莱恩工学院 2022 级网络工程）。本工具最初为学院成绩处理场景编写。

## 功能

- 同时读取多个班级的中方 Excel、多个学期的美方 Excel
- 按学号 / 美方 ID 对照后计算中方、中美融合、美方平均分与绩点
- 默认权重：最终成绩 / 绩点 = 中方 × 0.7 + 美方 × 0.3（可在界面调整）
- 可剔除缓考、重修，并可限制通识选修课最多计 6 学分
- 桌面窗口运行（Flask + pywebview）；窗口打不开时会改用系统浏览器

详细的表格格式、按钮说明和公式见 [docs/使用说明书.md](docs/使用说明书.md)。

## 运行环境

- Python 3.9 或更高版本
- Windows / macOS / Linux

```bash
pip install -r requirements.txt
python main.py
```

建议在虚拟环境中安装依赖。macOS 若占用 5000 端口，程序会自动改用空闲端口。pandas 请使用 2.x（`requirements.txt` 已限制小于 3）。

## 输入数据

请使用你自己的成绩表，不要把真实学生 Excel 提交到 Git。仓库的 `.gitignore` 已忽略 `*.xlsx`。需要的三类输入是：

1. **学号映射表**（单个 Excel）：列名为 `学号`、`ID`
2. **中方成绩文件夹**：按班级导出的 Excel，至少包含学号、姓名、最终成绩、考试情况、绩点
3. **美方成绩文件夹**：按学期的 Excel，至少包含 `id_num`、`grade_cde`

说明书里的示例学号和姓名都是虚构的。

## 协议

本项目以 [MIT + No Capture License (MITNC-1.1)](LICENSE) 发布。© 2025-2026 张邵涵。

这是一份源码可得许可（非 OSI 开源）：非 Excluded Party 可在保留完整许可证与版权声明的前提下使用、修改和再分发；Excluded Party 及其相关用途不获授权。详情见 `LICENSE`。原先内部使用时带有激活校验，公开版本已全部移除。
