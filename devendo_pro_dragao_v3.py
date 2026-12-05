# Devendo pro Dragao v3 - mundo grande, visual estilo "Hora de Aventura"
# Instale antes com:  pip install pygame-ce
#
# Controles: Setas/WASD andar | ESPACO atacar | E falar com NPC
#            P pagar o dragao | Q beber pocao | R reiniciar no fim
#
# MAPA (da esquerda pra direita):  CAVERNA -> campo -> VILA -> campo -> DRAGAO
# Va pro lado contrario do dragao pra achar a caverna e o mini boss!
#
# FINAIS: pagar 10.000 | derrotar o dragao (segredo) | ruim (dragao chega na forma 5 e o tempo acaba)

import math
import random
import pygame

pygame.init()
W, H = 800, 560
tela = pygame.display.set_mode((W, H))
pygame.display.set_caption("Devendo pro Dragao")
relogio = pygame.time.Clock()
fonte = pygame.font.SysFont("arial", 18, bold=True)
fonte_p = pygame.font.SysFont("arial", 14, bold=True)
fonte_g = pygame.font.SysFont("arial", 46, bold=True)

# ---------- Regras (mexa aqui!) ----------
DIVIDA_INICIAL = 10000
MINUTOS_FORMA = 4            # 5 formas x 4 min = 20 min ate o final ruim
DRAGAO_VIDA = 60             # vida do dragao (final secreto)
CUSTO_ADVOGADO = 150         # cada golpe no dragao custa isso
PRECOS_ESPADA = [200, 500, 1000, 2000]   # nivel 2, 3, 4, 5
PRECO_POCAO = 60
LIMITE_EMPRESTIMO = 1000     # limite TOTAL do agiota
VALOR_EMPRESTIMO = 250       # cada emprestimo (a divida sobe o dobro)
OURO_BOSS = 1500

MUNDO_W, MUNDO_H = 4200, 960
CONTORNO = (38, 24, 52)
BRANCO = (255, 255, 255)
AMARELO = (255, 226, 80)
ROSA = (255, 140, 180)
VERDE_C = (130, 235, 150)
VERMELHO = (255, 110, 120)

TIPOS_SLIME = {
    "campo": {"cor": (255, 140, 180), "hp": 2, "ouro": 10, "dano": 10, "vel": 1},
    "caverna": {"cor": (100, 220, 255), "hp": 5, "ouro": 40, "dano": 15, "vel": 2},
}
FALAS_FORMA = [
    "",
    "O dragao acordou e abriu os olhos...",
    "O dragao esta irritado! Cuidado com o fogo!",
    "O dragao esta FURIOSO!",
    "FORMA FINAL! Pague agora ou a vila sera queimada!",
]
FRASES_DRAGAO = ["Isso mal paga meu monoculo!", "Chamo isso de gorjeta.",
                 "Volte com mais dinheiro!", "Meu monoculo vale mais que voce!"]


def zona(x):
    if x < 1100:
        return "caverna"
    if 1500 <= x <= 2700:
        return "vila"
    return "campo"


def dist(a, b):
    return math.hypot(a.centerx - b.centerx, a.centery - b.centery)


def perto(a, b, r):
    """True se b esta a menos de r pixels de a (contando o tamanho de b)."""
    return dist(a, b) - max(b.w, b.h) / 2 < r


# =====================================================
#  VISUAL: textos, paineis, contorno
# =====================================================
def texto(txt, x, y, cor=BRANCO, f=None, centro=False):
    f = f or fonte
    img = f.render(txt, True, cor)
    borda = f.render(txt, True, CONTORNO)
    if centro:
        x -= img.get_width() // 2
    for ox, oy in ((-2, 0), (2, 0), (0, -2), (0, 2), (-1, -1), (1, 1), (-1, 1), (1, -1)):
        tela.blit(borda, (x + ox, y + oy))
    tela.blit(img, (x, y))


def painel(x, y, w, h, cor=(88, 60, 150)):
    pygame.draw.rect(tela, CONTORNO, (x - 3, y - 3, w + 6, h + 6), border_radius=16)
    pygame.draw.rect(tela, cor, (x, y, w, h), border_radius=13)


def barra(x, y, w, h, fracao, cor):
    fracao = max(0, min(1, fracao))
    pygame.draw.rect(tela, CONTORNO, (x - 2, y - 2, w + 4, h + 4), border_radius=8)
    pygame.draw.rect(tela, (60, 40, 80), (x, y, w, h), border_radius=6)
    if fracao > 0:
        pygame.draw.rect(tela, cor, (x, y, max(6, int(w * fracao)), h), border_radius=6)


def contorno(img, e=2):
    """Poe o contorno grosso escuro em volta do sprite (o charme do estilo)."""
    sil = pygame.mask.from_surface(img).to_surface(
        setcolor=CONTORNO + (255,), unsetcolor=(0, 0, 0, 0))
    out = pygame.Surface((img.get_width() + 2 * e, img.get_height() + 2 * e), pygame.SRCALPHA)
    for dx in range(-e, e + 1):
        for dy in range(-e, e + 1):
            if dx * dx + dy * dy <= e * e + 1:
                out.blit(sil, (e + dx, e + dy))
    out.blit(img, (e, e))
    return out


def clarear(img, q=110):
    c = img.copy()
    c.fill((q, q, q), special_flags=pygame.BLEND_RGB_ADD)
    return c


def clarao(cor, d=60):
    return tuple(max(0, min(255, c + d)) for c in cor)


_sombras = {}


