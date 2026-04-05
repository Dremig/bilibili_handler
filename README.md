# bilibili_handler

一个可网页使用、可 Docker 部署的 Bilibili 下载小项目。

支持：
- 输入 `BV号` / `av号` / 完整视频 URL
- 下载视频封面
- 下载视频文件
- 仅查看视频元信息（不下载）

## 1. 本地运行（Web）

要求：
- Python 3.9+

安装并启动：

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

浏览器打开：

```text
http://127.0.0.1:8000
```

### Web 使用说明

- 在输入框填 `BV号 / av号 / 链接`
- 选择模式：`封面+视频` / `仅封面` / `仅视频` / `仅信息`
- 可选粘贴 `cookies.txt` 内容（用于会员或登录可见视频）
- 处理完成后页面会给出下载链接

下载文件默认在 `./downloads_web/<任务ID>/` 下。

## 2. Docker 部署

在项目根目录执行：

```bash
docker compose up --build -d
```

访问：

```text
http://127.0.0.1:8000
```

停止服务：

```bash
docker compose down
```

说明：
- 容器内已安装 `ffmpeg`（用于音视频合并）
- `docker-compose.yml` 已将本地 `./downloads_web` 挂载到容器，下载结果可持久化

## 3. CLI 用法（保留）

基本命令：

```bash
python bili_downloader.py <BV号|av号|URL>
```

示例：

```bash
# 下载封面 + 视频（默认）
python bili_downloader.py BV1xx411c7mD

# 只下载封面
python bili_downloader.py BV1xx411c7mD --cover-only

# 只下载视频
python bili_downloader.py https://www.bilibili.com/video/BV1xx411c7mD --video-only

# 指定输出目录
python bili_downloader.py av170001 -o ./my_downloads

# 仅查看信息，不下载
python bili_downloader.py BV1xx411c7mD --info
```

可选 cookies 文件：

```bash
python bili_downloader.py BV1xx411c7mD --cookie-file /path/to/cookies.txt
```

## 4. 注意事项

- 请仅下载你有权使用的内容，并遵守 Bilibili 与当地法律法规。
- 若视频下载失败，优先检查：网络、cookies、视频可见权限、地区限制。
