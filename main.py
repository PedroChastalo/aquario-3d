# ======================================================================
# AQUÁRIO 3D — VERSÃO 2  (arquivo PRINCIPAL — comece a ler por aqui)
# ----------------------------------------------------------------------
# Este é o "maestro": ele monta a cena, cria o mundo, liga os controles
# e roda o loop que anima tudo. A lógica pesada está nos outros módulos:
#     cenario.py  -> sala, aquário, decorações, luz e bolhas
#     peixes.py   -> os peixes (corpo 3D + movimentação)
#     comida.py   -> a ração que afunda e é comida
#     camera.py   -> os modos de câmera (livre / seguir / 1ª pessoa / fixa)
#
# COMO UM PROGRAMA DE ANIMAÇÃO 3D FUNCIONA (em VPython):
#   1. Configuramos a cena (tamanho, fundo, luzes, câmera).
#   2. Criamos os objetos UMA vez (eles continuam existindo na tela).
#   3. Entramos num loop infinito: a cada "frame" mexemos um pouquinho na
#      posição dos objetos; o VPython redesenha e isso vira movimento.
#   'rate(60)' pede ~60 frames por segundo. 'dt = 1/60' é quanto tempo
#   passou em cada frame — usamos dt para o movimento ter a mesma
#   velocidade independente do computador.
# ======================================================================
import warnings
warnings.filterwarnings("ignore", category=UserWarning)   # silencia avisos chatos

from vpython import *

# Importa as funções/classes dos nossos módulos.
import cenario as cen
from cenario import criar_cenario, criar_luminaria, aplicar_luminaria, animar_plantas
from peixes import criar_peixes
from comida import GerenciadorComida
from camera import Camera

# ==========================================================
# 1. CONFIGURAÇÃO DA CENA E DA ILUMINAÇÃO
# ==========================================================
# Resolução interna do canvas em 16:9 (o CSS abaixo estica mantendo essa
# proporção, então a cena não fica distorcida).
scene.width = 1600
scene.height = 820
scene.background = color.gray(0.08)   # cinza bem escuro de fundo
scene.autoscale = False               # não deixa o VPython reenquadrar sozinho

# O VPython desenha o canvas num tamanho fixo e sobra MUITO espaço vazio em
# volta na janela. Este CSS injetado faz o canvas preencher a largura toda
# da janela (height:auto mantém a proporção) e deixa a página escura.
scene.append_to_caption("""
<style>
  html, body { margin:0 !important; padding:0 !important;
               background-color:#0c0e13 !important; color:#e8e8e8 !important;
               font-family:'Segoe UI',Helvetica,Arial,sans-serif; overflow-x:hidden; }
  #glowscript { width:100% !important; }
  canvas { width:99vw !important; height:auto !important; display:block; margin:0 auto; }
  .caption { max-width:99vw; padding:6px 12px; }
  a { color:#8ab4ff; }
  select, button { background:#1a1f2b; color:#e8e8e8; border:1px solid #333a4a;
                   border-radius:6px; padding:3px 6px; }
</style>
""")
scene.title = "<b style='font-size:18px'>&#128031; Aquário 3D — V2</b>\n"

# Iluminação: apagamos as luzes padrão para a LUMINÁRIA do aquário ser a
# luz principal. Duas distant_light fracas só revelam a sala e o móvel
# (distant_light = luz direcional, como o sol, vinda de uma direção).
scene.lights = []
distant_light(direction=vector(0.4, -1, -0.3), color=color.gray(0.28))
distant_light(direction=vector(-0.5, -0.7, 0.6), color=color.gray(0.16))

# Posição inicial da câmera: um pouco acima e bem à frente, olhando o centro.
scene.center = vector(0, cen.ALTURA / 2, 0)
scene.camera.pos = vector(0, cen.ALTURA * 0.75, cen.PROFUNDIDADE * 2.4)
scene.camera.axis = scene.center - scene.camera.pos

# ==========================================================
# 2. CONSTRUÇÃO DO MUNDO
# ==========================================================
plantas, bolhas = criar_cenario()   # sala + aquário + decorações; devolve o que é animado
luminaria = criar_luminaria()       # cria a luminária e devolve seu "estado"
aplicar_luminaria(luminaria)        # acende a luz com os valores iniciais

