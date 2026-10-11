# community-buzz（已并入 smart-buyer）

本仓库已归档，不再更新。社区口碑挖掘已并入 [smart-buyer](https://github.com/ruodou233/smart-buyer) 的「只看口碑」模式：门槛不变（对象自身原生正向计数不少于 10），不再写死社区清单。

This repository is archived. Community review mining now lives in [smart-buyer](https://github.com/ruodou233/smart-buyer) as its "community reviews only" mode.

## 迁移

删除旧安装，改装 smart-buyer：

```bash
rm -rf ~/.claude/skills/community-buzz ~/.codex/skills/community-buzz
git clone https://github.com/ruodou233/smart-buyer.git ~/.claude/skills/smart-buyer
git clone https://github.com/ruodou233/smart-buyer.git ~/.codex/skills/smart-buyer
```

已经装过 smart-buyer 的，更新即可：

```bash
git -C ~/.claude/skills/smart-buyer pull
git -C ~/.codex/skills/smart-buyer pull
```

## License

见 LICENSE。
