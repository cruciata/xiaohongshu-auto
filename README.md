# 社交媒体自动回复系统

基于 Python + Playwright + 本地 Ollama AI 的自动化评论回复系统。零成本运行，为商户节省 24 小时守手机的人力。

## 🎯 核心特性

- **持久化登录**: 使用 `launch_persistent_context` 保存浏览器状态，一次扫码永久免登
- **本地 AI 驱动**: 调用本地 Ollama (Qwen2.5-7B) 生成自然回复，零成本、零隐私泄露
- **反爬虫保护**: 随机延迟 2-5 秒，模拟真人操作，降低被检测风险
- **适配多平台**: 小红书、抖音、快手等，通过修改选择器快速适配
- **完善的日志**: 每条评论处理都有详细记录，便于问题排查

## 📋 前置要求

### 硬件
- 本地运行的 Ollama 服务 (至少 7GB 显存或 16GB 内存)

### 软件
- Python 3.8+
- Ollama 已启动并加载模型

## 🚀 快速开始

### 1. 环境准备

```bash
# 安装 Python 依赖
pip install -r requirements.txt

# 下载浏览器驱动 (首次自动)
playwright install chromium
```

### 2. 启动 Ollama

```bash
# 终端 1: 启动 Ollama 服务
ollama serve

# 终端 2: 下载/加载模型 (首次需要)
ollama pull qwen:7b
# 或用更新的
ollama pull qwen2.5:7b
```

### 3. 运行脚本

```bash
# 正常模式
python auto_responder_production.py

# 调试模式 (测试 AI 功能)
python auto_responder_production.py debug
```

### 4. 首次使用流程

1. 脚本启动后，浏览器会打开小红书登录页
2. **手动扫码登录**
3. 脚本完成登录后，会自动进入循环
4. 之后每次启动，脚本会直接使用保存的登录状态

> **重要**: 如果需要切换账号，删除 `~/.xiaohongshu_auto_responder` 目录后重新运行

## 🔧 配置调整

### 修改检查间隔

编辑 `auto_responder_production.py` 最后：

```python
# 改为其他秒数 (下面是 300 秒 = 5 分钟)
await automation.monitoring_loop(check_interval=300)
```

### 修改 AI 模型

```python
ai_client = OllamaAIClient(
    base_url="http://localhost:11434",
    model="qwen2.5:7b"  # 改为其他模型
)
```

## 🎨 核心代码部分说明

### 1. CSS 选择器定制

脚本中有大量 **占位符注释** 指出需要修改的地方：

```python
# TODO: 根据实际网页修改
reply_button_selector = ".reply-btn"  # 改为实际的选择器
reply_input_selector = ".reply-input"
send_button_selector = ".send-btn"
```

**如何找到正确的选择器:**

1. 在 Chrome/Edge 中打开评论页面
2. 右键 → 检查 (Inspect)
3. 找到对应元素的 CSS 类或 ID
4. 在脚本中替换选择器

### 2. Ollama API 调用

```python
def get_ai_response(self, comment_text: str) -> Optional[str]:
    """
    调用本地 Ollama API 获取回复
    
    - 接收评论文本
    - 发送到 http://localhost:11434/api/generate
    - 模型自动识别意图并生成回复
    - 返回生成的文本
    """
```

### 3. 主循环流程

```
每 5 分钟:
  1. 导航到评论页面
  2. 获取所有"未回复"评论
  3. 对每条评论:
     - 调用 AI 识别意图
     - 生成回复内容
     - 点击回复按钮
     - 填入回复 (加随机延迟)
     - 发送
  4. 等待 5 分钟后继续
```

## 📊 日志说明

脚本会输出两份日志：

- **控制台**: 实时显示正在进行的操作 (INFO 级别)
- **auto_responder.log**: 详细日志文件包括 DEBUG 信息

日志格式:
```
2024-01-15 14:30:45 - AutoResponder - [INFO] - 找到 3 条未回复的评论
2024-01-15 14:30:46 - AutoResponder - [DEBUG] - 评论 [1/3]: 天哪，太棒了！
```

## 🛠️ 故障排查

### Ollama 连接失败

```
✗ Ollama 服务无法连接 (http://localhost:11434)
  请运行: ollama serve
```

**解决方案:**
1. 打开新终端窗口
2. 运行 `ollama serve`
3. 等待 "listening on 127.0.0.1:11434"

### 选择器无法匹配

日志会显示:
```
✗ 未找到回复按钮，尝试直接定位输入框
✗ 未找到输入框 '.reply-input'
这是一个占位符选择器，请检查实际网页源码
```

**解决方案:**
1. 运行脚本进入调试模式: `python auto_responder_production.py debug`
2. 手动检查评论页面源码
3. 在脚本中找到对应的 `# TODO` 注释
4. 替换为正确的选择器

### 页面加载超时

可能是网络问题，脚本会自动跳过本次循环并继续

## 💡 使用建议

### 市场应用场景

1. **电商商户**: 自动回复"多少钱"、"有现货吗"等常见问题
2. **知识创作者**: 回复"怎么做"、"在哪里学"等提问
3. **美妆/服饰博主**: 用自然的语气回复夸奖和工作询问
4. **小红书/抖音运营**: 批量管理多个账号的评论回复

### 定价策略

- **个人商户版**: ¥99/月 (1 个账号，AI 调用无限制)
- **中小商户版**: ¥299/月 (3 个账号)
- **企业版**: ¥599/月 (10 个账号，专业支持)

**卖点强调:**
- "节省 1 个专职员工的成本 (年薪 5-8 万)"
- "24 小时宝宝，永不下线"
- "回复比机器人更温暖，比手工更稳定"
- "零隐私泄露，所有 AI 计算本地完成"

## 🔒 隐私安全

所有 AI 调用都在本地完成:
- ✅ 评论文本不上传云端
- ✅ 不依赖任何第三方 API
- ✅ 完全可控，100% 隐私安全

## 📝 进阶定制

### 自定义 AI 提示词

编辑 `OllamaAIClient.get_ai_response()` 中的 `system_prompt`:

```python
system_prompt = """修改这里的提示词...
你可以定制 AI 的回复风格、语气等"""
```

### 支持多平台

修改 `main()` 中的 `platform_url`:

```python
automation = XiaoHongShuAutomation(
    platform_url="https://creator.douyin.com/creator-center/comment/all"  # 抖音
)
```

### 批量处理多账号

创建多个 `XiaoHongShuAutomation` 实例，分别保存不同的 `user_data_dir`

## 📞 支持

遇到问题？检查：
1. Ollama 是否运行 (`ollama serve`)
2. 浏览器选择器是否正确
3. 网络连接是否正常
4. 查看详细日志: `auto_responder.log`

## 📄 许可证

MIT License - 可自由使用和修改

---

**祝你使用愉快！有任何问题欢迎 feedback！** 🚀
