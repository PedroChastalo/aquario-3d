# ======================================================================
# CENARIO.PY — Sala, aquário, areia, água, decorações, luminária e bolhas
# ----------------------------------------------------------------------
# Aqui montamos tudo que NÃO é peixe nem ração: o cenário.
#
# COLA das primitivas 3D do VPython usadas neste arquivo:
#   box(pos, size, color)        -> caixa/paralelepípedo (paredes, móvel)
#   ellipsoid(pos, size, color)  -> "bola" esticada (areia, pedras, folhas)
#   cylinder(pos, axis, radius)  -> cilindro (torres, galhos, hastes)
#   cone(pos, axis, radius)      -> cone (telhados do castelo)
#   sphere(pos, radius)          -> esfera (bolhas de ar)
#   compound([...])              -> junta vários objetos em UMA malha só
#   local_light(pos, color)      -> luz pontual (como uma lâmpada num ponto)
#   opacity=0..1                 -> transparência (0 invisível, 1 opaco)
#   emissive=True                -> o objeto "brilha" (parece aceso)
#
# DESEMPENHO: todo objeto ESTÁTICO (molduras, areia, pedras, tronco,
# castelo, móvel) é agrupado com compound(). Cada compound vira UMA única
# malha no WebGL, reduzindo muito o número de objetos desenhados por frame
# — que é o principal gargalo do VPython. Objetos transparentes (vidro,
# água) ficam de fora dos compounds para a transparência renderizar certo.
# ======================================================================
from vpython import *
import random
import math

# ----------------------------------------------------------------------
# DIMENSÕES GLOBAIS DO AQUÁRIO
# ----------------------------------------------------------------------
LARGURA      = 10.0
ALTURA       = 6.0
PROFUNDIDADE = 7.0
ESPESSURA    = 0.08
ALTURA_AREIA = 0.7
Y_AGUA       = ALTURA - 0.45        # nível da linha d'água

X_INT = (LARGURA - 2 * ESPESSURA) / 2    # meia-largura interna
Z_INT = (PROFUNDIDADE - 2 * ESPESSURA) / 2

# Lista global de obstáculos (plantas, tronco, castelo)
# Cada item: {'pos': vector no plano XZ, 'raio': r, 'y_min': a, 'y_max': b}
obstaculos = []


# ----------------------------------------------------------------------
# SALA (piso, paredes, janela) + MÓVEL sob o aquário
# ----------------------------------------------------------------------
def criar_sala():
    piso_y = -1.6
    # piso
    box(pos=vector(0, piso_y, 2), size=vector(34, 0.2, 30),
        color=vector(0.32, 0.28, 0.24))
    # tapete sob o móvel
    box(pos=vector(0, piso_y + 0.11, 0), size=vector(LARGURA + 6, 0.02, PROFUNDIDADE + 6),
        color=vector(0.20, 0.26, 0.32))

    # paredes (atrás em -Z e à esquerda em -X; deixam frente e lado direito livres p/ a câmera)
    cor_parede = vector(0.46, 0.47, 0.52)
    z_parede = -(PROFUNDIDADE / 2 + 4)
    x_parede = -(LARGURA / 2 + 5)
    box(pos=vector(0, 4, z_parede), size=vector(40, 16, 0.3), color=cor_parede)
    box(pos=vector(x_parede, 4, 2), size=vector(0.3, 16, 34), color=cor_parede)
    # rodapé
    box(pos=vector(0, piso_y + 0.4, z_parede + 0.16), size=vector(40, 0.5, 0.1),
        color=cor_parede * 0.7)

    # janela na parede de trás (vidro "iluminado" + caixilho)
    jx, jy, jw, jh = -4.5, 6.5, 4.5, 4.0
    box(pos=vector(jx, jy, z_parede + 0.18), size=vector(jw, jh, 0.05),
        color=vector(0.75, 0.86, 0.95), emissive=True)       # claridade do dia
    caixilho = vector(0.30, 0.25, 0.22)
    box(pos=vector(jx, jy, z_parede + 0.2), size=vector(0.12, jh, 0.08), color=caixilho)
    box(pos=vector(jx, jy, z_parede + 0.2), size=vector(jw, 0.12, 0.08), color=caixilho)
    for dx in (-jw / 2, jw / 2):
        box(pos=vector(jx + dx, jy, z_parede + 0.2), size=vector(0.14, jh, 0.1), color=caixilho)
    for dy in (-jh / 2, jh / 2):
        box(pos=vector(jx, jy + dy, z_parede + 0.2), size=vector(jw, 0.14, 0.1), color=caixilho)

    # quadro decorativo na parede
    box(pos=vector(3.5, 7, z_parede + 0.2), size=vector(3, 2, 0.1),
        color=vector(0.2, 0.3, 0.4))
    box(pos=vector(3.5, 7, z_parede + 0.25), size=vector(2.6, 1.6, 0.05),
        color=vector(0.4, 0.55, 0.6))


