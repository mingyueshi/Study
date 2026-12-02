# 后台主题与统计图表资源

## Nova 主题

主题由 [requirements.txt](../../../requirements.txt) 固定到仓库内的 [Nova 0.6.3 wheel](../../../vendor/nova_django_admin_theme-0.6.3-py3-none-any.whl)。源码提交为 `a3de37edcb635fb8bb760fee4ff92ef75faf9831`，制品提交为 `b05e46812b61b7211d8e62a3cd1203d3680a28a9`，SHA-256 为 `bed866e06b6d5432fc7ae720fc8d5def260ee902ee3b0ad38a02695324d1347b`。在系统目录执行 `.venv/bin/python scripts/check_nova_wheel.py` 可核对归档与安装摘要，加 `--repair` 从本地固定文件重装主题。

0.6.3 沿用 0.6.2 的主题布局，主要更新上游 Demo 与分发校验；wheel 不含 Demo，主题无新增数据库迁移。部署时沿用宿主的 `collectstatic --noinput` 与静态缓存更新流程，无需导入演示数据。

## 首页图表

`chartjs/` 来自 Nova 官方仓库 `dist/vendor/charts/chartjs/`，随本系统保存，运行时无需联网或构建。

- Chart.js 4.6.1，已和 Nova 源码修订 `2e5dae463ca483bde08f938a79799e7ec889d5ef` 逐字节核对。 [Nova 图表资源](https://github.com/mingyueshi/django-nova-admin/tree/2e5dae463ca483bde08f938a79799e7ec889d5ef/dist/vendor/charts/chartjs)
- 保留 Chart.js 与内含颜色库的许可文本。图表只接收本系统后台按权限聚合的数据，不使用 Nova 静态演示的数据。

更新时整体替换脚本与许可文本，核对版本，并复查后台首页的图表、数据表与无脚本降级。
