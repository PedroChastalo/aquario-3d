# ======================================================================
# PEIXES.PY — Espécies, modelo 3D dos peixes e movimentação (steering)
# ----------------------------------------------------------------------
# Aqui mora o "cérebro" e o "corpo" de cada peixe.
#
# CORPO (visual): montado com várias primitivas do VPython (elipsoides,
#   esferas, cone) juntadas num compound() — uma única malha que gira de
#   uma vez. A cauda fica separada porque precisa balançar sozinha.
#
# CÉREBRO (movimento): usamos "steering behaviors" (comportamentos de
#   direção). A ideia é simples: vários desejos viram VETORES de força
#   (ir para a comida, se afastar da parede, não grudar no vizinho...).
#   Somamos todas as forças, aplicamos na velocidade e andamos um passo.
#   Como mudamos a velocidade aos poucos (aceleração limitada), o peixe
#   faz curvas suaves em vez de viradas robóticas.
#
# Vetores: no VPython um vector(x, y, z) tem .norm() (vira comprimento 1,
#   só a direção) e .mag (o comprimento). mag(a - b) = distância entre a e b.
# ======================================================================
from vpython import *
import random
import math
import cenario as cen   # dimensões do aquário e lista de obstáculos


# ----------------------------------------------------------------------
# ESPÉCIES — "fichas técnicas" dos tipos de peixe
# ----------------------------------------------------------------------
# Cada espécie é um dicionário com tamanho, cores, velocidade e o quanto
# as nadadeiras são grandes. Para criar uma espécie nova, basta adicionar
# uma entrada aqui — o resto do código se adapta sozinho.
#   comp/alt/larg = comprimento, altura e largura do corpo
#   vel           = velocidade de cruzeiro (nado tranquilo)
#   cor           = cor principal;  cor_detalhe = cor das listras/nadadeiras
#   listras       = posições (ao longo do corpo) de listras verticais
#   fator_cauda / fator_dorsal = multiplicam o tamanho dessas nadadeiras
ESPECIES = {
    'Neon': {
        'comp': 0.34, 'alt': 0.11, 'larg': 0.07,
        'vel': 0.85, 'cor': vector(0.25, 0.75, 1.0),
        'cor_detalhe': vector(1.0, 0.25, 0.25),
        'listras': [], 'fator_cauda': 0.8, 'fator_dorsal': 0.7,
    },
    'Dourado': {
        'comp': 0.52, 'alt': 0.20, 'larg': 0.13,
        'vel': 0.55, 'cor': vector(1.0, 0.55, 0.08),
        'cor_detalhe': vector(1.0, 0.75, 0.25),
        'listras': [], 'fator_cauda': 1.25, 'fator_dorsal': 1.0,
    },
    'Palhaço': {
        'comp': 0.46, 'alt': 0.17, 'larg': 0.11,
        'vel': 0.65, 'cor': vector(1.0, 0.42, 0.05),
        'cor_detalhe': vector(0.95, 0.95, 0.95),
        'listras': [-0.12, 0.08, 0.26], 'fator_cauda': 0.9, 'fator_dorsal': 0.8,
    },
    'Betta': {
        'comp': 0.42, 'alt': 0.15, 'larg': 0.09,
        'vel': 0.45, 'cor': vector(0.55, 0.15, 0.85),
        'cor_detalhe': vector(0.9, 0.3, 0.6),
        'listras': [], 'fator_cauda': 1.7, 'fator_dorsal': 1.5,
    },
}

ZONA_VIRADA = 0.9   # a quantos "metros" da parede o peixe começa a curvar
FOLGA = 0.15        # folga extra para o corpo nunca encostar no vidro