peixes = criar_peixes(18)           # cria o cardume (18 peixes)
comida = GerenciadorComida()        # começa sem nenhuma ração na água

# ==========================================================
# 3. CÂMERA
# ==========================================================
cam = Camera(scene, centro=vector(0, cen.ALTURA / 2, 0),
             dist_base=cen.PROFUNDIDADE * 2.2)
cam.livre()   # começa no modo livre (mouse controla)

# Variáveis que lembram qual peixe está selecionado e o tipo de visão.
idx_peixe = 0           # índice do peixe atual na lista 'peixes'
prim_pessoa = False     # False = 3ª pessoa (atrás); True = 1ª pessoa (boca)


# As funções abaixo são "atalhos" chamados pelos botões E pelo teclado,
# para não repetir código. 'global' permite alterar as variáveis acima.
def seguir(indice):
    """Passa a seguir o peixe de índice 'indice' (dá a volta na lista)."""
    global idx_peixe
    idx_peixe = indice % len(peixes)
    cam.seguir(peixes[idx_peixe], prim_pessoa)
    if menu_peixe is not None:
        menu_peixe.index = idx_peixe   # mantém o menu sincronizado
    atualizar_hud()


def alternar_pessoa():
    """Troca entre 1ª e 3ª pessoa no peixe que já está sendo seguido."""
    global prim_pessoa
    prim_pessoa = not prim_pessoa
    if cam.peixe is not None:
        cam.seguir(cam.peixe, prim_pessoa)
    atualizar_hud()


def camera_livre():
    cam.livre()
    atualizar_hud()


def ir_preset(nome):
    cam.preset(nome)
    atualizar_hud()


# ==========================================================
# 4. INTERFACE (HUD de texto + botões/menus/sliders)
# ==========================================================
# HUD = o texto amarelo no canto. 'pixel_pos=True' posiciona em pixels da
# tela (não em coordenadas 3D), então ele fica fixo no canto.
hud = label(pixel_pos=True, pos=vector(14, scene.height - 22, 0), align='left',
            text="", height=13, color=color.yellow, box=True,
            background=color.black, opacity=0.45)


def atualizar_hud():
    """Reescreve o texto do HUD com o estado atual (visão, luz, ração...)."""
    luz_txt = "ligada" if luminaria['ligada'] else "desligada"
    total_comidos = sum(p.comidos for p in peixes)
    hud.text = (f"Visão: {cam.descricao()}  |  Luminária: {luz_txt}  |  "
                f"Ração: {comida.quantidade()}  |  Comidos: {total_comidos}\n"
                f"F alimentar  V trocar peixe  P 1ª/3ª pessoa  C livre  "
                f"1-4 ângulos fixos  L luz  (clique na água = ração)")


# --- Linha 1 de controles: alimentar + luz ---
# 'bind' recebe a função que roda quando o widget é usado. Usamos 'lambda'
# (função curtinha anônima) para executar uma ou duas ações no clique.
scene.append_to_caption("\n  ")
button(text=" Alimentar (F) ", bind=lambda b: (comida.alimentar(), atualizar_hud()))
scene.append_to_caption("    ")


def _toggle_luz(b):
    """Liga/desliga a luminária e troca o texto do botão."""
    luminaria['ligada'] = not luminaria['ligada']
    aplicar_luminaria(luminaria)
    botao_luz.text = " Apagar luz (L) " if luminaria['ligada'] else " Acender luz (L) "
    atualizar_hud()


botao_luz = button(text=" Apagar luz (L) ", bind=_toggle_luz)
scene.append_to_caption("    Intensidade: ")
# slider da intensidade da luz (0 a 1). s.value é a posição do slider.
slider(bind=lambda s: (luminaria.__setitem__('intensidade', s.value),
                       aplicar_luminaria(luminaria)),
       min=0.0, max=1.0, value=1.0, length=160)

