# 自媒体文案助手

本项目是一个 Windows 本地桌面应用，用来辅助小红书、抖音内容创作：

- 检索小红书、抖音热点榜单
- 根据本地图片生成基础识别信息
- 调用用户自配的大模型生成标题、文案、话题标签和发布建议
- 未配置大模型时，仍可输出本地模板草稿
- 支持打包为 `.exe`，本地双击运行

## 运行

```powershell
python -m pip install -r requirements.txt
python main.py
```

## 打包 EXE

```powershell
.\build_exe.ps1
```

生成文件：

```text
dist\MediaCopyAssistant\MediaCopyAssistant.exe
```

## 大模型配置

打开程序后进入“配置”页，填写：

- `Base URL`：兼容 OpenAI Chat Completions 的接口地址，例如 `https://api.openai.com/v1`
- `API Key`：用户自己的模型服务密钥
- `模型名`：例如 `gpt-4o-mini`，也可以填其他兼容视觉输入的模型

图片识别会优先使用视觉模型。如果模型不支持图片输入，程序会回退到本地图片尺寸、明暗、色调分析，并继续生成模板草稿。

## 热点接口

默认抖音热点接口使用 `https://v2.xxapi.cn/api/douyinhot`。

小红书公开热榜数据源不稳定，默认预留 `https://api-hot.imsyy.top/xiaohongshu`，也可以配置 TikHub Key。填写 `TikHub Key` 后，程序会调用：

```text
https://api.tikhub.io/api/v1/xiaohongshu/web_v2/fetch_hot_list
```

如果第三方接口变更或不可用，可在配置页替换为新的 JSON 接口。程序会尝试从 `data/result/items/list` 等常见字段中自动识别榜单。

## 项目结构

```text
main.py                 程序入口
src/app.py              Tkinter 桌面界面
src/config.py           本地配置读写
src/hotlists.py         热点榜单抓取与归一化
src/image_analysis.py   图片基础识别
src/llm_client.py       OpenAI-compatible 大模型调用
src/copywriter.py       文案生成逻辑
build_exe.ps1           Windows EXE 打包脚本
```

## 合规说明

本工具只做内容辅助和公开/用户配置接口的数据读取，不自动发布内容。热点和文案结果应由用户人工确认后再使用，避免虚假承诺、夸大宣传或搬运他人内容。
