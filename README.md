# 📚 Study · 多学段学习系统仓库

每个学习系统独立一个目录：入口页面 + 数据 + 逻辑 + 测试，互不依赖、可单独拷走使用。

## 🖥 现有系统

| 目录 | 系统 | 面向 | 状态 |
|---|---|---|---|
| [`primary-system/`](primary-system/) | 乐学堂统一系统 | 多年级、多账号、多教材、多学科 | 数据库、Nova 后台、个人进度、开放词库与统一查字查词、历史与地理专题、天文探索、文学常识、科学实验室、未解之谜研究所、人类起源 |

原 `personal-learning` 已迁至 AI 中控台的「学习模块」，包含英文学习、AI 学习、开发命令和语言与框架。[打开工作台学习模块](http://127.0.0.1:4317/?learning=home) · [迁移旧学习记录](personal-learning/README.md)。

快速开始：

- 乐学堂统一系统可在 [`primary-system/`](primary-system/) 运行 `python3.12 bootstrap.py --serve`。目录自带离线基础包和 296 道可练题，详见[本地运行](primary-system/README.md#本地运行)。
- 小学课程维护：教材、专题、素材、生成命令和测试见[小学课程文件源](primary-system/content_sources/README.md)。

原 `primary/` 双击离线版已归档，可从 Git 修订 `fb47d0b` 下恢复。小学课程统一在 `primary-system/` 使用和维护。

## 🚧 学段规划

| 规划目录 | 学段 | 状态 |
|---|---|---|
| `junior/` | 初中 | 🚧 规划中 |
| `senior/` | 高中 | 🚧 规划中 |
| `university/` | 大学 | 🚧 规划中 |

> 命名约定：每个系统一个顶层目录，目录名用系统标识（如 primary-system）；面向某学段的系统可在根 README 的表格登记。

## 🧭 新系统的建议做法

1. 复制现有系统作为起点（架构已验证：页面 + 数据 + 逻辑分离，离线可用，语音模块 `speech.js` 可直接复用）；
2. 替换数据文件（`*-data.js`），调整内容与难度；
3. 在本 README 的表格登记入口，并为数据文件补一套 `test/`。

## 🧪 数据质量保障

小学版在 `primary-system/` 运行 `make test-content-sources`、`make test-frontend` 和 `make test`。
