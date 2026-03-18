# 项目文件总览

社交媒体自动回复系统的完整文件说明。

## 📁 项目结构

```
social-media-comment-auto-responder/
│
├── 📄 主程序
│   ├── auto_responder_production.py  ⭐ 生产级脚本 (main)
│   ├── main.py                        异步框架版本
│   ├── examples.py                    完整使用示例
│   └── selector_validator.py          CSS 选择器验证工具
│
├── 📚 核心模块
│   ├── ollama_client.py               Ollama AI 客户端
│   ├── playwright_handler.py          Playwright 自动化处理
│   ├── intent_parser.py               意图识别和回复生成
│   └── config.yaml                    配置文件
│
├── 📖 文档 (重要!)
│   ├── README.md                      ⭐ 完整文档
│   ├── QUICK_START.md                 ⭐ 5分钟快速开始
│   ├── PLATFORM_SELECTOR_GUIDE.md     各平台选择器指南
│   ├── MONETIZATION_STRATEGY.md       变现和商业方案
│   └── PROJECT_FILES.md               本文件
│
├── 📦 依赖
│   └── requirements.txt               Python 依赖列表
│
└── 📊 数据 (运行时生成)
    ├── auto_responder.log             详细日志
    ├── selector_validation.json       选择器验证结果
    ├── screenshots/                   调试截图
    └── .xiaohongshu_auto_responder/   浏览器数据 (Cookie等)

```

---

## 🎯 文件详细说明

### 主程序文件

#### `auto_responder_production.py` ⭐ **推荐使用**

**这是你应该直接运行的文件！**

```bash
python auto_responder_production.py        # 正常运行
python auto_responder_production.py debug  # 调试模式
```

- 包含完整的 Ollama 客户端
- 包含完整的 Playwright 自动化
- 包含主监控循环
- 随机延迟防反爬
- 详细日志和异常处理
- **包含大量 CSS 选择器占位符注释** (方便定制)

**代码量**: ~1000 行
**依赖**: playwright, requests

#### `main.py`

模块化版本 (推荐学习)

- 分离 Ollama、Playwright、意图解析为独立类
- 更容易测试和扩展
- 更容易理解架构

**使用场景**: 你想要理解系统设计，或者需要修改底层逻辑

#### `examples.py`

6 个完整使用示例

```bash
python examples.py
```

可选示例:
1. 基础 Ollama 调用
2. Playwright 浏览器导航
3. 意图解析
4. 完整工作流
5. 模拟监控循环 ✅ 推荐先试这个
6. 自定义 AI 提示词

#### `selector_validator.py`

CSS 选择器验证和测试工具

```bash
python selector_validator.py              # 交互菜单
python selector_validator.py interactive  # 交互式查找
python selector_validator.py batch        # 批量验证
python selector_validator.py ai           # 测试 AI
```

**功能:**
- 打开浏览器让你手动测试选择器
- 批量验证多个平台
- 测试 AI 意图识别

---

### 核心模块

#### `ollama_client.py`

Ollama 本地 AI 客户端

**主要类:**
- `OllamaAIClient`: 调用 Ollama API

**主要方法:**
- `check_ollama_health()`: 检查服务
- `identify_intent()`: 识别意图
- `generate_reply()`: 生成回复
- `batch_analyze()`: 批量分析

**使用示例:**
```python
from ollama_client import OllamaAIClient

client = OllamaAIClient()
intent, reason, _ = client.identify_intent("多少钱？", "...")
reply = client.generate_reply("多少钱？", intent)
```

#### `playwright_handler.py`

Playwright 浏览器自动化

**主要类:**
- `PlaywrightHandler`: 浏览器操作

**主要方法:**
- `initialize()`: 初始化浏览器
- `login_with_qrcode()`: 二维码登录
- `navigate_to_comments()`: 导航到评论页
- `get_comments()`: 获取评论列表
- `reply_to_comment()`: 发送回复
- `refresh_page()`: 刷新页面

