# -*- coding: utf-8 -*-
"""
============================================================
 圣诞树 · Python 桌面版（对齐网页版观感）
 ----------------------------------------------------------
 纯 Python 标准库（tkinter），不需要 pip 安装任何东西
 PyCharm 打开本文件 → 右键 → Run，直接就能跑
 ----------------------------------------------------------
 交互：
   按 1 / 2 / 3 / 4   切换配色主题（极夜鎏金/玫瑰石英/冰川蓝调/墨玉冷银）
   按 ESC             退出
 ----------------------------------------------------------
 关键技巧：tkinter 没有透明通道，所有"发光/光晕"都用
 「颜色向所在位置的背景色线性混合」来模拟透明度。
============================================================
"""
import tkinter as tk
import math
import random
import time

# ============================================================
# 一、画布与相机参数
# ============================================================
W, H   = 960, 640
CX, CY = W * 0.50, H * 0.52   # 树底中心的屏幕锚点
CAM_D  = 7.6                  # 相机距离（世界单位）
FOV    = 520                  # 焦距（像素）
TREE_H = 3.40                 # 树高
TREE_R = 1.26                 # 底半径
STAR_Y = TREE_H + 0.26        # 树顶星高度
FPS    = 30

# ============================================================
# 二、四套配色主题
# ============================================================
THEMES = {
    "1": dict(name="极夜鎏金",
              bg_top="#0b1424", bg_bot="#04060e", haze="#8a5a20",
              body_d="#0d2b1e", body_l="#2c8f5c",
              lights=("#ffb455", "#ffdea3", "#f0473a"),
              garland="#ffcf7a",
              orn=("#ffcf7a", "#ff8f52", "#e02b33", "#fff0e2"),
              ripple="#f0b45c", star="#fff8e8", snow="#cfe0f2",
              nebula="#3d5a96", text="#f3d9a4"),
    "2": dict(name="玫瑰石英",
              bg_top="#1a0b17", bg_bot="#0a0409", haze="#8a3a52",
              body_d="#2a0f1e", body_l="#8a3a52",
              lights=("#ff9e94", "#ffe8de", "#f24772"),
              garland="#ffbd9e",
              orn=("#ffb8a6", "#ff8f6e", "#e03361", "#fff2ee"),
              ripple="#ff9db2", star="#fff5f0", snow="#ffe4ea",
              nebula="#6a4a8c", text="#f9cbd3"),
    "3": dict(name="冰川蓝调",
              bg_top="#0a1a2e", bg_bot="#02060e", haze="#2a5a7a",
              body_d="#052430", body_l="#1e6b80",
              lights=("#d1f0ff", "#8cdbff", "#ffdb99"),
              garland="#c2f0ff",
              orn=("#e2f2ff", "#8ccaee", "#486bd1", "#ffdb99"),
              ripple="#9fdcff", star="#f8feff", snow="#e2f0fb",
              nebula="#2c5a86", text="#d2e8fb"),
    "4": dict(name="墨玉冷银",
              bg_top="#0a0c0c", bg_bot="#030404", haze="#4a4438",
              body_d="#0c1210", body_l="#3a4a40",
              lights=("#f2f5fa", "#ebd1a0", "#8a9199"),
              garland="#e6e5dc",
              orn=("#eef0f4", "#d9bd88", "#595f66", "#fffdf6"),
              ripple="#c9c6ba", star="#fffdf6", snow="#e8ecf2",
              nebula="#2e3440", text="#e9e3d7"),
}

BASE_LINES = [
    "夜色很深，灯刚好够暖",
    "雪落得很慢，像有人在等",
    "树在轻轻晃，是风路过",
    "今晚的星星，比昨晚多几颗",
    "许个愿吧，反正没人看见",
    "光攒了一整年，就为今晚",
]
METEOR_LINES = [
    "✦ 流星划过 · 快许愿",
    "✦ 刚才那颗，替你把愿望收好了",
    "✦ 又一颗，这次别眨眼",
    "✦ 它走得很快，愿望记得很快",
]

# ============================================================
# 三、颜色工具
# ============================================================
def _rgb(h):
    return (int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16))


def _hex(r, g, b):
    f = lambda v: max(0, min(255, int(v)))
    return "#%02x%02x%02x" % (f(r), f(g), f(b))


def mix(c1, c2, t):
    """线性混合：t=0 → c1，t=1 → c2。模拟 tkinter 缺失的透明度。"""
    a, b = _rgb(c1), _rgb(c2)
    return _hex(a[0] + (b[0] - a[0]) * t,
                a[1] + (b[1] - a[1]) * t,
                a[2] + (b[2] - a[2]) * t)


