# Luotopia Promo

「珞家一日」是珞家 App 宣传片。`captures/` 保存的是用本地演示数据录制的真实 Flutter 操作，采用无损 RGB 视频。AppKit 和 FFmpeg 将录屏、手机边框、文字和片尾合成，另外生成配乐版。

[下载成片、字幕和封面](https://github.com/ClosedWHU/Luotopia-Promo/releases/latest)

## 故事

片头采用武大老图书馆实拍。第一帧直接显示图书馆，供按首帧取封面的应用生成预览。「珞家一日」随后从屋脊后方微微上浮并淡入。

1. 首页课表切换到下一周，再打开「日程」的「我的一天」，展示当天安排和待办
2. 从校园服务常用区打开空闲教室
3. 按节次筛选并展开 501 教室
4. 在 AI 助手发送课表问题，展开查询计划，回放三个工具的执行和结果，最后呈现回答
5. 在珞家论坛的校园生活板块浏览樱顶风景分享，点开原图时拉回完整手机构图
6. 在同窗学习小组查看共同空窗，约同学自习
7. 在今天吃什么里抽签选菜
8. 片尾显示珞家 App 图标、平台说明、团队署名和官网的两张 QQ 用户群二维码

## 构建与发布

在 GitHub Actions 中运行 [Build and publish promo](https://github.com/ClosedWHU/Luotopia-Promo/actions/workflows/release.yml)。可填写 `v1.1.0` 等标签，也可留空使用 `promo-<运行编号>`。工作流在 GitHub 托管的 macOS runner 重建视频并检查音视频，随后由发布任务上传两版 MP4、SRT 和 PNG 封面并发布 Release。构建使用公开的录屏素材，发布使用 GitHub 自动提供的 `GITHUB_TOKEN`。

本地构建需要 macOS、Swift 工具链、Python 3.10+ 和 FFmpeg。

```bash
python3 render.py
python3 render_music.py
```

输出在 `final/`。静音版为 `luotopia-day-one.mp4`，配乐版为 `luotopia-day-one-music.mp4`。两版均为 1080p、30 fps，共用 `luotopia-day-one.srt` 和 `luotopia-day-one-cover.png`。可通过 `FFMPEG` 指定编码器路径。

录屏更新时，使用 App 工作区的宣传片录制入口 `test/screenshots/app_screenshots_test.dart` 写出 `LT_PROMO_OUT` 目录。`python3 render.py --frames <目录>` 可先预览这批帧，确认后用 `python3 render.py --pack-frames <目录>` 替换仓库的录屏素材。持有录制代码的维护者也可设置 `LT_PROMO_APP` 指向本地 App 工作区，用 `python3 render.py --record` 录制并渲染。

`artwork/` 保存已审阅的片头和版式底稿，使 GitHub 托管 runner 无需启动 AppKit 图形会话。修改片头、布局或文案后，在 macOS 桌面运行 `python3 render.py --refresh-artwork` 更新底稿，再重新构建成片。

`render_music.py` 编排钢琴主题、电钢琴、指弹贝斯、尼龙弦吉他和弦乐，并合成鼓点。`render_ensemble.swift` 使用 macOS 内置音色库按音符力度渲染。乐谱按 D 大调记谱，导出时整体降三个半音。AI 段用四个四拍小节延续开头的钢琴主题、切分贝斯和轻鼓，最后一小节引入弦乐衔接论坛。抽签揭晓时合奏，片尾回到 B 大调。

全曲固定 111 BPM，首拍在 0.24 秒。`render.py` 中各场景的 `downbeat` 从 0 开始计拍，`scene_timing()` 根据扫幕时长将转场中点对齐到该拍，画面取最近一帧。翻页和普通点击都不另加提示音。

## 素材来源

- 老图书馆和樱顶照片取自 [WHU-Calendar](https://github.com/ClosedWHU/WHU-Calendar/tree/e07fd86985e89c6b773819016a5ba46085da0fd5/assets)，随素材保留其 [MIT 许可声明](assets/WHU-Calendar-LICENSE)。
- App 图标及两个 QQ 群二维码取自 [珞家官网仓库](https://github.com/ClosedWHU/Luotopia/tree/1d23ce250e0cf5f2d6ae29e69956e182742da05f/public/img)。
