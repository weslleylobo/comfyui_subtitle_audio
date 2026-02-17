# 🎧 ComfyUI – Tradução/Dublagem de Áudio e Vídeo (sincronizada)

Este repositório fornece **nós customizados** e **workflows prontos** para transformar um áudio (ou o áudio de um vídeo) em uma nova faixa traduzida, com foco em **sincronia e compreensão**.

> 🎯 **Objetivo do projeto**
> 
> Este fluxo **não** tem como objetivo entregar uma dublagem perfeita (atuação, emoção ou naturalidade absoluta).
> 
> A proposta é gerar uma dublagem funcional e sincronizada, voltada para estudo e para facilitar a compreensão do conteúdo.
> 
> Eu criei este projeto porque, no momento em que ele foi desenvolvido, eu não encontrei em uma pesquisa rápida uma solução gratuita, seja programa, workflow ou nó para o ComfyUI, que resolvesse o problema de forma simples e com um resultado aceitável em português (menos robótico e sem “cara de experimento”).
> 
> Além disso, eu decidi seguir por este caminho por ser a forma mais rápida e prática de chegar a um resultado utilizável: eu já tinha no ComfyUI quase tudo o que precisava (transcrição, tradução e TTS). Assim, montar o workflow e desenvolver apenas os nós restantes foi mais eficiente do que investir tempo em uma pesquisa maior ou em alternativas mais complexas.
>
> ⚠️ **Aviso Importante sobre o Estado do Projeto**
>
> Este código **cumpre perfeitamente o seu objetivo inicial** (descrito acima) e foi compartilhado para ajudar quem tiver a mesma necessidade.
>
> No entanto, ele **não é um produto finalizado** e não foi testado exaustivamente em outros cenários. Algumas funcionalidades podem apresentar comportamentos inesperados ou limitações não documentadas.
>
> **Não há garantia de correção de erros ou atualizações futuras** (seja a curto ou longo prazo). Use-o "como está" (as-is).

---

![Tela do workflow](Tela.png)



## ✨ O que funciona bem

- ⚡ Fluxo rápido e automático (do arquivo até o vídeo ou áudio final).
- 🕒 Boa sincronia com a timeline das legendas.
- ✅ Uso simples (workflows prontos e poucos parâmetros essenciais).
- 🧩 Modular: você pode trocar transcrição, tradução e TTS mantendo a estrutura do pipeline.

---

## ⚠️ Limitações conhecidas

- 🎞️ **Vídeo**: recomendado até **60 minutos** no workflow completo. Para mais do que isso, use:
  - somente geração de áudio, ou
  - divisão em partes.
- 🎧 **Áudio**: o limite prático tende a ser RAM/tempo de processamento (depende do seu sistema e do TTS).
- 🗣️ Qualidade de voz/pronúncia varia conforme voz de referência, idioma e modelo de TTS.

---

## 🧪 Ambiente testado

- 🧰 Instalador/ambiente: **ComfyUI-Easy-Install** — **Release v2.02.5**  
  https://github.com/Tavris1/ComfyUI-Easy-Install  
- 🪟 Sistema: **Windows 11**
- 🖥️ GPU: **RTX 5060 Ti – 16 GB VRAM**
- 🧠 RAM: **64 GB**
  
- 🎬 Testes realizados: **vídeos de até 1 hora** e **áudios de até 5 horas**.
- 🧠 Observação sobre RAM: **áudios muito grandes em arquivo único** tendem a exigir mais memória RAM. Para economizar RAM, recomenda-se **dividir o áudio em partes** e processar em etapas separadas, juntando os resultados ao final.
- 🌍 Cenário validado: **vídeo em inglês → áudio em português**, porém o workflow aceita **diversos idiomas** (entrada/saída) conforme os nós de transcrição/tradução configurados.
  
- ℹ️ Observação: é provável que o fluxo também funcione em **configurações mais simples** e em **outras plataformas** (ex.: Linux), mas esses cenários **ainda não foram testados** por mim.

---

## 🧩 Nós/Extensões usados (além deste repositório)

Os workflows de exemplo foram montados usando:

- 🎙️ **Whisper (ComfyUI-Whisper)**: transcrição e geração de legendas (SRT). GitHub: https://github.com/yuvraj108c/ComfyUI-Whisper
  
- 🌍 **GF_Translate (GF_translate / GFDeepTranslate)**: tradução do texto (recomendado para PT-BR). GitHub: https://github.com/gorillaframeai/GF_translate
  
- 🗣️ **F5-TTS (ComfyUI-F5-TTS)**: síntese/clonagem de voz para gerar os trechos de áudio. GitHub: https://github.com/niknah/ComfyUI-F5-TTS 
  
- 🌐 Idiomas/modelos personalizados do F5-TTS (Hugging Face): https://huggingface.co/firstpixel/F5-TTS-pt-br  
  