# ----------------------------------------------------------------------
# CLASSE PEIXE — um peixe = um corpo 3D + uma posição + uma velocidade
# ----------------------------------------------------------------------
class Peixe:
    def __init__(self, nome_especie, pos, numero):
        # --- copia a ficha da espécie para atributos do peixe ---
        e = ESPECIES[nome_especie]
        self.especie = nome_especie
        self.numero = numero                 # número exibido no menu/HUD
        self.comp = e['comp']
        self.alt = e['alt']
        self.larg = e['larg']
        # velocidade de cruzeiro com uma variação individual (uns mais rápidos)
        self.vel_cruzeiro = e['vel'] * random.uniform(0.85, 1.15)
        self.cor = e['cor']

        # Raio de SEGURANÇA = metade da diagonal do corpo. Usamos a diagonal
        # (e não só a maior medida) porque o peixe pode estar virado em
        # qualquer ângulo; assim o corpo inteiro cabe nesse raio sempre.
        self.raio = math.sqrt((self.comp / 2) ** 2 + (self.alt / 2) ** 2 +
                              (self.larg / 2) ** 2)

        # Limites onde o CENTRO do peixe pode ir sem o corpo tocar o vidro.
        self.lim_x = cen.X_INT - self.raio - FOLGA
        self.lim_z = cen.Z_INT - self.raio - FOLGA
        self.y_min = cen.ALTURA_AREIA + self.raio + FOLGA   # não entra na areia
        self.y_max = cen.Y_AGUA - self.raio - FOLGA         # não sai da água

        # --- posição e velocidade iniciais ---
        self.pos = vector(pos)
        ang = random.uniform(0, 2 * math.pi)      # direção horizontal aleatória
        self.vel = vector(math.cos(ang), random.uniform(-0.15, 0.15),
                          math.sin(ang)).norm() * self.vel_cruzeiro

        # --- estado do comportamento ---
        self.alvo_passeio = self._novo_ponto_passeio()  # para onde está passeando
        self.altura_preferida = random.uniform(self.y_min + 0.4, self.y_max - 0.4)
        self.fase_cauda = random.uniform(0, 2 * math.pi)  # p/ o balanço da cauda
        self.boost = 0.0       # segundos de velocidade extra após comer
        self.comidos = 0       # quantos pellets este peixe já comeu

        # --- constrói o corpo 3D ---
        self._montar_corpo(e)

    # ------------------------------------------------------------------
    # MODELO 3D — junta várias peças num compound + cria a cauda
    # ------------------------------------------------------------------
    def _montar_corpo(self, e):
        # Montamos as peças CENTRADAS na origem (0,0,0), apontando para +x.
        # Depois o compound inteiro é movido/girado pela posição e direção
        # reais do peixe. 'partes' junta tudo que fará parte do corpo rígido.
        c, a, l = self.comp, self.alt, self.larg
        cor, cor_det = e['cor'], e['cor_detalhe']
        partes = []

        # corpo principal (um elipsoide = "bola" esticada)
        corpo = ellipsoid(pos=vector(0, 0, 0), color=cor)
        corpo.size = vector(c, a, l)
        partes.append(corpo)

        # listras verticais (ex.: peixe-palhaço) — finas fatias coloridas
        for lx in e['listras']:
            listra = ellipsoid(pos=vector(lx * c, 0, 0), color=cor_det)
            listra.size = vector(c * 0.10, a * 1.04, l * 1.04)
            partes.append(listra)

        # faixa lateral colorida nos flancos (só o Neon tem)
        if self.especie == 'Neon':
            for sz in (-1, 1):   # um de cada lado (z negativo e positivo)
                faixa = ellipsoid(pos=vector(-c * 0.08, -a * 0.08, sz * l * 0.42),
                                  color=cor_det)
                faixa.size = vector(c * 0.65, a * 0.22, l * 0.12)
                partes.append(faixa)

        # olhos: esfera branca (esclera) + esfera preta menor (pupila)
        for sz in (-1, 1):
            olho = sphere(pos=vector(c * 0.30, a * 0.14, sz * l * 0.38),
                          radius=a * 0.16, color=color.white)
            pupila = sphere(pos=vector(c * 0.35, a * 0.14, sz * l * 0.44),
                            radius=a * 0.08, color=color.black)
            partes += [olho, pupila]

        # nadadeira dorsal (em cima), inclinada para trás
        dorsal = ellipsoid(pos=vector(-c * 0.06, a * 0.52 * e['fator_dorsal'], 0),
                           color=cor_det)
        dorsal.axis = vector(-0.35, 1, 0).norm()
        dorsal.size = vector(a * 0.9 * e['fator_dorsal'], c * 0.38, l * 0.10)
        partes.append(dorsal)

        # nadadeiras peitorais (uma de cada lado), levemente transparentes
        for sz in (-1, 1):
            peit = ellipsoid(pos=vector(c * 0.08, -a * 0.12, sz * l * 0.55),
                             color=cor_det, opacity=0.9)
            peit.axis = vector(-0.4, -0.25, sz).norm()
            peit.size = vector(c * 0.30, a * 0.30, l * 0.10)
            partes.append(peit)

        # junta TODAS as peças numa única malha e a posiciona no peixe
        self.corpo = compound(partes)
        self.corpo.pos = self.pos
        self.corpo.axis = self.vel.norm()   # aponta o corpo na direção do nado

        # Cauda: fica FORA do compound porque precisa balançar sozinha.
        # É um cone achatado (vira um "leque").
        self.comp_cauda = c * 0.45 * e['fator_cauda']
        self.cauda = cone(pos=self.pos - self.vel.norm() * (c / 2 + self.comp_cauda),
                          axis=self.vel.norm() * self.comp_cauda,
                          radius=a * 0.45, color=self.cor * 0.75, opacity=0.95)
        self.cauda.size = vector(self.comp_cauda, a * 0.95 * e['fator_cauda'],
                                 l * 0.18)

    def boca(self):
        """Ponto da boca (frente do corpo). Usado para detectar se o peixe
        alcançou um pellet de ração."""
        return self.pos + self.vel.norm() * (self.comp / 2)

    def _novo_ponto_passeio(self):
        """Sorteia um novo destino de passeio DENTRO dos limites seguros."""
        return vector(random.uniform(-self.lim_x + 0.3, self.lim_x - 0.3),
                      random.uniform(self.y_min + 0.3, self.y_max - 0.3),
                      random.uniform(-self.lim_z + 0.3, self.lim_z - 0.3))

    # ------------------------------------------------------------------
    # UPDATE — o "cérebro": soma de forças de steering (1 frame)
    # ------------------------------------------------------------------
    def update(self, dt, t, peixes, alvo_comida=None):
        # Começamos com força zero e vamos SOMANDO cada desejo.
        forca = vector(0, 0, 0)

        # 1) PERSEGUIR COMIDA — prioridade máxima quando há um pellet perto.
        com_fome = alvo_comida is not None
        if com_fome:
            # vetor unitário apontando para a comida, com peso forte (3.0)
            forca += (alvo_comida - self.pos).norm() * 3.0
        else:
            # 2) PASSEAR — vai até um ponto aleatório; chegou perto, sorteia outro
            dist_alvo = mag(self.alvo_passeio - self.pos)
            if dist_alvo < 0.8:
                self.alvo_passeio = self._novo_ponto_passeio()
            forca += (self.alvo_passeio - self.pos).norm() * 0.45
            # 3) ALTURA PREFERIDA — cada peixe gosta de uma faixa de nado
            forca.y += (self.altura_preferida - self.pos.y) * 0.15
            # 4) ONDULAÇÃO — três senos dão o "serpentear" natural do trajeto
            forca += vector(0.25 * math.sin(0.9 * t + self.fase_cauda),
                            0.10 * math.sin(0.6 * t + self.fase_cauda * 2),
                            0.25 * math.cos(0.8 * t + self.fase_cauda)) * 0.6

        # 5) DESVIAR DE OBSTÁCULOS (plantas, tronco, castelo). Cada obstáculo
        #    é um "cilindro proibido"; se o peixe entra no raio dele (e está
        #    na faixa de altura do obstáculo), empurramos para fora.
        for obs in cen.obstaculos:
            dx = self.pos.x - obs['pos'].x
            dz = self.pos.z - obs['pos'].z
            dist = math.hypot(dx, dz)   # distância no plano horizontal
            if 0 < dist < obs['raio'] and obs['y_min'] <= self.pos.y <= obs['y_max']:
                # quanto mais fundo entrou, mais forte o empurrão para fora
                forca += vector(dx, 0.3, dz).norm() * (obs['raio'] - dist) * 2.5

        # 6) SEPARAÇÃO — não grudar/atravessar outro peixe. Se dois estão
        #    perto demais, empurra um para longe do outro.
        for outro in peixes:
            if outro is self:
                continue
            d = self.pos - outro.pos
            dist = mag(d)
            alcance = (self.raio + outro.raio) * 1.6
            if 0 < dist < alcance:
                forca += d.norm() * (alcance - dist) * 2.0

        # 7) VIRADA SUAVE NAS PAREDES — perto do vidro cresce uma força que
        #    empurra de volta ao centro; o peixe CURVA em vez de bater.
        #    'empurrao' devolve uma intensidade que cresce ao quadrado quanto
        #    mais perto da parede o peixe chega.
        def empurrao(dist_borda):
            if dist_borda < ZONA_VIRADA:
                inten = (ZONA_VIRADA - dist_borda) / ZONA_VIRADA
                return inten ** 2 * 2.0
            return 0.0

        forca.x -= empurrao(self.lim_x - self.pos.x)   # parede +x
        forca.x += empurrao(self.pos.x + self.lim_x)   # parede -x
        forca.z -= empurrao(self.lim_z - self.pos.z)   # parede +z
        forca.z += empurrao(self.pos.z + self.lim_z)   # parede -z
        forca.y -= empurrao(self.y_max - self.pos.y)   # superfície
        forca.y += empurrao(self.pos.y - self.y_min)   # fundo

        # --- INTEGRAÇÃO: aplica a força na velocidade (aceleração) ---
        self.vel += forca * dt

        # conta o tempo restante do "boost" ganho ao comer
        if self.boost > 0:
            self.boost -= dt

        # Rapidez-alvo: normal, mais rápido se com fome, ainda mais com boost.
        alvo_vel = self.vel_cruzeiro * (1.8 if com_fome else 1.0) \
            * (1.5 if self.boost > 0 else 1.0)

        if self.vel.mag > 1e-6:
            # a força mudou a DIREÇÃO; aqui ajustamos a RAPIDEZ aos poucos
            # em direção à rapidez-alvo (muda de velocidade suavemente)
            rapidez = self.vel.mag + (alvo_vel - self.vel.mag) * min(1, 2.5 * dt)
            self.vel = self.vel.norm() * rapidez
        else:
            self.vel = vector(0, 0, alvo_vel)

        # impede o peixe de nadar "em pé": limita a inclinação vertical
        self.vel.y = max(-0.55 * self.vel.mag, min(0.55 * self.vel.mag, self.vel.y))

        # anda um passo: posição nova = posição + velocidade * tempo
        self.pos += self.vel * dt

        # --- CLAMP RÍGIDO: rede de segurança final ---
        # Se mesmo com a virada suave o peixe passou do limite, grudamos ele
        # no limite e invertemos a velocidade naquele eixo (quica de volta).
        if self.pos.x < -self.lim_x:
            self.pos.x = -self.lim_x; self.vel.x = abs(self.vel.x)
        elif self.pos.x > self.lim_x:
            self.pos.x = self.lim_x; self.vel.x = -abs(self.vel.x)
        if self.pos.z < -self.lim_z:
            self.pos.z = -self.lim_z; self.vel.z = abs(self.vel.z)
        elif self.pos.z > self.lim_z:
            self.pos.z = self.lim_z; self.vel.z = -abs(self.vel.z)
        if self.pos.y < self.y_min:
            self.pos.y = self.y_min; self.vel.y = abs(self.vel.y)
        elif self.pos.y > self.y_max:
            self.pos.y = self.y_max; self.vel.y = -abs(self.vel.y)

        # por fim, atualiza o visual (orientação do corpo + balanço da cauda)
        self._atualizar_visual(dt)

    # ------------------------------------------------------------------
    # VISUAL — vira o corpo para a direção do nado e balança a cauda
    # ------------------------------------------------------------------
    def _atualizar_visual(self, dt):
        direcao = self.vel.norm()
        self.corpo.pos = self.pos       # move o corpo para a posição nova
        self.corpo.axis = direcao       # aponta o corpo para onde nada

        # A cauda balança: a fase avança mais rápido quanto mais veloz o peixe.
        self.fase_cauda += dt * (5.0 + 11.0 * self.vel.mag)
        balanco = 0.55 * math.sin(self.fase_cauda)
        # gira a direção da cauda um pouco para os lados (eixo vertical)
        dir_cauda = rotate(direcao, angle=balanco, axis=vector(0, 1, 0))

        # posiciona a cauda logo atrás do corpo, apontando para trás
        apice = self.pos - direcao * (self.comp * 0.48)
        base = apice - dir_cauda * self.comp_cauda
        self.cauda.pos = base
        self.cauda.axis = dir_cauda * self.comp_cauda
        self.cauda.size = vector(self.comp_cauda, self.alt * 0.95, self.larg * 0.18)


# ----------------------------------------------------------------------
# CRIAÇÃO DO CARDUME — cria vários peixes de espécies alternadas
# ----------------------------------------------------------------------
def criar_peixes(quantidade=18):
    peixes = []
    nomes = list(ESPECIES.keys())
    for i in range(quantidade):
        # alterna as espécies: Neon, Dourado, Palhaço, Betta, Neon, ...
        especie = nomes[i % len(nomes)]
        e = ESPECIES[especie]
        raio = math.sqrt((e['comp'] / 2) ** 2 + (e['alt'] / 2) ** 2 + (e['larg'] / 2) ** 2)
        # posição inicial aleatória, já dentro dos limites seguros
        x = random.uniform(-(cen.X_INT - raio - 0.5), cen.X_INT - raio - 0.5)
        z = random.uniform(-(cen.Z_INT - raio - 0.5), cen.Z_INT - raio - 0.5)
        y = random.uniform(cen.ALTURA_AREIA + 0.6, cen.Y_AGUA - 0.6)
        peixes.append(Peixe(especie, vector(x, y, z), i + 1))
    return peixes
