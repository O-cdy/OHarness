# admin

平台管理入口在壳侧栏底部，不是侧栏里的一个产品。

`index.html` 由 `python src/write_shell.py` 根据 `src/admin.html` 写出。页面内联 static 共享产物和 admin-kit，提供平台概览、只读资产目录、系统能力，以及产品运营 iframe。本机端口和令牌只读 `../.oharness/runtime.js`。它不改产品库。边界见 ADR 0010。

系统能力页读控制面。服务未启动或未配置时显示离线说明，一键复制 `python services/control-plane/run.py`。在线后可管理 AI Provider 与通知渠道；密钥只写不回显。
