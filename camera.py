# ======================================================================
# CAMERA.PY — Sistema de câmera com transições suaves
# ----------------------------------------------------------------------
# A "câmera" é o olho do observador: de onde olhamos (scene.camera.pos) e
# para onde olhamos (scene.camera.axis, um vetor que aponta na direção do
# olhar). Esta classe decide esses dois valores a cada frame.
#
# MODOS DISPONÍVEIS:
#   'livre'     -> o usuário gira a cena com o mouse (padrão do VPython)
#   'seguir'    -> acompanha um peixe em 3ª pessoa (câmera atrás dele)
#   'primeira'  -> visão em 1ª pessoa, grudada na boca do peixe
#   'preset'    -> ângulos fixos prontos (frente, lado, cima, diagonal)
#
# IDEIA-CHAVE (suavização exponencial):
#   Em vez de teleportar a câmera direto para o alvo, a cada frame damos só
#   um "passo" na direção dele:
#         atual = atual + (alvo - atual) * k
#   Com k pequeno, a câmera se aproxima do alvo aos poucos. Isso cria
#   transições macias ao trocar de modo e, principalmente, impede o
#   "tremor" da 1ª pessoa quando o peixe serpenteia de um lado para o outro.
# ======================================================================
from vpython import *


class Camera:
    def __init__(self, scene, centro, dist_base):
        self.scene = scene            # a cena do VPython que vamos controlar
        self.centro = vector(centro)  # ponto central do aquário
        self.dist = dist_base         # distância base dos ângulos fixos

        self.modo = 'livre'
        self.peixe = None             # peixe seguido (modos seguir/primeira)
        self.suavidade = 6.0          # maior = câmera chega mais rápido no alvo

        # Estado da suavização: a posição e o eixo "atuais" que vamos
        # empurrando em direção ao alvo, frame a frame.
        self.pos_atual = vector(scene.camera.pos)
        self.axis_atual = vector(scene.camera.axis)

        # Direção de nado FILTRADA. A velocidade real do peixe oscila muito
        # (ele serpenteia), então guardamos uma versão "amortecida" dessa
        # direção para a câmera não balançar a cada rebolada.
        self.dir_suave = None

        # Ângulos predefinidos. Cada um é uma tripla:
        #   (posição da câmera, ponto para onde olhar, vetor "para cima")
        cy = centro.y
        self.presets = {
            'frente':   (vector(0, cy, dist_base),            centro, vector(0, 1, 0)),
            'lado':     (vector(dist_base, cy, 0),            centro, vector(0, 1, 0)),
            # na vista de cima o "up" não pode ser (0,1,0) (ficaria paralelo
            # ao olhar); usamos (0,0,-1) para a imagem não degenerar
            'cima':     (vector(0.01, cy + dist_base, 0),     centro, vector(0, 0, -1)),
            'diagonal': (vector(dist_base * 0.75, cy + dist_base * 0.45,
                                dist_base * 0.75),            centro, vector(0, 1, 0)),
        }
        self._preset_atual = None

    # ==================================================================
    # TROCA DE MODO (chamadas pelos botões/teclas do main.py)
    # ==================================================================
    def livre(self):
        """Devolve o controle ao mouse (orbitar/zoom padrão do VPython)."""
        self.modo = 'livre'
        self.peixe = None
        self._preset_atual = None
        self.scene.up = vector(0, 1, 0)   # desfaz o 'up' deitado do preset "cima"
        self.scene.userspin = True        # deixa o usuário girar com o mouse
        self.scene.userzoom = True        # deixa o usuário dar zoom
        self.scene.autoscale = False

    def seguir(self, peixe, primeira_pessoa=False):
        """Começa a seguir um peixe, em 3ª pessoa (atrás) ou 1ª pessoa (boca)."""
        self._sair_do_livre()
        self.modo = 'primeira' if primeira_pessoa else 'seguir'
        self.peixe = peixe
        self._preset_atual = None
        self.dir_suave = None   # zera o filtro de direção para o novo peixe

    def alternar_pessoa(self):
        """Troca entre 3ª e 1ª pessoa mantendo o mesmo peixe."""
        if self.peixe is not None:
            self.modo = 'primeira' if self.modo == 'seguir' else 'seguir'

    def preset(self, nome):
        """Vai para um ângulo fixo ('frente', 'lado', 'cima', 'diagonal')."""
        if nome not in self.presets:
            return
        self._sair_do_livre()
        self.modo = 'preset'
        self.peixe = None
        self._preset_atual = nome

    def _sair_do_livre(self):
        """Ao sair do modo livre, desligamos o controle do mouse e copiamos
        a posição atual da câmera para a suavização começar DAQUI — assim a
        transição parte de onde o usuário tinha deixado, sem um salto feio."""
        self.scene.userspin = False
        self.scene.userzoom = False
        self.pos_atual = vector(self.scene.camera.pos)
        self.axis_atual = vector(self.scene.camera.axis)

    # ==================================================================
    # CÁLCULO DO ALVO (para onde a câmera quer ir neste frame)
    # ==================================================================
    def _direcao_peixe(self, dt):
        """Devolve a direção de nado do peixe já FILTRADA (low-pass).

        'bruta' é a direção instantânea (que treme). A cada frame damos um
        passo pequeno (kd) em direção a ela; como kd é pequeno, a direção
        resultante muda devagar e a câmera fica estável."""
        p = self.peixe
        bruta = p.vel.norm() if p.vel.mag > 1e-6 else vector(0, 0, 1)
        if self.dir_suave is None:
            self.dir_suave = vector(bruta)          # primeira vez: adota a bruta
        else:
            kd = min(1.0, 3.0 * dt)                 # filtro lento (estável)
            self.dir_suave = self.dir_suave + (bruta - self.dir_suave) * kd
            if self.dir_suave.mag > 1e-6:
                self.dir_suave = self.dir_suave.norm()
        return self.dir_suave

    def _alvo(self, dt):
        """Devolve (posição_alvo, ponto_que_olha, vetor_up) do frame atual."""
        # Ângulo fixo: o alvo é a tripla guardada no preset.
        if self.modo == 'preset':
            pos, olhar, up = self.presets[self._preset_atual]
            return vector(pos), vector(olhar), vector(up)

        # Seguindo um peixe:
        if self.peixe is not None:
            p = self.peixe
            d = self._direcao_peixe(dt)   # direção suave do nado
            if self.modo == 'primeira':
                # logo à frente da boca, olhando para onde o peixe vai
                pos = p.pos + d * (p.comp * 0.6)
                olhar = pos + d * 4
            else:  # 3ª pessoa: atrás e acima, olhando um pouco à frente do peixe
                pos = p.pos - d * (p.comp * 5 + 1.2) + vector(0, p.comp * 2 + 0.6, 0)
                olhar = p.pos + d * 0.8
            return pos, olhar, vector(0, 1, 0)

        # Sem peixe e sem preset: fica parada onde está.
        return self.pos_atual, self.pos_atual + self.axis_atual, vector(0, 1, 0)

    # ==================================================================
    # UPDATE — chamado a cada frame pelo loop principal
    # ==================================================================
    def update(self, dt):
        if self.modo == 'livre':
            return  # no modo livre quem manda é o mouse; não mexemos na câmera

        pos_alvo, olhar_para, up = self._alvo(dt)
        axis_alvo = olhar_para - pos_alvo   # eixo = do olho até o ponto olhado

        # Passo de suavização (mesma fórmula para posição e eixo).
        # min(1, ...) garante que nunca passamos do alvo, mesmo com dt grande.
        k = min(1.0, self.suavidade * dt)
        self.pos_atual = self.pos_atual + (pos_alvo - self.pos_atual) * k
        self.axis_atual = self.axis_atual + (axis_alvo - self.axis_atual) * k

        # Aplica de fato na câmera do VPython.
        self.scene.up = up
        self.scene.camera.pos = self.pos_atual
        self.scene.camera.axis = self.axis_atual

    # ==================================================================
    # Texto do modo atual (mostrado no HUD)
    # ==================================================================
    def descricao(self):
        if self.modo == 'livre':
            return "Câmera livre"
        if self.modo == 'preset':
            return f"Ângulo fixo ({self._preset_atual})"
        pessoa = "1ª pessoa" if self.modo == 'primeira' else "3ª pessoa"
        p = self.peixe
        return f"Peixe {p.numero} ({p.especie}) — {pessoa}"
