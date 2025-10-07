# 本地部署配置指南

## 问题解答

### Q1: 系统是否支持本地部署的LLM？
**A: 完全支持！** 系统已经配置为使用本地部署的 DeepSeek R1 进行翻译和评估。

### Q2: 如何配置本地DeepSeek R1？

#### 方案1: 兼容OpenAI API格式（推荐）

如果你的本地 DeepSeek R1 提供了兼容 OpenAI 的 API 接口，只需配置环境变量：

1. 编辑 `.env` 文件：
```bash
# 本地 DeepSeek R1 端点
LOCAL_DEEPSEEK_BASE_URL=http://localhost:8000/v1

# 如果需要API Key（本地部署通常不需要）
# 可以设置任意值，如: sk-local
```

2. 确保你的本地API支持以下格式：
```bash
POST http://localhost:8000/v1/chat/completions
Content-Type: application/json

{
  "model": "deepseek-reasoner",
  "messages": [{"role": "user", "content": "Hello"}],
  "temperature": 0.1,
  "max_tokens": 4000
}
```

3. 响应格式应该兼容OpenAI:
```json
{
  "choices": [{
    "message": {
      "content": "回复内容"
    }
  }]
}
```

#### 方案2: 自定义接口适配器

如果你的 DeepSeek R1 API 接口不兼容 OpenAI 格式：

1. 编辑 `src/deepseek_adapter.py`，实现 `DeepSeekR1Client` 类

2. 示例实现：
```python
import requests

class DeepSeekR1Client:
    def __init__(self, base_url: str, api_key: str = "sk-local", **kwargs):
        self.base_url = base_url
        self.api_key = api_key
        self.timeout = kwargs.get('timeout', 180)

    def create_completion(self, model, messages, temperature, max_tokens, **kwargs):
        # 调用你的本地API
        response = requests.post(
            f"{self.base_url}/your-endpoint",
            json={
                # 根据你的API格式构造请求
                "prompt": messages[-1]["content"],
                "temp": temperature,
                "max_len": max_tokens
            },
            timeout=self.timeout
        )

        data = response.json()

        # 转换为OpenAI兼容格式
        return {
            "choices": [{
                "message": {
                    "content": data["your_response_field"]
                }
            }]
        }

    @property
    def chat(self):
        return self

    @property
    def completions(self):
        return self

    def create(self, **kwargs):
        return self.create_completion(**kwargs)
```

3. 修改 `src/translator.py` 和 `src/evaluator.py`，在 `__init__` 方法中：

```python
# 在导入部分
from src.deepseek_adapter import DeepSeekR1Client

# 在 __init__ 方法中替换客户端初始化
if self.provider_config.get('provider') == 'local_deepseek':
    # 使用自定义适配器
    self.client = DeepSeekR1Client(
        base_url=self.provider_config['base_url'],
        api_key=self.provider_config.get('api_key', 'sk-local'),
        timeout=self.provider_config.get('timeout', 180)
    )
else:
    # 使用OpenAI客户端
    from openai import OpenAI
    self.client = OpenAI(
        api_key=self.provider_config['api_key'],
        base_url=self.provider_config.get('base_url')
    )
```

## 配置说明

### 当前默认配置

系统已配置为默认使用本地 DeepSeek R1：

- **翻译模型**: `local-deepseek-translation` (本地DeepSeek R1)
- **评估模型**: `local-deepseek-eval` (本地DeepSeek R1)
- **端口**: 8060

### 模型配置文件

查看 `config/models.yaml`:

```yaml
providers:
  local_deepseek:
    api_key: "sk-local"
    base_url: "${LOCAL_DEEPSEEK_BASE_URL}"  # 从.env读取
    timeout: 180
    max_retries: 3

translation_models:
  default: "local-deepseek-translation"  # 默认使用本地

evaluation_models:
  default: "local-deepseek-eval"  # 默认使用本地
```

### 切换到云端API

如果需要切换回云端API，修改 `config/models.yaml`:

```yaml
translation_models:
  default: "gpt-4o-mini-translation"  # 改为使用OpenAI

evaluation_models:
  default: "gpt-4o-mini-eval"  # 改为使用OpenAI
```

## 启动应用

```bash
# 确保配置了本地端点
cat .env

# 启动应用
python app.py

# 访问
open http://localhost:8060
```

## 测试本地API连接

```bash
# 测试本地 DeepSeek R1 是否可访问
curl -X POST http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "deepseek-reasoner",
    "messages": [{"role": "user", "content": "Hello"}],
    "temperature": 0.1,
    "max_tokens": 100
  }'
```

## 常见问题

### Q: 启动时提示连接失败
A: 检查本地DeepSeek R1是否已启动，端口是否正确

### Q: 翻译/评估时报错
A:
1. 检查 `.env` 中的 `LOCAL_DEEPSEEK_BASE_URL` 是否正确
2. 查看 `logs/app.log` 日志文件定位问题
3. 如果接口不兼容，使用方案2自定义适配器

### Q: 如何查看详细日志
A: 查看 `logs/app.log` 文件，包含完整的请求和错误信息

## 性能优化建议

1. **本地部署优势**:
   - 无API调用费用
   - 更低延迟
   - 数据隐私保护

2. **推荐配置**:
   - 翻译: 本地 DeepSeek R1
   - 评估: 本地 DeepSeek R1
   - 对话重放: 可配置不同的本地模型

3. **超时设置**:
   - 本地部署建议 timeout: 180秒
   - 云端API建议 timeout: 60秒
