# -*- coding: utf-8 -*-
"""
============================================================
 圣诞树 · Python 桌面版
 ----------------------------------------------------------
 纯 Python 标准库实现（tkinter），不需要 pip 安装任何东西
 PyCharm 打开本文件 → 右键 → Run，直接就能跑
 ----------------------------------------------------------
 交互：
   按 1 / 2 / 3 / 4   切换配色主题（极夜鎏金/玫瑰石英/冰川蓝调/墨玉冷银）
   按 ESC             退出
============================================================
"""
import tkinter as tk
import math
import random
import time

# ============================================================
# 一、画布与相机参数
# ============================================================
W, H   = 960, 640            # 窗口大小
CX, CY = W * 0.50, H * 0.52  # 树底中心的屏幕锚点
CAM_D  = 7.6                 # 相机距离（世界单位）
FOV    = 500                 # 焦距（像素），越大树越大
TREE_H = 3.40                # 树高（世界单位）
TREE_R = 1.26                # 底半径
STAR_Y = TREE_H + 0.28       # 树顶星星的高度
FPS    = 40                  # 目标帧率

# ============================================================
# 二、四套配色主题（与网页版同名同色系）
# ============================================================
THEMES = {
    "1": dict(name="极夜鎏金",
              bg_top="#0b1424", bg_bot="#04060e", haze="#8a5a20",
              body_d="#0d2b1e", body_l="#2c8f5c",
              lights=("#ffb455", "#ffdea3", "#f0473a"),
              garland="#ffcf7a",
              orn=("#ffcf7a", "#ff8f52", "#e02b33", "#fff0e2"),
              ripple="#f0b45c", star="#fff8e8", snow="#cfe0f2",
              text="#f3d9a4"),
    "2": dict(name="玫瑰石英",
              bg_top="#1a0b17", bg_bot="#0a0409", haze="#8a3a52",
              body_d="#2a0f1e", body_l="#8a3a52",
              lights=("#ff9e94", "#ffe8de", "#f24772"),
              garland="#ffbd9e",
              orn=("#ffb8a6", "#ff8f6e", "#e03361", "#fff2ee"),
              ripple="#ff9db2", star="#fff5f0", snow="#ffe4ea",
              text="#f9cbd3"),
    "3": dict(name="冰川蓝调",
              bg_top="#0a1a2e", bg_bot="#02060e", haze="#2a5a7a",
              body_d="#052430", body_l="#1e6b80",
              lights=("#d1f0ff", "#8cdbff", "#ffdb99"),
              garland="#c2f0ff",
              orn=("#e2f2ff", "#8ccaee", "#486bd1", "#ffdb99"),
              ripple="#9fdcff", star="#f8feff", snow="#e2f0fb",
              text="#d2e8fb"),
    "4": dict(name="墨玉冷银",
              bg_top="#0a0c0c", bg_bot="#030404", haze="#4a4438",
              body_d="#0c1210", body_l="#3a4a40",
              lights=("#f2f5fa", "#ebd1a0", "#8a9199"),
              garland="#e6e5dc",
              orn=("#eef0f4", "#d9bd88", "#595f66", "#fffdf6"),
              ripple="#c9c6ba", star="#fffdf6", snow="#e8ecf2",
              text="#e9e3d7"),
}

# 文案池：与星空事件联动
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
    """两种颜色线性混合，t=0 返回 c1，t=1 返回 c2"""
    a, b = _rgb(c1), _rgb(c2)
    return _hex(a[0] + (b[0] - a[0]) * t,
                a[1] + (b[1] - a[1]) * t,
                a[2] + (b[2] - a[2]) * t)


