# 互认拒绝原因归因引擎

## 项目简介

互认拒绝原因归因引擎（Mutual Recuse Analyzer）是一款针对医疗检查检验互认业务的分析工具。输入各机构上传的检查检验互认记录（CSV格式），自动将拒绝原因归类为「可整改因素」与「不可整改因素」，生成整改建议清单与HTML可视化报告，辅助医保办和卫健委推进互认工作。

### 背景

检查检验结果互认是深化医药卫生体制改革的重要举措，旨在减少重复检查、减轻患者负担。但在实际执行中，由于设备差异、标本质量、医师判断等原因，互认拒绝率较高。本工具帮助管理部门分析拒绝原因，区分可整改与不可整改因素，制定针对性的改进措施。

## 核心功能

- **数据导入**：支持CSV格式的互认记录导入，自动校验数据完整性，支持批量导入和字段标准化
- **原因标准化**：将非结构化拒绝原因文本映射到标准分类（设备不符合、标本不合格、医师不信任等6类）
- **归因分析**：判断「可整改」vs「不可整改」，生成归因报告，支持自定义归因规则
- **统计聚合**：按机构、按项目、按时间段多维度聚合，生成多视角统计报表
- **整改建议**：针对可整改因素给出具体建议清单，按优先级排序
- **HTML报告**：生成可视化报告，支持ECharts图表交互、表格排序、建议筛选导出

## 技术栈

| 组件 | 技术 | 说明 |
|------|------|------|
| 语言 | Python 3.10+ | 核心开发语言 |
| CLI框架 | Click | 命令行交互 |
| CLI美化 | Rich | 进度条、表格、颜色 |
| 数据处理 | pandas | 数据导入与处理 |
| 图表 | matplotlib/ECharts | 静态/交互图表 |
| 模板引擎 | Jinja2 | HTML报告生成 |
| 配置 | PyYAML | 配置文件管理 |

## 安装

### 环境要求

- Python 3.10 或更高版本
- pip 包管理器

### 安装步骤

```bash
# 克隆或下载项目
cd mutual-recuse-analyzer

# 安装依赖
pip install -r requirements.txt

# 验证安装
mutual-recuse-analyzer --version
```

## 快速开始

### 1. 准备数据

确保CSV文件包含以下字段（支持别名映射）：

| 标准字段名 | 别名示例 | 说明 |
|-----------|---------|------|
| apply_org | 申请机构、送检单位 | 申请互认的机构 |
| accept_org | 接收机构、被检单位 | 接收申请的机构 |
| item_code | 项目代码、项目编号 | 检查检验项目代码 |
| item_name | 项目名称、项目 | 检查检验项目名称 |
| reject_time | 拒绝时间、拒绝日期 | 拒绝发生时间 |
| reject_reason_code | 原因代码、拒绝码 | 拒绝原因代码 |
| reject_reason_text | 拒绝原因、原因描述 | 拒绝原因文本描述 |

示例CSV：
```csv
apply_org,accept_org,item_code,item_name,reject_time,reject_reason_code,reject_reason_text
A医院,某三甲医院,CT001,CT头部平扫,2026-03-15 10:30:00,R01,该设备分辨率不符合互认标准
B医院,某三甲医院,MR001,MRI腰椎平扫,2026-03-15 14:20:00,R02,标本溶血，需重新采集
```

### 2. 导入数据

```bash
mutual-recuse-analyzer import -f data/sample_records.csv --validate
```

输出示例：
```
✅ 成功导入 40 条记录
   - 设备不符合: 9 条 (22.5%)
   - 标本不合格: 8 条 (20.0%)
   - 医师不信任: 6 条 (15.0%)
   - 超出互认范围: 9 条 (22.5%)
   - 患者病情差异: 5 条 (12.5%)
   - 其他: 3 条 (7.5%)
```

### 3. 分析数据

```bash
mutual-recuse-analyzer analyze -f data/sample_records.csv -o output/
```

输出示例：
```
📊 分析完成
   总记录数: 40
   拒绝数: 40
   拒绝率: 100%

   可整改因素: 23 条 (57.5%)
   不可整改因素: 17 条 (42.5%)

   生成整改建议: 3 条
```

### 4. 生成报告

```bash
mutual-recuse-analyzer report -i output/stats.json -o report.html
```