# --- Linha 2: controles de câmera ---
scene.append_to_caption("\n\n  Câmera:  ")
button(text=" Livre (C) ", bind=lambda b: camera_livre())
button(text=" Seguir peixe (V) ", bind=lambda b: seguir(idx_peixe + 1))
button(text=" 1ª/3ª pessoa (P) ", bind=lambda b: alternar_pessoa())
scene.append_to_caption("   Ângulos: ")
button(text=" Frente ", bind=lambda b: ir_preset('frente'))
button(text=" Lado ",   bind=lambda b: ir_preset('lado'))
button(text=" Cima ",   bind=lambda b: ir_preset('cima'))
button(text=" Diagonal ", bind=lambda b: ir_preset('diagonal'))

# --- Linha 3: escolher o peixe + suavidade da câmera ---
scene.append_to_caption("\n\n  Seguir peixe:  ")
menu_peixe = None   # declarado antes porque 'seguir' o referencia
menu_peixe = menu(choices=[f"Peixe {p.numero} — {p.especie}" for p in peixes],
                  bind=lambda m: seguir(m.index), index=0)
scene.append_to_caption("    Suavidade da câmera: ")
# ajusta o quão rápido a câmera persegue o alvo (ver camera.py)
slider(bind=lambda s: setattr(cam, 'suavidade', s.value),
       min=1.0, max=15.0, value=6.0, length=140)
scene.append_to_caption("\n")


# --- Teclado: cada tecla chama o mesmo atalho dos botões ---
def ao_teclar(evt):
    k = evt.key.lower()   # evt.key é a tecla pressionada
    if k == 'f':
        comida.alimentar(); atualizar_hud()
    elif k == 'l':
        _toggle_luz(botao_luz)
    elif k == 'v':
        seguir(idx_peixe + 1)
    elif k == 'p':
        alternar_pessoa()
    elif k == 'c' or k == 'esc':
        camera_livre()
    elif k == '1':
        ir_preset('frente')
    elif k == '2':
        ir_preset('lado')
    elif k == '3':
        ir_preset('cima')
    elif k == '4':
        ir_preset('diagonal')


scene.bind('keydown', ao_teclar)   # liga a função ao evento de teclado


# --- Clique na água: joga ração exatamente onde o mouse clicou ---
def ao_clicar(evt):
    ponto = scene.mouse.pos   # ponto 3D sob o cursor
    # só alimenta se o clique caiu DENTRO do aquário
    if (abs(ponto.x) < cen.X_INT and abs(ponto.z) < cen.Z_INT
            and -1 < ponto.y < cen.ALTURA + 1):
        comida.alimentar(6, centro=ponto)
        atualizar_hud()


scene.bind('click', ao_clicar)

atualizar_hud()   # mostra o HUD já preenchido antes do loop começar

# ==========================================================
# 5. LOOP PRINCIPAL — roda para sempre, ~60 vezes por segundo
# ==========================================================
dt = 1 / 60    # tempo (em segundos) de cada frame
t = 0.0        # tempo total acumulado (usado nas ondas de senos)
frame = 0      # contador de frames (para fazer coisas "de vez em quando")

while True:
    rate(60)   # segura o loop em ~60 FPS (não corre mais que isso)
    t += dt
    frame += 1

    # Ambiente: bolhas sobem todo frame; plantas balançam em frames
    # ALTERNADOS (metade do custo). Fica igual visualmente porque o ângulo
    # da planta é recalculado a partir de 't', não acumulado.
    bolhas.update(dt, t)
    if frame % 2 == 0:
        animar_plantas(plantas, t)

    # Ração: afunda, repousa e se dissolve.
    comida.update(dt, t)

    # Peixes: para cada peixe, achamos o pellet mais próximo (o "cheiro"),
    # pedimos para o peixe se atualizar e vemos se ele comeu.
    for peixe in peixes:
        alvo = comida.mais_proxima(peixe.pos)
        alvo_pos = alvo['esfera'].pos if alvo is not None else None
        peixe.update(dt, t, peixes, alvo_pos)
        if alvo is not None:
            comida.tentar_comer(peixe)

    # Câmera: aplica o modo atual (não faz nada no modo livre).
    cam.update(dt)

    # HUD: atualizamos ~4x por segundo (a cada 15 frames) para economizar.
    if frame % 15 == 0:
        atualizar_hud()
