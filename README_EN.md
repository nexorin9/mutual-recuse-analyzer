# Mutual Recuse Reason Attribution Engine

## Project Overview

Mutual Recuse Analyzer is an analysis tool designed for medical examination and inspection mutual recognition business. By inputting mutual recognition records uploaded by various institutions (CSV format), it automatically classifies rejection reasons into "rectifiable factors" and "non-rectifiable factors", generates remediation recommendations and HTML visualization reports, assisting medical insurance offices and health commissions in advancing mutual recognition work.

### Background

Mutual recognition of examination and inspection results is an important measure in deepening healthcare reform, aimed at reducing duplicate examinations and alleviating patient burden. However, in actual implementation, due to equipment differences, specimen quality, and physician judgment, the mutual recognition rejection rate is relatively high. This tool helps management departments analyze rejection reasons, distinguish between rectifiable and non-rectifiable factors, and formulate targeted improvement measures.

## Core Features

- **Data Import**: Supports CSV format mutual recognition record import, automatic data integrity validation, batch import and field standardization
- **Reason Standardization**: Maps unstructured rejection reason text to standard classifications (6 categories including equipment mismatch, specimen unqualified, physician distrust, etc.)
- **Attribution Analysis**: Determines "rectifiable" vs "non-rectifiable", generates attribution reports, supports custom attribution rules
- **Statistical Aggregation**: Multi-dimensional aggregation by institution, item, and time period, generating multi-perspective statistical reports
- **Remediation Recommendations**: Provides specific recommendation lists for rectifiable factors, sorted by priority
- **HTML Report**: Generates visualization reports with ECharts interactive charts, sortable tables, and recommendation filtering/export

## Tech Stack

| Component | Technology | Description |
|-----------|------------|-------------|
| Language | Python 3.10+ | Core development language |
| CLI Framework | Click | Command-line interaction |
| CLI Beautification | Rich | Progress bars, tables, colors |
| Data Processing | pandas | Data import and processing |
| Charts | matplotlib/ECharts | Static/interactive charts |
| Template Engine | Jinja2 | HTML report generation |
| Configuration | PyYAML | Configuration file management |

## Installation

### Requirements

- Python 3.10 or higher
- pip package manager

### Installation Steps

```bash
# Clone or download the project
cd mutual-recuse-analyzer

# Install dependencies
pip install -r requirements.txt

# Verify installation
mutual-recuse-analyzer --version
```

## Quick Start

### 1. Prepare Data

Ensure the CSV file contains the following fields (alias mapping supported):

| Standard Field Name | Alias Examples | Description |
|--------------------|----------------|-------------|
| apply_org | 申请机构, 送检单位 | Institution applying for mutual recognition |
| accept_org | 接收机构, 被检单位 | Institution receiving the application |
| item_code | 项目代码, 项目编号 | Examination/inspection item code |
| item_name | 项目名称, 项目 | Examination/inspection item name |
| reject_time | 拒绝时间, 拒绝日期 | Time of rejection |
| reject_reason_code | 原因代码, 拒绝码 | Rejection reason code |
| reject_reason_text | 拒绝原因, 原因描述 | Rejection reason text description |

Sample CSV:
```csv
apply_org,accept_org,item_code,item_name,reject_time,reject_reason_code,reject_reason_text
A医院,某三甲医院,CT001,CT头部平扫,2026-03-15 10:30:00,R01,该设备分辨率不符合互认标准
B医院,某三甲医院,MR001,MRI腰椎平扫,2026-03-15 14:20:00,R02,标本溶血，需重新采集
```

### 2. Import Data

```bash
mutual-recuse-analyzer import -f data/sample_records.csv --validate
```

Sample output:
```
✅ Successfully imported 40 records
   - Equipment mismatch: 9 (22.5%)
   - Specimen unqualified: 8 (20.0%)
   - Physician distrust: 6 (15.0%)
   - Out of scope: 9 (22.5%)
   - Patient condition: 5 (12.5%)
   - Other: 3 (7.5%)
```

### 3. Analyze Data

```bash
mutual-recuse-analyzer analyze -f data/sample_records.csv -o output/
```

