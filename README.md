# 对话LLM模型评估系统

基于Gradio的对话LLM模型评估系统，支持对话数据导入、自动翻译、AI评估、人工标注和统计分析。

## 功能特性

- 📊 **数据导入导出** - 支持Excel格式对话数据导入导出
- 🌐 **智能翻译** - 自动检测语言（中文/日文），翻译为英文
- 🤖 **AI自动评估** - 使用LLM自动评估对话质量（指令跟随、事实准确性、流畅度、有用性）
- 👤 **人工标注** - 支持质量评分、准确性判断、问题分类
- 📈 **统计分析** - 准确率、平均质量分、问题分布、性能监控
- ⏱️ **性能指标** - FirstTokenLatency、ContinueTokenLatency统计
- 🔧 **可配置** - YAML配置文件管理模型、问题标签、评估维度

## 快速开始

### 1. 环境要求

- Python 3.10+
- OpenAI API Key（用于翻译和评估）

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 配置环境变量

复制 `.env.example` 为 `.env`，填入你的API Key:

```bash
cp .env.example .env
```

编辑 `.env` 文件:

```env
OPENAI_API_KEY=sk-your-openai-api-key-here
```

### 4. 创建测试数据（可选）

```bash
python test_data/create_test_data.py
```

### 5. 启动应用

```bash
python app.py
```

访问: http://localhost:7860

## 使用指南

### 数据导入

1. 进入"数据导入"Tab
2. 上传Excel文件（格式见下方）
3. 点击"导入数据"

#### Excel格式要求

必需列:
- `dataset_id` - 数据集ID
- `dataset_name` - 数据集名称
- `conversation_id` - 对话ID
- `turn_index` - 轮次序号（从1开始）
- `role` - 角色（user/assistant）
- `content_ja` - 原文（日语或中文）

可选列:
- `content_en` - 英文翻译
- `model_name` - 模型名称
- `first_token_latency_ms` - 首token延迟（毫秒）
- `total_latency_ms` - 总延迟（毫秒）
- `token_count` - token总数
- `timestamp` - 时间戳

### 对话评审

1. 进入"对话评审"Tab
2. 选择数据集和对话
3. 使用功能：
   - 🌐 **翻译** - 翻译当前对话缺失的翻译
   - 🤖 **AI评估** - 自动评估对话质量
   - 💾 **保存标注** - 保存人工评审结果

### 统计看板

1. 进入"统计看板"Tab
2. 选择数据集
3. 查看核心指标、问题分布、性能统计

## 项目结构

```
diaglog_review/
├── app.py                    # 主应用入口
├── config/                   # 配置文件
│   ├── app_config.yaml       # 应用配置
│   ├── issue_tags.yaml       # 问题分类标签
│   ├── models.yaml           # 模型配置
│   ├── evaluation_dimensions.yaml  # 评估维度
│   └── prompts/              # Prompt模板
├── src/                      # 源代码
│   ├── logging_config.py     # 日志配置
│   ├── config_loader.py      # 配置加载器
│   ├── database_schema.py    # 数据库Schema
│   ├── database_function.py  # 数据库操作
│   ├── data_manager.py       # 数据导入导出
│   ├── translator.py         # 翻译服务
│   ├── evaluator.py          # AI评估
│   └── metrics_calculator.py # 指标计算
├── ui/                       # UI组件
│   ├── import_tab.py         # 导入Tab
│   ├── review_tab.py         # 评审Tab
│   └── dashboard_tab.py      # 看板Tab
├── data/                     # 数据目录
├── logs/                     # 日志目录
├── test_data/                # 测试数据
└── requirements.txt          # 依赖包
```

## 配置说明

### 问题分类标签

编辑 `config/issue_tags.yaml` 自定义问题分类:

- logic_error - 逻辑错误
- factual_error - 事实错误
- security_issue - 安全问题
- tone_issue - 语气不当
- format_issue - 格式问题
- performance_issue - 性能问题
- instruction_mismatch - 指令偏离
- incomplete_response - 回答不完整
- no_issue - 无问题

### 模型配置

编辑 `config/models.yaml` 配置翻译和评估模型:

- translation_models - 翻译模型（默认: gpt-4o-mini）
- evaluation_models - 评估模型（默认: gpt-4o-mini）
- dialog_models - 对话模型（用于重放）

### 评估维度

编辑 `config/evaluation_dimensions.yaml` 自定义评估维度和权重:

- instruction_following - 指令跟随（权重30%）
- factual_accuracy - 事实准确性（权重35%）
- fluency - 流畅度（权重15%）
- helpfulness - 有用性（权重20%）

## 技术栈

- **Web框架**: Gradio 4.x
- **数据库**: SQLite
- **数据处理**: pandas, openpyxl
- **LLM集成**: OpenAI SDK
- **模板引擎**: Jinja2
- **语言检测**: langdetect
- **配置管理**: PyYAML, python-dotenv

## 日志

日志文件位于 `logs/app.log`，每天自动轮转，保留30天。

日志格式:
```
2025-01-15 10:30:00 - module_name - INFO - file.py:42 - 日志消息
```

## 常见问题

### Q: 翻译失败？
A: 检查 `.env` 中的 `OPENAI_API_KEY` 是否正确配置。

### Q: 导入数据失败？
A: 确认Excel格式符合要求，必需列不能为空。

### Q: AI评估失败？
A: 确保对话已翻译为英文，评估基于英文内容。

### Q: 如何修改问题分类？
A: 编辑 `config/issue_tags.yaml`，添加或修改 `issue_categories`。

## 开发计划

- [ ] 模型重放对比功能
- [ ] 多人协作标注
- [ ] 导出PPT汇报材料
- [ ] PostgreSQL支持
- [ ] Benchmark数据集管理

## License

MIT License

## 作者

Cherry

## 更新日志

### v1.0.0 (2025-01-15)

- 初始版本发布
- 支持Excel数据导入导出
- 自动语言检测和翻译
- AI自动评估
- 人工标注
- 统计分析看板