def sombra(alvo, cx, base, largura):
    if largura not in _sombras:
        s = pygame.Surface((largura, largura // 3), pygame.SRCALPHA)
        pygame.draw.ellipse(s, (20, 10, 40, 80), s.get_rect())
        _sombras[largura] = s
    img = _sombras[largura]
    alvo.blit(img, (cx - largura // 2, base - img.get_height() // 2))


# =====================================================
#  VISUAL: sprites
# =====================================================
def sprite_pessoa(roupa, cabelo, item=None):
    s = pygame.Surface((32, 40), pygame.SRCALPHA)
    pygame.draw.rect(s, (70, 60, 110), (9, 31, 5, 8))
    pygame.draw.rect(s, (70, 60, 110), (18, 31, 5, 8))
    pygame.draw.rect(s, roupa, (7, 17, 18, 16), border_radius=4)
    pygame.draw.rect(s, (120, 75, 45), (7, 27, 18, 3))
    pygame.draw.circle(s, (250, 215, 175), (16, 12), 9)
    pygame.draw.ellipse(s, cabelo, (7, 3, 18, 9))
    pygame.draw.circle(s, CONTORNO, (13, 13), 1)
    pygame.draw.circle(s, CONTORNO, (19, 13), 1)
    if item == "espada":
        pygame.draw.line(s, (230, 235, 245), (28, 14), (28, 29), 3)
        pygame.draw.line(s, (130, 90, 40), (25, 24), (31, 24), 3)
    elif item == "martelo":
        pygame.draw.line(s, (130, 90, 40), (27, 16), (27, 32), 3)
        pygame.draw.rect(s, (160, 165, 180), (22, 12, 11, 7))
    elif item == "bruxa":
        pygame.draw.polygon(s, (150, 70, 200), [(4, 8), (16, 0), (28, 8)])
        pygame.draw.line(s, (255, 226, 80), (5, 8), (27, 8), 3)
    elif item == "cartola":
        pygame.draw.rect(s, (40, 30, 50), (9, 0, 14, 8))
        pygame.draw.line(s, (255, 226, 80), (6, 8), (26, 8), 3)
        pygame.draw.ellipse(s, (245, 245, 245), (10, 17, 12, 10))
    return contorno(s)


_cache_slime = {}


def img_slime(cor, extra):
    k = (cor, extra)
    if k not in _cache_slime:
        h = 24 + extra
        s = pygame.Surface((32, h), pygame.SRCALPHA)
        pygame.draw.ellipse(s, cor, (2, 2, 28, h - 2))
        pygame.draw.ellipse(s, clarao(cor, 70), (7, 5, 10, 6))
        for ex in (11, 21):
            pygame.draw.circle(s, BRANCO, (ex, h - 10), 4)
            pygame.draw.circle(s, CONTORNO, (ex, h - 9), 2)
        _cache_slime[k] = contorno(s)
    return _cache_slime[k]


def sprite_boss():
    s = pygame.Surface((110, 92), pygame.SRCALPHA)
    pygame.draw.ellipse(s, (130, 110, 255), (4, 20, 102, 70))
    pygame.draw.ellipse(s, (190, 180, 255), (20, 30, 30, 16))
    for ex in (38, 72):
        pygame.draw.circle(s, BRANCO, (ex, 56), 9)
        pygame.draw.circle(s, CONTORNO, (ex, 58), 4)
    pygame.draw.line(s, CONTORNO, (28, 42), (46, 48), 4)
    pygame.draw.line(s, CONTORNO, (82, 42), (64, 48), 4)
    pygame.draw.polygon(s, (255, 215, 60), [(34, 24), (36, 6), (46, 18), (55, 2),
                                            (64, 18), (74, 6), (76, 24)])
    pygame.draw.arc(s, CONTORNO, (38, 66, 34, 16), 0.3, 2.8, 3)
    return contorno(s, 3)


def sprite_arvore(cor):
    s = pygame.Surface((70, 92), pygame.SRCALPHA)
    pygame.draw.rect(s, (150, 100, 65), (29, 56, 12, 34), border_radius=4)
    pygame.draw.circle(s, cor, (35, 34), 30)
    pygame.draw.circle(s, clarao(cor, 55), (25, 24), 11)
    pygame.draw.arc(s, clarao(cor, -40), (12, 12, 46, 44), 0.5, 3.8, 3)
    return contorno(s)


def sprite_cogumelo():
    s = pygame.Surface((44, 44), pygame.SRCALPHA)
    pygame.draw.rect(s, (235, 225, 245), (17, 22, 10, 20), border_radius=4)
    pygame.draw.ellipse(s, (90, 230, 230), (2, 4, 40, 26))
    for x, y in ((12, 12), (24, 9), (32, 17)):
        pygame.draw.circle(s, (210, 255, 255), (x, y), 3)
    return contorno(s)


def sprite_casa(w, h, parede, telhado, tipo):
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    topo = int(h * 0.42)
    pygame.draw.rect(s, parede, (6, topo, w - 12, h - topo), border_radius=8)
    pygame.draw.polygon(s, telhado, [(0, topo + 8), (w // 2, 2), (w, topo + 8)])
    for k in range(1, 5):
        pygame.draw.line(s, clarao(telhado, 50), (w // 2, 5), (k * w // 5, topo + 6), 3)
    pygame.draw.rect(s, (120, 75, 65), (w // 2 - 12, h - 44, 24, 44),
                     border_top_left_radius=12, border_top_right_radius=12)
    for cx in (24, w - 24):
        pygame.draw.circle(s, (170, 225, 255), (cx, topo + 32), 10)
        pygame.draw.line(s, CONTORNO, (cx - 10, topo + 32), (cx + 10, topo + 32), 2)
    cx, cy = w // 2, topo + 14
    if tipo == "ferreiro":
        pygame.draw.rect(s, (110, 115, 130), (cx - 14, cy - 4, 28, 9))
        pygame.draw.rect(s, (80, 85, 100), (cx - 7, cy + 5, 14, 6))
    elif tipo == "pocoes":
        pygame.draw.circle(s, (255, 90, 190), (cx, cy + 3), 8)
        pygame.draw.rect(s, (230, 230, 240), (cx - 3, cy - 9, 6, 8))
    elif tipo == "agiota":
        pygame.draw.circle(s, (255, 215, 60), (cx, cy + 2), 9)
        pygame.draw.circle(s, (180, 130, 20), (cx, cy + 2), 9, 2)
        s.blit(fonte_p.render("$", True, (130, 85, 10)), (cx - 4, cy - 7))
    else:
        pygame.draw.rect(s, (110, 80, 90), (w - 34, 2, 12, 22))   # chamine
    return contorno(s, 3)


def sprite_fonte():
    s = pygame.Surface((90, 70), pygame.SRCALPHA)
    pygame.draw.ellipse(s, (170, 175, 205), (0, 24, 90, 44))
    pygame.draw.ellipse(s, (90, 180, 255), (8, 30, 74, 30))
    pygame.draw.rect(s, (200, 205, 230), (40, 8, 10, 36))
    pygame.draw.circle(s, (170, 225, 255), (45, 8), 8)
    return contorno(s, 3)


def sprite_dragao(f):
    """f = 0..4: sentado, acordado, irritado, furioso, final."""
    s = pygame.Surface((100, 86), pygame.SRCALPHA)
    cor = [(150, 95, 205), (150, 85, 205), (195, 75, 150), (210, 60, 60), (130, 25, 70)][f]
    esc = tuple(max(0, c - 45) for c in cor)
    if f == 0:
        pygame.draw.ellipse(s, esc, (14, 38, 22, 34))
        pygame.draw.ellipse(s, esc, (64, 38, 22, 34))
    else:
        asa = [(36, 46), (2, 8), (16, 34), (4, 44), (24, 54)]
        pygame.draw.polygon(s, esc, asa)
        pygame.draw.polygon(s, esc, [(100 - x, y) for x, y in asa])
    pygame.draw.polygon(s, cor, [(66, 62), (96, 74), (92, 56), (72, 50)])
    pygame.draw.ellipse(s, cor, (28, 32, 44, 44))
    pygame.draw.ellipse(s, (240, 210, 130), (37, 44, 26, 30))
    pygame.draw.ellipse(s, cor, (32, 10, 36, 30))
    pygame.draw.ellipse(s, clarao(cor, 25), (38, 26, 24, 14))
    pygame.draw.circle(s, (60, 20, 80), (45, 32), 2)
    pygame.draw.circle(s, (60, 20, 80), (55, 32), 2)
    h = 0 if f >= 2 else 2
    pygame.draw.polygon(s, (250, 240, 210), [(34, 16), (30 - h, 2 - h), (40, 12)])
    pygame.draw.polygon(s, (250, 240, 210), [(66, 16), (70 + h, 2 - h), (60, 12)])
    if f == 0:
        pygame.draw.line(s, CONTORNO, (36, 22), (46, 22), 3)   # olhos fechados
        pygame.draw.line(s, CONTORNO, (54, 22), (64, 22), 3)
    else:
        ocor = [(255, 230, 60), (255, 230, 60), (255, 120, 40), (255, 60, 40), (255, 255, 255)][f]
        for ex in (41, 59):
            pygame.draw.circle(s, ocor, (ex, 22), 5)
            pygame.draw.line(s, CONTORNO, (ex, 18), (ex, 26), 2)
    pygame.draw.circle(s, (255, 215, 60), (59, 22), 9, 2)       # monoculo
    pygame.draw.line(s, (255, 215, 60), (66, 28), (72, 48), 1)
    if f >= 3:
        pygame.draw.polygon(s, (255, 130, 30), [(42, 38), (50, 70), (58, 38)])
        pygame.draw.polygon(s, (255, 230, 80), [(46, 38), (50, 58), (54, 38)])
    pygame.draw.ellipse(s, esc, (30, 70, 16, 12))
    pygame.draw.ellipse(s, esc, (54, 70, 16, 12))
    fator = [1.0, 1.1, 1.25, 1.4, 1.6][f]
    s = pygame.transform.scale(s, (int(100 * fator), int(86 * fator)))
    return contorno(s, 3)


# =====================================================
#  MUNDO: terreno, caminhos, construcoes (feito uma vez)
# =====================================================
def criar_mundo():
    rnd = random.Random(5)
    s = pygame.Surface((MUNDO_W, MUNDO_H))
    solidos, objetos = [], []

    def base(x):
        if x < 1100:
            return (92, 82, 118)
        if x > 3300:
            return (124, 90, 156)
        return (118, 205, 92)

    for x in range(0, MUNDO_W, 40):
        pygame.draw.rect(s, base(x), (x, 0, 40, MUNDO_H))
    for _ in range(150):                       # colinas suaves
        x, y = rnd.randint(0, MUNDO_W), rnd.randint(0, MUNDO_H)
        d = rnd.randint(-14, 14)
        c = tuple(max(0, min(255, v + d)) for v in base(x))
        if x < 1100:
            s.set_clip((0, 0, 1100, MUNDO_H))
        elif x > 3300:
            s.set_clip((3300, 0, MUNDO_W - 3300, MUNDO_H))
        else:
            s.set_clip((1100, 0, 2200, MUNDO_H))
        w, h = rnd.randint(120, 320), rnd.randint(80, 200)
        pygame.draw.ellipse(s, c, (x - w // 2, y - h // 2, w, h))
    s.set_clip(None)

    # caminhos de terra
    segs = [((1100, 480), (3600, 480))]
    casas = [  # (x, bottom, w, h, parede, telhado, tipo)
        (1800, 380, 140, 130, (255, 210, 225), (255, 120, 170), "ferreiro"),
        (2150, 380, 140, 130, (210, 235, 255), (150, 110, 230), "pocoes"),
        (2450, 380, 140, 130, (255, 240, 190), (255, 180, 60), "agiota"),
        (1650, 230, 120, 110, (220, 255, 220), (90, 200, 140), "casa"),
        (2000, 220, 120, 110, (255, 225, 205), (240, 120, 100), "casa"),
        (2300, 215, 120, 110, (230, 220, 255), (120, 130, 240), "casa"),
        (2580, 230, 120, 110, (255, 230, 240), (230, 110, 190), "casa"),
        (1650, 740, 120, 110, (255, 235, 200), (240, 150, 70), "casa"),
        (1900, 740, 130, 120, (215, 245, 255), (90, 170, 235), "casa"),
        (2150, 750, 120, 110, (240, 255, 215), (140, 210, 80), "casa"),
        (2400, 740, 130, 120, (255, 215, 235), (220, 90, 160), "casa"),
        (2620, 745, 110, 105, (225, 225, 255), (140, 110, 220), "casa"),
    ]
    for x, b, w, h, pa, te, tp in casas:
        segs.append(((x, 480), (x, b)))
    for cor, r in (((172, 122, 74), 36), ((242, 208, 145), 31)):
        for (x0, y0), (x1, y1) in segs:
            n = int(max(abs(x1 - x0), abs(y1 - y0)) // 10) + 1
            rr = r if (x0, y0) == (1100, 480) else r - 8
            for k in range(n + 1):
                pygame.draw.circle(s, cor, (int(x0 + (x1 - x0) * k / n), int(y0 + (y1 - y0) * k / n)), rr)
    pygame.draw.circle(s, (250, 228, 175), (2100, 480), 100)    # praca
    pygame.draw.circle(s, (232, 192, 135), (2100, 480), 100, 4)

    # lagos
    for x, y in [(1300, 200), (1250, 780), (3050, 770), (2950, 200)]:
        pygame.draw.ellipse(s, CONTORNO, (x - 90, y - 55, 180, 110))
        pygame.draw.ellipse(s, (90, 175, 245), (x - 85, y - 50, 170, 100))
        pygame.draw.ellipse(s, (160, 215, 255), (x - 60, y - 30, 60, 22))
        pygame.draw.circle(s, (110, 220, 120), (x + 30, y + 10), 10)
        solidos.append(pygame.Rect(x - 80, y - 40, 160, 80))

    # chao da caverna: cristais ; campo: tufos e flores ; covil: ouro
    for _ in range(70):
        x, y = rnd.randint(60, 1040), rnd.randint(40, MUNDO_H - 40)
        c = rnd.choice([(110, 235, 255), (255, 130, 220), (170, 140, 255)])
        pts = [(x, y), (x - 7, y - 14), (x, y - 34), (x + 7, y - 14)]
        pygame.draw.polygon(s, c, pts)
        pygame.draw.polygon(s, CONTORNO, pts, 2)
    for _ in range(420):
        x, y = rnd.randint(1110, MUNDO_W - 10), rnd.randint(10, MUNDO_H - 10)
        if x > 3300:
            pygame.draw.polygon(s, (90, 55, 120), [(x, y), (x + 4, y - 12), (x + 8, y)])
        elif rnd.random() < 0.5:
            pygame.draw.line(s, (60, 150, 60), (x, y), (x - 4, y - 8), 3)
            pygame.draw.line(s, (60, 150, 60), (x, y), (x + 4, y - 8), 3)
        else:
            c = rnd.choice([BRANCO, ROSA, (255, 230, 90), (160, 180, 255)])
            pygame.draw.circle(s, c, (x, y), 4)
            pygame.draw.circle(s, (255, 190, 60), (x, y), 1)
    for _ in range(150):                                        # tesouro do dragao
        a, r = rnd.uniform(0, 6.28), math.sqrt(rnd.random())
        x, y = 3850 + math.cos(a) * 190 * r, 530 + math.sin(a) * 90 * r
        pygame.draw.circle(s, CONTORNO, (int(x), int(y)), 9)
        pygame.draw.circle(s, (255, 215, 60), (int(x), int(y)), 7)
        pygame.draw.circle(s, (255, 245, 170), (int(x) - 2, int(y) - 2), 2)

    # entrada da caverna: pedras com abertura no meio e placa
    for y in range(40, MUNDO_H, 75):
        if abs(y - 480) > 90:
            x = 1100 + rnd.randint(-12, 12)
            pygame.draw.circle(s, CONTORNO, (x, y), 44)
            pygame.draw.circle(s, (135, 125, 155), (x, y), 40)
            pygame.draw.circle(s, (180, 170, 200), (x - 12, y - 14), 12)
            solidos.append(pygame.Rect(x - 34, y - 34, 68, 68))
    pygame.draw.rect(s, CONTORNO, (1140, 392, 84, 34), border_radius=6)
    pygame.draw.rect(s, (170, 120, 70), (1143, 395, 78, 28), border_radius=5)
    s.blit(fonte_p.render("CAVERNA", True, BRANCO), (1150, 402))

    # objetos com profundidade (arvores, cogumelos, casas, fonte)
    cores_arv = [(255, 140, 190), (120, 220, 110), (90, 205, 210), (255, 205, 90), (190, 140, 255)]
    arv = {c: sprite_arvore(c) for c in cores_arv}
    for _ in range(300):
        x, y = rnd.randint(40, MUNDO_W - 40), rnd.randint(90, MUNDO_H - 20)
        if zona(x) == "caverna" or 1480 < x < 2720 and 90 < y < 880:
            continue
        if abs(y - 480) < 95 or math.hypot(x - 3850, y - 500) < 280 or math.hypot(x - 1100, y - 480) < 120:
            continue
        img = arv[rnd.choice(cores_arv)]
        sombra(s, x, y, 56)
        objetos.append((y, img, x))
        solidos.append(pygame.Rect(x - 9, y - 12, 18, 12))
    cog = sprite_cogumelo()
    for _ in range(40):
        x, y = rnd.randint(60, 1040), rnd.randint(90, MUNDO_H - 20)
        if abs(y - 480) < 90:
            continue
        sombra(s, x, y, 40)
        objetos.append((y, cog, x))
        solidos.append(pygame.Rect(x - 10, y - 10, 20, 10))
    for x, b, w, h, pa, te, tp in casas:
        sombra(s, x, b, w)
        objetos.append((b, sprite_casa(w, h, pa, te, tp), x))
        solidos.append(pygame.Rect(x - w // 2 + 8, b - int(h * 0.5), w - 16, int(h * 0.5)))
    sombra(s, 2100, 505, 90)
    objetos.append((505, sprite_fonte(), 2100))
    solidos.append(pygame.Rect(2060, 470, 80, 36))
    objetos.sort(key=lambda o: o[0])
    return s, solidos, objetos


def mover(rect, dx, dy):
    rect.x += dx
    if rect.collidelist(solidos) != -1 or rect.left < 0 or rect.right > MUNDO_W:
        rect.x -= dx
    rect.y += dy
    if rect.collidelist(solidos) != -1 or rect.top < 0 or rect.bottom > MUNDO_H:
        rect.y -= dy


mundo, solidos, objetos = criar_mundo()
solidos.append(pygame.Rect(3790, 450, 120, 80))   # o dragao tambem e solido

# sprites fixos
img_jogador = sprite_pessoa((70, 140, 255), (110, 60, 30), "espada")
img_ferreiro = sprite_pessoa((110, 115, 130), (60, 40, 30), "martelo")
img_pocoes = sprite_pessoa((170, 90, 220), (200, 200, 255), "bruxa")
img_agiota = sprite_pessoa((150, 90, 40), (240, 240, 240), "cartola")
img_boss = sprite_boss()
imgs_dragao = [sprite_dragao(i) for i in range(5)]
nuvem = pygame.Surface((300, 150), pygame.SRCALPHA)
for ex, ey, ew, eh in ((10, 50, 140, 70), (90, 20, 150, 90), (150, 55, 140, 70)):
    pygame.draw.ellipse(nuvem, (20, 10, 50, 34), (ex, ey, ew, eh))
nuvens = [(random.uniform(0, MUNDO_W), random.uniform(0, MUNDO_H), random.uniform(0.2, 0.5))
          for _ in range(16)]

dragao = pygame.Rect(0, 0, 120, 80)
dragao.center = (3850, 490)
npcs = [
    {"tipo": "ferreiro", "rect": pygame.Rect(1784, 418, 32, 32), "img": img_ferreiro, "nome": "Ferreiro"},
    {"tipo": "pocoes", "rect": pygame.Rect(2134, 418, 32, 32), "img": img_pocoes, "nome": "Pocoes"},
    {"tipo": "agiota", "rect": pygame.Rect(2434, 418, 32, 32), "img": img_agiota, "nome": "Agiota"},
]


# =====================================================
#  JOGO: estado e regras
# =====================================================
def resetar():
    global jogador, vida, moedas, divida, emprestado, espada, pocoes, inimigos
    global boss, boss_vida, forma, forma_frames, tempo_inv, tempo_spawn, tempo_aura
    global estado, mensagem, tempo_msg, textos, particulas, ataque_t, dragao_vida
    jogador = pygame.Rect(2084, 520, 28, 28)
    vida, moedas, divida, emprestado = 100, 0, DIVIDA_INICIAL, 0
    espada, pocoes = 1, 0
    inimigos = []
    boss = pygame.Rect(380, 450, 90, 70)
    boss_vida = 25
    forma, forma_frames = 0, 0
    dragao_vida = DRAGAO_VIDA
    tempo_inv = tempo_spawn = tempo_aura = ataque_t = 0
    textos, particulas = [], []
    estado = "jogando"
    mensagem = "Junte 10.000 moedas pra pagar o dragao (ele fica no leste)!"
    tempo_msg = 300


def mostrar(txt, frames=170):
    global mensagem, tempo_msg
    mensagem, tempo_msg = txt, frames


def flutuar(txt, x, y, cor=AMARELO):
    textos.append([x, y, txt, cor, 55])


def explodir(x, y, cor, n=12):
    for _ in range(n):
        a, v = random.uniform(0, 6.28), random.uniform(1, 3.5)
        particulas.append([x, y, math.cos(a) * v, math.sin(a) * v, random.randint(18, 32), cor])


def interagir(tipo, n):
    global moedas, divida, emprestado, espada, pocoes
    r = n["rect"]
    if tipo == "ferreiro":
        if espada >= 5:
            mostrar("Ferreiro: sua espada ja e a melhor que eu sei fazer!")
        elif moedas < PRECOS_ESPADA[espada - 1]:
            mostrar("Ferreiro: melhorar a espada custa %d moedas." % PRECOS_ESPADA[espada - 1])
        else:
            moedas -= PRECOS_ESPADA[espada - 1]
            espada += 1
            explodir(r.centerx, r.y, (255, 255, 255), 16)
            mostrar("Espada nivel %d! Mais dano e mais alcance!" % espada)
    elif tipo == "pocoes":
        if pocoes >= 9:
            mostrar("Pocoes: sua bolsa esta cheia (9)!")
        elif moedas < PRECO_POCAO:
            mostrar("Pocoes: cada pocao custa %d moedas." % PRECO_POCAO)
        else:
            moedas -= PRECO_POCAO
            pocoes += 1
            flutuar("+1 pocao", r.centerx, r.y - 10, ROSA)
    else:
        if emprestado + VALOR_EMPRESTIMO > LIMITE_EMPRESTIMO:
            mostrar("Agiota: Chega! Seu limite de %d acabou." % LIMITE_EMPRESTIMO)
        else:
            emprestado += VALOR_EMPRESTIMO
            moedas += VALOR_EMPRESTIMO
            divida += VALOR_EMPRESTIMO * 2
            flutuar("+%d" % VALOR_EMPRESTIMO, r.centerx, r.y - 10)
            mostrar("Agiota: +%d moedas, mas a divida subiu %d!" %
                    (VALOR_EMPRESTIMO, VALOR_EMPRESTIMO * 2))


def atacar():
    global moedas, estado, boss_vida, dragao_vida, ataque_t
    ataque_t = 8
    alcance = 55 + 6 * espada
    vivos = []
    for i in inimigos:
        if perto(jogador, i["rect"], alcance):
            i["hp"] -= espada
        if i["hp"] > 0:
            vivos.append(i)
        else:
            moedas += i["ouro"]
            flutuar("+%d" % i["ouro"], i["rect"].centerx, i["rect"].y)
            explodir(i["rect"].centerx, i["rect"].centery, i["cor"])
    inimigos[:] = vivos
    if boss_vida > 0 and perto(jogador, boss, alcance):
        boss_vida -= espada
        explodir(boss.centerx, boss.centery, (150, 130, 255), 8)
        if boss_vida <= 0:
            moedas += OURO_BOSS
            flutuar("+%d" % OURO_BOSS, boss.centerx, boss.y - 10)
            explodir(boss.centerx, boss.centery, AMARELO, 40)
            mostrar("Voce derrotou o Rei Gelatina! +%d moedas!" % OURO_BOSS)
    if perto(jogador, dragao, alcance):
        if moedas >= CUSTO_ADVOGADO:
            moedas -= CUSTO_ADVOGADO
            dragao_vida -= espada
            flutuar("-%d" % CUSTO_ADVOGADO, jogador.centerx, jogador.y, VERMELHO)
            explodir(dragao.centerx, dragao.centery, (200, 120, 240), 14)
            mostrar("Advogado cobrou %d! Vida do dragao: %d" % (CUSTO_ADVOGADO, max(0, dragao_vida)), 70)
            if dragao_vida <= 0:
                estado = "secreto"
        else:
            mostrar("Advogado: sem %d moedas eu nao trabalho!" % CUSTO_ADVOGADO)


def spawn_slime():
    a = random.uniform(0, 6.28)
    x = jogador.centerx + math.cos(a) * random.randint(420, 520)
    y = jogador.centery + math.sin(a) * random.randint(300, 380)
    if not (50 < x < MUNDO_W - 50 and 50 < y < MUNDO_H - 50) or zona(x) == "vila":
        return
    t = TIPOS_SLIME["caverna" if zona(x) == "caverna" else "campo"]
    r = pygame.Rect(int(x), int(y), 28, 28)
    if r.collidelist(solidos) == -1 and not r.colliderect(dragao.inflate(300, 300)):
        inimigos.append({"rect": r, "hp": t["hp"], "ouro": t["ouro"], "dano": t["dano"],
                         "vel": t["vel"], "cor": t["cor"]})


# =====================================================
#  VISUAL: HUD, minimapa, telas
# =====================================================
AURA_RAIO = [0, 0, 170, 190, 220]
AURA_DANO = [0, 0, 3, 5, 8]
NOMES_FORMA = ["Sentado", "Acordado", "Irritado", "Furioso", "FINAL"]


def hud():
    painel(12, 12, 262, 140)
    texto("VIDA", 24, 20, BRANCO, fonte_p)
    barra(76, 22, 186, 14, vida / 100, (255, 90, 110))
    pygame.draw.circle(tela, CONTORNO, (34, 55), 10)
    pygame.draw.circle(tela, AMARELO, (34, 55), 8)
    texto("%d" % moedas, 52, 45, AMARELO)
    texto("DIVIDA %d" % divida, 24, 70, VERMELHO)
    texto("Espada nv %d   Pocoes %d" % (espada, pocoes), 24, 94, BRANCO, fonte_p)
    texto("DRAGAO: %s (%d/5)" % (NOMES_FORMA[forma], forma + 1), 24, 114, ROSA, fonte_p)
    barra(24, 134, 238, 8, forma_frames / (MINUTOS_FORMA * 3600), (255, 160, 60))


def minimapa():
    x0, y0, w, h = W - 222, H - 46, 210, 34
    painel(x0, y0, w, h, (60, 45, 100))
    k = (w - 16) / MUNDO_W
    for a, b, c in ((0, 1100, (130, 110, 190)), (1500, 2700, (255, 170, 210)),
                    (3300, MUNDO_W, (200, 90, 100))):
        pygame.draw.rect(tela, c, (x0 + 8 + a * k, y0 + 12, (b - a) * k, 10), border_radius=3)
    pygame.draw.circle(tela, (255, 60, 60), (int(x0 + 8 + dragao.centerx * k), y0 + 17), 5)
    if boss_vida > 0:
        pygame.draw.circle(tela, (160, 140, 255), (int(x0 + 8 + boss.centerx * k), y0 + 17), 4)
    pygame.draw.circle(tela, CONTORNO, (int(x0 + 8 + jogador.centerx * k), y0 + 17), 6)
    pygame.draw.circle(tela, BRANCO, (int(x0 + 8 + jogador.centerx * k), y0 + 17), 4)


def balao(txt):
    w = min(W - 40, fonte.size(txt)[0] + 40)
    painel(W // 2 - w // 2, H - 64, w, 38, (88, 60, 150))
    texto(txt, W // 2, H - 56, BRANCO, fonte, centro=True)


def escurecer(cor, alpha):
    f = pygame.Surface((W, H))
    f.fill(cor)
    f.set_alpha(alpha)
    tela.blit(f, (0, 0))


def tela_menu():
    escurecer((110, 190, 255), 150)
    texto("DEVENDO PRO DRAGAO", W // 2, 90, AMARELO, fonte_g, centro=True)
    texto("Voce deve 10.000 moedas ao Barao Ganancia!", W // 2, 160, BRANCO, fonte, centro=True)
    linhas = ["Setas / WASD - andar      ESPACO - atacar", "E - falar com NPCs      Q - beber pocao",
              "P - pagar o dragao (no leste)", "Dica: a caverna do mini boss fica no OESTE!"]
    for i, l in enumerate(linhas):
        texto(l, W // 2, 215 + i * 30, VERDE_C, fonte, centro=True)
    if (pygame.time.get_ticks() // 500) % 2 == 0:
        texto("Aperte ENTER para comecar", W // 2, 380, BRANCO, fonte, centro=True)


def tela_final():
    escurecer((20, 10, 40), 200)
    t = {"vitoria": ("DIVIDA PAGA!", VERDE_C, ["O dragao foi embora chorando", "e a vila esta salva!"]),
         "secreto": ("FINAL SECRETO!", AMARELO, ["Voce derrotou o dragao e ele", "te pagou uma indenizacao!"]),
         "ruim": ("FINAL RUIM", VERMELHO, ["O tempo acabou! O dragao em sua", "forma final queimou a vila inteira."]),
         "derrota": ("GAME OVER", VERMELHO, ["Voce desmaiou..."])}[estado]
    texto(t[0], W // 2, 170, t[1], fonte_g, centro=True)
    for i, l in enumerate(t[2]):
        texto(l, W // 2, 245 + i * 30, BRANCO, fonte, centro=True)
    texto("Aperte R para jogar de novo", W // 2, 245 + len(t[2]) * 30 + 30, BRANCO, fonte, centro=True)


# =====================================================
#  LOOP PRINCIPAL
# =====================================================
resetar()
estado = "menu"
tempo = 0
andando = False
rodando = True

while rodando:
    relogio.tick(60)
    tempo += 1

    for ev in pygame.event.get():
        if ev.type == pygame.QUIT:
            rodando = False
        if ev.type != pygame.KEYDOWN:
            continue
        if estado == "menu":
            if ev.key in (pygame.K_RETURN, pygame.K_SPACE):
                estado = "jogando"
            continue
        if estado != "jogando":
            if ev.key == pygame.K_r:
                resetar()
            continue
        if ev.key == pygame.K_SPACE:
            atacar()
        elif ev.key == pygame.K_e:
            for n in npcs:
                if dist(jogador, n["rect"]) < 90:
                    interagir(n["tipo"], n)
                    break
        elif ev.key == pygame.K_q:
            if pocoes > 0 and vida < 100:
                pocoes -= 1
                vida = min(100, vida + 50)
                flutuar("+50 vida", jogador.centerx, jogador.y, VERDE_C)
        elif ev.key == pygame.K_p and perto(jogador, dragao, 100):
            if moedas <= 0:
                mostrar("Voce nao tem moedas pra pagar!")
            else:
                pago = min(moedas, divida)
                moedas -= pago
                divida -= pago
                flutuar("-%d" % pago, dragao.centerx, dragao.y - 30, VERDE_C)
                explodir(dragao.centerx, dragao.centery, AMARELO, 16)
                mostrar("Dragao: " + random.choice(FRASES_DRAGAO))
                if divida <= 0:
                    estado = "vitoria"

    # ---------- atualizar ----------
    if estado == "jogando":
        t = pygame.key.get_pressed()
        dx = (t[pygame.K_RIGHT] or t[pygame.K_d]) - (t[pygame.K_LEFT] or t[pygame.K_a])
        dy = (t[pygame.K_DOWN] or t[pygame.K_s]) - (t[pygame.K_UP] or t[pygame.K_w])
        antes = jogador.topleft
        mover(jogador, dx * 4, dy * 4)
        andando = jogador.topleft != antes

        # o dragao muda de forma com o tempo
        forma_frames += 1
        if forma_frames >= MINUTOS_FORMA * 3600:
            forma_frames = 0
            forma += 1
            if forma > 4:
                forma = 4
                estado = "ruim"
            else:
                mostrar(FALAS_FORMA[forma], 240)
        # aura de fogo nas formas 3, 4 e 5
        if AURA_RAIO[min(forma, 4)] and perto(jogador, dragao, AURA_RAIO[min(forma, 4)]):
            tempo_aura += 1
            if tempo_aura % 30 == 0:
                vida -= AURA_DANO[forma]
                tempo_inv = max(tempo_inv, 12)
                explodir(jogador.centerx, jogador.centery, (255, 140, 50), 5)

        tempo_spawn -= 1
        if tempo_spawn <= 0:
            tempo_spawn = 80
            if len(inimigos) < 6:
                spawn_slime()
        for i in inimigos[:]:
            r = i["rect"]
            d = dist(r, jogador)
            if d > 900:
                inimigos.remove(i)
                continue
            if d < 340:
                mover(r, i["vel"] * ((jogador.centerx > r.centerx) - (jogador.centerx < r.centerx)),
                      i["vel"] * ((jogador.centery > r.centery) - (jogador.centery < r.centery)))
            if r.colliderect(jogador) and tempo_inv == 0:
                vida -= i["dano"]
                tempo_inv = 40
        if boss_vida > 0 and dist(boss, jogador) < 300:
            boss.x += 2 * ((jogador.centerx > boss.centerx) - (jogador.centerx < boss.centerx))
            boss.y += 2 * ((jogador.centery > boss.centery) - (jogador.centery < boss.centery))
            if boss.colliderect(jogador) and tempo_inv == 0:
                vida -= 25
                tempo_inv = 45
        if tempo_inv > 0:
            tempo_inv -= 1
        if vida <= 0:
            estado = "derrota"

    for p in particulas:
        p[0] += p[2]
        p[1] += p[3]
        p[4] -= 1
    particulas[:] = [p for p in particulas if p[4] > 0]
    for tx in textos:
        tx[1] -= 1
        tx[4] -= 1
    textos[:] = [tx for tx in textos if tx[4] > 0]
    if estado == "jogando" and forma == 0 and tempo % 120 == 0:
        flutuar("Zzz...", dragao.centerx + 30, dragao.y - 40, (200, 220, 255))

    # ---------- desenhar ----------
    camx = max(0, min(MUNDO_W - W, jogador.centerx - W // 2))
    camy = max(0, min(MUNDO_H - H, jogador.centery - H // 2))
    tela.blit(mundo, (0, 0), pygame.Rect(camx, camy, W, H))
    for nx, ny, nv in nuvens:                                  # sombras de nuvens
        x = (nx + tempo * nv) % (MUNDO_W + 600) - 300
        tela.blit(nuvem, (x - camx, ny - camy))

    ents = []
    for b, img, mx in objetos:
        if camx - 160 < mx < camx + W + 160 and camy - 40 < b < camy + H + 160:
            ents.append((b, img, (mx - camx, b - camy)))
    for n in npcs:
        r = n["rect"]
        sombra(tela, r.centerx - camx, r.bottom - camy, 30)
        ents.append((r.bottom, n["img"], (r.centerx - camx, r.bottom - camy)))
    sombra(tela, jogador.centerx - camx, jogador.bottom - camy, 28)
    bob = -int(abs(math.sin(tempo * 0.3)) * 3) if andando else 0
    ij = clarear(img_jogador) if tempo_inv % 10 > 5 else img_jogador
    ents.append((jogador.bottom, ij, (jogador.centerx - camx, jogador.bottom - camy + bob)))
    for i in inimigos:
        r = i["rect"]
        sombra(tela, r.centerx - camx, r.bottom - camy, 28)
        ents.append((r.bottom, img_slime(i["cor"], int(math.sin(tempo * 0.15 + r.x) * 3)),
                     (r.centerx - camx, r.bottom - camy)))
    if boss_vida > 0:
        sombra(tela, boss.centerx - camx, boss.bottom - camy, 90)
        ents.append((boss.bottom, img_boss, (boss.centerx - camx, boss.bottom - camy)))
    sombra(tela, dragao.centerx - camx, dragao.bottom - camy, 130)
    ents.append((dragao.bottom, imgs_dragao[min(forma, 4)], (dragao.centerx - camx, dragao.bottom - camy + 10)))

    for b, img, (px, py) in sorted(ents, key=lambda e: e[0]):
        tela.blit(img, img.get_rect(midbottom=(px, py + 2)))

    if ataque_t > 0:
        pygame.draw.circle(tela, BRANCO, (jogador.centerx - camx, jogador.centery - camy),
                           30 + (8 - ataque_t) * 5, 4)
        ataque_t -= 1
    if boss_vida > 0 and dist(boss, jogador) < 300:
        barra(boss.centerx - camx - 35, boss.y - camy - 26, 70, 9, boss_vida / 25, (160, 140, 255))
    if forma > 0 or dragao_vida < DRAGAO_VIDA:
        barra(dragao.centerx - camx - 40, dragao.y - camy - 70 - forma * 12, 80, 9,
              dragao_vida / DRAGAO_VIDA, (200, 90, 240))
    for p in particulas:
        pygame.draw.circle(tela, p[5], (int(p[0] - camx), int(p[1] - camy)), max(1, p[4] // 7))
    for tx in textos:
        texto(tx[2], tx[0] - camx, tx[1] - camy, tx[3], fonte, centro=True)

    if estado == "jogando":                                    # dicas
        for n in npcs:
            if dist(jogador, n["rect"]) < 90:
                dica = {"ferreiro": "Melhorar espada: %s" % (PRECOS_ESPADA[espada - 1] if espada < 5 else "MAX"),
                        "pocoes": "Comprar pocao: %d" % PRECO_POCAO,
                        "agiota": "Pedir %d (limite %d/%d)" % (VALOR_EMPRESTIMO, emprestado, LIMITE_EMPRESTIMO)}[n["tipo"]]
                texto(n["nome"], n["rect"].centerx - camx, n["rect"].y - camy - 62, AMARELO, fonte_p, centro=True)
                texto("[E] " + dica, n["rect"].centerx - camx, n["rect"].y - camy - 46, BRANCO, fonte_p, centro=True)
        if perto(jogador, dragao, 120):
            texto("[P] Pagar   [ESPACO] Advogado (-%d)" % CUSTO_ADVOGADO,
                  dragao.centerx - camx, dragao.y - camy - 100 - forma * 12, BRANCO, fonte_p, centro=True)

    if tempo_inv > 0:
        f = pygame.Surface((W, H))
        f.fill((220, 0, 40))
        f.set_alpha(tempo_inv * 2)
        tela.blit(f, (0, 0))
    hud()
    minimapa()
    if estado == "jogando" and tempo_msg > 0:
        balao(mensagem)
        tempo_msg -= 1
    if estado == "menu":
        tela_menu()
    elif estado != "jogando":
        tela_final()
    pygame.display.flip()

pygame.quit()