Sample output:
```
📊 Analysis complete
   Total records: 40
   Rejections: 40
   Rejection rate: 100%

   Rectifiable factors: 23 (57.5%)
   Non-rectifiable factors: 17 (42.5%)

   Generated remediation recommendations: 3
```

### 4. Generate Report

```bash
mutual-recuse-analyzer report -i output/stats.json -o report.html
```

The generated HTML report contains:
- Summary area: Key metric cards
- Reason distribution charts: Pie charts, bar charts, trend line charts
- Institution comparison table: Sortable table
- Remediation recommendations area: Filterable and exportable

### 5. One-Click Analysis (Full Flow)

```bash
mutual-recuse-analyzer analyze -f data/sample_records.csv -o output/ --report
```

## Command Reference

### import - Import Data

```bash
mutual-recuse-analyzer import -f <file> [options]
```

| Option | Description |
|--------|-------------|
| `-f, --file` | CSV file path (required) |
| `--validate` | Validate data after import |
| `--anonymize` | Anonymize institution names |
| `--start-date` | Filter start date |
| `--end-date` | Filter end date |

### analyze - Analyze Data

```bash
mutual-recuse-analyzer analyze -f <file> [options]
```

| Option | Description |
|--------|-------------|
| `-f, --file` | CSV file path (required) |
| `-o, --output` | Output directory (required) |
| `-c, --config` | Configuration file path |
| `--report` | Auto-generate HTML report |
| `--format` | Output format (json/csv), default is json |

### report - Generate Report

```bash
mutual-recuse-analyzer report -i <input> [options]
```

| Option | Description |
|--------|-------------|
| `-i, --input` | Analysis result JSON path (required) |
| `-o, --output` | Output HTML path (required) |
| `-t, --template` | Custom template path |
| `--anonymize` | Anonymize institution names |

### config - Configuration Management

```bash
# View current configuration
mutual-recuse-analyzer config show

# Initialize default configuration
mutual-recuse-analyzer config init

# Edit configuration
mutual-recuse-analyzer config edit

# Validate configuration
mutual-recuse-analyzer config validate
```

## Configuration File

`config.yaml` is the core configuration file, supporting customization:

### Rejection Reason Keyword Mapping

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
  # ... other categories
```

### Attribution Rules

```yaml
attribution_rules:
  EQUIPMENT_MISMATCH: RECTIFIABLE
  SPECIMEN_UNQUALIFIED: RECTIFIABLE
  DOCTOR_DISTRUST: RECTIFIABLE
  OUT_OF_SCOPE: NON_RECTIFIABLE
  PATIENT_CONDITION: NON_RECTIFIABLE
  OTHER: NON_RECTIFIABLE
```

### Time Window Configuration

```yaml
time_thresholds:
  recent_1month: "1 month"
  recent_3months: "3 months"
  this_quarter: "quarter"
```

## Report Interpretation

### Summary Area

Displays key metrics:
- **Total Records**: Total number of imported mutual recognition records
- **Total Rejections**: Number of rejected mutual recognition applications
- **Rejection Rate**: Rejections as a proportion of total applications
- **Rectifiable Count/Ratio**: Factors that can be remediated through training, equipment upgrades, etc.
- **Non-rectifiable Count/Ratio**: Uncontrollable factors such as policy and patient condition

### Reason Distribution Charts

- **Pie Chart**: Shows proportion of each rejection reason category
- **Bar Chart**: Compares rectifiable vs non-rectifiable proportions across institutions
- **Line Chart**: Shows monthly rejection reason trends

### Institution Comparison Table

| Column | Description |
|--------|-------------|
| Institution Name | Institution applying for mutual recognition |
| Applications | Total mutual recognition applications by this institution |
| Rejections | Number of rejected applications |
| Rejection Rate | Rejections / Applications |
| Rectifiable Rate | Rectifiable factors as proportion of rejections |
| TOP1 Reason | Primary rejection reason |

The table supports sorting by clicking column headers; rows with rejection rates exceeding the threshold are highlighted.

### Remediation Recommendations Area

Each recommendation contains:
- **Priority**: High/Medium/Low (determined by impact scope and proportion)
- **Problem Description**: Specific problem explanation
- **Institutions/Items Involved**: Institutions and items involved
- **Remediation Measures**: Actionable improvement recommendations

Supports filtering by priority and CSV export.

## Project Structure

```
mutual-recuse-analyzer/
├── data/                       # Sample data
│   ├── sample_records.csv      # Sample mutual recognition records
│   └── generate_sample.py      # Sample data generation script
├── templates/                  # Jinja2 templates
│   └── report.html             # HTML report template
├── src/                        # Source code
│   ├── __init__.py
│   ├── models.py               # Data models
│   ├── data_loader.py          # Data import
│   ├── reason_classifier.py    # Reason classification
│   ├── attribution_engine.py   # Attribution judgment
│   ├── statistics.py           # Statistical aggregation
│   ├── recommendation.py       # Remediation recommendations
│   ├── config.py               # Configuration management
│   ├── report_generator.py     # Report generation
│   ├── cli.py                  # CLI entry point
│   └── main.py                 # Main program
├── tests/                      # Test cases
│   ├── test_data_loader.py
│   ├── test_reason_classifier.py
│   ├── test_attribution_engine.py
│   ├── test_statistics.py
│   └── test_integration.py
├── config.yaml                 # Configuration file
├── requirements.txt            # Dependencies
├── LICENSE                    # MIT License
└── README.md                  # This document
```

## FAQ

### Q: How to add custom rejection reason categories?

A: Edit the `reason_keyword_map` section in `config.yaml` to add new categories and keywords:

```yaml
reason_keyword_map:
  CUSTOM_CATEGORY:
    - keyword1
    - keyword2
