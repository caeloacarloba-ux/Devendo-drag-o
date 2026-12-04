# Devendo pro Dragao - versao com visual novo (Pygame)
# Instale antes com:  pip install pygame-ce
#
# Controles:
#   Setas / WASD = andar
#   ESPACO       = atacar (slimes e dragao)
#   E            = pegar emprestimo (perto do Agiota)
#   P            = pagar a divida (perto do Dragao)
#   R            = reiniciar depois do fim
#
# FINAL NORMAL:  zere a divida.
# FINAL SECRETO: derrote o dragao (cada golpe custa moedas de advogado).
# GAME OVER:     o dragao te encostar ou sua vida zerar.

import math
import random
import pygame

pygame.init()
LARGURA, ALTURA = 640, 480
tela = pygame.display.set_mode((LARGURA, ALTURA))
pygame.display.set_caption("Devendo pro Dragao")
relogio = pygame.time.Clock()

fonte = pygame.font.SysFont("arial", 18, bold=True)
fonte_pequena = pygame.font.SysFont("arial", 14, bold=True)
fonte_grande = pygame.font.SysFont("arial", 40, bold=True)

# ---------- Regras do jogo (mexa aqui!) ----------
DIVIDA_INICIAL = 1000
LIMITE_EMPRESTIMO = 200   # maximo TOTAL que o agiota empresta
VALOR_EMPRESTIMO = 50     # quanto ele empresta de cada vez
JUROS_AGIOTA = 2          # voce ganha 50 mas a divida sobe 50 * 2 = 100
SEGUNDOS_JUROS = 30       # a cada quanto tempo a divida cresce 10%
CUSTO_ADVOGADO = 40       # cada golpe no dragao custa isso
DRAGAO_VIDA = 15          # golpes necessarios pra derrotar o dragao
FURIA_DRAGAO = 0.2        # velocidade extra do dragao a cada golpe

# ---------- Cores ----------
BRANCO = (255, 255, 255)
AMARELO = (255, 220, 70)
VERMELHO = (230, 70, 80)
VERDE_CLARO = (120, 230, 140)

FRASES_DRAGAO = [
    "Isso mal paga meu monoculo!",
    "Chamo isso de gorjeta.",
    "Volte quando tiver dinheiro de verdade.",
    "Meu monoculo vale mais que voce!",
]


# =====================================================
#  DESENHO: funcoes auxiliares
# =====================================================
def texto(txt, x, y, cor=BRANCO, f=None, centro=False):
    """Escreve texto com uma sombrinha pra ficar legivel."""
    f = f or fonte
    img = f.render(txt, True, cor)
    sombra = f.render(txt, True, (0, 0, 0))
    if centro:
        x = x - img.get_width() // 2
    tela.blit(sombra, (x + 2, y + 2))
    tela.blit(img, (x, y))


def barra(x, y, w, h, fracao, cor):
    fracao = max(0, min(1, fracao))
    pygame.draw.rect(tela, (15, 15, 22), (x, y, w, h), border_radius=6)
    if fracao > 0:
        pygame.draw.rect(tela, cor, (x + 2, y + 2, int((w - 4) * fracao), h - 4),
                         border_radius=5)


_sombras = {}


