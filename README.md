# 社区热议雷达｜Community Buzz

Find out what people have been saying about a topic lately: discussion volume over recent weeks, the stories behind the spikes, and the representative takes, across Chinese and English communities.

想知道一件事最近在社区里聊成什么样，往往要把 HN、Reddit、V2EX、B站、小红书、知乎挨个翻一遍，还分不清是真火了还是只在一个圈子里热。`community-buzz` 帮 Agent 跨中英文社区查最近几周的讨论：热度在涨还是在退，是哪几件事带起来的，各方怎么说、争什么，每条都附原帖、时间和计数。

## 可以拿来问什么

- **最近为什么火**：“DeepSeek 最近怎么又上热搜了？”找出带起热度的那几件事，按时间排好，附上各社区的原帖。
- **一件事社区怎么看**：“Claude Code 那个隐私问题，开发者社区怎么看？”把主流看法、担忧、反驳和段子分开摆，注明各自在哪说的、多少人认同。
- **热度凉了没**：“这个话题还有人在聊吗？”按周对比同一社区的新帖量和互动量，说清是持续升温、一波就过，还是已经降温。
- **见人之前补课**：“明天要见某个创始人，他最近在忙什么？”汇总他本人的发帖和社区对他的讨论。
- **中英文社区温差**：“这个产品在国外和国内的讨论差在哪？”同一件事，HN 和 V2EX、Reddit 和 B站的关注点经常不一样，放在一起看。
- **产品口碑**：“社区怎么评价这款耳机？”“A 和 B 哪个真实口碑更好？”从爱好者社区里找达到门槛的讨论，把具体体验、长期反馈、比较和争议摆出来，每条附来源、时间和采集时的正向计数。

## 和 smart-buyer 的分工

- **community-buzz**：社区里在说什么。对象可以是话题、产品、人物、公司或事件，看的是近期讨论、热度变化、观点分布，以及产品的长期口碑和真实体验，不给购买建议。
- **[smart-buyer](https://github.com/ruodou233/smart-buyer)**：该不该买、选哪个。先定评价标准、查常见坑，再核实价格，给出推荐；要看社区口碑时用本 skill 取讨论，再按它自己的门槛判断。

一个问“大家怎么说”，一个问“值不值、选哪个”。两个都装，Agent 会按问题挑。

## 怎么判断热度

- **只在同一社区内比**：各社区体量差得远，HN 的 500 分和 V2EX 的 50 条回复不能直接比，只比较同一社区不同时间段的变化。
- **原生正向计数挑代表**：帖子、视频、回答、评论各看自身的点赞或 upvote，不拿播放量、阅读量代替；没有点赞数的社区用回复数并注明。
- **同一件事合并**：一件事在几个社区被讨论，合成一条，下面列各处来源；转载和重复发布不累加。
- **诚实标注覆盖**：哪些社区查了、哪些失败或要登录、哪些数字只能看相对变化，都写出来。没搜到不等于没人聊。

## 附带的脚本

`scripts/pulse.py` 只用 Python 标准库（3.9 以上），一次查完几个免登录来源：Hacker News、Reddit（arctic-shift 公开存档）、V2EX、B站、Polymarket，以及微博、知乎、B站、抖音、头条、百度的热榜。输出每周新帖量、窗口内互动最高的条目和相关预测市场，Agent 再去读原帖、补小红书和知乎这类要登录的社区。

```bash
python3 scripts/pulse.py "大模型 编程" --en "ai coding agent" --subreddits ChatGPTCoding,LocalLLaMA
```

## 安装

Claude Code：

```bash
git clone https://github.com/ruodou233/community-buzz.git ~/.claude/skills/community-buzz
```

Codex：

```bash
git clone https://github.com/ruodou233/community-buzz.git ~/.agents/skills/community-buzz
```

也可以用 `npx skills add ruodou233/community-buzz -g`。

## Changelog

| 时间 | 变更 |
|---|---|
| 2026-07-21 | 首次开源：社区口碑挖掘，原生正向计数门槛 |
| 2026-10-12 | 口碑挖掘并入 smart-buyer，本仓归档 |
| 2026-11 | 重新启用，改做“最近大家在说什么”：跨社区热度走势、事件归并、代表观点；加入 `pulse.py` |
| 2026-11-20 | 产品口碑从 smart-buyer 移回本仓；`pulse.py` 归一链接时保留查询串，不同的 YouTube 视频、HN 帖子不再被当成同一条 |

## 反馈与作者

欢迎在本仓库提交 issue 或 PR。也可以通过以下渠道找到作者：

- 小红书：错误乱码
- 微信公众号：能工智人错误乱码
- B站：若逗道人

## License

MIT，见 LICENSE。
