# ======================================================================
# COMIDA.PY — Sistema de alimentação (a ração que afunda e é comida)
# ----------------------------------------------------------------------
# Este arquivo cuida de TODA a vida de um "pellet" de ração:
#   1. nasce na superfície da água quando o jogador alimenta;
#   2. afunda devagar (como se a água freasse a queda);
#   3. para quando encosta na areia;
#   4. se ninguém comer, ele se dissolve (encolhe até sumir);
#   5. quando a boca de um peixe encosta nele, é comido (some).
#
# Cada pellet é guardado como um DICIONÁRIO com algumas informações:
#   {'esfera': <objeto 3D>, 'fase': ..., 'idade': ..., 'no_fundo': ...}
# Assim conseguimos lembrar, pellet por pellet, há quanto tempo ele existe
# e se já chegou ao fundo.
# ======================================================================
from vpython import *   # sphere, vector, mag, color...
import random
import math
import cenario as cen   # usamos as dimensões do aquário (X_INT, Y_AGUA...)


class GerenciadorComida:
    """Gerencia TODOS os pellets de ração ao mesmo tempo.

    Em vez de cada pellet se controlar sozinho, um único "gerente" guarda
    a lista de pellets e, a cada frame, atualiza todos de uma vez. Isso
    deixa o código do loop principal (main.py) bem simples:
        comida.update(dt, t)          # mexe em todos os pellets
        comida.tentar_comer(peixe)    # vê se esse peixe comeu algo
    """

    # --- "Constantes" (valores fixos) usadas por todos os pellets ---
    COR = vector(0.55, 0.33, 0.12)   # marrom de ração (R, G, B de 0 a 1)
    RAIO_PELLET = 0.05               # tamanho da bolinha de ração
    VEL_QUEDA = 0.35                 # unidades/segundo que o pellet afunda
    TEMPO_VIDA = 25.0                # segundos até um pellet não comido sumir

    def __init__(self):
        # Lista de pellets vivos. Começa vazia; enche quando alimentamos.
        self.pellets = []

    # ------------------------------------------------------------------
    # ALIMENTAR — joga um montinho de ração na água
    # ------------------------------------------------------------------
    def alimentar(self, n=8, centro=None, raio=0.35):
        """Cria n pellets concentrados em UM ponto só (um montinho), para
        dar para ver os peixes convergindo todos para o mesmo lugar.

        - Se 'centro' NÃO for passado (tecla F / botão): sorteamos um ponto
          aleatório na superfície e jogamos a ração ali.
        - Se 'centro' for passado (clique do mouse na água): usamos o ponto
          exato onde o jogador clicou.
        'raio' é o tamanho do montinho (espalhamento em volta do centro).
        """
        # 1) Decide ONDE cai a ração (um único ponto).
        if centro is None:
            centro = vector(random.uniform(-cen.X_INT + 0.8, cen.X_INT - 0.8),
                            0,
                            random.uniform(-cen.Z_INT + 0.8, cen.Z_INT - 0.8))

        # 2) Cria os n pellets espalhados só um pouquinho em volta desse ponto.
        for _ in range(n):
            x = centro.x + random.uniform(-raio, raio)
            z = centro.z + random.uniform(-raio, raio)
            # "trava" dentro do aquário para a ração nunca nascer no vidro
            x = max(-cen.X_INT + 0.3, min(cen.X_INT - 0.3, x))
            z = max(-cen.Z_INT + 0.3, min(cen.Z_INT - 0.3, z))

            # cria a bolinha 3D logo abaixo da superfície da água
            esfera = sphere(pos=vector(x, cen.Y_AGUA - 0.05, z),
                            radius=self.RAIO_PELLET * random.uniform(0.8, 1.2),
                            color=self.COR * random.uniform(0.85, 1.15))

            # guarda o pellet com suas "anotações"
            self.pellets.append({
                'esfera': esfera,                        # o objeto 3D
                'fase': random.uniform(0, 2 * math.pi),  # p/ a deriva lateral
                'idade': 0.0,                            # segundos de vida
                'no_fundo': False,                       # já tocou a areia?
            })

    # ------------------------------------------------------------------
    # UPDATE — chamado a cada frame para mover/envelhecer os pellets
    # ------------------------------------------------------------------
    def update(self, dt, t):
        # Percorremos uma CÓPIA da lista (self.pellets[:]) porque podemos
        # remover itens no meio do laço — mexer na lista original enquanto
        # a percorremos daria erro.
        for p in self.pellets[:]:
            p['idade'] += dt
            e = p['esfera']

            if not p['no_fundo']:
                # ainda caindo: afunda + deriva lateral suave (correnteza)
                e.pos.y -= self.VEL_QUEDA * dt
                e.pos.x += 0.05 * math.sin(2 * t + p['fase']) * dt
                e.pos.z += 0.05 * math.cos(2 * t + p['fase']) * dt
                # chegou na areia? para de cair.
                if e.pos.y <= cen.ALTURA_AREIA + e.radius:
                    e.pos.y = cen.ALTURA_AREIA + e.radius
                    p['no_fundo'] = True

            # velho demais? começa a dissolver (encolhe) e some.
            if p['idade'] > self.TEMPO_VIDA:
                e.radius *= 0.94
                if e.radius < 0.012:
                    self._remover(p)

    # ------------------------------------------------------------------
    # MAIS_PROXIMA — qual pellet está mais perto de um ponto?
    # ------------------------------------------------------------------
    def mais_proxima(self, pos, alcance=12.0):
        """Devolve o pellet mais próximo de 'pos' (ou None se não houver
        nenhum dentro de 'alcance'). Cada peixe chama isto para saber qual
        ração perseguir."""
        melhor, melhor_d = None, alcance
        for p in self.pellets:
            d = mag(p['esfera'].pos - pos)   # distância peixe -> pellet
            if d < melhor_d:
                melhor, melhor_d = p, d
        return melhor

    # ------------------------------------------------------------------
    # TENTAR_COMER — a boca do peixe encostou em algum pellet?
    # ------------------------------------------------------------------
    def tentar_comer(self, peixe):
        """Se a boca do peixe estiver bem perto de um pellet, ele come:
        o pellet some, o contador do peixe sobe e ele ganha uma arrancada."""
        boca = peixe.boca()   # ponto da boca (ver peixes.py)
        for p in self.pellets:
            if mag(p['esfera'].pos - boca) < 0.22 + p['esfera'].radius:
                self._remover(p)
                peixe.comidos += 1
                peixe.boost = 0.7   # 0,7 s de velocidade extra (satisfação)
                return True
        return False

    # ------------------------------------------------------------------
    # Utilitários internos
    # ------------------------------------------------------------------
    def _remover(self, p):
        # esconde o objeto 3D e tira o pellet da lista de vivos
        p['esfera'].visible = False
        if p in self.pellets:
            self.pellets.remove(p)

    def quantidade(self):
        # quantos pellets ainda estão na água (usado no HUD)
        return len(self.pellets)
