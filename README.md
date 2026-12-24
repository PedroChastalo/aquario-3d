# Aquário 3D

Simulação interativa de um aquário em Python e VPython, desenvolvida como projeto de computação gráfica. Quatro espécies de peixes dividem o tanque. Cada peixe combina a busca por alimento com o desvio de obstáculos e a separação dos vizinhos.

## Experimente primeiro

Clique na água perto de uma parede e observe os peixes se aproximarem da ração. Pressione **V** para seguir um peixe e **P** para ver o percurso em primeira pessoa. A cauda acelera junto com o peixe. Se a ração ficar no fundo sem ser consumida, ela se dissolve.

## Executar

Em um terminal na raiz do projeto, crie um ambiente virtual com Python 3.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py
```

No Windows, use `.venv\\Scripts\\python.exe` no lugar de `.venv/bin/python`. Mantenha o processo ativo enquanto a cena estiver aberta no navegador. A renderização usa WebGL. O [arquivo de dependências](requirements.txt) limita a versão do setuptools para manter a compatibilidade com o VPython.

## Controles

| Ação | Comando |
| --- | --- |
| Soltar ração em um ponto escolhido | Clique na água |
| Distribuir ração automaticamente | F ou botão de alimentação |
| Seguir o próximo peixe | V |
| Alternar entre primeira e terceira pessoa | P |
| Voltar à câmera livre | C ou Esc |
| Ver de frente, lado, cima ou diagonal | 1, 2, 3 ou 4 |
| Ligar ou desligar a luminária | L |
| Ajustar a intensidade da luz | Controle deslizante |

## Como a cena funciona

- [Peixes](peixes.py) combina forças de direção para que cada peixe persiga alimento, faça curvas perto das paredes e mantenha distância dos outros. As espécies são neon, dourado, palhaço e betta.
- [Comida](comida.py) controla queda, repouso na areia, consumo e dissolução da ração.
- [Câmera](camera.py) acompanha a posição e a orientação do peixe selecionado e suaviza as transições entre perspectivas.
- [Cenário](cenario.py) reúne sala, tanque, iluminação e bolhas. Objetos estáticos ficam agrupados em `compound` para reduzir o trabalho de renderização.
- [Loop principal](main.py) conecta os controles à simulação e alterna as atualizações de parte dos elementos de ambiente.

Para aprofundar, abra localmente a [explicação do código](explicacao-codigo.html) ou a [documentação de arquitetura](documentacao-aquario-v2.html) no navegador.
