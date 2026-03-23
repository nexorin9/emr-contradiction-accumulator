# 部署指南 - EMR Contradiction Accumulator

## 目录
- [本地部署](#本地部署)
- [Docker 部署](#docker-部署)
- [环境变量](#环境变量)
- [常见问题](#常见问题)

## 本地部署

### 系统要求
- Python 3.10+
- pip 包管理器
- 64 位操作系统（Windows/Linux/macOS）

### 安装步骤

#### 1. 克隆项目
```bash
# 如果有 Git 仓库
git clone https://github.com/your-username/emr-contradiction-accumulator.git
cd emr-contradiction-accumulator

# 或者直接解压项目文件
```

#### 2. 创建虚拟环境（推荐）
```bash
# Windows
python -m venv .venv
.\.venv\Scripts\activate

# Linux/macOS
python -m venv .venv
source .venv/bin/activate
```

#### 3. 安装依赖
```bash
pip install -r requirements.txt
```

#### 4. 验证安装
```bash
# 运行 CLI 工具
python -m src.cli.main info

# 运行演示脚本
python scripts/demo_single.py
```

### 运行服务

#### CLI 工具
```bash
# 单文件分析
python -m src.cli.main --input data/example_patient1.json --output report.json

# 批量分析
python -m src.cli.main --input data/ --output reports/ --batch
```

#### Web 服务
```bash
# 启动服务
uvicorn src.web.server:app --host 0.0.0.0 --port 8000

# 访问 Web 界面
http://localhost:8000

# 访问 API 文档
http://localhost:8000/docs
```

## Docker 部署

### 构建镜像
```bash
docker build -t emr-contradiction-accumulator .
```

### Dockerfile 示例
```dockerfile
FROM python:3.10-slim

WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    && rm -rf /var/lib/apt/lists/*

# 复制 requirements 并安装
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 复制项目文件
COPY src/ ./src/
COPY scripts/ ./scripts/
COPY data/ ./data/
COPY templates/ ./templates/
COPY static/ ./static/

# 暴露端口
EXPOSE 8000

# 启动命令
CMD ["uvicorn", "src.web.server:app", "--host", "0.0.0.0", "--port", "8000"]
```

### 运行容器
```bash
# 基本运行
docker run -p 8000:8000 emr-contradiction-accumulator

# 挂载数据目录
docker run -p 8000:8000 -v ./data:/app/data emr-contradiction-accumulator

# 后台运行
docker run -d -p 8000:8000 --name emr-accumulator emr-contradiction-accumulator
```

## 环境变量

### 可配置项

| 变量名 | 说明 | 默认值 | 示例 |
|--------|------|--------|------|
| `LOG_LEVEL` | 日志级别 | `INFO` | `DEBUG`, `WARNING`, `ERROR` |
| `OPENAI_API_KEY` | OpenAI API 密钥 | - | `sk-xxxxx` |
| `CONTRADICTOR_TIME_THRESHOLD_DAYS` | 时间矛盾阈值（天） | `2` | `3`, `5` |
| `CONTRADICTOR_DISABLE_TEMPORAL_DETECTOR` | 禁用时间检测器 | `false` | `true` |

### 设置环境变量

#### Windows (PowerShell)
```powershell
# 临时设置
$env:LOG_LEVEL = "DEBUG"
$env:OPENAI_API_KEY = "sk-xxxxx"

# 永久设置（用户级别）
[Environment]::SetEnvironmentVariable("LOG_LEVEL", "DEBUG", "User")
```

#### Linux/macOS (Bash)
```bash
# 临时设置
export LOG_LEVEL="DEBUG"
export OPENAI_API_KEY="sk-xxxxx"

# 永久设置（~/.bashrc 或 ~/.zshrc）
echo 'export LOG_LEVEL="DEBUG"' >> ~/.bashrc
```

#### .env 文件
```env
# 日志配置
LOG_LEVEL=INFO

# OpenAI API（可选）
OPENAI_API_KEY=sk-your-api-key-here

# 检测器阈值
CONTRADICTOR_TIME_THRESHOLD_DAYS=2
CONTRADICTOR_DISABLE_TEMPORAL_DETECTOR=false
```

## 常见问题

### Q1: 导入错误 "No module named 'src'"
**解决方法**:
```bash
# 确保在项目根目录运行
cd emr-contradiction-accumulator

# 或使用完整路径
python -m src.cli.main --input data/test.json
```

### Q2: Web 服务无法启动
**错误信息**: `Address already in use`

**解决方法**:
```bash
# 使用不同端口
uvicorn src.web.server:app --host 0.0.0.0 --port 8001

# 或停止占用端口的进程
# Windows
netstat -ano | findstr :8000
taskkill /PID <pid> /F

# Linux/macOS
lsof -i :8000
kill -9 <pid>
```

### Q3: 无法加载模型数据
**解决方法**:
```bash
# 检查 data 目录
ls -la data/

# 运行示例数据
python scripts/demo_single.py

# 检查文件格式（应为 JSON）
cat data/example_patient1.json
```

### Q4: LLM 功能无法使用
**解决方法**:
```bash
# 设置 API 密钥
export OPENAI_API_KEY="sk-xxxxx"

# 或创建 .env 文件
echo "OPENAI_API_KEY=sk-xxxxx" > .env

# 注意：LLM 功能是可选的，不设置也可正常运行基本检测
```

### Q5: 权限问题（Linux/macOS）
**解决方法**:
```bash
# 添加执行权限
chmod +x scripts/*.py

# 或使用 python 直接运行
python scripts/demo_single.py
```

### Q6: 性能优化
**建议**:
```bash
# 增大 Python 内存限制
# Windows (PowerShell)
$env:PYTHONMALLOC=malloc
```

## 验证部署

### 1. 运行测试
```bash
# 运行所有测试
pytest tests/ --verbose

# 运行特定模块测试
pytest tests/ accumulator_test.py -v
```

### 2. CLI 功能验证
```bash
# 查看帮助
python -m src.cli.main --help

# 查看版本
python -m src.cli.main --version
```

### 3. Web 服务验证
```bash
# 访问健康检查
curl http://localhost:8000/health

# 访问首页
curl http://localhost:8000/
```

## 更新与维护

### 更新依赖
```bash
pip install -r requirements.txt --upgrade
```

### 清理缓存
```bash
# 删除 Python 缓存
find . -type d -name "__pycache__" -exec rm -rf {} +
find . -type f -name "*.pyc" -delete

# 删除 pytest 缓存
rm -rf .pytest_cache/
```

### 日志管理
```bash
# 查看日志（如果启用文件日志）
tail -f logs/app.log
```

## 联系支持

如遇到问题，请检查：
1. Python 版本是否为 3.10+
2. 所有依赖是否正确安装
3. 环境变量是否正确配置
4. 查看日志文件获取详细错误信息

---

**支持作者**

如果您觉得这个项目对您有帮助，欢迎打赏支持！

Wechat: gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
