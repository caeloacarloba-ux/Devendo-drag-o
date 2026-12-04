# Devendo pro Dragao (Pygame)
# Instale antes com:  pip install pygame
#
# Controles:
#   Setas / WASD = andar
#   ESPACO       = atacar (slimes e dragao)
#   E            = pegar emprestimo (perto do Agiota amarelo)
#   P            = pagar a divida (perto do Dragao roxo)
#   R            = reiniciar depois do fim
#
# FINAL NORMAL:  zere a divida.
# FINAL SECRETO: derrote o dragao (cada golpe custa 40 moedas de advogado
#                e o dragao fica mais rapido a cada golpe).
# GAME OVER:     o dragao te encostar ou sua vida zerar.

import math
import random
import pygame

pygame.init()
LARGURA, ALTURA = 640, 480
tela = pygame.display.set_mode((LARGURA, ALTURA))
pygame.display.set_caption("Devendo pro Dragao")
relogio = pygame.time.Clock()
fonte = pygame.font.SysFont(None, 26)
fonte_grande = pygame.font.SysFont(None, 40)

# ---------- Regras do jogo (mexa aqui!) ----------
DIVIDA_INICIAL = 1000
LIMITE_EMPRESTIMO = 200   # maximo TOTAL que o agiota empresta
VALOR_EMPRESTIMO = 50     # quanto ele empresta de cada vez
JUROS_AGIOTA = 2          # voce ganha 50 mas a divida sobe 50 * 2 = 100
SEGUNDOS_JUROS = 30       # a cada quanto tempo a divida cresce 10%
CUSTO_ADVOGADO = 40       # cada golpe no dragao custa isso (honorarios!)
DRAGAO_VIDA = 15          # golpes necessarios pra derrotar o dragao
FURIA_DRAGAO = 0.2        # velocidade extra que o dragao ganha a cada golpe

# ---------- Cores ----------
VERDE = (60, 140, 60)
AZUL = (60, 100, 220)
AMARELO = (240, 220, 60)
VERMELHO = (200, 50, 50)
ROXO = (140, 60, 180)
BRANCO = (255, 255, 255)
PRETO = (0, 0, 0)

FRASES_DRAGAO = [
    "Isso mal paga meu monoculo!",
    "Chamo isso de gorjeta.",
    "Volte quando tiver dinheiro de verdade.",
    "Meu monoculo vale mais que voce!",
]

npc_agiota = pygame.Rect(80, 80, 32, 32)
dragao = pygame.Rect(0, 0, 56, 56)


def distancia(a, b):
    return math.hypot(a.centerx - b.centerx, a.centery - b.centery)


def resetar():
    """Coloca tudo no comeco. Usa 'global' pra mudar as variaveis la de fora."""
    global jogador, vida, moedas, divida, emprestado, inimigos
    global dragao_x, dragao_y, dragao_vida, dragao_furia, tempo_juros, tempo_spawn
    global tempo_invencivel, estado, mensagem, tempo_mensagem
    jogador = pygame.Rect(300, 240, 32, 32)
    vida = 100
    moedas = 0
    divida = DIVIDA_INICIAL
    emprestado = 0
    inimigos = []
    dragao_x, dragao_y = 560.0, 420.0
    dragao_vida = DRAGAO_VIDA
    dragao_furia = 0.0
    tempo_juros = SEGUNDOS_JUROS * 60
    tempo_spawn = 0
    tempo_invencivel = 0
    estado = "jogando"  # jogando / vitoria / secreto / derrota
    mensagem = "Mate slimes pra juntar moedas e pague o dragao (P)!"
    tempo_mensagem = 240


def mostrar(texto, frames=150):
    global mensagem, tempo_mensagem
    mensagem = texto
    tempo_mensagem = frames


def empurrar_dragao(pixels):
    """Empurra o dragao pra longe do jogador."""
    global dragao_x, dragao_y
    dx = dragao.centerx - jogador.centerx
    dy = dragao.centery - jogador.centery
    tamanho = math.hypot(dx, dy) or 1
    dragao_x += dx / tamanho * pixels
    dragao_y += dy / tamanho * pixels
    dragao_x = max(0, min(LARGURA - 56, dragao_x))
    dragao_y = max(0, min(ALTURA - 56, dragao_y))


def desenhar_texto(texto, x, y, cor=BRANCO, f=None):
    tela.blit((f or fonte).render(texto, True, cor), (x, y))