- 📖 Vocabulário/dicionário de idiomas (F5-TTS Base, `vocab.txt`): https://huggingface.co/SWivid/F5-TTS  

> Observação: você pode substituir por alternativas equivalentes (outro Whisper, outro tradutor, outro TTS), desde que mantenha os formatos esperados (texto + timestamps + áudio por trecho).


---

## 📁 Pasta de exemplos (workflows)

Este repositório inclui uma pasta de **exemplos** com workflows prontos, incluindo:

- ✅ **Completo (vídeo → áudio traduzido → vídeo com novo áudio)**
- 🔁 **Alternativo (áudio → áudio traduzido)**
- 🧾 **Simplificado (legenda já formatada e já no idioma final → áudio)**

---

## 📦 Instalação

1. No terminal, entre na pasta `custom_nodes` do seu ComfyUI:
```bash
cd ComfyUI/custom_nodes/
```

2. Clone este repositório:
```bash
git clone https://github.com/weslleylobo/comfyui_subtitle_audio.git
```

3. Entre na pasta do repositório clonado:
```bash
cd comfyui_subtitle_audio
```

4. Instale as dependências no **Python do ComfyUI** (não no Python do sistema):
```bash
pip install -r requirements.txt
```

5. Reinicie o ComfyUI.

### requirements.txt
- O arquivo **requirements.txt** instala as dependências necessárias do pacote.
- Ele inclui  **num2words**, usado para converter números em palavras e melhorar pronúncia no TTS.

---
## ## ▶️ Como usar (visão direta)

### 1) Entrada (vídeo ou áudio)
- Use o botão de **upload** no workflow para enviar o arquivo e preenchê-lo automaticamente.
- Para vídeos longos, processe em partes (ex.: dividir por tempo) para manter o fluxo estável.

### 2) Legenda (SRT)
Você pode obter um SRT de três formas:
- **Gerar via Whisper** (recomendado quando você não tem legenda pronta).
- **Usar legenda do YouTube** (baixar/copiar e converter para o padrão do workflow, se necessário).
- **Usar um SRT já formatado** (workflows simplificados).

### 3) Tradução (duas opções)
A tradução pode ser feita em dois pontos:
- **No Whisper** (quando a transcrição já é gerada no idioma final), ou
- **No GF_Translate** (recomendado para PT-BR, pois tende a gerar resultados mais consistentes).

### 4) Melhorando a pronúncia (números → palavras)
- O workflow inclui um passo que converte **números em palavras** (ex.: “2026” → “dois mil e vinte e seis”), reduzindo erros de pronúncia no TTS.

### 5) TTS e montagem do áudio final
- O TTS gera um trecho de áudio para cada segmento de legenda.
- Em seguida, o workflow ajusta cada trecho para caber no intervalo e monta o áudio final respeitando a timeline.

### 6) Saídas
- 🎧 **Saída de áudio**: salva o áudio final traduzido.
- 🎞️ **Saída de vídeo**: substitui o áudio do vídeo e salva um novo arquivo com a faixa traduzida.

---

## 🧱 Nós deste repositório

Este repositório inclui nós para apoiar o pipeline de legendas/timeline/saída:

Este repositório inclui nós personalizados para criar o pipeline de dublagem. Abaixo, os detalhes de cada nó:

### 📄 Read SRT Subtitles (Text+Time)
Lê legendas de um texto direto ou arquivo SRT e retorna listas sincronizadas.
- **Entradas**:
  - `subtitles_srt`: Texto do SRT colado diretamente (se input_mode = text).
  - `srt_file`: Caminho para um arquivo .srt (se input_mode = file).
  - `start_index` / `end_index`: Permite processar apenas uma faixa de legendas (ex: da 1 à 10).
  - `join_n`: Agrupa legendas em blocos de N (ex: junta linhas 1, 2 e 3 em um único trecho de áudio). Ajuda a dar mais tempo para o TTS falar.
  - `skip_empty_text`: Ignora linhas sem texto.
  - `skip_zero_duration`: Ignora linhas com duração zero.
- **Saídas**: Listas de `text`, `duration` (duração do trecho), `start` (tempo inicial), `end` (tempo final).

### 🧮 Plan TTS Speeds
Calcula a velocidade necessária para o TTS ler o texto dentro do tempo da legenda.
- **Entradas**:
  - `texts`: Lista de textos.
  - `durations`: Lista de durações alvo.
  - `words_per_second`: Estimativa base de palavras por segundo (padrão: 2.6).
  - `punct_pause_sec`: Tempo extra adicionado por pontuação.
  - `safety`: Margem de segurança (padrão 0.98, ou seja, tenta ocupar 98% do tempo).
  - `min_speed` / `max_speed`: Limites para evitar que o áudio fique rápido ou lento demais.
- **Saída**: Lista de `speeds` para conectar no nó de TTS.