**使用示例:**
```python
from playwright_handler import PlaywrightHandler

handler = PlaywrightHandler(platform="xiaohongshu")
await handler.initialize()
comments = await handler.get_comments()
```

#### `intent_parser.py`

意图识别和回复生成

**主要类:**
- `IntentParser`: 意图识别
- `ResponseGenerator`: 回复生成

**使用示例:**
```python
from intent_parser import IntentParser, ResponseGenerator

parser = IntentParser(rules)
generator = ResponseGenerator(ai_client, parser)
result = generator.process_comment(comment)
```

#### `config.yaml`

配置文件 (高级用户)

包含:
- Ollama 连接配置
- 平台信息
- 监控设置
- 登录配置
- 意图识别规则
- 回复模板
- CSS 选择器
- 日志配置

---

### 📖 文档文件

#### `README.md` ⭐ **首先阅读**

完整的项目文档，包括:
- 项目介绍
- 核心特性
- 前置要求
- 快速开始
- 配置调整
- 代码说明
- 故障排查
- 市场应用场景
- 定价建议

#### `QUICK_START.md` ⭐ **第二阅读**

5 分钟快速启动指南

按步骤:
1. 前置检查
2. 安装依赖
3. 启动 Ollama
4. 验证设置
5. 修改选择器
6. 启动系统

包含常见问题速查表

#### `PLATFORM_SELECTOR_GUIDE.md` 🔍 **需要时查阅**

各个平台的 CSS 选择器指南

包括:
- 小红书、抖音、快手、YouTube 的选择器
- 如何查找正确的选择器
- 常见问题和解决方案
- 通用选择器查找方法
- 动态选择器处理

#### `MONETIZATION_STRATEGY.md` 💰 **商业应用**

变现和商业策略

包括:
- 市场分析
- 定价策略
- 销售文案
- 营销渠道
- 增长策略
- 预计收入模型
- 竞争分析

#### `PROJECT_FILES.md`

本文件。项目文件的总览和说明。

---

### 📦 依赖和配置

#### `requirements.txt`

Python 依赖列表

```
playwright==1.40.0      # 浏览器自动化
pyyaml==6.0.1          # YAML 配置文件
requests==2.31.0       # HTTP 请求 (调用 Ollama API)
python-dotenv==1.0.0   # 环境变量 (可选)
```

**安装:**
```bash
pip install -r requirements.txt
playwright install chromium
```

---

## 🚀 如何选择使用哪个文件？

### 场景 1: 我想立即启动系统

**使用: `auto_responder_production.py`**

```bash
python auto_responder_production.py
```

### 场景 2: 我想学习代码架构

**使用: `main.py` + `examples.py`**

```bash
python examples.py
# 选择示例 5: 模拟监控循环
```

### 场景 3: 我不确定 CSS 选择器是否正确

**使用: `selector_validator.py`**

```bash
python selector_validator.py
# 选择: 1 (交互式)
```

### 场景 4: 我想测试 AI 功能

**使用: `examples.py`**

```bash
python examples.py
# 选择: 6 (自定义 AI 提示词)
```

或直接运行 `auto_responder_production.py debug`

### 场景 5: 我需要定制化修改

**阅读: `main.py` + 各个模块**

- `ollama_client.py` - 修改 AI 提示词
- `playwright_handler.py` - 修改浏览器操作
- `intent_parser.py` - 修改回复逻辑
- `config.yaml` - 修改配置

---

## 📊 代码阅读顺序建议

如果你是初学者:

1. 先看 `README.md` - 理解整体概念
2. 再看 `QUICK_START.md` - 快速上手
3. 运行 `examples.py` - 感受代码效果
4. 阅读 `main.py` - 理解架构
5. 深入 `auto_responder_production.py` - 学习细节

如果你是开发者:

1. 看 `config.yaml` - 理解配置
2. 看 `main.py` - 理解架构
3. 看各个模块 (`ollama_client.py` 等)
4. 看 `auto_responder_production.py` - 生产实现
5. 根据需要修改