resetar()
rodando = True
while rodando:
    relogio.tick(60)

    # ================= EVENTOS =================
    for ev in pygame.event.get():
        if ev.type == pygame.QUIT:
            rodando = False
        if ev.type != pygame.KEYDOWN:
            continue

        if estado != "jogando":
            if ev.key == pygame.K_r:
                resetar()
            continue

        # ---- ATACAR ----
        if ev.key == pygame.K_SPACE:
            for i in inimigos:
                if distancia(jogador, i["rect"]) < 60:
                    i["vida"] -= 1
            vivos = []
            for i in inimigos:
                if i["vida"] > 0:
                    vivos.append(i)
                else:
                    moedas += 10  # slime morto solta moeda
            inimigos = vivos

            if distancia(jogador, dragao) < 80:
                if moedas >= CUSTO_ADVOGADO:
                    moedas -= CUSTO_ADVOGADO
                    dragao_vida -= 1
                    dragao_furia += FURIA_DRAGAO  # ele fica mais rapido!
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
                empurrar_dragao(200)
                mostrar("Dragao: " + random.choice(FRASES_DRAGAO))
                if divida <= 0:
                    estado = "vitoria"

    # ================= ATUALIZAR =================
    if estado == "jogando":
        # Movimento do jogador
        teclas = pygame.key.get_pressed()
        if teclas[pygame.K_LEFT] or teclas[pygame.K_a]:
            jogador.x -= 4
        if teclas[pygame.K_RIGHT] or teclas[pygame.K_d]:
            jogador.x += 4
        if teclas[pygame.K_UP] or teclas[pygame.K_w]:
            jogador.y -= 4
        if teclas[pygame.K_DOWN] or teclas[pygame.K_s]:
            jogador.y += 4
        jogador.clamp_ip(tela.get_rect())

        # Juros da divida
        tempo_juros -= 1
        if tempo_juros <= 0:
            divida = int(divida * 1.10)
            tempo_juros = SEGUNDOS_JUROS * 60
            mostrar("JUROS! A divida subiu 10%!")

        # Dragao persegue (fica mais rapido quanto maior a divida)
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

    # ================= DESENHAR =================
    tela.fill(VERDE)
    pygame.draw.rect(tela, AMARELO, npc_agiota)
    desenhar_texto("Agiota", npc_agiota.x - 4, npc_agiota.y - 20)
    pygame.draw.rect(tela, ROXO, dragao)
    desenhar_texto("Barao", dragao.x, dragao.y - 20)
    for i in inimigos:
        pygame.draw.rect(tela, VERMELHO, i["rect"])
    cor = BRANCO if tempo_invencivel % 10 > 5 else AZUL
    pygame.draw.rect(tela, cor, jogador)

    # Barra de vida e informacoes
    pygame.draw.rect(tela, PRETO, (10, 10, 204, 24))
    pygame.draw.rect(tela, VERMELHO, (12, 12, 200 * max(vida, 0) // 100, 20))
    desenhar_texto("Moedas: %d" % moedas, 10, 42)
    desenhar_texto("Divida: %d" % divida, 10, 66, AMARELO)
    desenhar_texto("Emprestimo: %d/%d" % (emprestado, LIMITE_EMPRESTIMO), 10, 90)
    desenhar_texto("Juros em: %ds" % (tempo_juros // 60), 10, 114)

    if tempo_mensagem > 0 and estado == "jogando":
        desenhar_texto(mensagem, 10, ALTURA - 30)
        tempo_mensagem -= 1

    # Telas de final
    if estado != "jogando":
        fundo = pygame.Surface((LARGURA, ALTURA))
        fundo.set_alpha(180)
        tela.blit(fundo, (0, 0))
        if estado == "vitoria":
            linhas = ["FINAL: DIVIDA PAGA!", "O dragao foi embora chorando."]
        elif estado == "secreto":
            linhas = ["FINAL SECRETO!", "O dragao te pagou uma indenizacao",
                      "e voce ficou rico!"]
        else:
            linhas = ["GAME OVER", "O dragao tomou a sua casa."]
        y = 170
        for linha in linhas:
            desenhar_texto(linha, 120, y, AMARELO, fonte_grande)
            y += 45
        desenhar_texto("Aperte R para jogar de novo", 190, y + 20)

    pygame.display.flip()

pygame.quit()