```

Also add corresponding attribution rules in `attribution_rules`.

### Q: What if CSV field names don't match the standard?

A: `data_loader.py` has built-in field name alias mapping, supporting:

- Applying institution: `apply_org`, `送检单位`, `申请单位`, `申请机构`
- Receiving institution: `accept_org`, `被检单位`, `接收单位`, `接收机构`
- Rejection reason text: `reject_reason_text`, `原因描述`, `拒绝原因`, `reason`

### Q: How to handle large data volumes?

A: Use the `--limit` parameter to limit processed records:

```bash
mutual-recuse-analyzer analyze -f large_file.csv --limit 10000
```

### Q: Does it support batch importing multiple files?

A: Use wildcard import:

```bash
mutual-recuse-analyzer batch-import "data/*.csv"
```

### Q: How to generate an anonymized report?

A: Use the `--anonymize` parameter; institution names will be replaced with "Institution A", "Institution B", etc.:

```bash
mutual-recuse-analyzer report -i stats.json -o report.html --anonymize
```

### Q: Charts in the report won't display, what should I do?

A: Ensure stable network connection (ECharts loads from CDN). For offline use, modify the template to use a local ECharts file.

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                      CLI Entry                          │
│                   (click + rich)                        │
└────────────────────────┬────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────┐
│                    Data Import Layer                    │
│                 (data_loader.py)                        │
│            CSV parsing → Field standardization → Validation│
└────────────────────────┬────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────┐
│                    Business Logic Layer                 │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐    │
│  │   Reason    │  │ Attribution │  │  Statistics │    │
│  │ Classifier  │  │   Engine    │  │  Aggregator │    │
│  │reason_      │  │attribution_ │  │statistics   │    │
│  │classifier   │  │engine       │  │             │    │
│  └─────────────┘  └─────────────┘  └─────────────┘    │
│  ┌─────────────┐  ┌─────────────┐                      │
│  │Recommendation│  │   Config   │                      │
│  │ Generator  │  │  Manager    │                      │
│  └─────────────┘  └─────────────┘                      │
└────────────────────────┬────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────┐
│                    Report Generation Layer               │
│              (report_generator.py)                       │
│         Jinja2 template + ECharts + Data binding         │
└────────────────────────┬────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────┐
│                    HTML Report                           │
│         Interactive charts + Sortable tables + Filtering │
└─────────────────────────────────────────────────────────┘
```

## Contributing

Issues and Pull Requests are welcome!

1. Fork the project
2. Create a feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Create a Pull Request

## Changelog

### v0.1.0 (2026-05-07)

- Initial release
- CSV data import and standardization support
- 6 categories of rejection reason classification
- Rectifiable/non-rectifiable attribution judgment
- Aggregation statistics by institution, item, and time
- HTML visualization report generation
- CLI command support (import/analyze/report/config)