生成的HTML报告包含：
- 摘要区：关键指标卡片
- 原因分布图：饼图、柱状图、趋势折线图
- 机构对比表：可排序的表格
- 整改建议区：可筛选、可导出

### 5. 一键分析（完整流程）

```bash
mutual-recuse-analyzer analyze -f data/sample_records.csv -o output/ --report
```

## 命令行参考

### import - 导入数据

```bash
mutual-recuse-analyzer import -f <file> [选项]
```

| 选项 | 说明 |
|------|------|
| `-f, --file` | CSV文件路径（必需） |
| `--validate` | 导入后校验数据 |
| `--anonymize` | 脱敏机构名称 |
| `--start-date` | 筛选开始日期 |
| `--end-date` | 筛选结束日期 |

### analyze - 分析数据

```bash
mutual-recuse-analyzer analyze -f <file> [选项]
```

| 选项 | 说明 |
|------|------|
| `-f, --file` | CSV文件路径（必需） |
| `-o, --output` | 输出目录（必需） |
| `-c, --config` | 配置文件路径 |
| `--report` | 自动生成HTML报告 |
| `--format` | 输出格式（json/csv），默认json |

### report - 生成报告

```bash
mutual-recuse-analyzer report -i <input> [选项]
```

| 选项 | 说明 |
|------|------|
| `-i, --input` | 分析结果JSON路径（必需） |
| `-o, --output` | 输出HTML路径（必需） |
| `-t, --template` | 自定义模板路径 |
| `--anonymize` | 脱敏机构名称 |

### config - 配置管理

```bash
# 查看当前配置
mutual-recuse-analyzer config show

# 初始化默认配置
mutual-recuse-analyzer config init

# 编辑配置
mutual-recuse-analyzer config edit

# 校验配置
mutual-recuse-analyzer config validate
```

## 配置文件

`config.yaml` 是项目的核心配置文件，支持自定义：

### 拒绝原因关键词映射

```yaml
reason_keyword_map:
  EQUIPMENT_MISMATCH:
    - 分辨率
    - 机型
    - 老旧
    - 加装
    - 不符合标准
  SPECIMEN_UNQUALIFIED:
    - 不合格
    - 污染
    - 量少
    - 溶血
  # ... 其他分类
```

### 归因规则

```yaml
attribution_rules:
  EQUIPMENT_MISMATCH: RECTIFIABLE
  SPECIMEN_UNQUALIFIED: RECTIFIABLE
  DOCTOR_DISTRUST: RECTIFIABLE
  OUT_OF_SCOPE: NON_RECTIFIABLE
  PATIENT_CONDITION: NON_RECTIFIABLE
  OTHER: NON_RECTIFIABLE
```

### 时间窗口配置

```yaml
time_thresholds:
  recent_1month: "1 month"
  recent_3months: "3 months"
  this_quarter: "quarter"
```

## 输出报告解读

### 摘要区

展示关键指标：
- **总记录数**：导入的互认记录总数
- **总拒绝数**：被拒绝的互认申请数
- **拒绝率**：拒绝数占总申请数的比例
- **可整改数/占比**：可通过培训、设备升级等方式整改的因素
- **不可整改数/占比**：受政策、患者病情等不可控因素

### 原因分布图

- **饼图**：展示各类拒绝原因占比
- **柱状图**：对比各机构可整改vs不可整改比例
- **折线图**：展示月度拒绝原因变化趋势

### 机构对比表

| 列名 | 说明 |
|------|------|
| 机构名称 | 申请互认的机构 |
| 申请数 | 该机构申请的互认总数 |
| 拒绝数 | 被拒绝的申请数 |
| 拒绝率 | 拒绝数/申请数 |
| 可整改率 | 可整改因素占拒绝数的比例 |
| TOP1原因 | 最主要的拒绝原因 |

表格支持点击表头排序，拒绝率超过阈值的行会高亮显示。

### 整改建议区

每条建议包含：
- **优先级**：高/中/低（根据影响范围和占比确定）
- **问题描述**：具体问题说明
- **涉及机构/项目**：问题涉及的机构和项目
- **整改措施**：可操作的改进建议

支持按优先级筛选和导出CSV。

## 项目结构

