# 快速启动指南 (Quick Start Guide)

5 分钟即可启动社交媒体自动回复系统！

## ⏱️ 第 0 分钟：前置检查

### 检查清单

- [ ] 已安装 Python 3.8+ (检查: `python --version`)
- [ ] 已安装 Ollama (检查: `ollama --version`)
- [ ] 有可用的 GPU 或至少 16GB 内存
- [ ] 网络连接正常

### 快速验证

```powershell
# PowerShell 窗口
python --version
ollama --version
```

## ⏱️ 第 1 分钟：下载并配置项目

```powershell
# 进入项目目录
cd c:\Users\Administrator\.openclaw\workspace\social-media-comment-auto-responder

# 安装依赖 (首次)
pip install -r requirements.txt

# 下载浏览器驱动 (首次)
python -m playwright install chromium
```

## ⏱️ 第 2 分钟：启动 Ollama

**打开新的 PowerShell 窗口，运行：**

```powershell
# 启动 Ollama 服务
ollama serve

# 如果这是第一次，可能会自动加载模型
# 如果没有自动加载，另开一个窗口运行:
ollama pull qwen:7b
```

等待看到:
```
listening on 127.0.0.1:11434
```

## ⏱️ 第 3 分钟：验证设置

**原来的 PowerShell 窗口，运行：**

```powershell
# 进入项目目录
cd c:\Users\Administrator\.openclaw\workspace\social-media-comment-auto-responder

# 测试 AI 功能 (调试模式)
python auto_responder_production.py debug

# 你会看到:
# ✓ Ollama 服务正常
# ✓ 模型已加载
# 【评论】这个产品多少钱？
# 意图: price_inquiry
# 模板回复: 已私信，请查收～
```

## ⏱️ 第 4 分钟：修改 CSS 选择器 (首次需要)

> **如果你只是想快速测试，可以跳过这步**

1. 打开 `auto_responder_production.py`
2. 搜索 `# TODO: 根据实际网页修改`
3. 根据 [PLATFORM_SELECTOR_GUIDE.md](PLATFORM_SELECTOR_GUIDE.md) 更新选择器

或者使用选择器验证工具:

```powershell
python selector_validator.py
# 选择: 1 (交互式查找)
```

## ⏱️ 第 5 分钟：启动！

```powershell
python auto_responder_production.py

# 输出应该是:
# ======================================================================
# 社交媒体自动回复系统 v1.0
# 基于 Playwright + 本地 Ollama AI
# ======================================================================
#
# [1/3] 初始化 Ollama AI 客户端...
# ✓ Ollama 服务正常
#
# [2/3] 初始化浏览器自动化...
# ✓ 浏览器已初始化
#
# [3/3] 启动监控循环...
# 首次运行，请手动扫码登录
```

**此时浏览器会打开，扫码登录！** 

> 一旦登录成功，之后每次启动都会自动保持登录状态

### EXE 交互启动（无需 bat）

现在 `auto_responder.exe` 已内置参数交互：

- 双击 `dist\\auto_responder.exe`（不带参数）会自动提示输入：检查间隔、最近小时、每轮最多回复数等。
- 命令行也可主动触发交互：

```powershell
.\dist\auto_responder.exe --interactive
```

- 若你传了命令行参数，则按参数直接运行（不进入交互）：

```powershell
.\dist\auto_responder.exe --interval-minutes 5 --recent-hours 2 --max-replies 3
```

---

## 🎯 常见问题速查

### "找不到 python 命令"

```powershell
# 使用完整路径
& "$env:USERPROFILE\AppData\Local\Programs\Python\Python312\python.exe" auto_responder_production.py

# 或重新安装 Python，勾选 "Add Python to PATH"
```

### "Ollama 连接失败"

```powershell
# 检查 Ollama 是否运行
Get-Process ollama

# 或尝试重新启动
ollama serve

# 或检查端口
netstat -ano | findstr :11434
```

### "playwright install 失败"

```powershell
# 推荐方案：使用 python -m（最稳定）
python -m playwright install chromium

# 或带依赖安装
python -m playwright install chromium --with-deps

# 如果上面都失败，可以尝试
set PLAYWRIGHT_EXECUTABLE_PATH=C:\path\to\chromium.exe
```

### "页面加载超时"

这通常不是问题，脚本会自动跳过并继续。或者：

```powershell
# 检查网络
ping creator.xiaohongshu.com

# 或改用代理
```

---

## 📊 系统运行示意

```
【第 1 次检查】- 2024-01-15 14:30:45
  导航到: https://www.xiaohongshu.com/notification
  ✓ 页面加载成功
  ✓ 找到 3 条未回复的评论
  
  处理评论 [1/3]
    用户: 小王子
    内容: 这个产品多少钱？
    意图识别: price_inquiry
    生成回复: 已私信，请查收～
    ✓ 评论回复成功
  
  处理评论 [2/3]
    用户: 李四
    内容: 太棒了！爱死了！
    意图识别: praise
    生成回复: 感谢亲的支持！😊
    ✓ 评论回复成功
  
  处理评论 [3/3]
    用户: 王五
    内容: 怎么使用这个产品？
    意图识别: question
    生成回复: 感谢提问，稍后给你详细回复哦~
    ✓ 评论回复成功
  
  等待 300 秒进行下一次检查...

【第 2 次检查】- 2024-01-15 14:35:45
  ...
```

---

## 🛑 如何停止

```powershell
# 在运行脚本的 PowerShell 中
# 按 Ctrl+C

^C
用户中断
✓ 资源已清理
```

---

## 💾 重要文件说明

| 文件 | 说明 |
|------|------|
| `auto_responder_production.py` | 主程序（生产版） |
| `selector_validator.py` | CSS 选择器验证工具 |
| `config.yaml` | 配置文件（高级用户） |
| `auto_responder.log` | 详细日志 |
| `.xiaohongshu_auto_responder/` | 浏览器数据（Cookie/缓存） |

---

## 🚀 下一步

1. **修改选择器** (如果需要给其他平台)
   - 参考 [PLATFORM_SELECTOR_GUIDE.md](PLATFORM_SELECTOR_GUIDE.md)

2. **自定义 AI 提示词**
   - 编辑 `auto_responder_production.py` 中的 `system_prompt`

3. **支持多账号**
   - 为每个账号创建不同的 `user_data_dir`

4. **定时任务**（可选）
   - Windows 任务调度器定时运行脚本
   - 详见 [SCHEDULING.md](SCHEDULING.md)

---

## 📞 需要帮助？

检查日志文件：
```powershell
# 查看详细日志
Get-Content auto_responder.log -Tail 50

# 或在记事本中打开
notepad auto_responder.log
```

---

## ✅ 成功标志

当你看到这些日志时，说明系统运行正常：

```
✓ Ollama 服务正常
✓ 浏览器已初始化
✓ 开始监控评论
✓ 找到 X 条未回复的评论
✓ 评论回复成功
```

---

**祝你使用愉快！🚀**

有任何问题，查看详细文档：
- 📖 [README.md](README.md) - 完整文档
- 🔍 [PLATFORM_SELECTOR_GUIDE.md](PLATFORM_SELECTOR_GUIDE.md) - 选择器查找
- ⚙️ [config.yaml](config.yaml) - 配置参数