def criar_movel():
    """Armário/rack sob o aquário (compound = 1 malha)."""
    partes = []
    cor_madeira = vector(0.28, 0.19, 0.12)
    cor_porta   = vector(0.33, 0.23, 0.15)
    topo_y = -0.12
    altura = 1.45
    larg = LARGURA + 1.0
    prof = PROFUNDIDADE + 1.0
    base_y = topo_y - altura

    # tampo
    partes.append(box(pos=vector(0, topo_y, 0), size=vector(larg, 0.18, prof),
                      color=cor_madeira * 1.15))
    # corpo
    partes.append(box(pos=vector(0, topo_y - altura / 2, 0),
                      size=vector(larg - 0.3, altura, prof - 0.3), color=cor_madeira))
    # frente: duas portas com puxadores
    zf = (prof - 0.3) / 2
    for dx in (-1, 1):
        partes.append(box(pos=vector(dx * larg * 0.24, topo_y - altura / 2, zf),
                          size=vector(larg * 0.44, altura - 0.2, 0.04), color=cor_porta))
        partes.append(cylinder(pos=vector(dx * larg * 0.24 - dx * 0.02,
                                          topo_y - altura / 2, zf + 0.02),
                               axis=vector(0, 0.25, 0), radius=0.03,
                               color=vector(0.8, 0.8, 0.85)))
    # pés
    for sx in (-1, 1):
        for sz in (-1, 1):
            partes.append(box(pos=vector(sx * (larg / 2 - 0.3), base_y - 0.1,
                                         sz * (prof / 2 - 0.3)),
                              size=vector(0.25, 0.25, 0.25), color=cor_madeira * 0.8))
    compound(partes)


