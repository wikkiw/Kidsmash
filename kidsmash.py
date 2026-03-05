import math
import random
import time
import pygame


FPS = 60

STAR_COUNT = 260
SPAWN_PER_KEY = (1, 1)
MAX_OBJECTS = 900
TRAIL_FADE_ALPHA = 24

PARENT_EXIT_COMBO = True
PARENT_EXIT_HOLD_SEC = 2.0


def clamp(x, a, b):
    return a if x < a else b if x > b else x


def lerp(a, b, t):
    return a + (b - a) * t


def rand_color():
    palette = [
        (255, 94, 98), (255, 195, 113), (132, 255, 196), (137, 207, 255),
        (186, 155, 255), (255, 140, 220), (255, 255, 255)
    ]
    c = random.choice(palette)
    return (
        clamp(c[0] + random.randint(-10, 10), 0, 255),
        clamp(c[1] + random.randint(-10, 10), 0, 255),
        clamp(c[2] + random.randint(-10, 10), 0, 255),
    )


def add_alpha(rgb, a):
    return (rgb[0], rgb[1], rgb[2], a)


def make_stars(n, W, H):
    stars = []
    for _ in range(n):
        x = random.randrange(0, W)
        y = random.randrange(0, H)
        r = random.choice([1, 1, 1, 2])
        b = random.randint(120, 255)
        tw = random.uniform(0.5, 2.5)
        ph = random.uniform(0, math.tau)
        stars.append([x, y, r, b, tw, ph])
    return stars


class Particle:
    __slots__ = ("x", "y", "vx", "vy", "life", "max_life", "size", "color", "spin", "kind")

    def __init__(self, x, y, vx, vy, life, size, color, kind):
        self.x = float(x)
        self.y = float(y)
        self.vx = float(vx)
        self.vy = float(vy)
        self.life = float(life)
        self.max_life = float(life)
        self.size = float(size)
        self.color = color
        self.spin = random.uniform(-6.0, 6.0)
        self.kind = kind  # spark, ring, star, comet

    def update(self, dt, W, H):
        self.life -= dt
        if self.life <= 0:
            return False

        self.vy += 18.0 * dt
        self.vx *= (1.0 - 0.06 * dt)
        self.vy *= (1.0 - 0.03 * dt)

        self.x += self.vx * dt
        self.y += self.vy * dt

        if self.x < 0:
            self.x = 0
            self.vx = abs(self.vx) * 0.8
        elif self.x > W:
            self.x = W
            self.vx = -abs(self.vx) * 0.8

        if self.y < 0:
            self.y = 0
            self.vy = abs(self.vy) * 0.8
        elif self.y > H:
            self.y = H
            self.vy = -abs(self.vy) * 0.75

        return True

    def draw(self, surf):
        t = self.life / self.max_life
        a = int(255 * (t ** 0.9))
        if a <= 0:
            return

        c = add_alpha(self.color, a)

        if self.kind == "spark":
            r = max(1, int(self.size * (0.7 + 0.6 * (1 - t))))
            pygame.draw.circle(surf, c, (int(self.x), int(self.y)), r)

        elif self.kind == "ring":
            r = max(2, int(self.size * (1.0 + (1.6 * (1 - t)))))
            width = max(1, int(2 * t))
            pygame.draw.circle(surf, c, (int(self.x), int(self.y)), r, width)

        elif self.kind == "star":
            cx, cy = self.x, self.y
            outer = self.size * (1.2 + 0.8 * (1 - t))
            inner = outer * 0.45
            rot = self.spin * (1 - t)
            pts = []
            for i in range(10):
                ang = rot + i * (math.tau / 10.0)
                rr = outer if i % 2 == 0 else inner
                pts.append((cx + math.cos(ang) * rr, cy + math.sin(ang) * rr))
            pygame.draw.polygon(surf, c, [(int(px), int(py)) for px, py in pts])

        else:  # comet
            head_r = max(2, int(self.size * (0.9 + 0.4 * (1 - t))))
            pygame.draw.circle(surf, c, (int(self.x), int(self.y)), head_r)

            tail_len = int(28 + 50 * (1 - t))
            ang = math.atan2(self.vy, self.vx) + math.pi
            tx = self.x + math.cos(ang) * tail_len
            ty = self.y + math.sin(ang) * tail_len
            pygame.draw.line(surf, c, (int(self.x), int(self.y)), (int(tx), int(ty)), 2)