```
mutual-recuse-analyzer/
├── data/                       # 示例数据
│   ├── sample_records.csv      # 示例互认记录
│   └── generate_sample.py      # 示例数据生成脚本
├── templates/                  # Jinja2 模板
│   └── report.html             # HTML报告模板
├── src/                        # 源代码
│   ├── __init__.py
│   ├── models.py               # 数据模型
│   ├── data_loader.py          # 数据导入
│   ├── reason_classifier.py    # 原因分类
│   ├── attribution_engine.py   # 归因判断
│   ├── statistics.py           # 统计聚合
│   ├── recommendation.py       # 整改建议
│   ├── config.py               # 配置管理
│   ├── report_generator.py     # 报告生成
│   ├── cli.py                  # CLI入口
│   └── main.py                 # 主程序
├── tests/                      # 测试用例
│   ├── test_data_loader.py
│   ├── test_reason_classifier.py
│   ├── test_attribution_engine.py
│   ├── test_statistics.py
│   └── test_integration.py
├── config.yaml                 # 配置文件
├── requirements.txt            # 依赖清单
├── LICENSE                    # MIT许可证
└── README.md                  # 本文档
```

## 常见问题

### Q: 如何添加自定义拒绝原因分类？

A: 编辑 `config.yaml` 中的 `reason_keyword_map` 部分，添加新的分类和关键词：

```yaml
reason_keyword_map:
  CUSTOM_CATEGORY:
    - 关键词1
    - 关键词2
```

并在 `attribution_rules` 中添加对应的归因规则。

### Q: CSV文件字段名与标准不一致怎么办？

A: `data_loader.py` 内置了字段名别名映射，支持以下别名：

- 申请机构：`apply_org`, `送检单位`, `申请单位`, `申请机构`
- 接收机构：`accept_org`, `被检单位`, `接收单位`, `接收机构`
- 拒绝原因文本：`reject_reason_text`, `原因描述`, `拒绝原因`, `reason`

### Q: 如何处理大数据量？

A: 使用 `--limit` 参数限制处理记录数：

```bash
mutual-recuse-analyzer analyze -f large_file.csv --limit 10000
```

### Q: 支持批量导入多个文件吗？

A: 使用通配符导入：

```bash
mutual-recuse-analyzer batch-import "data/*.csv"
```

### Q: 如何生成脱敏报告？

A: 使用 `--anonymize` 参数，机构名称将替换为「机构A」「机构B」等：

```bash
mutual-recuse-analyzer report -i stats.json -o report.html --anonymize
```

### Q: 报告中的图表无法显示怎么办？

A: 确保网络连接正常（ECharts从CDN加载）。如需离线使用，可修改模板使用本地ECharts文件。

## 架构说明

```
┌─────────────────────────────────────────────────────────┐
│                      CLI 入口                           │
│                   (click + rich)                        │
└────────────────────────┬────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────┐
│                    数据导入层                            │
│                 (data_loader.py)                        │
│            CSV解析 → 字段标准化 → 校验                   │
└────────────────────────┬────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────┐
│                    业务逻辑层                            │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐    │
│  │原因分类器    │  │归因引擎     │  │统计聚合器    │    │
│  │reason_     │  │attribution_ │  │statistics   │    │
│  │classifier   │  │engine       │  │             │    │
│  └─────────────┘  └─────────────┘  └─────────────┘    │
│  ┌─────────────┐  ┌─────────────┐                      │
│  │整改建议生成器│  │配置管理器   │                      │
│  │recommendation│  │config       │                      │
│  └─────────────┘  └─────────────┘                      │
└────────────────────────┬────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────┐
│                    报告生成层                            │
│              (report_generator.py)                      │
│         Jinja2模板 + ECharts图表 + 数据绑定              │
└────────────────────────┬────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────┐
│                    HTML报告                              │
│         可视化图表 + 可排序表格 + 交互筛选               │
└─────────────────────────────────────────────────────────┘
```

## 贡献指南

欢迎提交Issue和Pull Request！

1. Fork 本项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 创建Pull Request

## 更新日志

### v0.1.0 (2026-05-07)

- 初始版本发布
- 支持CSV数据导入和标准化
- 实现6类拒绝原因分类
- 实现可整改/不可整改归因判断
- 支持按机构、项目、时间聚合统计
- 生成HTML可视化报告
- CLI命令支持（import/analyze/report/config）

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |