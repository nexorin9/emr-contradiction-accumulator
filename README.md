# emr-contradiction-accumulator (病历矛盾累积器)

**emr-contradiction-accumulator** 是一个追踪病历中矛盾传播路径的AI工具。它不仅检测病历中的矛盾点，更量化矛盾对诊疗决策的累积影响。

## 核心功能

- **矛盾检测**: 检测时间、数值、逻辑三类矛盾
- **传播路径追踪**: 构建矛盾从哪里开始、如何传播、影响哪些决策
- **风险评分**: 计算0-10的综合风险评分
- **CLI + Web双模式**: 支持批量分析和单患者详情查看

## 项目结构

```
emr-contradiction-accumulator/
├── src/
│   ├── core/          # 核心引擎：检测器、路径图、风险评分
│   ├── cli/           # CLI工具
│   ├── web/           # Web服务
│   ├── models/        # 数据模型
│   ├── storage/       # 报告存储
│   ├── config/        # 配置管理
│   ├── batch/         # 批处理
│   ├── llm/           # LLM集成（可选）
│   └── utils/         # 工具函数
├── tests/             # 单元测试
├── templates/         # Web模板
├── static/            # 前端资源
├── data/              # 示例数据
├── scripts/           # 演示脚本
└── docs/              # 文档
```

## 快速开始

### 安装依赖

```bash
pip install -r requirements.txt
```

### CLI 使用

```bash
# 单文件分析
python -m src.cli.main --input data/example_patient1.json --output report.json

# 批量分析
python -m src.cli.main --input data/ --output reports/ --batch

# 查看帮助
python -m src.cli.main --help
```

### CLI 命令说明

#### `analyze` 命令

分析单个文件或批量处理目录。

**参数说明：**

| 参数 | 简写 | 说明 | 示例 |
|------|------|------|------|
| `--input` | `-i` | 输入文件或目录路径（必需） | `--input data/patient.json` |
| `--output` | `-o` | 输出报告路径（必需） | `--output report.json` |
| `--format` | `-f` | 输出格式：json/text/markdown | `--format markdown` |
| `--verbose` | `-v` | 详细输出模式（显示调试日志） | `--verbose` |
| `--batch` | `-b` | 批量处理模式（用于目录） | `--batch` |

**使用示例：**

```bash
# 分析单个文件，JSON 输出
python -m src.cli.main --input data/patient.json --output report.json

# 分析单个文件，Markdown 输出
python -m src.cli.main -i data/patient.json -o report.md -f markdown

# 批量分析目录
python -m src.cli.main --input data/ --output reports/ --batch

# 详细模式分析
python -m src.cli.main --input data/patient.json --output report.json --verbose
```

#### `quick` 命令

快速分析（默认 JSON 输出到标准输出）。

**参数说明：**

| 参数 | 简写 | 说明 | 示例 |
|------|------|------|------|
| `--input` | `-i` | 输入文件路径（必需） | `--input data/patient.json` |
| `--verbose` | `-v` | 详细输出模式 | `--verbose` |

**使用示例：**

```bash
# 快速分析（输出到终端）
python -m src.cli.main quick --input data/patient.json

# 详细模式快速分析
python -m src.cli.main quick -i data/patient.json -v
```

#### `info` 命令

显示工具信息和功能说明。

```bash
python -m src.cli.main info
```

### 使用脚本演示

项目提供两个演示脚本：

```bash
# 单文件分析演示
python scripts/demo_single.py

# 批量分析演示
python scripts/demo_batch.py
```

### Web 服务

```bash
# 启动服务
uvicorn src.web.server:app --host 0.0.0.0 --port 8000

# 访问 Web 界面
open http://localhost:8000
```

## 矛盾类型

1. **时间矛盾**: 主诉时间与实际记录不一致
   - 例如："发热3天"但"第1天体温正常"

2. **数值矛盾**: 数值逻辑不一致
   - 例如："血压180/110"但"医嘱降压药未加量"

3. **逻辑矛盾**: 诊断-症状-检查-治疗不匹配
   - 例如："诊断心梗"但"无胸痛症状"且"心电图正常"

## 技术栈

- Python 3.10+
- FastAPI (Web)
- Click (CLI)
- pandas (数据处理)
- Jinja2 (模板)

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
