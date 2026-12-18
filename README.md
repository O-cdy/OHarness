# OHarness

当前阶段版本 0.1.0。底座标准已经可以支撑新产品开发，仍处早期。本阶段改了什么见 [CHANGELOG.md](CHANGELOG.md)。

底座仓库。负责产品侧栏、产品登记，以及把当前产品放进侧栏右侧的内容区。产品自己的展示台、运营后台、数据和流水线不在这里。

每个业务产品是 `products/` 下的独立项目，不依赖迁入前的文件夹位置。起步样例在 `examples/sample-product/`，复制步骤在 [docs/playbooks/add-product.md](docs/playbooks/add-product.md)。第二个业务产品的名称还没有定，名称确定之前不在 `products/` 下建目录。

## 去哪里看

- 不可违背的边界：[CONSTITUTION.md](CONSTITUTION.md)
- 给人看的条款和验收：[docs/specs/](docs/specs/)
- 产品内部怎么组织：[docs/specs/product-architecture.md](docs/specs/product-architecture.md)
- 产品可引用的登记定义：[packages/contract/](packages/contract/)
- 字体和基础色候选：[packages/design-tokens/](packages/design-tokens/)
- 跨产品做法：[docs/playbooks/](docs/playbooks/)
- 已经选定的取舍：[docs/adr/](docs/adr/)
- 某一次实际改了什么：[CHANGELOG.md](CHANGELOG.md)

新闻产品在 [products/global-news-central/](products/global-news-central/)。

## 怎么打开

在底座根执行。需要 Python 3 和 `jsonschema`，依赖见 [tools/requirements.txt](tools/requirements.txt)。

```text
python -m pip install -r tools/requirements.txt
python src/write_shell.py
```

扫描发生在写出壳时。直接打开 `var/shell.html`，或从底座根起本地静态服务后打开 `/var/shell.html`。新增、停用或修改 `product.json` 之后要重新写出。`var/` 不进版本库，克隆后要再生成一次。

单独打开产品入口时没有产品侧栏。登记不合格时写出失败，并指出目录和原因。细节见 [docs/playbooks/open-shell.md](docs/playbooks/open-shell.md)。