def bg_at(th, sy):
    """该屏幕高度处的夜空背景色"""
    t = min(1.0, max(0.0, sy / H)) ** 1.15
    return mix(th["bg_bot"], th["bg_top"], t)


# ============================================================
# 四、主程序
# ============================================================
class TreeApp:

    def __init__(self, root, theme_key="1", selftest=False):
        self.root = root
        root.title("圣诞树 · Python 桌面版")
        root.geometry("%dx%d+%d+%d" % (W, H, 80, 40))
        root.resizable(False, False)
        root.configure(bg="#04060e")

        self.cv = tk.Canvas(root, width=W, height=H,
                            highlightthickness=0, bg="#04060e")
        self.cv.pack()
        root.bind("<Escape>", lambda e: root.destroy())
        for k in "1234":
            root.bind(k, lambda e, key=k: self.set_theme(key))

        self.selftest = selftest
        self.yaw = 0.6
        self.t0 = time.time()
        self.last = self.t0
        self.base_i = 0
        self.base_t = 2.0
        self.meteor_i = 0
        self.meteor_say_lock = 0
        self.sky_boost = 0.0
        self.fps_n, self.fps_t = 0, self.t0
        self._fcache = {}

        self._make_particles()
        self.set_theme(theme_key)
        self._tick()

    # --------------------------------------------------------
    # 粒子数据
    # --------------------------------------------------------
    def _make_particles(self):
        rnd = random.Random(1201)

        self.lights = []
        for i in range(92):
            t = rnd.random() ** 0.85
            a = rnd.random() * math.tau
            r = TREE_R * (1 - t) * (1.02 + 0.05 * rnd.random())
            self.lights.append([math.cos(a) * r, t * TREE_H, math.sin(a) * r,
                                rnd.random() * math.tau,
                                0.55 + 0.45 * rnd.random(),
                                int(rnd.random() * 3)])

        self.garland = []
        for s in range(3):
            for k in range(30):
                t = 0.02 + 0.95 * k / 44
                a = t * math.tau * 4.6 + s * math.tau / 3
                r = TREE_R * (1 - t) * 1.06 + 0.02
                self.garland.append([math.cos(a) * r, t * TREE_H + 0.03,
                                     math.sin(a) * r, rnd.random() * math.tau])

        self.orn = []
        for i in range(12):
            t = 0.08 + 0.75 * rnd.random()
            a = rnd.random() * math.tau
            r = TREE_R * (1 - t) * 1.10 + 0.02
            self.orn.append([math.cos(a) * r, t * TREE_H + 0.03,
                             math.sin(a) * r, rnd.random()])

        self.pool = []
        for i in range(8):
            a = rnd.random() * math.tau
            r = 0.15 + 1.05 * rnd.random()
            self.pool.append([math.cos(a) * r, 0.012, math.sin(a) * r * 0.8,
                              rnd.random() * math.tau])

        self.stars = []
        for i in range(58):
            self.stars.append([rnd.random() * W,
                               rnd.random() * H * 0.58,
                               rnd.random() * math.tau,
                               0.6 + 1.8 * rnd.random(),
                               1.1 + 1.9 * rnd.random()])

        self.snow = []
        for i in range(62):
            a = rnd.random() * math.tau
            r = math.sqrt(rnd.random()) * 4.6
            self.snow.append([math.cos(a) * r, rnd.random() * 8 + 1,
                              math.sin(a) * r, 0.5 + 0.9 * rnd.random(),
                              rnd.random() * math.tau])

        self.ripples = [0.15 + i * 0.9 for i in range(5)]

        self.meteors = [{"on": False, "t": 0, "dur": 2.2,
                         "x": 0, "y": 0, "vx": 0, "vy": 0} for _ in range(3)]
        self.meteor_next = 0.9

        self._body_at = lambda t: mix(self.theme["body_d"], self.theme["body_l"],
                                      0.25 + 0.75 * t)

    # --------------------------------------------------------
    # 三层光晕：颜色向背景/树体色混合，模拟透明发光
    # --------------------------------------------------------
    def _fill(self, item, option, value):
        key = (item, option)
        if self._fcache.get(key) != value:
            self._fcache[key] = value
            self.cv.itemconfig(item, **{option: value})

    def _glow2(self, c, ids, sx, sy, r, col, back, k):
        c.coords(ids[0], sx - r * 1.7, sy - r * 1.7, sx + r * 1.7, sy + r * 1.7)
        self._fill(ids[0], "fill", mix(back, col, 0.40 * k))
        c.coords(ids[1], sx - r, sy - r, sx + r, sy + r)
        self._fill(ids[1], "fill", mix(back, col, min(1.0, 0.95 * k)))

    def _glow3(self, c, ids, sx, sy, r, col, back, k):
        c.coords(ids[0], sx - r * 2.5, sy - r * 2.5, sx + r * 2.5, sy + r * 2.5)
        self._fill(ids[0], "fill", mix(back, col, 0.20 * k))
        c.coords(ids[1], sx - r * 1.55, sy - r * 1.55, sx + r * 1.55, sy + r * 1.55)
        self._fill(ids[1], "fill", mix(back, col, 0.50 * k))
        c.coords(ids[2], sx - r, sy - r, sx + r, sy + r)
        self._fill(ids[2], "fill", mix(back, col, min(1.0, 0.95 * k)))

    def _hide(self, c, ids):
        for i in ids:
            c.coords(i, -12, -12, -11, -11)

    # --------------------------------------------------------
    # 主题切换
    # --------------------------------------------------------
    def set_theme(self, key):
        self.theme = THEMES[key]
        th = self.theme
        c = self.cv
        c.delete("all")

        # 1. 夜空渐变
        steps = 40
        for i in range(steps):
            t = i / (steps - 1)
            col = mix(th["bg_bot"], th["bg_top"], t ** 1.15)
            y0 = H * i / steps
            c.create_rectangle(0, y0, W, y0 + H / steps + 1, outline="", fill=col)

        # 2. 地平线光污染
        for i in range(18):
            t = i / 17.0
            yy = H * (0.24 + 0.36 * t)
            k = max(0.0, 1 - abs(t - 0.5) * 1.7)
            base = mix(th["bg_bot"], th["bg_top"], yy / H)
            c.create_rectangle(0, yy - H * 0.012, W, yy + H * 0.012,
                               outline="", fill=mix(base, th["haze"], k * 0.6))

        # 3. 雾状光带
        for cy_, hh in ((H * 0.30, H * 0.05), (H * 0.62, H * 0.04)):
            for j, a in enumerate((0.10, 0.16, 0.10)):
                rr = hh * (0.5 + j * 0.5)
                col = mix(mix(th["bg_bot"], th["bg_top"], cy_ / H), th["haze"], a)
                c.create_oval(-W * 0.15, cy_ - rr, W * 1.15, cy_ + rr,
                              outline="", fill=col)

        # 4. 文字（深色投影 + 主题色）
        c.create_text(W / 2 + 3, H * 0.862 + 3, text="Merry Christmas",
                      fill="#000000", font=("Georgia", int(H * 0.068)))
        c.create_text(W / 2, H * 0.858, text="Merry Christmas",
                      fill=th["text"], font=("Georgia", int(H * 0.068)))
        c.create_text(W / 2 + 2, H * 0.928 + 2, text="圣 诞 快 乐",
                      fill="#000000", font=("Microsoft YaHei", int(H * 0.026)))
        c.create_text(W / 2, H * 0.924, text="圣 诞 快 乐",
                      fill=mix(th["text"], "#ffffff", 0.18),
                      font=("Microsoft YaHei", int(H * 0.026)))

        # 5. 动态元素
        self.i_neb = []
        for _ in range(2):
            self.i_neb.append([c.create_oval(-9, -9, -8, -8, outline="")
                               for _ in range(4)])
        self.i_star = [c.create_oval(-9, -9, -8, -8, outline="")
                       for _ in self.stars]
        self.i_rip = []
        for _ in self.ripples:
            self.i_rip.append([c.create_oval(-1, -1, -1, -1, outline="",
                                             width=2) for _ in range(2)])
        self.i_body = [c.create_polygon(0, 0, 0, 0, 0, 0, 0, 0, outline="")
                       for _ in range(16)]
        self.i_pool = []
        for _ in self.pool:
            self.i_pool.append([c.create_oval(-9, -9, -8, -8, outline="")
                                for _ in range(3)])
        self.i_gar = []
        for _ in self.garland:
            self.i_gar.append([c.create_oval(-9, -9, -8, -8, outline="")
                               for _ in range(2)])
        self.i_light = []
        for _ in self.lights:
            self.i_light.append([c.create_oval(-9, -9, -8, -8, outline="")
                                 for _ in range(3)])
        self.i_orn = []
        for _ in self.orn:
            self.i_orn.append([c.create_oval(-9, -9, -8, -8, outline="")
                               for _ in range(3)])
        self.i_snow = [c.create_oval(-9, -9, -8, -8, outline="")
                       for _ in self.snow]
        self.i_met = []
        for _ in range(3):
            line = c.create_line(0, 0, 0, 0, fill=th["star"], width=2)
            dots = [c.create_oval(-9, -9, -8, -8, outline="") for _ in range(6)]
            halo = c.create_oval(-9, -9, -8, -8, outline="")
            head = c.create_oval(-9, -9, -8, -8, outline="", fill="#ffffff")
            self.i_met.append((line, dots, halo, head))
        self.i_starrays = [c.create_line(0, 0, 0, 0, fill=th["star"], width=2)
                           for _ in range(4)]
        self.i_starhalo = c.create_oval(-9, -9, -8, -8, outline="")
        self.i_star_top = c.create_oval(-9, -9, -8, -8, outline="",
                                        fill=th["star"])
        self.i_whisper_sh = c.create_text(W / 2 + 2, 46, text="",
                                          fill="#000000",
                                          font=("Microsoft YaHei", 16))
        self.i_whisper = c.create_text(W / 2, 44, text="",
                                       fill=mix(th["text"], "#ffffff", 0.2),
                                       font=("Microsoft YaHei", 16))

    # --------------------------------------------------------
    # 3D → 2D
    # --------------------------------------------------------
    def _proj(self, x, y, z):
        ca, sa = math.cos(self.yaw), math.sin(self.yaw)
        rx = x * ca - z * sa
        rz = x * sa + z * ca
        d = CAM_D - rz
        f = FOV / max(d, 0.3)
        return CX + rx * f, CY - y * f

    # --------------------------------------------------------
    # 每帧
    # --------------------------------------------------------
    def _tick(self):
        now = time.time()
        dt = min(0.05, now - self.last)
        self.last = now
        T = now - self.t0
        self.yaw += dt * 0.22

        th = self.theme
        c = self.cv
        f0 = FOV / CAM_D
        bgt = mix(th["bg_bot"], th["bg_top"], 0.35)

        # ---- 星云 ----
        for nb in range(2):
            NN = ({"a": 0.9, "rad": 5.2, "dy": -H * 0.16, "sz": 3.0, "k": 0.30}
                  if nb == 0 else
                  {"a": 3.6, "rad": 6.0, "dy": -H * 0.10, "sz": 3.6, "k": 0.20})
            na = NN["a"] + T * 0.03
            nx = CX + math.cos(na) * NN["rad"] * f0 * 0.55
            ny = CY + math.sin(na) * NN["rad"] * f0 * 0.30 + NN["dy"] \
                 + math.sin(T * 0.10 + nb) * 8
            nsz = NN["sz"] * f0 * 0.5
            col = th["nebula"]
            for j, a in enumerate((0.10, 0.16, 0.22, 0.30)):
                rr = nsz * (1.6 - j * 0.38)
                c.coords(self.i_neb[nb][j],
                         nx - rr, ny - rr * 0.72, nx + rr, ny + rr * 0.72)
                c.itemconfig(self.i_neb[nb][j],
                             fill=mix(bgt, col,
                                      a * (0.7 + 0.3 * math.sin(T * 0.4 + nb))))

        # ---- 星空 ----
        for i, (sx, sy, ph, spd, sz) in enumerate(self.stars):
            tw = 0.45 + 0.55 * math.sin(T * spd + ph)
            r = sz * (0.75 + 0.45 * tw) * (1 + self.sky_boost * 0.5)
            c.coords(self.i_star[i], sx - r, sy - r, sx + r, sy + r)
            c.itemconfig(self.i_star[i],
                         fill=mix(bg_at(th, sy), th["star"], 0.28 + 0.55 * tw))

        # ---- 地面波纹 ----
        for i in range(len(self.ripples)):
            self.ripples[i] += dt * 0.62
            if self.ripples[i] > 4.6:
                self.ripples[i] = 0.18
            r = self.ripples[i]
            k = 1 - r / 4.6
            for j, mul in enumerate((1.0, 0.62)):
                rx = r * f0 * mul
                ry = rx * 0.40
                c.coords(self.i_rip[i][j],
                         CX - rx, CY - ry, CX + rx, CY + ry)
                c.itemconfig(self.i_rip[i][j],
                             outline=mix(th["bg_bot"], th["ripple"],
                                         (0.20 + 0.50 * k) * (1 - j * 0.4)),
                             width=2 if (k > 0.5 and j == 0) else 1)

        # ---- 树体：16 段渐变剪影 ----
        N = 16
        for k in range(N):
            t0, t1 = k / N, (k + 1) / N
            pts = []
            for t in (t0, t1):
                wob = 1 + 0.075 * math.sin(t * math.tau * 4.5
                                           + math.sin(T * 0.85) * 0.6)
                rr = TREE_R * (1 - t) * wob
                pts += [CX - rr * f0, CY - t * TREE_H * f0]
            for t in (t1, t0):
                wob = 1 + 0.075 * math.sin(t * math.tau * 4.5
                                           + math.sin(T * 0.85) * 0.6)
                rr = TREE_R * (1 - t) * wob
                pts += [CX + rr * f0, CY - t * TREE_H * f0]
            c.coords(self.i_body[k], *pts)
            c.itemconfig(self.i_body[k],
                         fill=mix(th["body_d"], th["body_l"],
                                  0.18 + 0.82 * (k / (N - 1))))

        # ---- 地面光点 ----
        for i, (x, y, z, ph) in enumerate(self.pool):
            sx, sy = self._proj(x, y, z)
            r = 5 + 2 * math.sin(T * 1.4 + ph)
            self._glow3(c, self.i_pool[i], sx, sy, r, th["ripple"],
                        mix(th["bg_bot"], th["ripple"], 0.10), 0.85)

        # ---- 螺旋灯带 ----
        for i, (x, y, z, ph) in enumerate(self.garland):
            sx, sy = self._proj(x, y, z)
            r = 2.7 + 0.9 * math.sin(T * 1.6 + ph)
            t = min(1.0, max(0.0, y / TREE_H))
            back = mix(bg_at(th, sy), self._body_at(t), 0.6)
            self._glow2(c, self.i_gar[i], sx, sy, r, th["garland"], back, 0.9)

        # ---- 灯串 ----
        for i, (x, y, z, ph, twk, ci) in enumerate(self.lights):
            sx, sy = self._proj(x, y, z)
            t = min(1.0, max(0.0, y / TREE_H))
            wave = 0.5 + 0.5 * math.sin(T * 1.05 - y * 1.9)
            flare = max(0.0, math.sin(T * 2.1 + ph * 4.3)) ** 16
            pulse = 1 + twk * (0.35 * math.sin(T * 1.55 + ph)
                               + 0.26 * (wave - 0.5) + 1.1 * flare)
            r = 2.8 * pulse
            col = th["lights"][ci]
            core = mix(col, "#ffffff", min(0.55, 0.30 * flare + 0.18 * (pulse - 1)))
            back = mix(bg_at(th, sy), self._body_at(t), 0.75)
            self._glow3(c, self.i_light[i], sx, sy, r, core, back,
                        0.75 + 0.45 * twk)

        # ---- 挂饰 ----
        for i, (x, y, z, rd) in enumerate(self.orn):
            sx, sy = self._proj(x, y, z)
            t = min(1.0, max(0.0, y / TREE_H))
            r = 5.0 + 1.2 * math.sin(T * 1.2 + rd * 6)
            back = mix(bg_at(th, sy), self._body_at(t), 0.55)
            self._glow3(c, self.i_orn[i], sx, sy, r,
                        th["orn"][int(rd * 4) % 4], back, 0.95)

        # ---- 雪 ----
        for i, (x, y, z, spd, ph) in enumerate(self.snow):
            y = (y - dt * spd) % 8.6
            self.snow[i][1] = y
            sx, sy = self._proj(x + math.sin(T * 0.35 + ph) * 0.35, y,
                                z + math.cos(T * 0.28 + ph * 1.6) * 0.30)
            r = 1.7 + 1.2 * ((ph * 7) % 1)
            c.coords(self.i_snow[i], sx - r, sy - r, sx + r, sy + r)
            c.itemconfig(self.i_snow[i], fill=mix(bg_at(th, sy), th["snow"], 0.72))

        # ---- 流星群 ----
        if T > self.meteor_next:
            slot = next((m for m in self.meteors if not m["on"]), None)
            if slot:
                slot["on"] = True
                slot["t"] = 0
                slot["dur"] = 1.9 + (T * 13 % 1) * 0.8
                side = -1 if (int(T * 7) % 2) else 1
                slot["x"] = W * (0.30 if side < 0 else 0.70) + (T * 31 % 40) - 20
                slot["y"] = H * 0.15 + (T * 17 % 28)
                ang = 0.36 + (T * 11 % 1) * 0.14
                spd = 300 + (T * 23 % 1) * 90
                slot["vx"] = -side * spd * math.cos(ang)
                slot["vy"] = spd * math.sin(ang)
                self.sky_boost = 1.0
                if now > self.meteor_say_lock:
                    self._say(METEOR_LINES[self.meteor_i % len(METEOR_LINES)])
                    self.meteor_i += 1
                    self.meteor_say_lock = now + 7.2
                    self.base_t = T + 11
            self.meteor_next = T + (0.4 if getattr(self, "meteor_debug", False)
                                    else 1.5 + (T * 29 % 1) * 2.1)

        for i, m in enumerate(self.meteors):
            line, dots, halo, head = self.i_met[i]
            if not m["on"]:
                self._hide(c, [line] + dots + [halo, head])
                continue
            m["t"] += dt
            mk = m["t"] / m["dur"]
            if mk >= 1:
                m["on"] = False
                self._hide(c, [line] + dots + [halo, head])
                continue
            mx = m["x"] + m["vx"] * m["t"]
            my = m["y"] + m["vy"] * m["t"]
            menv = math.sin(math.pi * mk)
            tx, ty = mx - m["vx"] * 0.30, my - m["vy"] * 0.30
            c.coords(line, tx, ty, mx, my)
            c.itemconfig(line,
                         fill=mix(bg_at(th, my), th["star"], 0.55 + 0.45 * menv))
            for j in range(6):
                kk = (j + 1) / 7
                dx = mx - m["vx"] * 0.30 * kk
                dy = my - m["vy"] * 0.30 * kk
                r = 3.6 * (1 - kk) * menv + 0.6
                c.coords(dots[j], dx - r, dy - r, dx + r, dy + r)
                c.itemconfig(dots[j],
                             fill=mix(bg_at(th, dy), th["star"],
                                      0.55 * (1 - kk) * menv + 0.12))
            self._glow3(c, [halo, halo, head], mx, my,
                        4.5 * menv + 1.2, th["star"], bg_at(th, my), menv)

        # ---- 树顶星 ----
        sxs, sys = CX, CY - STAR_Y * f0
        sr = 6.0 + 1.6 * math.sin(T * 1.3)
        ray = (24 + 6 * math.sin(T * 0.8)) * (1 + self.sky_boost * 0.4)
        ra = T * 0.25
        for j in range(4):
            a = ra + j * math.pi / 2
            c.coords(self.i_starrays[j], sxs, sys,
                     sxs + math.cos(a) * ray, sys + math.sin(a) * ray)
            c.itemconfig(self.i_starrays[j],
                         fill=mix(bg_at(th, sys), th["star"],
                                  0.45 + 0.35 * math.sin(T * 1.3)))
        c.coords(self.i_starhalo, sxs - sr * 2.4, sys - sr * 2.4,
                 sxs + sr * 2.4, sys + sr * 2.4)
        c.itemconfig(self.i_starhalo,
                     fill=mix(bg_at(th, sys), th["star"], 0.28))
        c.coords(self.i_star_top, sxs - sr, sys - sr, sxs + sr, sys + sr)
        c.itemconfig(self.i_star_top, fill=th["star"])

        # ---- 文案节拍 ----
        if T > self.base_t:
            self._say(BASE_LINES[self.base_i % len(BASE_LINES)])
            self.base_i += 1
            self.base_t = T + 9 + (T * 37 % 1) * 3

        self.sky_boost *= math.exp(-1.1 * dt)

        self.fps_n += 1
        if now - self.fps_t > 2.0:
            self._fps = self.fps_n / (now - self.fps_t)
            self.fps_n, self.fps_t = 0, now

        if self.selftest and T > 2.2:
            print("SELFTEST OK  fps=%.1f" % getattr(self, "_fps", 0))
            self.root.destroy()
            return

        self.root.after(int(1000 / FPS), self._tick)

    # --------------------------------------------------------
    # 文案
    # --------------------------------------------------------
    def _say(self, text):
        self.cv.itemconfig(self.i_whisper, text=text)
        self.cv.itemconfig(self.i_whisper_sh, text=text)


# ============================================================
# 五、启动
# ============================================================
if __name__ == "__main__":
    root = tk.Tk()
    app = TreeApp(root, theme_key="1",
                  selftest="--selftest" in __import__("sys").argv)
    root.mainloop()
