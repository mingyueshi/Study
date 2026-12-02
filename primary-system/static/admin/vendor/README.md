# 后台主题与统计图表资源

## Nova 主题

主题由 [requirements.txt](../../../requirements.txt) 固定到仓库内的 [Nova 0.6.7 wheel](../../../vendor/nova_django_admin_theme-0.6.7-py3-none-any.whl)。源码提交为 `359cb1ae66d386d213c36895c655a5de3a6eb8d1`，制品提交为 `2aab0704925a0b9ff19c14e92a4c26bc1df86253`，SHA-256 为 `7e04c3a1ac2c0c771a35034fa66be332b612e8dea0adb5c2fce2d6d87733a32c`。在系统目录执行 `.venv/bin/python scripts/check_nova_wheel.py` 可核对归档与安装摘要，加 `--repair` 从本地固定文件重装主题。

0.6.7 包含统一的右侧列表与日期筛选，以及基础表单组件更新；wheel 不含 Demo，主题无新增数据库迁移。导航图标使用本项目 `config/settings.py` 中的应用和模型映射，不依赖 Demo 配置。作文草稿保留原有的 `updated_at` 日期筛选；未配置 `date_hierarchy` 的模型不会自动增加年／月／日导航。部署时沿用宿主的 `collectstatic --noinput` 与静态缓存更新流程，无需导入演示数据。

## 首页图表

`chartjs/` 来自 Nova 官方仓库 `dist/vendor/charts/chartjs/`，随本系统保存，运行时无需联网或构建。

- Chart.js 4.6.1，已和 Nova 源码修订 `2e5dae463ca483bde08f938a79799e7ec889d5ef` 逐字节核对。 [Nova 图表资源](https://github.com/mingyueshi/django-nova-admin/tree/2e5dae463ca483bde08f938a79799e7ec889d5ef/dist/vendor/charts/chartjs)
- 保留 Chart.js 与内含颜色库的许可文本。图表只接收本系统后台按权限聚合的数据，不使用 Nova 静态演示的数据。

更新时整体替换脚本与许可文本，核对版本，并复查后台首页的图表、数据表与无脚本降级。
