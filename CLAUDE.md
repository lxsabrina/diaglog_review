# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

# Dialogues Review - 对话LLM模型评估系统

基于Gradio的对话LLM模型评估系统，支持对话数据导入、自动翻译、AI评估、人工标注、模型对比和Benchmark评估。

## 核心架构原则

### 数据库操作规则（重要）
1. **单一权威**: `database_schema.py` 是数据库结构唯一定义
2. **单一入口**: `database_function.py` 是数据库唯一直接操作接口，所有业务代码必须通过它操作数据
3. **原子提交**: Schema修改与代码修改必须同一commit
4. **同步变更**: Schema变更立即更新对应操作函数

### 文件编辑规范
- **禁止创建副本**: 直接在原文件修改，不创建 `filename_v2.md`
- **版本控制**: 使用Git而非多文件管理

## 开发命令

### 启动应用
```bash
python app.py
# 访问: http://localhost:8060
```

### 创建测试数据
```bash
python test_data/create_test_data.py
```

### 环境配置
```bash
cp .env.example .env
# 编辑 .env 填入API Keys:
# - OPENAI_API_KEY
# - DEEPSEEK_API_KEY (可选)
# - CLAUDE_API_KEY (可选)
# - LOCAL_DEEPSEEK_BASE_URL (本地模型，可选)
```

## 系统架构

### 数据流
```
数据输入 → 解析存储 → 翻译 → 对话评审/模型对比 → 人工标注 → 统计分析
   ↓           ↓         ↓          ↓                 ↓           ↓
Excel      SQLite   Translator  UI Tabs          Database   Dashboard
```

### 三层数据模型
```
Dataset (数据集)
  └─ Conversation (对话)
      └─ Turn (轮次)
```

### 核心模块

#### 1. 数据层 (src/)
- `database_schema.py`: 数据库Schema定义（SQLite），6张表
  - datasets, conversations, turns
  - ai_evaluations, manual_evaluations, translation_cache
- `database_function.py`: 数据库操作封装，所有SQL查询统一入口
- `data_manager.py`: Excel导入导出，调用database_function操作数据

#### 2. 服务层 (src/)
- `translator.py`: 翻译服务，支持OpenAI兼容接口
- `claude_adapter.py`: Anthropic Claude API适配器
- `deepseek_adapter.py`: DeepSeek API适配器
- `evaluator.py`: AI评估服务（使用LLM评估对话质量）
- `metrics_calculator.py`: 指标计算（准确率、延迟统计、问题分布）
- `benchmark_evaluator_plugin.py`: **插件式Benchmark评估接口**，用户可自定义实现

#### 3. UI层 (ui/)
- `import_tab.py`: 数据导入Tab（Excel上传、字段配置、导入执行）
- `review_tab.py`: 对话评审Tab（数据集/对话选择、翻译、人工标注）
- `review_tab_v2.py`: **模型对比评审Tab**（Old vs New左右对比、Better标注、用于强化学习）
- `benchmark_tab.py`: Benchmark评估Tab（模型A vs B对比、插件代码编辑器）
- `dashboard_tab.py`: 统计看板Tab（核心指标、问题分布、性能对比）
- `config_tab.py`: **配置管理Tab**（字段配置、翻译配置、模型注册、代码编辑器）

#### 4. 配置层 (config/)
- `app_config.yaml`: 应用主配置（Excel字段、翻译设置、模块开关）
- `models.yaml`: **模型配置**（providers、translation_models、evaluation_models、dialog_models）
- `issue_tags.yaml`: 问题分类标签（logic_error, factual_error等9类）
- `evaluation_dimensions.yaml`: AI评估维度（指令跟随、事实准确性、流畅度、有用性）
- `prompts/*.jinja`: Prompt模板（translation.jinja, ai_evaluation.jinja, system_prompt.jinja）

#### 5. 应用入口
- `app.py`: Gradio主入口，创建所有Tab，配置CSS，端口8060

## 关键功能设计

### 1. 翻译功能
- **自动语言检测**: 使用langdetect检测中文/日文，翻译为英文
- **模型配置化**: 支持OpenAI、Claude、本地DeepSeek等多种翻译模型
- **模块化开关**: 在配置Tab中可单独控制review、comparison、benchmark模块的翻译
- **代码可编辑**: 配置Tab提供`src/translator.py`和`src/claude_adapter.py`的在线编辑器

### 2. 模型对比（review_tab_v2.py）
- **自动推理**: 选择对话和模型后自动触发New模型推理
- **左右对比**: Old模型（左）vs New模型（右）并排显示
- **Better标注**: 4选项（Old更好、New更好、相当、都不好）+ 质量差异 + 备注
- **用途**: 收集强化学习偏好数据