# ============================================================
# 四、主程序
# ============================================================
class TreeApp:

    def __init__(self, root, theme_key="1", selftest=False):
        self.root = root
        root.title("圣诞树 · Python 桌面版")
        root.geometry("%dx%d+%d+%d" % (W, H, 80, 60))
        root.resizable(False, False)
        root.configure(bg="#04060e")

        self.cv = tk.Canvas(root, width=W, height=H,
                            highlightthickness=0, bg="#04060e")
        self.cv.pack()

        # 按键绑定
        root.bind("<Escape>", lambda e: root.destroy())
        for k in "1234":
            root.bind(k, lambda e, key=k: self.set_theme(key))

        self.selftest = selftest
        self.yaw = 0.6            # 树的旋转角
        self.t0 = time.time()
        self.last = self.t0
        self.base_i = 0
        self.base_t = 2.0
        self.meteor_i = 0
        self.meteor_say_lock = 0
        self.sky_boost = 0.0
        self.fps_n, self.fps_t = 0, self.t0

        self._make_particles()
        self.set_theme(theme_key)
        self._tick()

    # --------------------------------------------------------
    # 粒子数据（只生成一次，之后每帧只改坐标和颜色）
    # --------------------------------------------------------
    def _make_particles(self):
        rnd = random.Random(1201)

        # 灯串：锥面上的点（会跟着树一起旋转）
        self.lights = []
        for i in range(120):
            t = rnd.random() ** 0.85              # 0=树底 1=树顶
            a = rnd.random() * math.tau
            r = TREE_R * (1 - t) * (1.02 + 0.05 * rnd.random())
            self.lights.append([math.cos(a) * r, t * TREE_H, math.sin(a) * r,
                                rnd.random() * math.tau,          # 相位
                                0.55 + 0.45 * rnd.random(),       # 闪烁强度
                                int(rnd.random() * 3)])           # 颜色序号

        # 三道螺旋灯带
        self.garland = []
        for s in range(3):
            for k in range(46):
                t = 0.02 + 0.95 * k / 46
                a = t * math.tau * 4.6 + s * math.tau / 3
                r = TREE_R * (1 - t) * 1.06 + 0.02
                self.garland.append([math.cos(a) * r, t * TREE_H + 0.03,
                                     math.sin(a) * r, rnd.random() * math.tau])

        # 挂饰
        self.orn = []
        for i in range(14):
            t = 0.08 + 0.75 * rnd.random()
            a = rnd.random() * math.tau
            r = TREE_R * (1 - t) * 1.10 + 0.02
            self.orn.append([math.cos(a) * r, t * TREE_H + 0.03,
                             math.sin(a) * r, rnd.random()])

        # 地面光点
        self.pool = []
        for i in range(10):
            a = rnd.random() * math.tau
            r = 0.15 + 1.05 * rnd.random()
            self.pool.append([math.cos(a) * r, 0.012, math.sin(a) * r * 0.8,
                              rnd.random() * math.tau])

        # 星空（屏幕空间，固定位置，只闪烁）
        self.stars = []
        for i in range(80):
            self.stars.append([rnd.random() * W,
                               rnd.random() * H * 0.60,
                               rnd.random() * math.tau,
                               0.6 + 1.8 * rnd.random(),
                               1.1 + 1.9 * rnd.random()])

        # 雪（世界坐标下落）
        self.snow = []
        for i in range(90):
            a = rnd.random() * math.tau
            r = math.sqrt(rnd.random()) * 4.6
            self.snow.append([math.cos(a) * r, rnd.random() * 8 + 1,
                              math.sin(a) * r, 0.5 + 0.9 * rnd.random(),
                              rnd.random() * math.tau])

        # 地面波纹：5 圈由内向外扩散的椭圆
        self.ripples = [0.15 + i * 0.9 for i in range(5)]

        # 流星：3 个槽位，屏幕空间直线运动
        self.meteors = [{"on": False, "t": 0, "dur": 2.2,
                         "x": 0, "y": 0, "vx": 0, "vy": 0} for _ in range(3)]
        self.meteor_next = 0.9

    # --------------------------------------------------------
    # 主题切换：重画静态背景 + 重建画布元素
    # --------------------------------------------------------
    def set_theme(self, key):
        self.theme = THEMES[key]
        c = self.cv
        c.delete("all")

        # 1. 夜空渐变（静态，26 条横带）
        steps = 26
        for i in range(steps):
            t = i / (steps - 1)
            col = mix(self.theme["bg_bot"], self.theme["bg_top"], t ** 1.15)
            y0 = H * i / steps
            c.create_rectangle(0, y0, W, y0 + H / steps + 1,
                               outline="", fill=col)

        # 2. 地平线光污染：暖色穹顶 + 全宽泛光带（静态）
        for i in range(16):
            t = i / 15.0
            yy = H * (0.26 + 0.34 * t)
            k = (1 - abs(t - 0.55) * 1.6) * (0.35 + 0.65 * (1 - abs(W / 2 - W / 2) * 0))
            col = mix(mix(self.theme["bg_bot"], self.theme["bg_top"], yy / H),
                      self.theme["haze"], max(0.0, k) * 0.55)
            c.create_rectangle(0, yy - H * 0.011, W, yy + H * 0.011,
                               outline="", fill=col)

        # 3. 雾状光带（静态近似两条）
        for cy_, hh, col in ((H * 0.30, H * 0.045, self.theme["haze"]),
                             (H * 0.62, H * 0.038, self.theme["haze"])):
            c.create_oval(-W * 0.15, cy_ - hh, W * 1.15, cy_ + hh,
                          outline="", fill=mix(col, self.theme["bg_top"], 0.62))

        # 4. 文字
        c.create_text(W / 2, H * 0.855, text="Merry Christmas",
                      fill=self.theme["text"],
                      font=("Georgia", int(H * 0.062)))
        c.create_text(W / 2, H * 0.925, text="圣 诞 快 乐",
                      fill=mix(self.theme["text"], "#ffffff", 0.15),
                      font=("Microsoft YaHei", int(H * 0.026)))

        # 5. 动态元素（按层级创建，后面的盖在上面）
        self.i_star = [c.create_oval(-9, -9, -8, -8, outline="", fill="#dde7f5")
                       for _ in self.stars]
        self.i_rip = [c.create_oval(-1, -1, -1, -1, outline=th_ripple, width=2)
                      for th_ripple in [self.theme["ripple"]] for _ in self.ripples]
        self.i_body = [c.create_polygon(0, 0, 0, 0, 0, 0, 0, 0, outline="")
                       for _ in range(10)]
        self.i_pool = [c.create_oval(-9, -9, -8, -8, outline="")
                       for _ in self.pool]
        self.i_gar = [c.create_oval(-9, -9, -8, -8, outline="")
                      for _ in self.garland]
        self.i_light = [c.create_oval(-9, -9, -8, -8, outline="")
                        for _ in self.lights]
        self.i_orn = [c.create_oval(-9, -9, -8, -8, outline="")
                      for _ in self.orn]
        self.i_snow = [c.create_oval(-9, -9, -8, -8, outline="")
                       for _ in self.snow]
        self.i_met = []
        for _ in range(3):
            line = c.create_line(0, 0, 0, 0, fill=self.theme["star"], width=2)
            dots = [c.create_oval(-9, -9, -8, -8, outline="") for _ in range(6)]
            head = c.create_oval(-9, -9, -8, -8, outline="", fill="#ffffff")
            self.i_met.append((line, dots, head))
        self.i_star_top = c.create_oval(-9, -9, -8, -8,
                                        outline="", fill=self.theme["star"])
        self.i_whisper = c.create_text(W / 2, 42, text="", fill=self.theme["text"],
                                       font=("Microsoft YaHei", 15))

    # --------------------------------------------------------
    # 3D → 2D 投影（绕 Y 轴旋转 + 简单透视）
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
        self.yaw += dt * 0.22                      # 树缓慢自转

        th = self.theme
        c = self.cv
        f0 = FOV / CAM_D

        # ---- 星空闪烁 ----
        for i, (sx, sy, ph, spd, sz) in enumerate(self.stars):
            tw = 0.45 + 0.55 * math.sin(T * spd + ph)
            r = sz * (0.7 + 0.5 * tw) * (1 + self.sky_boost * 0.5)
            c.coords(self.i_star[i], sx - r, sy - r, sx + r, sy + r)
            c.itemconfig(self.i_star[i],
                         fill=mix(th["bg_top"], th["star"], 0.35 + 0.6 * tw))

        # ---- 地面波纹 ----
        for i, rr in enumerate(self.ripples):
            self.ripples[i] = rr + dt * 0.62
            if self.ripples[i] > 4.6:
                self.ripples[i] = 0.18
            r = self.ripples[i]
            k = 1 - r / 4.6
            rx = r * f0
            ry = rx * 0.40
            c.coords(self.i_rip[i], CX - rx, CY - ry, CX + rx, CY + ry)
            c.itemconfig(self.i_rip[i],
                         outline=mix(th["bg_bot"], th["ripple"], 0.25 + 0.45 * k),
                         width=2 if k > 0.5 else 1)

        # ---- 树体：10 段渐变剪影（带分层摆动）----
        N = 10
        for k in range(N):
            t0, t1 = k / N, (k + 1) / N
            pts = []
            for t in (t0, t1):
                wob = 1 + 0.075 * math.sin(t * math.tau * 4.5
                                           + math.sin(T * 0.85) * 0.6)
                rr = TREE_R * (1 - t) * wob
                yy = t * TREE_H
                pts += [CX - rr * f0, CY - yy * f0]
            for t in (t1, t0):
                wob = 1 + 0.075 * math.sin(t * math.tau * 4.5
                                           + math.sin(T * 0.85) * 0.6)
                rr = TREE_R * (1 - t) * wob
                yy = t * TREE_H
                pts += [CX + rr * f0, CY - yy * f0]
            shade = k / (N - 1)
            c.coords(self.i_body[k], *pts)
            c.itemconfig(self.i_body[k],
                         fill=mix(th["body_d"], th["body_l"], 0.25 + 0.75 * shade))

        # ---- 地面光点 ----
        for i, (x, y, z, ph) in enumerate(self.pool):
            sx, sy = self._proj(x, y, z)
            r = 5 + 2 * math.sin(T * 1.4 + ph)
            c.coords(self.i_pool[i], sx - r, sy - r, sx + r, sy + r)
            c.itemconfig(self.i_pool[i], fill=mix(th["bg_bot"], th["ripple"], 0.30))

        # ---- 螺旋灯带 ----
        for i, (x, y, z, ph) in enumerate(self.garland):
            sx, sy = self._proj(x, y, z)
            r = 2.6 + 0.9 * math.sin(T * 1.6 + ph)
            c.coords(self.i_gar[i], sx - r, sy - r, sx + r, sy + r)
            c.itemconfig(self.i_gar[i], fill=th["garland"])

        # ---- 灯串：呼吸 + 自下而上的光波 + 闪光爆点 ----
        for i, (x, y, z, ph, twk, ci) in enumerate(self.lights):
            sx, sy = self._proj(x, y, z)
            wave = 0.5 + 0.5 * math.sin(T * 1.05 - y * 1.9)
            flare = max(0.0, math.sin(T * 2.1 + ph * 4.3)) ** 16
            pulse = 1 + twk * (0.35 * math.sin(T * 1.55 + ph)
                               + 0.26 * (wave - 0.5) + 1.1 * flare)
            r = 2.6 * pulse
            c.coords(self.i_light[i], sx - r, sy - r, sx + r, sy + r)
            col = th["lights"][ci]
            c.itemconfig(self.i_light[i],
                         fill=mix(col, "#ffffff", min(0.55, 0.30 * flare + 0.18 * (pulse - 1))))

        # ---- 挂饰 ----
        for i, (x, y, z, rd) in enumerate(self.orn):
            sx, sy = self._proj(x, y, z)
            r = 5.5 + 1.2 * math.sin(T * 1.2 + rd * 6)
            c.coords(self.i_orn[i], sx - r, sy - r, sx + r, sy + r)
            c.itemconfig(self.i_orn[i], fill=th["orn"][int(rd * 4) % 4])

        # ---- 雪 ----
        for i, (x, y, z, spd, ph) in enumerate(self.snow):
            y = (y - dt * spd) % 8.6
            self.snow[i][1] = y
            sx, sy = self._proj(x + math.sin(T * 0.35 + ph) * 0.35, y,
                                z + math.cos(T * 0.28 + ph * 1.6) * 0.30)
            r = 1.6 + 1.2 * ((ph * 7) % 1)
            c.coords(self.i_snow[i], sx - r, sy - r, sx + r, sy + r)
            c.itemconfig(self.i_snow[i], fill=th["snow"])

        # ---- 流星群 ----
        if T > self.meteor_next:
            slot = next((m for m in self.meteors if not m["on"]), None)
            if slot:
                slot["on"] = True
                slot["t"] = 0
                slot["dur"] = 1.9 + (T * 13 % 1) * 0.8
                side = -1 if (int(T * 7) % 2) else 1
                slot["x"] = W * (0.30 if side < 0 else 0.70) + (T * 31 % 40) - 20
                slot["y"] = H * 0.16 + (T * 17 % 30)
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
            line, dots, head = self.i_met[i]
            if not m["on"]:
                c.coords(line, -10, -10, -10, -10)
                for d in dots:
                    c.coords(d, -10, -10, -10, -10)
                c.coords(head, -10, -10, -10, -10)
                continue
            m["t"] += dt
            mk = m["t"] / m["dur"]
            if mk >= 1:
                m["on"] = False
                continue
            mx = m["x"] + m["vx"] * m["t"]
            my = m["y"] + m["vy"] * m["t"]
            menv = math.sin(math.pi * mk)
            # 拖尾：一条从尾部到头部的渐隐直线
            tx = mx - m["vx"] * 0.30
            ty = my - m["vy"] * 0.30
            c.coords(line, tx, ty, mx, my)
            c.itemconfig(line, fill=mix(th["bg_top"], th["star"], 0.55 + 0.45 * menv))
            # 拖尾光点
            for j in range(6):
                kk = (j + 1) / 7
                dx = mx - m["vx"] * 0.30 * kk
                dy = my - m["vy"] * 0.30 * kk
                r = 3.5 * (1 - kk) * menv + 0.6
                c.coords(dots[j], dx - r, dy - r, dx + r, dy + r)
                c.itemconfig(dots[j], fill=mix(th["bg_top"], th["star"],
                                               0.55 * (1 - kk) * menv + 0.12))
            # 亮头
            r = 4.5 * menv + 1.2
            c.coords(head, mx - r, my - r, mx + r, my + r)

        # ---- 树顶星 ----
        sr = 6.5 + 1.6 * math.sin(T * 1.3)
        c.coords(self.i_star_top, CX - sr, CY - STAR_Y * f0 - sr,
                 CX + sr, CY - STAR_Y * f0 + sr)

        # ---- 文案节拍 ----
        if T > self.base_t:
            self._say(BASE_LINES[self.base_i % len(BASE_LINES)])
            self.base_i += 1
            self.base_t = T + 9 + (T * 37 % 1) * 3

        # ---- sky_boost 衰减 ----
        self.sky_boost *= math.exp(-1.1 * dt)

        # ---- FPS 自检 ----
        self.fps_n += 1
        if now - self.fps_t > 2.0:
            self._fps = self.fps_n / (now - self.fps_t)
            self.fps_n, self.fps_t = 0, now

        if self.selftest and T > 2.2:
            print("SELFTEST OK  fps=%.1f" % getattr(self, "_fps", 0))
            try:
                self.cv.postscript(file="_canvas.ps", colormode="color")
                print("PS dumped")
            except Exception as e:
                print("PS fail:", e)
            self.root.destroy()
            return

        self.root.after(int(1000 / FPS), self._tick)

    # --------------------------------------------------------
    # 文案切换（带淡入淡出）
    # --------------------------------------------------------
    def _say(self, text):
        c = self.cv
        c.itemconfig(self.i_whisper, text=text,
                     fill=mix(self.theme["text"], "#ffffff", 0.2))


# ============================================================
# 五、启动
# ============================================================
if __name__ == "__main__":
    root = tk.Tk()
    app = TreeApp(root, theme_key="1",
                  selftest="--selftest" in __import__("sys").argv)
    root.mainloop()
