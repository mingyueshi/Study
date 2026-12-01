# 后台主题与统计图表资源

## Nova 主题

主题由 [requirements.txt](../../../requirements.txt) 固定。上游提交 `2e5dae463ca483bde08f938a79799e7ec889d5ef` 下的 [0.6.1 wheel 与校验清单](https://github.com/mingyueshi/django-nova-admin/tree/2e5dae463ca483bde08f938a79799e7ec889d5ef/releases/django-theme/8bdad88) 对应 SHA-256 `7d64db5986d0c4c50425c0ce66319ab72b550c8b54ff082123b0b40409e15f9d`。在系统目录执行 `.venv/bin/python scripts/check_nova_wheel.py` 可核对安装记录中的地址和摘要。原环境若仍是其他 0.6.1 构建，加 `--repair` 只重装锁定的主题 wheel。

## 首页图表

`chartjs/` 来自 Nova 官方仓库 `dist/vendor/charts/chartjs/`，随本系统保存，运行时无需联网或构建。

- Chart.js 4.6.1，已和 Nova 源码修订 `2e5dae463ca483bde08f938a79799e7ec889d5ef` 逐字节核对。 [Nova 图表资源](https://github.com/mingyueshi/django-nova-admin/tree/2e5dae463ca483bde08f938a79799e7ec889d5ef/dist/vendor/charts/chartjs)
- 保留 Chart.js 与内含颜色库的许可文本。图表只接收本系统后台按权限聚合的数据，不使用 Nova 静态演示的数据。

更新时整体替换脚本与许可文本，核对版本，并复查后台首页的图表、数据表与无脚本降级。
