# -*- coding: utf-8 -*-
"""
============================================================
 圣诞树 · Python 桌面版（pygame，60 FPS，效果对齐网页版）
 ----------------------------------------------------------
 运行前只需安装一次 pygame：
     在 PyCharm 终端执行   pip install pygame
 然后打开本文件 → 右键 → Run 即可
 ----------------------------------------------------------
 交互：
   按 1 / 2 / 3 / 4   切换配色主题（极夜鎏金/玫瑰石英/冰川蓝调/墨玉冷银）
   按 ESC             退出
============================================================
"""
import sys
import math
import random
import time

try:
    import pygame
except ImportError:
    print("缺少 pygame，请先在 PyCharm 终端执行一次：  pip install pygame")
    try:
        input("按回车退出...")
    except EOFError:
        pass
    sys.exit(1)

# ============================================================
# 一、画布与相机参数
# ============================================================
W, H   = 960, 640
CX, CY = W * 0.50, H * 0.52
CAM_D  = 7.6
FOV    = 520
TREE_H = 3.40
TREE_R = 1.26
STAR_Y = TREE_H + 0.26
FPS    = 60

TAU = math.tau

# ============================================================
# 二、四套配色主题
# ============================================================
THEMES = {
    "1": dict(name="极夜鎏金",
              bg_top=(11, 20, 36), bg_bot=(4, 6, 14), haze=(138, 90, 32),
              body_d=(13, 43, 30), body_l=(44, 143, 92),
              lights=((255, 180, 85), (255, 222, 163), (240, 71, 58)),
              garland=(255, 207, 122),
              orn=((255, 207, 122), (255, 143, 82), (224, 43, 51), (255, 240, 226)),
              ripple=(240, 180, 92), star=(255, 248, 232), snow=(207, 224, 242),
              nebula=(61, 90, 150), text=(243, 217, 164)),
    "2": dict(name="玫瑰石英",
              bg_top=(26, 11, 23), bg_bot=(10, 4, 9), haze=(138, 58, 82),
              body_d=(42, 15, 30), body_l=(138, 58, 82),
              lights=((255, 158, 148), (255, 232, 222), (242, 71, 114)),
              garland=(255, 189, 158),
              orn=((255, 184, 166), (255, 143, 110), (224, 51, 97), (255, 242, 238)),
              ripple=(255, 157, 178), star=(255, 245, 240), snow=(255, 228, 234),
              nebula=(106, 74, 140), text=(249, 203, 211)),
    "3": dict(name="冰川蓝调",
              bg_top=(10, 26, 46), bg_bot=(2, 6, 14), haze=(42, 90, 122),
              body_d=(5, 36, 48), body_l=(30, 107, 128),
              lights=((209, 240, 255), (140, 219, 255), (255, 219, 153)),
              garland=(194, 240, 255),
              orn=((226, 242, 255), (140, 202, 238), (72, 107, 209), (255, 219, 153)),
              ripple=(159, 220, 255), star=(248, 254, 255), snow=(226, 240, 251),
              nebula=(44, 90, 134), text=(210, 232, 251)),
    "4": dict(name="墨玉冷银",
              bg_top=(10, 12, 12), bg_bot=(3, 4, 4), haze=(74, 68, 56),
              body_d=(12, 18, 16), body_l=(58, 74, 64),
              lights=((242, 245, 250), (235, 209, 160), (138, 145, 153)),
              garland=(230, 229, 220),
              orn=((238, 240, 244), (217, 189, 136), (89, 95, 102), (255, 253, 246)),
              ripple=(201, 198, 186), star=(255, 253, 246), snow=(232, 236, 242),
              nebula=(46, 52, 64), text=(233, 227, 215)),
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
    "★ 流星划过 · 快许愿",
    "★ 刚才那颗，替你把愿望收好了",
    "★ 又一颗，这次别眨眼",
    "★ 它走得很快，愿望记得很快",
]

