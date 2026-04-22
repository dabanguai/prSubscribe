# 调试模式使用指南

## 启用调试模式

### 方法一：修改 .env 文件

将 `.env` 文件中的 `DEBUG` 设置为 `true`：

```env
DEBUG=true
RELOAD=true
```

### 方法二：设置环境变量

在启动前设置环境变量：

**Windows PowerShell:**
```powershell
$env:DEBUG="true"
$env:RELOAD="true"
python run.py
```

**Linux/Mac:**
```bash
export DEBUG=true
export RELOAD=true
python run.py
```

## 调试模式特性

### 1. 详细日志输出

- ✅ 显示毫秒级时间戳
- ✅ 显示进程ID
- ✅ 记录请求参数和请求体
- ✅ 记录响应状态码和处理时间
- ✅ 自动记录配置信息

示例输出：
```
2026-04-09 10:30:45.123 | DEBUG    | src.api.main:log_requests:135 | 12345 | 📨 Incoming request: GET /api/health
2026-04-09 10:30:45.124 | DEBUG    | src.api.main:log_requests:136 | 12345 |    Query params: {}
2026-04-09 10:30:45.125 | DEBUG    | src.api.main:log_requests:152 | 12345 | 📤 Response: 200 (0.002s)
```

### 2. 自动重载

当代码发生变化时，服务器会自动重启，无需手动停止和启动。

### 3. 调试信息端点

访问以下端点查看系统配置和状态：

```bash
curl http://localhost:8000/api/debug/info
```

返回示例：
```json
{
  "debug_mode": true,
  "settings": {
    "app_name": "code-analysis-agent",
    "host": "0.0.0.0",
    "port": 8000,
    "reload": true,
    "openai_model": "qwen-plus",
    "git_default_branch": "main",
    "schedule_enabled": true,
    "database_echo": false,
    "feishu_longpoll_enabled": true,
    "feishu_mcp_enabled": false
  },
  "environment": {
    "python_version": "3.11.x",
    "platform": "win32"
  }
}
```

### 4. 响应头信息

调试模式下，所有响应都会包含 `X-Process-Time` 头，显示请求处理时间（秒）。

## 生产环境注意事项

⚠️ **重要提示：**

- 生产环境请务必设置 `DEBUG=false`
- 调试模式会暴露敏感信息和详细错误堆栈
- 调试模式性能较低，不适合生产使用

## 快速切换调试/生产模式

创建不同的环境文件：

**开发环境 (.env.dev):**
```env
DEBUG=true
RELOAD=true
DATABASE_URL=mysql+pymysql://root:123123@localhost:3306/code_analysis_dev
```

**生产环境 (.env.prod):**
```env
DEBUG=false
RELOAD=false
DATABASE_URL=mysql+pymysql://user:password@prod-server:3306/code_analysis
```

启动时指定环境文件：
```bash
# Windows
copy .env.dev .env
python run.py

# Linux/Mac
cp .env.dev .env
python run.py
```
