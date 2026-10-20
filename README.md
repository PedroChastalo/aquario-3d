# 🐟 Aquário 3D — V2

Simulação interativa de um aquário em 3D, feita em **Python + VPython**. Os peixes nadam com comportamento natural (steering behaviors), você pode alimentá-los e vê-los convergir até a ração, olhar pela perspectiva de cada peixe e controlar a iluminação de uma luminária dentro do tanque — tudo dentro de um cenário de sala.

Versão evoluída do projeto final de Computação Gráfica (a V1 era um único arquivo). A V2 é modular, otimizada e documentada.

---

## ✨ Recursos

- **Alimentação** — tecla `F`, botão ou **clique na água** solta um montinho de ração num ponto; os peixes nadam até lá para comer. A ração afunda, repousa na areia e se dissolve se ninguém comer.
- **Visão por peixe** — siga qualquer peixe em **3ª pessoa** (atrás) ou **1ª pessoa** (na boca), com câmera suave.
- **Peixes detalhados** — 4 espécies (Neon, Dourado, Palhaço, Betta) com olhos, listras, nadadeiras e **cauda animada** que bate mais rápido quando o peixe acelera.
- **Movimentação realista** — soma de 7 forças de *steering*: perseguir comida, passear, desviar de obstáculos, separação entre peixes e curvas suaves nas paredes.
- **Iluminação** — luminária com **luz pontual real** dentro do aquário; liga/desliga (`L`) e slider de intensidade.
- **Cenário de sala** — piso, paredes, janela, quadro e um móvel de madeira sob o tanque.
- **Desempenho** — objetos estáticos agrupados em `compound` (menos draw calls) e animações de ambiente em frames alternados.

---

## 🚀 Como rodar

```bash
python3 -m venv .venv
./.venv/bin/pip install vpython "setuptools<81"
./.venv/bin/python main.py
```

A cena abre sozinha no navegador (renderização via WebGL).

> **Atenção:** o `vpython 7.6.5` quebra com `setuptools >= 81` (removeram o `pkg_resources`). Por isso instalamos `"setuptools<81"`.

---

## 🎮 Controles

| Tecla / ação      | Efeito                                             |
|-------------------|----------------------------------------------------|
| `F` / botão       | Joga um montinho de ração num ponto                |
| Clique na água    | Joga ração exatamente onde você clicou             |
| `V`               | Segue o próximo peixe                              |
| `P`               | Alterna 1ª / 3ª pessoa                             |
| `C` / `Esc`       | Câmera livre (mouse)                               |
| `1` `2` `3` `4`   | Ângulos fixos: frente / lado / cima / diagonal     |
| `L` / slider      | Liga/desliga e regula a luminária                  |

---

## 📁 Estrutura

| Arquivo        | Responsabilidade                                                     |
|----------------|---------------------------------------------------------------------|
| `main.py`      | Maestro: cena, câmera, interface e o loop principal                 |
| `cenario.py`   | Sala, aquário, areia, água, decorações, luminária e bolhas          |
| `peixes.py`    | Espécies, modelo 3D dos peixes e movimentação por steering          |
| `comida.py`    | Ciclo de vida da ração (queda, repouso, dissolução, consumo)        |
| `camera.py`    | Modos de câmera e transições suaves                                 |

---

## 📄 Documentação

- **`explicacao-codigo.html`** — passeio completo pelo código, módulo por módulo, com trechos comentados.
- **`documentacao-aquario-v2.html`** — arquitetura, tecnologias, perguntas prováveis e melhorias futuras.

Abra os arquivos `.html` direto no navegador.

---

## 🛠️ Tecnologias

Python 3 · VPython 7.6 (GlowScript + WebGL) · `compound()` para performance.