### 📥 Load Audio/Video (Input) + Path
Carrega um arquivo da pasta `input` (áudio ou vídeo) e extrai o áudio.
- **Entradas**:
  - `uploaded_file`: Nome do arquivo (use o upload widget).
  - `start_time`: Ponto inicial para corte (segundos).
  - `duration`: Duração do corte (0 = até o fim).
- **Saídas**:
  - `audio`: Áudio extraído/carregado.
  - `duration`: Duração real do áudio.
  - `start_time`: Tempo inicial usado.
  - `file_path`: Caminho absoluto do arquivo.

### 🔢 Numbers → Words (num2words)
Converte números em texto extenso para melhorar a pronúncia do TTS (ex: "2024" vira "dois mil e vinte e quatro").
- **Entradas**:
  - `text`: Texto de entrada.
  - `lang`: Idioma principal (ex: `pt_BR`, `en`).
  - `custom_lang`: Para definir manualmente um idioma não listado (código ISO).
  - `only_integers`: Se verdadeiro, converte apenas números inteiros.
  - `fallback_lang`: Idioma de reserva caso o principal falhe.
- **Saída**: Texto convertido.

### 🧩 Assemble Audio (Timeline Start/End)
Monta o áudio final colocando cada trecho no seu tempo exato (start/end), preenchendo os espaços vazios com silêncio.
- **Entradas**:
  - `audios`: Lista de áudios gerados pelo TTS.
  - `starts` / `ends`: Listas de tempos vindas do leitor de SRT.
  - `overlap_mode`: `overwrite` (substitui) ou `mix` (mistura) se houver sobreposição.
- **Saída**: Áudio completo da timeline.

### ⏱️ Fit Audio to Duration
Força um áudio a ter uma duração exata (útil para ajustes finos).
- **Entradas**:
  - `audio`: Áudio original.
  - `target_duration`: Duração desejada em segundos.
- **Efeito**: Se o áudio for maior, acelera (resample). Se for menor, adiciona silêncio.

### 🎞️ Replace Video Audio (from AUDIO + FFmpeg)
Gera o vídeo final substituindo o áudio original pelo novo dublado.
- **Entradas**:
  - `video_path`: Caminho do vídeo original.
  - `audio`: Áudio final montado.
  - `output_name`: Nome do arquivo de saída.
  - `container`: Formato (mp4, mkv, mov).
  - `audio_codec`: Codec de áudio (aac, copy).
  - `audio_bitrate`: Qualidade do áudio (ex: 192k).
  - `shortest`: Se verdadeiro, corta o vídeo para acabar junto com o áudio (ou vice-versa, o que for menor).
- **Saída**: Não possui saída conectável nem preview no ComfyUI. O arquivo final é salvo automaticamente na pasta `output` e o caminho completo é exibido no console.

---

## 🧠 Parâmetros importantes

### join_n (agrupar legendas)
O parâmetro **join_n** agrupa as legendas em blocos de **N em N** antes do TTS.

- **join_n = 1**: 1 legenda por trecho (mais preciso para sincronia fina).
- **join_n > 1**: junta várias legendas em um trecho maior (pode melhorar estabilidade do TTS e reduzir “quebras”, mas perde granularidade).

Recomendação prática:
- Comece com **join_n = 1**.
- Se perceber muitas quebras/instabilidade, teste **join_n = 3** ou **join_n = 5**.

### Velocidade de fala
- Existe ajuste de velocidade (manual).
- O ajuste automático pode variar conforme idioma, voz e tipo de texto; se a fala “não cabe” no tempo, ajuste a velocidade conforme o comportamento do seu nó de TTS.

---

## 🧯 Solução de problemas (Troubleshooting)

- 🎞️ **Vídeo final sem áudio / erro ao exportar**  
  Verifique se o **FFmpeg** está instalado e acessível no terminal (PATH).

- 🧩 **Erro de dependência do Python**  
  Reinstale as dependências:
  ```bash
  pip install -r requirements.txt
  ```
  e reinicie o ComfyUI.

- 🔢 **Pronúncia ruim de números**  
  Garanta que o passo “números → palavras” está ativo no workflow.

- 🕒 **Desincronia perceptível**
  - Ajuste **join_n** (testar 1, 3, 5).
  - Ajuste a velocidade no TTS.
  - Para vídeos longos, divida em partes.

---

## 🗺️ Roadmap (melhorias futuras)

- 🤖 Melhor ajuste automático de voz e velocidade (menos intervenção manual).
- 🧑‍🤝‍🧑 Suporte a **múltiplas vozes**, uma por locutor (diarização).
- 🗣️ Melhorias de pronúncia (normalização e correções específicas por idioma/palavra).

---

## 📌 Notas finais

- Este projeto foi feito com foco em **compreensão** e **estudo**, não em entretenimento.
- Se você precisa de dublagem “perfeita”, considere ferramentas específicas de estúdio; aqui a prioridade é **sincronia e utilidade**.

---

## 📜 Licença
---
Este projeto é distribuído sob a licença MIT. Sinta-se à vontade para usar, modificar e compartilhar.
