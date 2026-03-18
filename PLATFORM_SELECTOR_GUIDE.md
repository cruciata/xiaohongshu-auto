# 平台适配指南

这份文档帮助你快速找到各平台的正确 CSS 选择器。

## 📍 选择器查找步骤

1. 打开目标平台评论管理页面
2. 右键 → **检查** (Inspect element)
3. 在 DevTools 中查找对应元素
4. 复制选择器并替换脚本中的占位符

## 🔴 小红书 (Xiaohongshu)

### 后台 URL
```
https://www.xiaohongshu.com/notification
```

### 常用选择器

```python
# 评论列表容器
comments_container_selector = ".comment-list"

# 单条评论（未回复）
unreplied_comment_selector = ".feed-item[data-comment-status='unreplied']"

# 评论文本
comment_text_selector = ".comment-content"

# 评论者用户名
username_selector = ".feed-item-author"

# 回复按钮
reply_button_selector = ".feed-item-reply-btn"

# 回复输入框
reply_input_selector = ".reply-input textarea"

# 发送按钮
send_button_selector = ".reply-submit-btn"
```

### 调试技巧

- 在 DevTools Console 中运行:
  ```javascript
  // 检查是否找到元素
  document.querySelectorAll(".feed-item[data-comment-status='unreplied']").length
  // 返回数字代表找到几条未回复评论
  ```

---

## 🟡 抖音 (Douyin)

### 后台 URL
```
https://creator.douyin.com/creator-center/comment/all
```

### 常用选择器

```python
# 评论列表
comments_container_selector = ".comment-section"

# 单条评论（未回复状态通常用不同的类名）
unreplied_comment_selector = ".comment-item:not(.replied)"

# 评论文本
comment_text_selector = ".comment-text"

# 用户名
username_selector = ".user-name"

# 回复按钮
reply_button_selector = ".action-btn.reply"

# 输入框
reply_input_selector = "textarea.reply-textarea"

# 发送按钮
send_button_selector = ".btn.send"
```

---

## 🟢 快手 (Kuaishou)

### 后台 URL
```
https://cp.kuaishou.com/article/message
```

### 常用选择器

```python
# 评论列表
comments_container_selector = ".message-list"

# 单条评论
unreplied_comment_selector = ".message-item:not(.has-reply)"

# 评论文本
comment_text_selector = ".message-content"

# 用户名
username_selector = ".user-info .user-name"

# 回复按钮
reply_button_selector = ".msg-action-reply"

# 输入框
reply_input_selector = ".reply-input"

# 发送按钮
send_button_selector = ".btn-submit"
```

---

## 🟠 YouTube (生成式 AI 评论平台)

### 后台 URL
```
https://www.youtube.com/my_videos
```

### 常用选择器

```python
comments_container_selector = ".comments-section"
unreplied_comment_selector = ".comment"
comment_text_selector = ".comment-text"
reply_button_selector = ".reply-button"
reply_input_selector = "textarea[placeholder*='Reply']"
send_button_selector = "button[aria-label='Reply']"
```

---

## 🔍 通用选择器查找方法

### 方法 1: 直接 XPath (最精确)

```javascript
// 在 DevTools Console 中
$x("//div[@class='comment-item']")
```

### 方法 2: 组合选择器

如果元素没有唯一的 class，可以组合:

```python
# 组合选择器示例
unreplied_comment_selector = ".comment-list > .comment-item[data-status='pending']"

# 更复杂的选择器
reply_button_selector = ".comment-item .actions > button.reply:not(.disabled)"
```

### 方法 3: 测试选择器

使用脚本内的测试工具:

```python
from auto_responder_production import SelectorDebugger, XiaoHongShuAutomation
from playwright.async_api import async_playwright
import asyncio

async def test():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page()
        await page.goto("目标URL")
        
        # 测试选择器
        await SelectorDebugger.test_selector(page, ".your-selector")
        
        await browser.close()

asyncio.run(test())
```

---

## ⚙️ 动态选择器 (针对 React/Vue 应用)

某些现代网站使用随机 class 名 (如 `_abc123xyz_`)，这时需要用:

### 方法 1: data 属性
```python
# 如果元素有 data-testid
reply_button_selector = "[data-testid='reply-button']"
```

### 方法 2: 文本内容
```python
# 通过文本查找
reply_button_selector = "button:has-text('回复')"  # Playwright 支持
```

### 方法 3: 相对路径
```python
# 从稳定的容器查找
reply_button_selector = ".comment-item .reply-action"
```

---

## 🚨 常见问题

### Q: 选择器总是找不到元素？

**A:**
1. 检查页面是否完全加载 (等待网络请求完成)
2. 页面可能需要滚动才能加载评论
3. 某些元素是动态生成的，需要等待

修复脚本:
```python
# 在获取评论前
await self.page.wait_for_selector(".comment-item", timeout=10000)
```

### Q: 选择器在浏览器中有效，但脚本中不行？

**A:** 可能是 iframe 问题

```python
# 如果评论在 iframe 中
iframe = await self.page.frame_locator("iframe[name='comments']")
comments = await iframe.query_selector_all(".comment-item")
```

### Q: 怎么处理动态加载的页面？

**A:** 使用 Playwright 的等待机制

```python
# 等待网络空闲 (所有请求完成)
await self.page.goto(url, wait_until="networkidle")

# 或等待特定元素
await self.page.wait_for_selector(".comment-item", timeout=5000)
```

---

## 📋 选择器验证清单

复制粘贴这个检查列表，一个一个测试:

```python
selectors_to_test = {
    "评论容器": ".comment-list",
    "未回复评论": ".feed-item[data-status='unreplied']",
    "评论文本": ".comment-content",
    "用户名": ".feed-item-author",
    "回复按钮": ".reply-btn",
    "输入框": ".reply-input",
    "发送按钮": ".send-btn"
}

async def validate_selectors():
    for name, selector in selectors_to_test.items():
        found = await SelectorDebugger.test_selector(page, selector)
        print(f"{name}: {'✓' if found else '✗'} {selector}")
```

---

## 💾 保存你的选择器配置

一旦找到正确的选择器，建议保存到配置文件:

创建 `platform_config.json`:

```json
{
  "xiaohongshu": {
    "url": "https://www.xiaohongshu.com/notification",
    "comments_container": ".comment-list",
    "unreplied_comment": ".feed-item[data-comment-status='unreplied']",
    "comment_text": ".comment-content",
    "username": ".feed-item-author",
    "reply_button": ".feed-item-reply-btn",
    "reply_input": ".reply-input textarea",
    "send_button": ".reply-submit-btn"
  },
  "douyin": {
    "url": "https://creator.douyin.com/creator-center/comment/all",
    "comments_container": ".comment-section",
    ...
  }
}
```

然后在脚本中使用:

```python
with open("platform_config.json") as f:
    config = json.load(f)
    platform_config = config[platform_name]
```

---

## 🔗 资源链接

- [Playwright 选择器文档](https://playwright.dev/python/docs/selectors)
- [CSS 选择器参考](https://developer.mozilla.org/en-US/docs/Web/CSS/CSS_Selectors)
- [XPath 教程](https://developer.mozilla.org/en-US/docs/Web/XPath)

---

**提示**: 建议每个平台都在 `selectors.yaml` 中保存一份配置，这样升级脚本时不需要重新查找 ✨