# ============================================================
# 三、工具
# ============================================================
def mix(c1, c2, t):
    t = max(0.0, min(1.0, t))
    return (int(c1[0] + (c2[0] - c1[0]) * t),
            int(c1[1] + (c2[1] - c1[1]) * t),
            int(c1[2] + (c2[2] - c1[2]) * t))


def bg_at(th, y):
    """屏幕高度 y 处的夜空背景色"""
    t = min(1.0, max(0.0, y / H)) ** 1.15
    return mix(th["bg_bot"], th["bg_top"], t)


_GLOW = {}


def glow(color, level, radius):
    """径向发光贴片（加法混合用）：RGB 随半径平方衰减 × 亮度"""
    key = (color, round(level, 2), radius)
    s = _GLOW.get(key)
    if s is None:
        s = pygame.Surface((radius * 2 + 2, radius * 2 + 2), pygame.SRCALPHA)
        steps = max(6, min(radius, 40))
        for i in range(steps, 0, -1):
            t = min(1.0, i / radius)
            a = (1 - t) ** 2.3 * level
            c = (min(255, int(color[0] * a)),
                 min(255, int(color[1] * a)),
                 min(255, int(color[2] * a)), 255)
            pygame.draw.circle(s, c, (radius, radius), i)
        _GLOW[key] = s
    return s