def desenhar_sombra(cx, base, largura):
    if largura not in _sombras:
        s = pygame.Surface((largura, largura // 3), pygame.SRCALPHA)
        pygame.draw.ellipse(s, (0, 0, 0, 80), s.get_rect())
        _sombras[largura] = s
    img = _sombras[largura]
    tela.blit(img, (cx - largura // 2, base - img.get_height() // 2))


def clarear(img, quanto=110):
    """Copia o sprite deixando ele mais claro (usado no piscar de dano)."""
    c = img.copy()
    c.fill((quanto, quanto, quanto), special_flags=pygame.BLEND_RGB_ADD)
    return c


# =====================================================
#  DESENHO: cenario (desenhado uma vez so)
# =====================================================
def desenhar_arvore(s, x, y):
    pygame.draw.ellipse(s, (40, 100, 45), (x - 24, y + 16, 48, 16))
    pygame.draw.rect(s, (110, 70, 40), (x - 5, y, 10, 24))
    pygame.draw.circle(s, (30, 110, 50), (x, y - 10), 24)
    pygame.draw.circle(s, (40, 135, 60), (x - 6, y - 16), 16)
    pygame.draw.circle(s, (75, 170, 85), (x - 9, y - 20), 7)


def criar_cenario():
    s = pygame.Surface((LARGURA, ALTURA))
    rnd = random.Random(7)  # sempre o mesmo cenario

    # grama xadrez
    for gx in range(0, LARGURA, 32):
        for gy in range(0, ALTURA, 32):
            par = (gx // 32 + gy // 32) % 2 == 0
            pygame.draw.rect(s, (72, 152, 72) if par else (66, 144, 66),
                             (gx, gy, 32, 32))

    # caminho de terra
    pontos = [(96, 120), (190, 190), (300, 250), (420, 320), (540, 400)]
    for p in pontos:
        pygame.draw.circle(s, (150, 118, 80), p, 30)
    for p in pontos:
        pygame.draw.circle(s, (176, 142, 98), p, 24)

    # tufos de grama
    for _ in range(90):
        x, y = rnd.randint(5, LARGURA - 5), rnd.randint(8, ALTURA - 5)
        pygame.draw.line(s, (40, 112, 48), (x, y), (x - 3, y - 6), 2)
        pygame.draw.line(s, (40, 112, 48), (x, y), (x + 3, y - 6), 2)

    # flores
    for _ in range(35):
        x, y = rnd.randint(10, LARGURA - 10), rnd.randint(10, ALTURA - 10)
        cor = rnd.choice([(255, 255, 255), (255, 130, 160), (170, 140, 255)])
        pygame.draw.circle(s, cor, (x, y), 3)
        pygame.draw.circle(s, (255, 220, 70), (x, y), 1)

    # pedras
    for x, y in [(210, 100), (470, 150), (150, 380), (380, 420)]:
        pygame.draw.ellipse(s, (95, 100, 105), (x, y + 4, 24, 14))
        pygame.draw.ellipse(s, (135, 140, 145), (x + 1, y, 22, 14))

    # arvores (ordenadas de cima pra baixo)
    arvores = [(250, 34), (340, 28), (35, 190), (28, 320), (610, 170),
               (605, 280), (60, 430), (170, 445), (300, 450), (430, 452),
               (40, 40)]
    for x, y in sorted(arvores, key=lambda a: a[1]):
        desenhar_arvore(s, x, y)
    return s


cenario = criar_cenario()


# =====================================================
#  DESENHO: sprites (personagens feitos com formas)
# =====================================================
def sprite_jogador():
    s = pygame.Surface((32, 40), pygame.SRCALPHA)
    pygame.draw.rect(s, (60, 55, 95), (9, 31, 5, 8))            # pernas
    pygame.draw.rect(s, (60, 55, 95), (18, 31, 5, 8))
    pygame.draw.rect(s, (50, 95, 215), (7, 17, 18, 16), border_radius=4)   # tunica
    pygame.draw.rect(s, (110, 70, 40), (7, 27, 18, 3))          # cinto
    pygame.draw.circle(s, (245, 205, 165), (16, 12), 9)         # cabeca
    pygame.draw.ellipse(s, (95, 55, 30), (7, 2, 18, 10))        # cabelo
    pygame.draw.circle(s, (20, 20, 30), (13, 13), 1)            # olhos
    pygame.draw.circle(s, (20, 20, 30), (19, 13), 1)
    pygame.draw.line(s, (225, 230, 240), (28, 14), (28, 29), 3)  # espada
    pygame.draw.line(s, (130, 90, 40), (25, 24), (31, 24), 3)
    return s


def sprite_slime(altura_extra=0):
    h = 24 + altura_extra
    s = pygame.Surface((32, h), pygame.SRCALPHA)
    pygame.draw.ellipse(s, (60, 185, 90), (2, 2, 28, h - 2))
    pygame.draw.ellipse(s, (115, 230, 135), (7, 5, 10, 6))      # brilho
    for ex in (11, 21):
        pygame.draw.circle(s, BRANCO, (ex, h - 10), 4)
        pygame.draw.circle(s, (20, 40, 25), (ex, h - 9), 2)
    return s


def sprite_agiota():
    s = pygame.Surface((36, 48), pygame.SRCALPHA)
    pygame.draw.polygon(s, (140, 85, 35), [(18, 22), (3, 46), (33, 46)])    # manto
    pygame.draw.line(s, (235, 195, 60), (3, 46), (33, 46), 3)
    pygame.draw.circle(s, (245, 205, 165), (18, 16), 8)                      # cabeca
    pygame.draw.ellipse(s, (240, 240, 240), (11, 18, 14, 11))                # barba
    pygame.draw.rect(s, (40, 30, 35), (8, 9, 20, 4))                         # chapeu
    pygame.draw.rect(s, (40, 30, 35), (11, 0, 14, 10))
    pygame.draw.circle(s, (20, 20, 30), (15, 16), 1)
    pygame.draw.circle(s, (20, 20, 30), (21, 16), 1)
    pygame.draw.circle(s, (240, 200, 50), (30, 38), 7)                       # saco de moedas
    pygame.draw.circle(s, (170, 130, 20), (30, 38), 7, 2)
    s.blit(fonte_pequena.render("$", True, (120, 80, 10)), (26, 30))
    return s


def sprite_dragao():
    s = pygame.Surface((84, 76), pygame.SRCALPHA)
    roxo, escuro = (140, 60, 180), (100, 40, 140)
    asa = [(30, 40), (2, 10), (14, 32), (4, 38), (20, 46)]
    pygame.draw.polygon(s, escuro, asa)                                      # asa esq
    pygame.draw.polygon(s, escuro, [(84 - x, y) for x, y in asa])            # asa dir
    pygame.draw.polygon(s, roxo, [(56, 56), (82, 66), (78, 52), (62, 48)])   # cauda
    pygame.draw.ellipse(s, roxo, (20, 28, 44, 40))                           # corpo
    pygame.draw.ellipse(s, (235, 205, 125), (29, 38, 26, 28))                # barriga
    pygame.draw.ellipse(s, roxo, (24, 8, 36, 30))                            # cabeca
    pygame.draw.ellipse(s, (165, 85, 205), (30, 22, 24, 14))                 # focinho
    pygame.draw.circle(s, (60, 20, 80), (37, 29), 2)                         # narinas
    pygame.draw.circle(s, (60, 20, 80), (47, 29), 2)
    pygame.draw.polygon(s, (250, 240, 210), [(26, 14), (22, 2), (32, 10)])   # chifres
    pygame.draw.polygon(s, (250, 240, 210), [(58, 14), (62, 2), (52, 10)])
    pygame.draw.circle(s, (255, 230, 60), (33, 19), 4)                       # olhos
    pygame.draw.circle(s, (255, 230, 60), (51, 19), 4)
    pygame.draw.line(s, (30, 10, 40), (33, 16), (33, 22), 2)
    pygame.draw.line(s, (30, 10, 40), (51, 16), (51, 22), 2)
    pygame.draw.circle(s, (255, 215, 60), (51, 19), 8, 2)                    # monoculo
    pygame.draw.line(s, (255, 215, 60), (57, 24), (62, 44), 1)               # correntinha
    pygame.draw.ellipse(s, escuro, (24, 62, 14, 10))                         # pes
    pygame.draw.ellipse(s, escuro, (46, 62, 14, 10))
    return s


img_jogador = sprite_jogador()
img_agiota = sprite_agiota()
img_dragao = sprite_dragao()

npc_agiota = pygame.Rect(90, 90, 32, 32)
dragao = pygame.Rect(0, 0, 56, 56)


# =====================================================
#  JOGO: estado e regras
# =====================================================
def distancia(a, b):
    return math.hypot(a.centerx - b.centerx, a.centery - b.centery)


def resetar():
    """Coloca tudo no comeco. Usa 'global' pra mudar as variaveis la de fora."""
    global jogador, vida, moedas, divida, emprestado, inimigos
    global dragao_x, dragao_y, dragao_vida, dragao_furia, tempo_juros, tempo_spawn
    global tempo_invencivel, estado, mensagem, tempo_mensagem
    global textos, particulas, ataque_tempo
    jogador = pygame.Rect(300, 240, 32, 32)
    vida = 100
    moedas = 0
    divida = DIVIDA_INICIAL
    emprestado = 0
    inimigos = []
    dragao_x, dragao_y = 540.0, 400.0
    dragao_vida = DRAGAO_VIDA
    dragao_furia = 0.0
    tempo_juros = SEGUNDOS_JUROS * 60
    tempo_spawn = 0
    tempo_invencivel = 0
    textos = []
    particulas = []
    ataque_tempo = 0
    estado = "jogando"  # menu / jogando / vitoria / secreto / derrota
    mensagem = "Mate slimes pra juntar moedas e pague o dragao (P)!"
    tempo_mensagem = 240


def mostrar(txt, frames=150):
    global mensagem, tempo_mensagem
    mensagem = txt
    tempo_mensagem = frames


def flutuar(txt, x, y, cor=AMARELO):
    """Texto que sobe e some (ex: +10)."""
    textos.append([x, y, txt, cor, 50])


def explodir(x, y, cor, n=10):
    """Solta particulas coloridas."""
    for _ in range(n):
        ang = random.uniform(0, 6.28)
        vel = random.uniform(1, 3.5)
        particulas.append([x, y, math.cos(ang) * vel, math.sin(ang) * vel,
                           random.randint(18, 32), cor])


def empurrar_dragao(pixels):
    global dragao_x, dragao_y
    dx = dragao.centerx - jogador.centerx
    dy = dragao.centery - jogador.centery
    tamanho = math.hypot(dx, dy) or 1
    dragao_x += dx / tamanho * pixels
    dragao_y += dy / tamanho * pixels
    dragao_x = max(0, min(LARGURA - 56, dragao_x))
    dragao_y = max(0, min(ALTURA - 56, dragao_y))


# =====================================================
#  DESENHO: HUD, telas e balao
# =====================================================
def desenhar_hud():
    x0, y0, w, h = LARGURA - 232, 8, 224, 126
    painel = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(painel, (20, 20, 32, 175), (0, 0, w, h), border_radius=12)
    pygame.draw.rect(painel, (255, 255, 255, 70), (0, 0, w, h), 2, border_radius=12)
    tela.blit(painel, (x0, y0))

    texto("VIDA", x0 + 10, y0 + 10, BRANCO, fonte_pequena)
    barra(x0 + 62, y0 + 10, 152, 16, vida / 100, (225, 60, 75))

    pygame.draw.circle(tela, (245, 205, 55), (x0 + 20, y0 + 43), 8)
    pygame.draw.circle(tela, (170, 125, 15), (x0 + 20, y0 + 43), 8, 2)
    texto("%d" % moedas, x0 + 36, y0 + 33, AMARELO)

    texto("DIVIDA", x0 + 10, y0 + 56, BRANCO, fonte_pequena)
    texto("%d" % divida, x0 + 76, y0 + 53, VERMELHO)

    texto("AGIOTA", x0 + 10, y0 + 81, BRANCO, fonte_pequena)
    barra(x0 + 76, y0 + 81, 138, 14, emprestado / LIMITE_EMPRESTIMO, (230, 150, 50))
    texto("%d/%d" % (emprestado, LIMITE_EMPRESTIMO), x0 + 112, y0 + 80,
          BRANCO, fonte_pequena)

    texto("JUROS", x0 + 10, y0 + 103, BRANCO, fonte_pequena)
    barra(x0 + 76, y0 + 103, 138, 14, tempo_juros / (SEGUNDOS_JUROS * 60),
          (170, 90, 220))


def desenhar_balao(txt):
    w = LARGURA - 24
    balao = pygame.Surface((w, 34), pygame.SRCALPHA)
    pygame.draw.rect(balao, (20, 20, 32, 190), (0, 0, w, 34), border_radius=14)
    pygame.draw.rect(balao, (255, 255, 255, 80), (0, 0, w, 34), 2, border_radius=14)
    tela.blit(balao, (12, ALTURA - 46))
    texto(txt, LARGURA // 2, ALTURA - 40, BRANCO, fonte, centro=True)


def escurecer(alpha):
    fundo = pygame.Surface((LARGURA, ALTURA))
    fundo.set_alpha(alpha)
    tela.blit(fundo, (0, 0))


def tela_menu():
    escurecer(150)
    texto("DEVENDO PRO DRAGAO", LARGURA // 2, 90, AMARELO, fonte_grande, centro=True)
    texto("Voce deve 1000 moedas ao Barao Ganancia...", LARGURA // 2, 150,
          BRANCO, fonte, centro=True)
    linhas = ["Setas / WASD  -  andar",
              "ESPACO  -  atacar",
              "E  -  pedir emprestimo ao agiota",
              "P  -  pagar o dragao"]
    for i, l in enumerate(linhas):
        texto(l, LARGURA // 2, 200 + i * 26, VERDE_CLARO, fonte, centro=True)
    if (pygame.time.get_ticks() // 500) % 2 == 0:
        texto("Aperte ENTER para comecar", LARGURA // 2, 350, BRANCO, fonte,
              centro=True)


def tela_final():
    escurecer(190)
    if estado == "vitoria":
        titulo, cor = "DIVIDA PAGA!", VERDE_CLARO
        linhas = ["O dragao foi embora chorando."]
    elif estado == "secreto":
        titulo, cor = "FINAL SECRETO!", AMARELO
        linhas = ["O dragao te pagou uma indenizacao", "e voce ficou rico!"]
    else:
        titulo, cor = "GAME OVER", VERMELHO
        linhas = ["O dragao tomou a sua casa."]
    texto(titulo, LARGURA // 2, 150, cor, fonte_grande, centro=True)
    for i, l in enumerate(linhas):
        texto(l, LARGURA // 2, 210 + i * 28, BRANCO, fonte, centro=True)
    texto("Aperte R para jogar de novo", LARGURA // 2, 210 + len(linhas) * 28 + 30,
          BRANCO, fonte, centro=True)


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

    # ================= EVENTOS =================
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

        # ---- ATACAR ----
        if ev.key == pygame.K_SPACE:
            ataque_tempo = 8
            for i in inimigos:
                if distancia(jogador, i["rect"]) < 60:
                    i["vida"] -= 1
            vivos = []
            for i in inimigos:
                if i["vida"] > 0:
                    vivos.append(i)
                else:
                    moedas += 10  # slime morto solta moeda
                    flutuar("+10", i["rect"].centerx, i["rect"].y)
                    explodir(i["rect"].centerx, i["rect"].centery, (100, 220, 120))
            inimigos = vivos

            if distancia(jogador, dragao) < 80:
                if moedas >= CUSTO_ADVOGADO:
                    moedas -= CUSTO_ADVOGADO
                    dragao_vida -= 1
                    dragao_furia += FURIA_DRAGAO  # ele fica mais rapido!
                    flutuar("-%d" % CUSTO_ADVOGADO, jogador.centerx, jogador.y, VERMELHO)
                    explodir(dragao.centerx, dragao.centery, (190, 100, 230), 14)
                    mostrar("Advogado cobrou %d! Vida do dragao: %d" %
                            (CUSTO_ADVOGADO, dragao_vida), 60)
                    if dragao_vida <= 0:
                        estado = "secreto"
                else:
                    mostrar("Advogado: sem %d moedas eu nao trabalho!" % CUSTO_ADVOGADO)

        # ---- PEGAR EMPRESTIMO ----
        if ev.key == pygame.K_e and distancia(jogador, npc_agiota) < 70:
            if emprestado + VALOR_EMPRESTIMO > LIMITE_EMPRESTIMO:
                mostrar("Agiota: Chega! Seu limite de %d acabou." % LIMITE_EMPRESTIMO)
            else:
                emprestado += VALOR_EMPRESTIMO
                moedas += VALOR_EMPRESTIMO
                divida += VALOR_EMPRESTIMO * JUROS_AGIOTA
                flutuar("+%d" % VALOR_EMPRESTIMO, npc_agiota.centerx, npc_agiota.y - 20)
                mostrar("Agiota: +%d moedas, mas a divida subiu %d!" %
                        (VALOR_EMPRESTIMO, VALOR_EMPRESTIMO * JUROS_AGIOTA))

        # ---- PAGAR O DRAGAO ----
        if ev.key == pygame.K_p and distancia(jogador, dragao) < 90:
            if moedas <= 0:
                mostrar("Voce nao tem moedas pra pagar!")
            else:
                pagamento = min(moedas, divida)
                moedas -= pagamento
                divida -= pagamento
                flutuar("-%d" % pagamento, dragao.centerx, dragao.y - 10, VERDE_CLARO)
                explodir(dragao.centerx, dragao.centery, (255, 220, 70), 12)
                empurrar_dragao(200)
                mostrar("Dragao: " + random.choice(FRASES_DRAGAO))
                if divida <= 0:
                    estado = "vitoria"

    # ================= ATUALIZAR =================
    if estado == "jogando":
        teclas = pygame.key.get_pressed()
        antes = jogador.topleft
        if teclas[pygame.K_LEFT] or teclas[pygame.K_a]:
            jogador.x -= 4
        if teclas[pygame.K_RIGHT] or teclas[pygame.K_d]:
            jogador.x += 4
        if teclas[pygame.K_UP] or teclas[pygame.K_w]:
            jogador.y -= 4
        if teclas[pygame.K_DOWN] or teclas[pygame.K_s]:
            jogador.y += 4
        jogador.clamp_ip(tela.get_rect())
        andando = jogador.topleft != antes

        # Juros da divida
        tempo_juros -= 1
        if tempo_juros <= 0:
            divida = int(divida * 1.10)
            tempo_juros = SEGUNDOS_JUROS * 60
            mostrar("JUROS! A divida subiu 10%!")

        # Dragao persegue (mais rapido com divida alta e com furia)
        velocidade_dragao = 0.5 + divida / 1500 + dragao_furia
        dx = jogador.centerx - dragao.centerx
        dy = jogador.centery - dragao.centery
        tamanho = math.hypot(dx, dy) or 1
        dragao_x += dx / tamanho * velocidade_dragao
        dragao_y += dy / tamanho * velocidade_dragao
        dragao.topleft = (int(dragao_x), int(dragao_y))

        if dragao.colliderect(jogador):
            estado = "derrota"

        # Nascem slimes de tempos em tempos (maximo 5)
        tempo_spawn -= 1
        if tempo_spawn <= 0 and len(inimigos) < 5:
            tempo_spawn = 150
            x = random.choice([20, LARGURA - 50])
            y = random.randint(40, ALTURA - 60)
            inimigos.append({"rect": pygame.Rect(x, y, 28, 28), "vida": 2})

        # Slimes perseguem e machucam
        for i in inimigos:
            r = i["rect"]
            r.x += 1 if r.x < jogador.x else -1 if r.x > jogador.x else 0
            r.y += 1 if r.y < jogador.y else -1 if r.y > jogador.y else 0
            if r.colliderect(jogador) and tempo_invencivel == 0:
                vida -= 10
                tempo_invencivel = 40
        if tempo_invencivel > 0:
            tempo_invencivel -= 1
        if vida <= 0:
            estado = "derrota"
    else:
        dragao.topleft = (int(dragao_x), int(dragao_y))

    # Particulas e textos flutuantes
    for p in particulas:
        p[0] += p[2]
        p[1] += p[3]
        p[4] -= 1
    particulas = [p for p in particulas if p[4] > 0]
    for t in textos:
        t[1] -= 1
        t[4] -= 1
    textos = [t for t in textos if t[4] > 0]

    # ================= DESENHAR =================
    tela.blit(cenario, (0, 0))

    # sombras primeiro
    desenhar_sombra(npc_agiota.centerx, npc_agiota.bottom, 30)
    desenhar_sombra(jogador.centerx, jogador.bottom, 28)
    desenhar_sombra(dragao.centerx, dragao.bottom + 4, 64)
    for i in inimigos:
        desenhar_sombra(i["rect"].centerx, i["rect"].bottom, 26)

    # personagens ordenados por "profundidade" (quem esta mais embaixo fica na frente)
    desenhos = []
    desenhos.append((npc_agiota.bottom, img_agiota, (npc_agiota.x - 2, npc_agiota.y - 16)))

    bob = -int(abs(math.sin(tempo * 0.3)) * 3) if andando and estado == "jogando" else 0
    img_j = clarear(img_jogador) if tempo_invencivel % 10 > 5 else img_jogador
    desenhos.append((jogador.bottom, img_j, (jogador.x, jogador.bottom - 40 + bob)))

    for i in inimigos:
        esticar = int(math.sin(tempo * 0.15 + i["rect"].x) * 3)
        img_s = sprite_slime(esticar)
        desenhos.append((i["rect"].bottom, img_s,
                         (i["rect"].x - 2, i["rect"].bottom - img_s.get_height())))

    img_d = img_dragao
    if dragao_furia > 0:  # fica avermelhado quando furioso
        img_d = img_dragao.copy()
        img_d.fill((min(140, int(dragao_furia * 60)), 0, 0),
                   special_flags=pygame.BLEND_RGB_ADD)
    pos_d = img_d.get_rect(midbottom=(dragao.centerx, dragao.bottom + 8))
    desenhos.append((dragao.bottom, img_d, pos_d.topleft))

    for _, img, pos in sorted(desenhos, key=lambda d: d[0]):
        tela.blit(img, pos)

    # efeito do ataque (circulo que cresce)
    if ataque_tempo > 0:
        raio = 28 + (8 - ataque_tempo) * 4
        pygame.draw.circle(tela, (255, 255, 255), jogador.center, raio, 3)
        ataque_tempo -= 1

    # barra de vida do dragao (aparece depois do primeiro golpe)
    if dragao_furia > 0:
        barra(dragao.centerx - 30, dragao.y - 24, 60, 10, dragao_vida / DRAGAO_VIDA,
              (190, 80, 230))

    # dicas de tecla quando esta perto
    if estado == "jogando":
        if distancia(jogador, npc_agiota) < 70:
            texto("[E] Pedir emprestimo", npc_agiota.centerx, npc_agiota.y - 36,
                  AMARELO, fonte_pequena, centro=True)
        if distancia(jogador, dragao) < 90:
            texto("[P] Pagar   [ESPACO] Advogado (-%d)" % CUSTO_ADVOGADO,
                  dragao.centerx, dragao.y - 44, BRANCO, fonte_pequena, centro=True)

    for p in particulas:
        pygame.draw.circle(tela, p[5], (int(p[0]), int(p[1])), max(1, p[4] // 8))
    for t in textos:
        texto(t[2], t[0], t[1], t[3], fonte, centro=True)

    # flash vermelho ao levar dano
    if tempo_invencivel > 0:
        flash = pygame.Surface((LARGURA, ALTURA))
        flash.fill((200, 0, 0))
        flash.set_alpha(tempo_invencivel * 2)
        tela.blit(flash, (0, 0))

    desenhar_hud()

    if estado == "jogando" and tempo_mensagem > 0:
        desenhar_balao(mensagem)
        tempo_mensagem -= 1

    if estado == "menu":
        tela_menu()
    elif estado != "jogando":
        tela_final()

    pygame.display.flip()

pygame.quit()