# ----------------------------------------------------------------------
# ESTRUTURA DO AQUÁRIO (vidro, molduras, areia, água)
# ----------------------------------------------------------------------
def criar_aquario():
    cor_vidro = vector(0.55, 0.85, 1.0)

    # 4 paredes de vidro + fundo (transparentes: ficam FORA do compound,
    # pois agrupar objetos translúcidos atrapalha a ordenação do WebGL)
    box(pos=vector(0, ALTURA / 2,  PROFUNDIDADE / 2),
        size=vector(LARGURA, ALTURA, ESPESSURA), color=cor_vidro, opacity=0.12)
    box(pos=vector(0, ALTURA / 2, -PROFUNDIDADE / 2),
        size=vector(LARGURA, ALTURA, ESPESSURA), color=cor_vidro, opacity=0.12)
    box(pos=vector( LARGURA / 2, ALTURA / 2, 0),
        size=vector(ESPESSURA, ALTURA, PROFUNDIDADE), color=cor_vidro, opacity=0.12)
    box(pos=vector(-LARGURA / 2, ALTURA / 2, 0),
        size=vector(ESPESSURA, ALTURA, PROFUNDIDADE), color=cor_vidro, opacity=0.12)
    box(pos=vector(0, -ESPESSURA / 2, 0),
        size=vector(LARGURA, ESPESSURA, PROFUNDIDADE), color=cor_vidro, opacity=0.3)

    # Molduras pretas (opacas, estáticas) -> 1 compound
    cor_moldura = vector(0.12, 0.12, 0.14)
    g = 0.14
    molduras = []
    for y in (0, ALTURA):
        molduras.append(box(pos=vector(0, y,  PROFUNDIDADE / 2), size=vector(LARGURA + g, g, g), color=cor_moldura))
        molduras.append(box(pos=vector(0, y, -PROFUNDIDADE / 2), size=vector(LARGURA + g, g, g), color=cor_moldura))
        molduras.append(box(pos=vector( LARGURA / 2, y, 0), size=vector(g, g, PROFUNDIDADE + g), color=cor_moldura))
        molduras.append(box(pos=vector(-LARGURA / 2, y, 0), size=vector(g, g, PROFUNDIDADE + g), color=cor_moldura))
    for sx in (-1, 1):
        for sz in (-1, 1):
            molduras.append(box(pos=vector(sx * LARGURA / 2, ALTURA / 2, sz * PROFUNDIDADE / 2),
                                size=vector(g, ALTURA, g), color=cor_moldura))
    compound(molduras)

    # Areia (base + montinhos de relevo) -> 1 compound
    cor_areia = vector(0.78, 0.70, 0.52)
    areia = [box(pos=vector(0, ALTURA_AREIA / 2, 0),
                 size=vector(LARGURA - 2 * ESPESSURA, ALTURA_AREIA, PROFUNDIDADE - 2 * ESPESSURA),
                 color=cor_areia)]
    for _ in range(10):
        mx = random.uniform(-X_INT + 0.6, X_INT - 0.6)
        mz = random.uniform(-Z_INT + 0.6, Z_INT - 0.6)
        areia.append(ellipsoid(pos=vector(mx, ALTURA_AREIA, mz),
                     size=vector(random.uniform(0.6, 1.4), 0.18, random.uniform(0.5, 1.2)),
                     color=cor_areia * random.uniform(0.88, 1.05)))
    compound(areia)

    # Volume de água + superfície (transparentes, separados)
    box(pos=vector(0, (ALTURA_AREIA + Y_AGUA) / 2, 0),
        size=vector(LARGURA - 2 * ESPESSURA, Y_AGUA - ALTURA_AREIA, PROFUNDIDADE - 2 * ESPESSURA),
        color=vector(0.25, 0.55, 0.85), opacity=0.06)
    box(pos=vector(0, Y_AGUA, 0),
        size=vector(LARGURA - 2 * ESPESSURA, 0.03, PROFUNDIDADE - 2 * ESPESSURA),
        color=vector(0.5, 0.8, 1.0), opacity=0.18)


# ----------------------------------------------------------------------
# PLANTAS (compound animável — balançam com a "correnteza")
# ----------------------------------------------------------------------
def criar_planta(base, n_folhas=6, alt_max=1.6, cor=None):
    if cor is None:
        cor = vector(0.05, random.uniform(0.45, 0.65), 0.12)
    partes = []
    for i in range(n_folhas):
        ang = random.uniform(0, 2 * math.pi)
        alt = random.uniform(alt_max * 0.55, alt_max)
        incl = random.uniform(0.15, 0.4)
        dx, dz = math.cos(ang) * incl, math.sin(ang) * incl
        folha = ellipsoid(pos=base + vector(dx * alt * 0.4, alt / 2, dz * alt * 0.4),
                          color=cor * random.uniform(0.85, 1.1), opacity=0.95)
        folha.axis = vector(dx, 1, dz).norm()
        folha.size = vector(alt, 0.16, 0.04)
        partes.append(folha)
    planta = compound(partes)
    planta.base = vector(base)
    planta.fase = random.uniform(0, 2 * math.pi)
    planta.ang_atual = 0.0
    return planta