class SpriteThing:
    __slots__ = ("x", "y", "vx", "vy", "life", "max_life", "size", "color", "kind", "phase", "spin")

    def __init__(self, x, y, vx, vy, life, size, color, kind):
        self.x = float(x)
        self.y = float(y)
        self.vx = float(vx)
        self.vy = float(vy)
        self.life = float(life)
        self.max_life = float(life)
        self.size = float(size)
        self.color = color
        self.kind = kind  # rocket, bus, train, ball, cat, fish, bird
        self.phase = random.uniform(0, math.tau)
        self.spin = random.uniform(-1.2, 1.2)

    def update(self, dt, W, H, particles):
        self.life -= dt
        if self.life <= 0:
            return False

        t = 1.0 - (self.life / self.max_life)

        if self.kind == "rocket":
            # rockets "steer" a bit and leave sparks
            self.vx += math.sin(self.phase + t * 6.0) * 20.0 * dt
            self.vy += math.cos(self.phase + t * 4.0) * 14.0 * dt
            if random.random() < 0.7:
                px = self.x - self.vx * dt * 2.0
                py = self.y - self.vy * dt * 2.0
                particles.append(Particle(px, py, -self.vx * 0.2 + random.uniform(-60, 60),
                                          -self.vy * 0.2 + random.uniform(-60, 60),
                                          random.uniform(0.25, 0.6),
                                          random.uniform(2.0, 4.0),
                                          rand_color(), "spark"))

        elif self.kind in ("bus", "train"):
            # gentle bobbing
            self.vy += math.sin(self.phase + t * 8.0) * 30.0 * dt
            self.vx *= (1.0 - 0.02 * dt)
            self.vy *= (1.0 - 0.08 * dt)

        elif self.kind == "ball":
            # bouncy ball with stronger gravity
            self.vy += 420.0 * dt

        else:
            # animals drift + float
            self.vy += math.sin(self.phase + t * 5.0) * 22.0 * dt
            self.vx *= (1.0 - 0.03 * dt)
            self.vy *= (1.0 - 0.06 * dt)

        # move
        self.x += self.vx * dt
        self.y += self.vy * dt

        # bounce edges
        if self.x < 0:
            self.x = 0
            self.vx = abs(self.vx) * 0.85
        elif self.x > W:
            self.x = W
            self.vx = -abs(self.vx) * 0.85

        if self.y < 0:
            self.y = 0
            self.vy = abs(self.vy) * 0.85
        elif self.y > H:
            self.y = H
            self.vy = -abs(self.vy) * (0.88 if self.kind == "ball" else 0.78)

        return True

    def draw(self, surf):
        t = self.life / self.max_life
        a = int(255 * (t ** 0.9))
        if a <= 0:
            return
        c = add_alpha(self.color, a)

        s = self.size
        x = int(self.x)
        y = int(self.y)

        if self.kind == "ball":
            r = max(6, int(s * (0.9 + 0.25 * (1 - t))))
            pygame.draw.circle(surf, c, (x, y), r)
            pygame.draw.circle(surf, add_alpha((255, 255, 255), int(a * 0.45)), (x - r // 3, y - r // 3), max(2, r // 4))
            return

        if self.kind == "rocket":
            # rocket body (capsule) + window + flame
            body_w = int(s * 1.1)
            body_h = int(s * 2.2)
            ang = math.atan2(self.vy, self.vx)
            rot = ang + math.pi / 2.0

            def rot_pt(px, py):
                cr = math.cos(rot)
                sr = math.sin(rot)
                return (self.x + px * cr - py * sr, self.y + px * sr + py * cr)

            nose = rot_pt(0, -body_h * 0.55)
            left = rot_pt(-body_w * 0.45, body_h * 0.25)
            right = rot_pt(body_w * 0.45, body_h * 0.25)
            tail = rot_pt(0, body_h * 0.55)

            pygame.draw.polygon(surf, c, [(int(nose[0]), int(nose[1])), (int(left[0]), int(left[1])), (int(tail[0]), int(tail[1])), (int(right[0]), int(right[1]))])

            # window
            win = rot_pt(0, -body_h * 0.05)
            pygame.draw.circle(surf, add_alpha((255, 255, 255), int(a * 0.8)), (int(win[0]), int(win[1])), max(2, int(s * 0.22)))

            # flame
            flame_len = s * (0.9 + 0.8 * (1 - t))
            f1 = rot_pt(-body_w * 0.18, body_h * 0.58)
            f2 = rot_pt(body_w * 0.18, body_h * 0.58)
            f3 = rot_pt(0, body_h * 0.58 + flame_len)
            pygame.draw.polygon(surf, add_alpha((255, 195, 113), int(a * 0.9)), [(int(f1[0]), int(f1[1])), (int(f2[0]), int(f2[1])), (int(f3[0]), int(f3[1]))])
            return

        if self.kind == "bus":
            # rounded rectangle body + windows + wheels
            w = int(s * 2.8)
            h = int(s * 1.5)
            rect = pygame.Rect(x - w // 2, y - h // 2, w, h)
            pygame.draw.rect(surf, c, rect, border_radius=max(6, int(s * 0.35)))

            # windows
            win_a = int(a * 0.65)
            wx = rect.x + int(w * 0.15)
            wy = rect.y + int(h * 0.18)
            ww = int(w * 0.62)
            wh = int(h * 0.40)
            pygame.draw.rect(surf, add_alpha((137, 207, 255), win_a), pygame.Rect(wx, wy, ww, wh), border_radius=max(4, int(s * 0.2)))

            # door
            dx = rect.x + int(w * 0.80)
            pygame.draw.rect(surf, add_alpha((255, 255, 255), int(a * 0.35)), pygame.Rect(dx, rect.y + int(h * 0.20), int(w * 0.12), int(h * 0.68)), border_radius=max(3, int(s * 0.2)))

            # wheels
            r = max(5, int(s * 0.32))
            pygame.draw.circle(surf, add_alpha((30, 30, 40), a), (rect.x + int(w * 0.25), rect.y + h), r)
            pygame.draw.circle(surf, add_alpha((30, 30, 40), a), (rect.x + int(w * 0.75), rect.y + h), r)
            return

        if self.kind == "train":
            # engine + wagons
            w = int(s * 3.2)
            h = int(s * 1.4)
            base = pygame.Rect(x - w // 2, y - h // 2, w, h)
            pygame.draw.rect(surf, c, base, border_radius=max(6, int(s * 0.35)))

            chimney = pygame.Rect(base.x + int(w * 0.12), base.y - int(h * 0.35), int(w * 0.12), int(h * 0.55))
            pygame.draw.rect(surf, add_alpha((255, 255, 255), int(a * 0.35)), chimney, border_radius=max(3, int(s * 0.2)))

            # windows
            for i in range(3):
                wx = base.x + int(w * (0.35 + i * 0.16))
                wy = base.y + int(h * 0.22)
                ww = int(w * 0.12)
                wh = int(h * 0.38)
                pygame.draw.rect(surf, add_alpha((132, 255, 196), int(a * 0.6)), pygame.Rect(wx, wy, ww, wh), border_radius=max(3, int(s * 0.18)))

            # wheels
            r = max(5, int(s * 0.30))
            for i in range(4):
                wx = base.x + int(w * (0.18 + i * 0.22))
                pygame.draw.circle(surf, add_alpha((30, 30, 40), a), (wx, base.y + h), r)

            # little smoke puffs
            if a > 30:
                sx = chimney.centerx
                sy = chimney.y
                for k in range(2):
                    rr = int(s * (0.18 + 0.12 * k))
                    pygame.draw.circle(surf, add_alpha((255, 255, 255), int(a * 0.25)), (sx + k * rr, sy - k * rr), rr)
            return

        # animals: simple icons
        if self.kind == "cat":
            r = int(s * 0.75)
            pygame.draw.circle(surf, c, (x, y), max(6, r))
            ear1 = [(x - r, y - r // 2), (x - r // 3, y - r), (x - r // 8, y - r // 3)]
            ear2 = [(x + r, y - r // 2), (x + r // 3, y - r), (x + r // 8, y - r // 3)]
            pygame.draw.polygon(surf, c, ear1)
            pygame.draw.polygon(surf, c, ear2)
            pygame.draw.circle(surf, add_alpha((255, 255, 255), int(a * 0.75)), (x - r // 3, y - r // 8), max(2, r // 7))
            pygame.draw.circle(surf, add_alpha((255, 255, 255), int(a * 0.75)), (x + r // 3, y - r // 8), max(2, r // 7))
            pygame.draw.circle(surf, add_alpha((30, 30, 40), int(a * 0.9)), (x, y + r // 6), max(2, r // 8))
            return

        if self.kind == "fish":
            body_r = int(s * 0.75)
            pygame.draw.ellipse(surf, c, pygame.Rect(x - body_r, y - body_r // 2, body_r * 2, body_r))
            tail = [(x - body_r, y), (x - body_r - body_r // 2, y - body_r // 3), (x - body_r - body_r // 2, y + body_r // 3)]
            pygame.draw.polygon(surf, c, tail)
            pygame.draw.circle(surf, add_alpha((255, 255, 255), int(a * 0.75)), (x + body_r // 2, y - body_r // 8), max(2, body_r // 6))
            return

        # bird
        wing = int(s * 1.0)
        pygame.draw.arc(surf, c, pygame.Rect(x - wing, y - wing // 2, wing, wing), math.pi, math.tau, 3)
        pygame.draw.arc(surf, c, pygame.Rect(x, y - wing // 2, wing, wing), math.pi, math.tau, 3)


def spawn_particles_burst(particles, x, y, base):
    k = random.randint(18, 32)
    for _ in range(k):
        ang = random.uniform(0, math.tau)
        sp = random.uniform(140, 440)
        vx = math.cos(ang) * sp
        vy = math.sin(ang) * sp
        life = random.uniform(0.6, 1.3)
        size = random.uniform(2.0, 5.0)
        particles.append(Particle(x, y, vx, vy, life, size, base, "spark"))
    particles.append(Particle(x, y, 0, 0, random.uniform(0.6, 1.0), random.uniform(10, 22), base, "ring"))


def spawn_effect(particles, sprites, W, H):
    margin = 40

    if W <= margin * 2:
        x = random.randint(0, W)
    else:
        x = random.randint(margin, W - margin)

    if H <= margin * 2:
        y = random.randint(0, H)
    else:
        y = random.randint(margin, H - margin)
    base = rand_color()

    choice = random.random()

    # 55% classic particles, 45% "big" objects
    if choice < 0.55:
        theme = random.choice(["burst", "comets", "rings", "stars"])
        if theme == "burst":
            spawn_particles_burst(particles, x, y, base)

        elif theme == "comets":
            k = random.randint(8, 14)
            for _ in range(k):
                ang = random.uniform(-math.pi * 0.15, math.pi * 1.15)
                sp = random.uniform(260, 720)
                vx = math.cos(ang) * sp
                vy = math.sin(ang) * sp - random.uniform(80, 240)
                life = random.uniform(0.9, 1.7)
                size = random.uniform(3.0, 7.0)
                particles.append(Particle(x, y, vx, vy, life, size, base, "comet"))
            particles.append(Particle(x, y, 0, 0, random.uniform(0.5, 0.9), random.uniform(12, 26), base, "ring"))

        elif theme == "rings":
            for _ in range(random.randint(2, 4)):
                c = rand_color()
                particles.append(Particle(x, y, 0, 0, random.uniform(0.9, 1.6), random.uniform(16, 30), c, "ring"))
            for _ in range(random.randint(14, 24)):
                ang = random.uniform(0, math.tau)
                sp = random.uniform(100, 260)
                particles.append(Particle(x, y, math.cos(ang) * sp, math.sin(ang) * sp,
                                          random.uniform(0.7, 1.2), random.uniform(2.0, 4.5),
                                          rand_color(), "spark"))

        else:  # stars
            for _ in range(random.randint(6, 12)):
                ang = random.uniform(0, math.tau)
                sp = random.uniform(120, 380)
                vx = math.cos(ang) * sp
                vy = math.sin(ang) * sp - random.uniform(30, 150)
                particles.append(Particle(x, y, vx, vy, random.uniform(0.9, 1.7), random.uniform(5.0, 11.0), rand_color(), "star"))
            for _ in range(random.randint(12, 20)):
                ang = random.uniform(0, math.tau)
                sp = random.uniform(80, 220)
                particles.append(Particle(x, y, math.cos(ang) * sp, math.sin(ang) * sp,
                                          random.uniform(0.6, 1.1), random.uniform(2.0, 4.0),
                                          base, "spark"))
        return

    # big objects
    kind = random.choices(
        ["rocket", "bus", "train", "ball", "cat", "fish", "bird"],
        weights=[20, 14, 14, 18, 12, 10, 12],
        k=1
    )[0]

    if kind == "rocket":
        ang = random.uniform(-math.pi, math.pi)
        sp = random.uniform(420, 980)
        vx = math.cos(ang) * sp
        vy = math.sin(ang) * sp - random.uniform(120, 480)
        sprites.append(SpriteThing(x, y, vx, vy, random.uniform(1.1, 2.2), random.uniform(14, 26), base, "rocket"))
        spawn_particles_burst(particles, x, y, base)

    elif kind in ("bus", "train"):
        vx = random.choice([-1, 1]) * random.uniform(220, 520)
        vy = random.uniform(-40, 40)
        sprites.append(SpriteThing(x, y, vx, vy, random.uniform(1.4, 2.6), random.uniform(16, 26), base, kind))
        if random.random() < 0.6:
            particles.append(Particle(x, y, 0, 0, random.uniform(0.6, 1.0), random.uniform(10, 22), base, "ring"))

    elif kind == "ball":
        vx = random.uniform(-520, 520)
        vy = random.uniform(-880, -420)
        sprites.append(SpriteThing(x, y, vx, vy, random.uniform(1.2, 2.4), random.uniform(14, 26), base, "ball"))
        for _ in range(random.randint(8, 16)):
            particles.append(Particle(x, y, random.uniform(-240, 240), random.uniform(-240, 240),
                                      random.uniform(0.4, 0.9), random.uniform(2.0, 4.0), rand_color(), "spark"))

    else:
        vx = random.uniform(-260, 260)
        vy = random.uniform(-220, 120)
        sprites.append(SpriteThing(x, y, vx, vy, random.uniform(1.1, 2.2), random.uniform(14, 28), base, kind))
        particles.append(Particle(x, y, 0, 0, random.uniform(0.6, 1.0), random.uniform(10, 22), base, "ring"))


def main():
    pygame.init()
    pygame.display.set_caption("KidSmash")

    # Robust fullscreen sizing on Windows (avoid (0,0)+SCALED issue)
    info = pygame.display.Info()
    global W, H
    W, H = info.current_w, info.current_h

    screen = pygame.display.set_mode((W, H), pygame.FULLSCREEN)

    clock = pygame.time.Clock()

    bg = pygame.Surface((W, H)).convert()
    trail = pygame.Surface((W, H), pygame.SRCALPHA)
    fx = pygame.Surface((W, H), pygame.SRCALPHA)

    stars = make_stars(STAR_COUNT, W, H)
    particles = []
    sprites = []

    exit_combo_start = None
    running = True

    while running:
        dt = clock.tick(FPS) / 1000.0

        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pass
            elif e.type == pygame.KEYDOWN:
                n = random.randint(SPAWN_PER_KEY[0], SPAWN_PER_KEY[1])
                for _ in range(n):
                    spawn_effect(particles, sprites, W, H)

                if len(particles) > MAX_OBJECTS:
                    particles = particles[-MAX_OBJECTS:]
                if len(sprites) > max(120, MAX_OBJECTS // 6):
                    sprites = sprites[-max(120, MAX_OBJECTS // 6):]

        if PARENT_EXIT_COMBO:
            keys = pygame.key.get_pressed()
            want = (keys[pygame.K_LCTRL] or keys[pygame.K_RCTRL]) and (keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]) and keys[pygame.K_q]
            now = time.time()
            if want:
                if exit_combo_start is None:
                    exit_combo_start = now
                elif now - exit_combo_start >= PARENT_EXIT_HOLD_SEC:
                    running = False
            else:
                exit_combo_start = None

        # background stars
        bg.fill((5, 6, 14))
        for s in stars:
            x, y, r, b, tw, ph = s
            ph += tw * dt
            s[5] = ph
            twinkle = int(b * (0.65 + 0.35 * (0.5 + 0.5 * math.sin(ph))))
            col = (twinkle, twinkle, twinkle + 10 if twinkle < 245 else 255)
            pygame.draw.circle(bg, col, (x, y), r)

        # Fade trail by multiplying channels (keeps colors lively longer)
        # 255 = no fade, lower = stronger fade
        FADE_MULT = 235
        trail.fill((FADE_MULT, FADE_MULT, FADE_MULT, FADE_MULT), special_flags=pygame.BLEND_RGBA_MULT)

        # update & draw
        fx.fill((0, 0, 0, 0))

        alive_p = []
        for p in particles:
            if p.update(dt, W, H):
                alive_p.append(p)
                p.draw(fx)
        particles = alive_p

        alive_s = []
        for s in sprites:
            if s.update(dt, W, H, particles):
                alive_s.append(s)
                s.draw(fx)
        sprites = alive_s

        trail.blit(fx, (0, 0), special_flags=pygame.BLEND_RGBA_ADD)

        screen.blit(bg, (0, 0))
        screen.blit(trail, (0, 0))
        # extra pop: draw current effects on top as well
        screen.blit(fx, (0, 0), special_flags=pygame.BLEND_RGBA_ADD)
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()