---

## 🛠️ 常见修改任务

### 任务 1: 改变 Ollama 模型

**文件**: `auto_responder_production.py`

```python
ai_client = OllamaAIClient(
    base_url="http://localhost:11434",
    model="qwen2.5:7b"  # 改这里
)
```

### 任务 2: 改变监控间隔

**文件**: `auto_responder_production.py`

```python
await automation.monitoring_loop(check_interval=300)  # 改这里 (秒)
```

### 任务 3: 改变 CSS 选择器

**文件**: `auto_responder_production.py`

搜索 `# TODO: 根据实际网页修改` 然后改变选择器

或使用 `python selector_validator.py` 验证

### 任务 4: 改变 AI 回复风格

**文件**: `ollama_client.py`

编辑 `get_ai_response()` 中的 `system_prompt`

### 任务 5: 支持新的平台

**文件**: `auto_responder_production.py`

在 `_login_*_qrcode()` 中添加新平台的登录逻辑

---

## 📈 文件大小参考

| 文件 | 行数 | 功能 |
|------|------|------|
| auto_responder_production.py | ~1000 | ⭐ 生产版 |
| main.py | ~700 | 模块化版 |
| examples.py | ~450 | 示例代码 |
| ollama_client.py | ~350 | AI 客户端 |
| playwright_handler.py | ~450 | 浏览器 |
| intent_parser.py | ~300 | 意图识别 |
| selector_validator.py | ~400 | 验证工具 |
| **总代码量** | ~**3600** | **生产就绪** |

---

## ✅ 质量检查清单

部署前检查:

- [ ] 已安装所有依赖 (`pip install -r requirements.txt`)
- [ ] 已下载 Playwright 驱动 (`playwright install chromium`)
- [ ] 已启动 Ollama 服务 (`ollama serve`)
- [ ] 已测试选择器 (`python selector_validator.py`)
- [ ] 已测试 AI 功能 (`python examples.py` → 示例 6)
- [ ] 已测试监控循环 (`python examples.py` → 示例 5)
- [ ] 已检查日志文件没有错误 (`auto_responder.log`)

---

## 🎓 学习资源

### 相关文档

- Playwright 官方文档: https://playwright.dev/python/
- Ollama 官方文档: https://github.com/ollama/ollama
- CSS 选择器参考: https://developer.mozilla.org/zh-CN/docs/Web/CSS/CSS_Selectors

### 相关教程

- 本项目的 QUICK_START.md 和 README.md
- PLATFORM_SELECTOR_GUIDE.md 中的选择器教程
- examples.py 中的 6 个代码示例

---

## 🤝 贡献和反馈

如果你有改进建议:

1. **错误报告**: 检查 `auto_responder.log` 并提供完整错误信息
2. **功能建议**: 详细描述你的用例
3. **代码改进**: Fork 或提 PR

---

## 📝 版本历史

```
v1.0 (2024-01-15)
  ✅ 完成核心功能
  ✅ 支持小红书、抖音、快手
  ✅ 本地 Ollama AI 集成
  ✅ 完整的选择器验证工具
  ✅ 详细文档和示例

计划 v1.1
  🔄 支持更多平台
  🔄 Web UI 控制面板
  🔄 云托管版本
  🔄 多账号管理
```

---

## 🎯 总结

**快速开始:**
```bash
# 1. 安装依赖
pip install -r requirements.txt
playwright install chromium

# 2. 启动 Ollama (新窗口)
ollama serve

# 3. 运行系统
python auto_responder_production.py
```

**主要文件:**
- 运行: `auto_responder_production.py`
- 学习: `examples.py` + `main.py`
- 文档: `README.md` + `QUICK_START.md`
- 验证: `selector_validator.py`

**需要帮助?**
- 查看 `README.md` 的故障排查
- 查看 `QUICK_START.md` 的常见问题
- 查看 `auto_responder.log` 的详细日志

---

**祝你使用愉快！** 🚀
