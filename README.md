# 🎄 Christmas Tree · v18.0

一棵会发光的圣诞树 —— 纯前端 WebGL 单文件实现，无任何外部依赖，无构建步骤。

## 在线预览

**https://xushiwenll.github.io/christmas-tree-v17.6/**

| 主题 | 直达链接 |
| --- | --- |
| 极夜鎏金 Aurum（默认） | [`?t=aurum`](https://xushiwenll.github.io/christmas-tree-v17.6/?t=aurum) |
| 玫瑰石英 Rose | [`?t=rose`](https://xushiwenll.github.io/christmas-tree-v17.6/?t=rose) |
| 冰川蓝调 Glacier | [`?t=glacier`](https://xushiwenll.github.io/christmas-tree-v17.6/?t=glacier) |
| 墨玉冷银 Noir | [`?t=noir`](https://xushiwenll.github.io/christmas-tree-v17.6/?t=noir) |

配色明细见 [THEMES.md](THEMES.md)。

## 交互

| 操作 | 效果 |
| --- | --- |
| 单指 / 鼠标拖动 | 旋转视角，松手带惯性 |
| 双指捏合 | 缩放（目标与当前同步跟随，无延迟） |
| 双指旋转 | 绕视线轴旋转 |
| 滚轮 | 缩放，带缓动 |
| 双击 / 双触 | 平滑复位到初始机位 |

## 动态效果

| 效果 | 实现 |
| --- | --- |
| 地面扩散波纹 | 独立圆盘网格 + 片元着色器同心环，随时间向外扩散并随距离淡出 |
| 整树风摆 | 顶点着色器按高度加权的正弦位移，树体网格与全部粒子同步摆动 |
| 灯串呼吸 | 自下而上的光波 + 每颗灯独立相位闪烁 |
| 闪光爆点 | 高次幂脉冲，随机在个别灯珠上炸出瞬时高光 |
| 上升余烬 | 390 个 GPU 循环粒子，带螺旋漂移与上下淡入淡出 |
| 偶发流星 | 每隔 5–13 秒划一道拖尾光迹 |
| 静止自转 | 无操作 1.4 秒后角速度平滑爬升，不突兀 |

## 技术要点

- **几何一次生成，主题只换色**：4 个主题共享同一组粒子坐标与随机种子，切换主题时只重传颜色缓冲，所以同一帧可以直接叠图对比。
- **粒子运动全在 GPU**：余烬、微尘、落雪、波纹的位置都由顶点/片元着色器按 `uTime` 计算，CPU 每帧零循环。
- **每帧 7 次 draw call**：背景、树体、地面波纹、树体粒子、环境粒子、雪、贴片各一次，无排序、无离屏缓冲。
- **像素预算**：按设备降采样（移动端 1.6M / 桌面 3.4M 像素上限），保证低端机也不掉帧。
- **帧率无关的物理**：惯性与缩放用 `exp(-k·dt)` 衰减，高刷屏和 30fps 设备手感一致。
- **完全静音**：页面不含任何音频代码（无 `<audio>`、无 `AudioContext`、无外部音频文件）。

## 实测

真机 OPPO PLC110（1272×2800，渲染分辨率 726×1406）：**91 FPS / 10.9 ms**。

## 调试

加 `?fps=1` 会在左上角显示实时帧率、帧耗时与渲染分辨率。

## 文件

| 文件 | 说明 |
| --- | --- |
| `index.html` | 主页面，带主题切换器 |
| `theme-aurum.html` | 极夜鎏金（锁定） |
| `theme-rose.html` | 玫瑰石英（锁定） |
| `theme-glacier.html` | 冰川蓝调（锁定） |
| `theme-noir.html` | 墨玉冷银（锁定） |
| `THEMES.md` | 四套配色方案明细 |
| `christmas-tree-v17.6.html` | 旧版入口，自动跳转到 `index.html` |

## 本地运行

直接用浏览器打开 `index.html` 即可，或：

```bash
python -m http.server 8000
```

## 浏览器要求

需要 WebGL 1.0。Chrome / Edge / Safari / Firefox 现代版本均可；不支持时会显示降级提示。
