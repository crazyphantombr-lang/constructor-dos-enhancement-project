# Constructor (DOS) — Patch 800×600 | GAME27

Patch de engenharia reversa para **Constructor (1997, DOS/4GW)**. O patch adapta o executável para modo de tela **800×600** e amplia a área jogável (*viewport*) de **416×416 para 576×480**, com ajustes no motor gráfico, câmera, *clipping*, diálogos e regiões de mouse.

[**Baixar patch — pacote para Windows/DOSBox**](../../releases/latest)

> **Beta GAME27:** esta versão distribui somente o patcher Python. Não contém o executável `GAME.EXE` nem arquivos comerciais do jogo. As imagens originais do jogo permanecem no lugar; a adaptação das artes é um marco separado do projeto.

## Capturas reais

As imagens abaixo documentam os três estados de teste. A primeira é a tela original em 640x480. A segunda captura é nosso objetivo final do projeto: usa uma moldura experimental adaptada e serve como demonstração visual; ela não faz parte do pacote patch GAME27! A terceira mostra a situação final obtida pelo usuário que aplicar o patch na versão GAME27, ou seja é a experiência real fornecida nesta versão.

### 1. Constructor original — 640×480

![Jogo original em 640×480](screenshots/01-original-640x480.jpg)

### 2. Objetivo final do projeto - Artes redesenhadas para 800x60

![GAME27 com moldura experimental](screenshots/02-game27-frame-adapted-800x600.jpg)

### 3. Situação atual do projeto - Patch GAME27

![GAME27 com artes originais](screenshots/03-game27-original-art-800x600.png)

## Builds suportadas

O patcher reconhece as duas builds pelo SHA-256, independentemente do nome do executável:

| Build | Data | Tamanho | Patches | SHA-256 original (prefixo…sufixo) | SHA-256 GAME27 (prefixo…sufixo) |
|---|---:|---:|---:|---|---|
| Retail / CD | 07 ago. 1997 | 1.156.937 bytes | 1.133 | `f9f806904b1ca5f5…ba836a90` | `8dd0fe0feacf1d48…89e8a068` |
| Steam Classic | 05 set. 1997 | 1.162.853 bytes | 1.130 | `cecb6689b2c54433…f7450360` | `a79c626e0c35c7a0…f641a5de` |

## O que o patch GAME27 modifica

Você já poderá jogar com a área de jogo ampliada, porém as artes do jogo estarão em seu formato original, pois estamos criando as artes finais adaptadas.
As alterações no executável são organizadas em 15 grupos técnicos:

1. `VIDEO_800x600_CORE` — modo VESA 800×600, dimensões globais e buffers.
2. `ISOMETRIC_STRIDE_800` — tabelas de *stride* e deslocamento isométrico.
3. `VIEWPORT_CAMERA_ENGINE` — viewport 576×480, câmera e loops de renderização.
4. `VIEWPORT_BLIT_576x480` — rotinas de *blit* do viewport (X=32..608, Y=32..512).
5. `FULLSCREEN_CLIP_800x600` — *clipping* em tela cheia.
6. `HUD_RIGHT_PANEL_640` — deslocamento do painel direito para X=640.
7. `MESSAGE_BAR_800x600` — reposicionamento da barra de mensagens inferior.
8. `POPUPS_MODAL_576x480` — centralização de diálogos e tela cinza de pausa.
9. `TEXT_CENTER_576x480` — centralização de títulos e avisos.
10. `WORLDRADAR_576x480` — expansão da tela Globo / Compra de Terrenos.
11. `BUILDER_ESTATE_CLIP` — *clipping* nos modos Construção e Terrenos.
12. `OBJ3_SCREEN_BOUNDS` — limites globais de tela e cursor no Objeto 3.
13. `OBJ3_VIEWPORT_MOUSE_576x480` — regiões de mouse do viewport no Objeto 3.
14. `OBJ3_HUD_RIGHT_BUTTONS_640` — áreas clicáveis do painel direito no Objeto 3.
15. `OBJ3_MENU_BUTTONS_800x600` — áreas clicáveis dos menus em 800×600.

## Instalação e uso

### Requisitos

- Windows com Python **3.8 ou superior** instalado e disponível como `python` no terminal.
- Uma cópia legítima de Constructor (DOS), Retail/CD ou Steam Classic.
- Faça uma cópia de segurança da pasta do jogo antes de aplicar qualquer patch.

### Passo a passo

1. Baixe o arquivo `constructor-dos-GAME27-beta.zip` na seção **Releases**.
2. Extraia `game27.py` para a pasta que contém o `GAME.EXE` que deseja modificar.
3. Abra o Prompt de Comando nessa pasta.
4. Execute primeiro a simulação:

   ```bat
   python game27.py --dry-run
   ```

5. Se a validação terminar sem erros, aplique:

   ```bat
   python game27.py
   ```

O patcher cria backups e um manifesto no diretório de saída. Não distribua nem compartilhe o executável modificado; ele é gerado localmente a partir da cópia legítima do usuário.

### Comandos adicionais

```bat
python game27.py --list-groups
python game27.py --restore-prev
python game27.py --restore-orig
```

Para aplicar em caminhos separados:

```bat
python game27.py --input origem\GAME.EXE --output destino\GAME.EXE
```

`--ignore-sha256` é uma opção experimental: ela contorna somente a verificação global do hash. A validação byte a byte de cada patch continua obrigatória; qualquer divergência local interrompe a operação.

## Testes e validação

- A suíte automatizada contém 8 testes com executáveis sintéticos e validações de segurança do patcher.
- A execução dos testes automatizados foi aprovada.
- O funcionamento do patch GAME27 foi aprovado em teste manual no DOSBox, conforme validação do mantenedor.
- Os testes sintéticos não substituem a verificação de hashes em executáveis reais de cada edição.

Para executar a suíte localmente:

```bat
python -m unittest discover -s tests -v
```

## Estrutura do repositório

```text
constructor-dos-800x600/
├── .github/workflows/tests.yml
├── docs/
│   ├── GAME27_manifest-retail-reference.json
│   └── TESTES.md
├── screenshots/
├── tests/test_game27.py
├── tools/game27.py
├── CHANGELOG.md
├── CONTRIBUTING.md
└── README.md
```

## Roadmap

- [x] Patch GAME27 — patch do executável para 800×600 / viewport 576×480.
- [ ] Milestone de artes — moldura STATUS.FLC, telas de abertura/menus e telas internas reconstruídas em GFX\DATA.FIL.
- [ ] Guia de instalação completa da versão Steam Classic.

## Aviso legal

Constructor é propriedade de seus respectivos titulares. Este projeto é uma modificação independente e não é afiliado nem endossado pelos titulares dos direitos. O repositório e os pacotes de release não incluem executáveis nem recursos comerciais originais do jogo.
