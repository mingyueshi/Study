# 后台主题与统计图表资源

## Nova 主题

主题由 [requirements.txt](../../../requirements.txt) 固定到仓库内的 [Nova 0.7.0 wheel](../../../vendor/nova_django_admin_theme-0.7.0-py3-none-any.whl)。源码提交为 `d53bd9b21baebeab523c0e8679ee42e278724617`，制品提交为 `aa0324dbbd85c27e0206299bbe0484bd146159e1`，SHA-256 为 `5fdba78003d906fac75c2237b8bd0cffadf14cd908c9461227a9848222a96a76`。在系统目录执行 `.venv/bin/python scripts/check_nova_wheel.py` 可核对归档与安装摘要，加 `--repair` 从本地固定文件重装主题。

0.7.0 支持按用户调整侧栏菜单的名称和同级顺序；wheel 不含 Demo，主题无新增数据库迁移。导航图标使用本项目 `config/settings.py` 中的应用和模型映射，不依赖 Demo 配置。作文草稿保留原有的 `updated_at` 日期筛选；未配置 `date_hierarchy` 的模型不会自动增加年／月／日导航。部署时沿用宿主的 `collectstatic --noinput` 与静态缓存更新流程，无需导入演示数据。

## 首页图表

`chartjs/` 来自 Nova 官方仓库 `dist/vendor/charts/chartjs/`，随本系统保存，运行时无需联网或构建。

- Chart.js 4.6.1，已和 Nova 源码修订 `2e5dae463ca483bde08f938a79799e7ec889d5ef` 逐字节核对。 [Nova 图表资源](https://github.com/mingyueshi/django-nova-admin/tree/2e5dae463ca483bde08f938a79799e7ec889d5ef/dist/vendor/charts/chartjs)
- 保留 Chart.js 与内含颜色库的许可文本。图表只接收本系统后台按权限聚合的数据，不使用 Nova 静态演示的数据。

更新时整体替换脚本与许可文本，核对版本，并复查后台首页的图表、数据表与无脚本降级。