### 3. Benchmark评估（插件化）
- **插件接口**: `src/benchmark_evaluator_plugin.py`定义标准接口
- **输入**: conversations（对话列表）、model_config（模型配置）、benchmark_config（评估配置）
- **输出**: 标准化结果（overall_score、accuracy、metrics、conversation_results）
- **支持框架**: 用户可集成lm-eval、OpenCompass或自定义逻辑
- **代码编辑器**: benchmark_tab.py提供在线编辑插件代码的能力

### 4. 配置管理（config_tab.py）
提供5个子Tab：
1. **关键字段配置**: Excel必需字段、可选字段、翻译配置
2. **翻译配置**:
   - 翻译开关：默认模型、总开关、各模块开关（review/comparison/benchmark）、翻译策略、批次大小
   - 翻译服务代码：在线编辑translator.py和claude_adapter.py
3. **SystemPrompt配置**: 编辑Jinja2模板（translation.jinja、ai_evaluation.jinja、system_prompt.jinja）
4. **模型注册**: 注册自定义对话模型（model_id、model_name、base_url、api_key、temperature、max_tokens）
5. **高级配置**: 直接编辑models.yaml（YAML格式）

### 5. 代码在线编辑
- **翻译服务**: config_tab.py → 翻译配置 → 翻译服务代码
- **Benchmark评估**: benchmark_tab.py → 代码编辑器Tab
- **使用gr.Code()组件**: Python语法高亮、加载/保存功能
- **修改后需重启**: 所有代码修改需要重启应用才能生效

## 模型配置架构（config/models.yaml）

### Provider结构
```yaml
providers:
  openai:
    api_key: "${OPENAI_API_KEY}"
    base_url: "https://api.openai.com/v1"
    timeout: 60

  local_deepseek:
    api_key: "sk-local"
    base_url: "${LOCAL_DEEPSEEK_BASE_URL}"
    timeout: 180

  claude:
    api_key: "${CLAUDE_API_KEY}"
    base_url: "https://api.anthropic.com"
    timeout: 120
```

### 模型类型
1. **translation_models**: 翻译模型（default指定默认模型）
2. **evaluation_models**: AI评估模型
3. **dialog_models**: 对话模型（用于模型对比）

每个模型包含：id、name、provider、model_name、temperature、max_tokens、system_prompt_template

### 模型注册
- 通过配置Tab → 模型注册，动态添加新模型
- 自动创建provider（格式：custom_{model_id}）
- 保存到models.yaml，需重启生效

## Excel数据格式

### 必需字段
- `dataset_id`: 数据集标识
- `dataset_name`: 数据集名称
- `conversation_id`: 对话唯一标识
- `turn_index`: 轮次序号（从1开始）
- `role`: user/assistant
- `content_ja`: 原文（日语或中文）

### 可选字段
- `content_en`: 英文翻译
- `model_name`: 模型标识
- `first_token_latency_ms`: 首token延迟
- `total_latency_ms`: 总延迟
- `token_count`: token总数
- `timestamp`: 时间戳

## 日志管理

### 配置（src/logging_config.py）
- 位置: `logs/app.log`
- 格式: `%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s`
- 级别: INFO
- 轮转: 每天一个文件，保留30天

### 使用方式
```python
import logging
logger = logging.getLogger(__name__)
logger.info("Message")
```

## 开发注意事项

### 添加新模型支持
1. 在`config/models.yaml`添加provider配置
2. 如需自定义API适配器，参考`claude_adapter.py`实现
3. 在对应的models列表添加模型配置
4. 重启应用

### 修改数据库Schema
1. 编辑`database_schema.py`的CREATE TABLE语句
2. 在`database_function.py`添加/更新对应操作函数
3. 删除`data/database.db`重新初始化，或编写迁移脚本
4. 同一commit提交Schema和Function修改

### 自定义Benchmark评估
1. 编辑`src/benchmark_evaluator_plugin.py`的`run_benchmark_evaluation()`函数
2. 可集成lm-eval、OpenCompass或自定义逻辑
3. 保持输入输出接口不变（conversations、model_config、benchmark_config → results）
4. 或在UI中通过benchmark_tab.py的代码编辑器在线修改

### 添加新的问题分类
1. 编辑`config/issue_tags.yaml`
2. 在`issue_categories`添加新分类（id、name、severity）
3. 无需重启，配置动态加载

### 修改评估维度
1. 编辑`config/evaluation_dimensions.yaml`
2. 修改dimensions列表（name、weight、description）
3. 同时更新`config/prompts/ai_evaluation.jinja`模板