def criar_plantas():
    posicoes = [
        vector(-3.6, ALTURA_AREIA, 2.2),
        vector(-3.9, ALTURA_AREIA, -1.8),
        vector(3.8, ALTURA_AREIA, 2.4),
        vector(4.0, ALTURA_AREIA, -2.0),
        vector(-1.2, ALTURA_AREIA, 2.6),
        vector(2.2, ALTURA_AREIA, -2.6),
    ]
    plantas = []
    for p in posicoes:
        plantas.append(criar_planta(p))
        obstaculos.append({'pos': vector(p.x, 0, p.z), 'raio': 0.5,
                           'y_min': ALTURA_AREIA, 'y_max': ALTURA_AREIA + 1.7})
    return plantas


def animar_plantas(plantas, t):
    """Balanço suave das folhas (seguro a pular frames: calcula o ângulo
    absoluto a partir de t e aplica só o delta)."""
    for pl in plantas:
        ang = 0.05 * math.sin(0.7 * t + pl.fase)
        delta = ang - pl.ang_atual
        pl.rotate(angle=delta, axis=vector(0, 0, 1), origin=pl.base)
        pl.ang_atual = ang


# ----------------------------------------------------------------------
# PEDRAS, TRONCO E CASTELO (cada um -> 1 compound)
# ----------------------------------------------------------------------
def criar_pedras():
    pedras = []
    for _ in range(7):
        px = random.uniform(-X_INT + 0.8, X_INT - 0.8)
        pz = random.uniform(-Z_INT + 0.8, Z_INT - 0.8)
        tom = random.uniform(0.35, 0.55)
        pedras.append(ellipsoid(pos=vector(px, ALTURA_AREIA + 0.06, pz),
                      size=vector(random.uniform(0.3, 0.7), random.uniform(0.2, 0.4),
                                  random.uniform(0.3, 0.6)),
                      color=vector(tom, tom, tom * 1.05)))
    compound(pedras)


def criar_tronco():
    pos = vector(2.2, ALTURA_AREIA + 0.12, 1.2)
    partes = [
        cylinder(pos=pos - vector(0.7, 0, 0), axis=vector(1.4, 0.1, 0.25),
                 radius=0.18, color=vector(0.42, 0.26, 0.12)),
        cylinder(pos=pos + vector(0.2, 0, 0.05), axis=vector(0.3, 0.55, 0.1),
                 radius=0.08, color=vector(0.38, 0.23, 0.10)),
    ]
    compound(partes)
    obstaculos.append({'pos': vector(pos.x, 0, pos.z), 'raio': 0.9,
                       'y_min': ALTURA_AREIA, 'y_max': ALTURA_AREIA + 0.8})


def criar_castelo():
    centro = vector(-1.6, ALTURA_AREIA, -0.9)
    larg, prof, alt_base = 1.4, 1.1, 0.8
    torre_r, torre_h = 0.22, 1.2
    cor_muro = vector(0.62, 0.60, 0.66)
    partes = []

    partes.append(box(pos=centro + vector(0, alt_base / 2, 0),
                      size=vector(larg, alt_base, prof), color=cor_muro))
    partes.append(box(pos=centro + vector(0, 0.22, prof / 2 + 0.01),
                      size=vector(0.28, 0.44, 0.03), color=vector(0.15, 0.1, 0.08)))
    for dx in (-0.4, 0.4):
        partes.append(box(pos=centro + vector(dx, 0.5, prof / 2 + 0.01),
                          size=vector(0.14, 0.18, 0.03), color=vector(0.1, 0.1, 0.15)))
    for sx, sz in [(-1, -1), (-1, 1), (1, -1), (1, 1)]:
        tp = centro + vector(sx * larg / 2, 0, sz * prof / 2)
        partes.append(cylinder(pos=tp, axis=vector(0, torre_h, 0), radius=torre_r, color=cor_muro * 0.92))
        partes.append(cone(pos=tp + vector(0, torre_h, 0), axis=vector(0, 0.35, 0),
                           radius=torre_r * 1.25, color=vector(0.55, 0.2, 0.2)))
    for dx in (-larg / 2 + 0.12, 0, larg / 2 - 0.12):
        partes.append(box(pos=centro + vector(dx, alt_base + 0.07, 0),
                          size=vector(0.14, 0.14, 0.14), color=cor_muro * 1.05))
    compound(partes)

    obstaculos.append({'pos': vector(centro.x, 0, centro.z), 'raio': 1.2,
                       'y_min': ALTURA_AREIA, 'y_max': ALTURA_AREIA + torre_h + 0.4})