# ============================================================
# 四、主程序
# ============================================================
class TreeApp:

    def __init__(self, root, theme_key="1", selftest=False):
        pygame.init()
        self.selftest = selftest
        self.screen = pygame.display.set_mode((W, H))
        pygame.display.set_caption("圣诞树 · Python 桌面版")
        self.clock = pygame.time.Clock()
        self.font_title = pygame.font.SysFont("georgia", int(H * 0.068))
        self.font_sub = pygame.font.SysFont("microsoftyahei", int(H * 0.026))
        self.font_whisper = pygame.font.SysFont("microsoftyahei", 17)
        self.theme_key = theme_key
        self.yaw = 0.6
        self.t0 = time.time()
        self.base_i = 0
        self.base_t = 2.0
        self.meteor_i = 0
        self.meteor_say_lock = 0
        self.sky_boost = 0.0

        self._make_particles()
        self._build_static()
        self._apply_theme()

    # --------------------------------------------------------
    # 粒子数据
    # --------------------------------------------------------
    def _make_particles(self):
        rnd = random.Random(1201)

        self.lights = []
        for i in range(110):
            t = rnd.random() ** 0.85
            a = rnd.random() * TAU
            r = TREE_R * (1 - t) * (1.02 + 0.05 * rnd.random())
            self.lights.append([math.cos(a) * r, t * TREE_H, math.sin(a) * r,
                                rnd.random() * TAU, 0.55 + 0.45 * rnd.random(),
                                int(rnd.random() * 3)])

        self.garland = []
        for s in range(3):
            for k in range(44):
                t = 0.02 + 0.95 * k / 44
                a = t * TAU * 4.6 + s * TAU / 3
                r = TREE_R * (1 - t) * 1.06 + 0.02
                self.garland.append([math.cos(a) * r, t * TREE_H + 0.03,
                                     math.sin(a) * r, rnd.random() * TAU])

        self.orn = []
        for i in range(14):
            t = 0.08 + 0.75 * rnd.random()
            a = rnd.random() * TAU
            r = TREE_R * (1 - t) * 1.10 + 0.02
            self.orn.append([math.cos(a) * r, t * TREE_H + 0.03,
                             math.sin(a) * r, rnd.random()])

        self.pool = []
        for i in range(10):
            a = rnd.random() * TAU
            r = 0.15 + 1.05 * rnd.random()
            self.pool.append([math.cos(a) * r, math.sin(a) * r * 0.8,
                              rnd.random() * TAU])

        self.stars = []
        for i in range(80):
            self.stars.append([rnd.random() * W, rnd.random() * H * 0.58,
                               rnd.random() * TAU, 0.6 + 1.8 * rnd.random(),
                               1.0 + 2.0 * rnd.random()])

        self.snow = []
        for i in range(90):
            a = rnd.random() * TAU
            r = math.sqrt(rnd.random()) * 4.6
            self.snow.append([math.cos(a) * r, rnd.random() * 8.6 + 1,
                              math.sin(a) * r, 0.5 + 0.9 * rnd.random(),
                              rnd.random() * TAU])

        self.ripples = [0.15 + i * 0.9 for i in range(5)]

        self.meteors = [{"on": False, "t": 0, "dur": 2.2,
                         "x": 0, "y": 0, "vx": 0, "vy": 0} for _ in range(3)]
        self.meteor_next = 0.9

    # --------------------------------------------------------
    # 静态背景（每套主题只渲染一次）：渐变 + 地平线光污染 + 雾带
    # --------------------------------------------------------
    def _build_static(self):
        self.bg = pygame.Surface((W, H))
        th = THEMES[self.theme_key]
        steps = 48
        for i in range(steps):
            t = i / (steps - 1)
            col = mix(th["bg_bot"], th["bg_top"], t ** 1.15)
            y0 = int(H * i / steps)
            pygame.draw.rect(self.bg, col, (0, y0, W, H // steps + 1))

        # 地平线光污染：全宽泛光带 + 树后穹顶（高斯衰减，48 条细带无硬边）
        steps = 48
        for i in range(steps):
            y0 = int(H * (0.24 + 0.52 * i / (steps - 1)))
            y1 = int(H * (0.24 + 0.52 * (i + 1) / (steps - 1))) + 1
            yn = (y0 + y1) / 2 / H
            base = mix(th["bg_bot"], th["bg_top"], yn)
            k_band = math.exp(-((yn - 0.50) * 7.5) ** 2)
            k_dome = math.exp(-((yn - 0.46) * 8.5) ** 2)
            col = mix(base, th["haze"],
                      min(1.0, (k_band * 0.40 + k_dome * 0.85) * 0.42))
            pygame.draw.rect(self.bg, col, (0, y0, W, y1 - y0))

        # 雾状光带两条
        for cy_, hh in ((H * 0.30, H * 0.05), (H * 0.62, H * 0.04)):
            for j, a in enumerate((0.10, 0.16, 0.10)):
                rr = hh * (0.5 + j * 0.5)
                col = mix(mix(th["bg_bot"], th["bg_top"], cy_ / H), th["haze"], a)
                pygame.draw.ellipse(self.bg, col,
                                    (-W * 0.15, cy_ - rr, W * 1.3, rr * 2))

        # 星云两团（静态化进背景，位置固定）
        for NN in ({"a": 0.9, "rad": 4.4, "dy": -H * 0.34, "sz": 2.6},
                   {"a": 3.6, "rad": 5.0, "dy": -H * 0.27, "sz": 3.1}):
            nx = CX + math.cos(NN["a"]) * NN["rad"] * FOV / CAM_D * 0.55
            ny = CY + math.sin(NN["a"]) * NN["rad"] * FOV / CAM_D * 0.30 + NN["dy"]
            g = glow(th["nebula"], 0.11, int(NN["sz"] * FOV / CAM_D))
            self.bg.blit(g, g.get_rect(center=(int(nx), int(ny))),
                         special_flags=pygame.BLEND_ADD)

    # --------------------------------------------------------
    # 主题切换
    # --------------------------------------------------------
    def _apply_theme(self):
        self._build_static()
        th = self.theme = THEMES[self.theme_key]
        self.title_img = self.font_title.render("Merry Christmas", True, th["text"])
        self.title_sh = self.font_title.render("Merry Christmas", True, (0, 0, 0))
        self.sub_img = self.font_sub.render("圣 诞 快 乐", True,
                                            mix(th["text"], (255, 255, 255), 0.18))
        self.sub_sh = self.font_sub.render("圣 诞 快 乐", True, (0, 0, 0))
        self.whisper_imgs = {}
        self._whisper_text = None

    def _whisper(self, text):
        if text != self._whisper_text:
            self._whisper_text = text
            self.whisper_img = self.font_whisper.render(text, True,
                                                        mix(self.theme["text"],
                                                            (255, 255, 255), 0.2))
            self.whisper_sh = self.font_whisper.render(text, True, (0, 0, 0))

    # --------------------------------------------------------
    # 每帧
    # --------------------------------------------------------
    def _frame(self, T, dt, events):
        th = self.theme
        f0 = FOV / CAM_D
        screen = self.screen
        bgt = mix(th["bg_bot"], th["bg_top"], 0.35)

        # 背景
        screen.blit(self.bg, (0, 0))

        # 星空
        for (sx, sy, ph, spd, sz) in self.stars:
            tw = 0.45 + 0.55 * math.sin(T * spd + ph)
            lvl = (0.22 + 0.5 * tw) * (1 + self.sky_boost * 0.5)
            r = int(sz * (0.8 + 0.4 * tw) * (1 + self.sky_boost * 0.4))
            screen.blit(glow(th["star"], lvl, max(3, r)),
                        (sx - r, sy - r), special_flags=pygame.BLEND_ADD)

        # 地面波纹（双圈，颜色向背景混出淡出感）
        for i in range(len(self.ripples)):
            self.ripples[i] += dt * 0.62
            if self.ripples[i] > 4.6:
                self.ripples[i] = 0.18
            r = self.ripples[i]
            k = 1 - r / 4.6
            for j, mul in enumerate((1.0, 0.62)):
                rx = r * f0 * mul
                ry = rx * 0.40
                col = mix(bg_at(th, CY), th["ripple"],
                          (0.22 + 0.55 * k) * (1 - j * 0.4))
                pygame.draw.ellipse(screen, col,
                                    (CX - rx, CY - ry, rx * 2, ry * 2),
                                    2 if (k > 0.5 and j == 0) else 1)

        # 树体：16 段渐变剪影（分层摆动）
        N = 16
        for k in range(N):
            t0, t1 = k / N, (k + 1) / N
            pts = []
            for t in (t0, t1):
                wob = 1 + 0.075 * math.sin(t * TAU * 4.5 + math.sin(T * 0.85) * 0.6)
                rr = TREE_R * (1 - t) * wob
                pts += [CX - rr * f0, CY - t * TREE_H * f0]
            for t in (t1, t0):
                wob = 1 + 0.075 * math.sin(t * TAU * 4.5 + math.sin(T * 0.85) * 0.6)
                rr = TREE_R * (1 - t) * wob
                pts += [CX + rr * f0, CY - t * TREE_H * f0]
            col = mix(th["body_d"], th["body_l"], 0.18 + 0.82 * (k / (N - 1)))
            pygame.draw.polygon(screen, col, [(pts[0], pts[1]), (pts[2], pts[3]),
                                              (pts[4], pts[5]), (pts[6], pts[7])])

        # 地面光点
        for i, (x, z, ph) in enumerate(self.pool):
            sx = CX + x * f0 * math.cos(self.yaw + ph)
            sy = CY + z * f0 * 0.4 * math.sin(self.yaw + ph)
            r = int(6 + 2 * math.sin(T * 1.4 + ph))
            screen.blit(glow(th["ripple"], 0.30, r), (sx - r, sy - r),
                        special_flags=pygame.BLEND_ADD)

        # 螺旋灯带
        for (x, y, z, ph) in self.garland:
            ca, sa = math.cos(self.yaw), math.sin(self.yaw)
            rx = x * ca - z * sa
            rz = x * sa + z * ca
            f = FOV / max(CAM_D - rz, 0.3)
            sx, sy = CX + rx * f, CY - y * f
            r = int(7 + 3 * math.sin(T * 1.6 + ph))
            lvl = 0.55 + 0.2 * math.sin(T * 1.6 + ph)
            screen.blit(glow(th["garland"], lvl, r), (sx - r, sy - r),
                        special_flags=pygame.BLEND_ADD)

        # 灯串：呼吸 + 光波 + 闪光爆点
        for (x, y, z, ph, twk, ci) in self.lights:
            ca, sa = math.cos(self.yaw), math.sin(self.yaw)
            rx = x * ca - z * sa
            rz = x * sa + z * ca
            f = FOV / max(CAM_D - rz, 0.3)
            sx, sy = CX + rx * f, CY - y * f
            wave = 0.5 + 0.5 * math.sin(T * 1.05 - y * 1.9)
            flare = max(0.0, math.sin(T * 2.1 + ph * 4.3)) ** 16
            pulse = 1 + twk * (0.35 * math.sin(T * 1.55 + ph)
                               + 0.26 * (wave - 0.5) + 1.1 * flare)
            col = mix(th["lights"][ci], (255, 255, 255),
                      min(0.55, 0.30 * flare + 0.18 * (pulse - 1)))
            r = int(9 * pulse)
            lvl = min(1.0, 0.55 + 0.45 * twk + 0.4 * flare)
            screen.blit(glow(col, lvl, r), (sx - r, sy - r),
                        special_flags=pygame.BLEND_ADD)

        # 挂饰
        for (x, y, z, rd) in self.orn:
            ca, sa = math.cos(self.yaw), math.sin(self.yaw)
            rx = x * ca - z * sa
            rz = x * sa + z * ca
            f = FOV / max(CAM_D - rz, 0.3)
            sx, sy = CX + rx * f, CY - y * f
            r = int(12 + 2.5 * math.sin(T * 1.2 + rd * 6))
            screen.blit(glow(th["orn"][int(rd * 4) % 4], 0.9, r),
                        (sx - r, sy - r), special_flags=pygame.BLEND_ADD)

        # 雪
        for i, (x, y, z, spd, ph) in enumerate(self.snow):
            y = (y - dt * spd) % 8.6
            self.snow[i][1] = y
            ca, sa = math.cos(self.yaw), math.sin(self.yaw)
            x2 = x + math.sin(T * 0.35 + ph) * 0.35
            z2 = z + math.cos(T * 0.28 + ph * 1.6) * 0.30
            rx = x2 * ca - z2 * sa
            rz = x2 * sa + z2 * ca
            f = FOV / max(CAM_D - rz, 0.3)
            sx, sy = CX + rx * f, CY - y * f
            r = int(2.2 + 1.4 * ((ph * 7) % 1))
            screen.blit(glow(th["snow"], 0.5, r), (sx - r, sy - r),
                        special_flags=pygame.BLEND_ADD)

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
                if time.time() > self.meteor_say_lock:
                    self._whisper(METEOR_LINES[self.meteor_i % len(METEOR_LINES)])
                    self.meteor_i += 1
                    self.meteor_say_lock = time.time() + 7.2
                    self.base_t = T + 11
            self.meteor_next = T + (0.4 if getattr(self, "meteor_debug", False)
                                    else 1.5 + (T * 29 % 1) * 2.1)

        for i, m in enumerate(self.meteors):
            if not m["on"]:
                continue
            m["t"] += dt
            mk = m["t"] / m["dur"]
            if mk >= 1:
                m["on"] = False
                continue
            mx = m["x"] + m["vx"] * m["t"]
            my = m["y"] + m["vy"] * m["t"]
            menv = math.sin(math.pi * mk)
            # 拖尾渐隐直线
            tx, ty = mx - m["vx"] * 0.30, my - m["vy"] * 0.30
            col = mix(bg_at(th, my), th["star"], 0.55 + 0.45 * menv)
            pygame.draw.line(screen, col, (tx, ty), (mx, my), 2)
            for j in range(6):
                kk = (j + 1) / 7
                dx = mx - m["vx"] * 0.30 * kk
                dy = my - m["vy"] * 0.30 * kk
                r = int(9 * (1 - kk) * menv) + 2
                screen.blit(glow(th["star"], 0.5 * (1 - kk) * menv + 0.08, r),
                            (dx - r, dy - r), special_flags=pygame.BLEND_ADD)
            r = int(10 * menv) + 2
            screen.blit(glow((255, 253, 244), 0.9 * menv, r), (mx - r, my - r),
                        special_flags=pygame.BLEND_ADD)

        # ---- 树顶星：光芒十字 ----
        sxs, sys = CX, CY - STAR_Y * f0
        ray = (24 + 6 * math.sin(T * 0.8)) * (1 + self.sky_boost * 0.4)
        ra = T * 0.25
        for j in range(4):
            a = ra + j * math.pi / 2
            col = mix(bg_at(th, sys), th["star"],
                      0.45 + 0.35 * math.sin(T * 1.3) + 0.4 * self.sky_boost)
            pygame.draw.line(screen, col, (sxs, sys),
                             (sxs + math.cos(a) * ray, sys + math.sin(a) * ray), 2)
        r = int(15 + 4 * math.sin(T * 1.3)) + int(12 * self.sky_boost)
        screen.blit(glow(th["star"], 0.85, r), (sxs - r, sys - r),
                    special_flags=pygame.BLEND_ADD)

        # ---- 文字 ----
        screen.blit(self.title_sh, self.title_sh.get_rect(
            center=(W // 2 + 3, int(H * 0.862) + 3)))
        screen.blit(self.title_img, self.title_img.get_rect(
            center=(W // 2, int(H * 0.858))))
        screen.blit(self.sub_sh, self.sub_sh.get_rect(
            center=(W // 2 + 2, int(H * 0.93) + 2)))
        screen.blit(self.sub_img, self.sub_img.get_rect(
            center=(W // 2, int(H * 0.926))))
        if getattr(self, "_whisper_text", None):
            screen.blit(self.whisper_sh, self.whisper_sh.get_rect(
                center=(W // 2 + 2, 48)))
            screen.blit(self.whisper_img, self.whisper_img.get_rect(
                center=(W // 2, 46)))

    # --------------------------------------------------------
    # 主循环
    # --------------------------------------------------------
    def run(self):
        t0 = time.time()
        last = t0
        shot_done = False
        running = True
        while running:
            T = time.time() - t0
            dt = min(0.05, T - (last - t0))
            last = time.time()

            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    running = False
                elif e.type == pygame.KEYDOWN:
                    if e.key == pygame.K_ESCAPE:
                        running = False
                    elif e.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4):
                        self.theme_key = e.unicode
                        self._apply_theme()

            # 文案节拍
            if T > self.base_t:
                self._whisper(BASE_LINES[self.base_i % len(BASE_LINES)])
                self.base_i += 1
                self.base_t = T + 9 + (T * 37 % 1) * 3

            self.sky_boost *= math.exp(-1.1 * dt)
            self._frame(T, dt, [])
            pygame.display.flip()
            self.clock.tick(FPS)

            if self.selftest and T > 2.4 and not shot_done:
                pygame.image.save(self.screen, "_pygame_shot.png")
                print("SELFTEST OK  fps=%.1f" % self.clock.get_fps())
                shot_done = True
                running = False


# ============================================================
# 五、启动
# ============================================================
if __name__ == "__main__":
    key = "1"
    selftest = "--selftest" in sys.argv
    for a in sys.argv[1:]:
        if a.startswith("--theme="):
            key = a.split("=")[1]
    app = TreeApp(None, theme_key=key, selftest=selftest)
    app.run()
    pygame.quit()