## 项目结构
```
diaglog_review/
├── app.py                              # Gradio主入口
├── config/                             # 配置文件
│   ├── app_config.yaml                 # 应用配置
│   ├── models.yaml                     # 模型配置
│   ├── issue_tags.yaml                 # 问题分类
│   ├── evaluation_dimensions.yaml      # 评估维度
│   └── prompts/                        # Prompt模板
│       ├── translation.jinja
│       ├── ai_evaluation.jinja
│       └── system_prompt.jinja
├── src/                                # 源代码
│   ├── database_schema.py              # 数据库Schema（唯一定义）
│   ├── database_function.py            # 数据库操作（唯一入口）
│   ├── data_manager.py                 # Excel导入导出
│   ├── translator.py                   # 翻译服务
│   ├── claude_adapter.py               # Claude适配器
│   ├── deepseek_adapter.py             # DeepSeek适配器
│   ├── evaluator.py                    # AI评估
│   ├── metrics_calculator.py           # 指标计算
│   ├── benchmark_evaluator.py          # Benchmark评估框架
│   ├── benchmark_evaluator_plugin.py   # Benchmark插件接口（用户可编辑）
│   ├── config_loader.py                # 配置加载器
│   └── logging_config.py               # 日志配置
├── ui/                                 # UI组件
│   ├── import_tab.py                   # 数据导入Tab
│   ├── review_tab.py                   # 对话评审Tab（人工标注）
│   ├── review_tab_v2.py                # 模型对比Tab（Better标注）
│   ├── benchmark_tab.py                # Benchmark评估Tab（含代码编辑器）
│   ├── dashboard_tab.py                # 统计看板Tab
│   └── config_tab.py                   # 配置管理Tab（含代码编辑器）
├── data/                               # 数据目录
│   ├── database.db                     # SQLite数据库
│   └── uploads/                        # 上传文件
├── logs/                               # 日志目录
├── test_data/                          # 测试数据
│   ├── sample_conversations.xlsx
│   └── create_test_data.py
├── .env.example                        # 环境变量示例
├── requirements.txt                    # 依赖包
└── README.md                           # 使用文档
```

## 技术栈
- **Web框架**: Gradio 4.44.0
- **数据库**: SQLite
- **数据处理**: pandas 2.2.0, openpyxl 3.1.2
- **LLM集成**: openai 1.54.0, anthropic 0.40.0
- **模板引擎**: Jinja2 3.1.2
- **语言检测**: langdetect 1.0.9
- **配置管理**: PyYAML 6.0.1, python-dotenv 1.0.0

## 关键文件交互

### 翻译流程
```
ui/review_tab.py (翻译按钮)
  → src/translator.py (get_translator())
    → config/models.yaml (读取translation_models.default)
    → src/claude_adapter.py 或 OpenAI Client
    → src/database_function.py (update_translation())
    → database_schema.py (turns表)
```

### 模型对比流程
```
ui/review_tab_v2.py (选择对话)
  → src/database_function.py (get_conversation_turns())
  → infer_new_model_internal() (实时推理)
    → config/models.yaml (读取dialog_models)
    → OpenAI Client / Claude Client
  → save_better_annotation() (保存Better标注)
    → src/database_function.py (save_better_annotation())
```

### Benchmark评估流程
```
ui/benchmark_tab.py (开始评估)
  → src/benchmark_evaluator.py (run_benchmark_evaluation())
    → src/benchmark_evaluator_plugin.py (用户自定义逻辑)
      → conversations + model_config + benchmark_config
      → lm-eval / OpenCompass / 自定义评估
      → 返回标准化结果
  → src/database_function.py (save_ai_evaluation())
```

## 配置文件关联

### app_config.yaml
- 控制Excel字段配置（required_columns、optional_columns）
- 控制翻译功能（enabled、auto_translate_on_import、batch_size、strategy）
- 控制模块开关（translation_modules: review、comparison、benchmark）

### models.yaml
- 定义所有providers（openai、claude、local_deepseek等）
- 定义三类模型：translation_models、evaluation_models、dialog_models
- 每个模型关联到provider，包含temperature、max_tokens等参数

### issue_tags.yaml
- 定义问题分类（9类：logic_error、factual_error等）
- 每个分类有severity（minor/medium/critical）

### evaluation_dimensions.yaml
- 定义AI评估维度（4个：instruction_following、factual_accuracy、fluency、helpfulness）
- 每个维度有weight和description

## 用户可编辑代码文件

### 1. 翻译实现（配置Tab）
- `src/translator.py`: OpenAI兼容接口翻译逻辑
- `src/claude_adapter.py`: Claude API适配器

### 2. Benchmark评估（Benchmark Tab）
- `src/benchmark_evaluator_plugin.py`: 插件接口，用户实现`run_benchmark_evaluation()`函数

### 编辑后处理
1. 在UI中加载代码（gr.Code组件）
2. 修改代码
3. 保存回文件
4. **重启应用**（python app.py）才能生效

## 端口配置
- 默认端口: **8060** (app.py第74行)
- 修改端口: 编辑`app.py`的`server_port=8060`