# ----------------------------------------------------------------------
# LUMINÁRIA (calha em cima + luz pontual DENTRO do aquário)
# ----------------------------------------------------------------------
def criar_luminaria():
    cinza = vector(0.18, 0.18, 0.20)
    cor_quente = vector(1.0, 0.95, 0.78)

    estrutura = []
    for sx in (-1, 1):
        estrutura.append(cylinder(pos=vector(sx * LARGURA * 0.32, ALTURA, 0),
                         axis=vector(0, 0.35, 0), radius=0.05, color=cinza))
    estrutura.append(box(pos=vector(0, ALTURA + 0.42, 0),
                     size=vector(LARGURA * 0.72, 0.16, 0.55), color=cinza))
    compound(estrutura)

    # tubo de LED (emissivo, separado -> precisamos mudar o brilho)
    tubo = cylinder(pos=vector(-LARGURA * 0.33, ALTURA + 0.30, 0),
                    axis=vector(LARGURA * 0.66, 0, 0),
                    radius=0.07, color=cor_quente, emissive=True)
    luz = local_light(pos=vector(0, ALTURA - 0.25, 0), color=cor_quente)

    return {'luz': luz, 'tubo': tubo, 'cor': cor_quente, 'ligada': True, 'intensidade': 1.0}


def aplicar_luminaria(lum):
    if lum['ligada'] and lum['intensidade'] > 0.02:
        lum['luz'].color = lum['cor'] * lum['intensidade']
        lum['tubo'].emissive = True
        lum['tubo'].color = lum['cor'] * max(0.4, lum['intensidade'])
        scene.ambient = color.gray(0.12 + 0.18 * lum['intensidade'])
    else:
        lum['luz'].color = color.black
        lum['tubo'].emissive = False
        lum['tubo'].color = vector(0.3, 0.3, 0.28)
        scene.ambient = color.gray(0.09)


# ----------------------------------------------------------------------
# AERADOR / BOLHAS
# ----------------------------------------------------------------------
class Bolhas:
    def __init__(self, base=None, quantidade=12):
        if base is None:
            base = vector(3.2, ALTURA_AREIA + 0.1, -2.2)
        self.base = base
        ellipsoid(pos=base, size=vector(0.35, 0.2, 0.35), color=vector(0.75, 0.75, 0.78))
        self.bolhas = []
        for _ in range(quantidade):
            b = sphere(pos=self._pos_inicial(), radius=random.uniform(0.025, 0.055),
                       color=vector(0.8, 0.95, 1.0), opacity=0.45)
            b.vel = random.uniform(0.5, 0.9)
            b.fase = random.uniform(0, 2 * math.pi)
            b.pos.y = random.uniform(self.base.y, Y_AGUA)
            self.bolhas.append(b)

    def _pos_inicial(self):
        return self.base + vector(random.uniform(-0.1, 0.1), 0.1,
                                  random.uniform(-0.1, 0.1))

    def update(self, dt, t):
        for b in self.bolhas:
            b.pos.y += b.vel * dt
            b.pos.x += 0.08 * math.sin(3 * t + b.fase) * dt
            if b.pos.y >= Y_AGUA:
                b.pos = self._pos_inicial()
                b.vel = random.uniform(0.5, 0.9)


# ----------------------------------------------------------------------
# MONTAGEM COMPLETA
# ----------------------------------------------------------------------
def criar_cenario():
    criar_sala()
    criar_movel()
    criar_aquario()
    plantas = criar_plantas()
    criar_pedras()
    criar_tronco()
    criar_castelo()
    bolhas = Bolhas()
    return plantas, bolhas
