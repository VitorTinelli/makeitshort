# 🚀 Quick Start Guide - Live to Video

## Pre-requisitos

Antes de começar, certifique-se de ter instalado:

### 1. Instalar Dependências do Sistema

```powershell
# FFmpeg
winget install ffmpeg

# VLC Media Player
winget install VideoLAN.VLC

# Ollama
winget install Ollama.Ollama
```

### 2. Configurar Ollama

```powershell
# Inicie o servidor Ollama (em um terminal separado)
ollama serve

# Em outro terminal, baixe o modelo
ollama pull llama3.2
```

### 3. Instalar Pacotes Python

```powershell
# Ative o ambiente virtual
.\\venv\\Scripts\\Activate.ps1

# Instale dependências
pip install -r requirements.txt

# Se tiver GPU NVIDIA
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121
```

---

## 🎬 Como Usar

### Passo 1: Iniciar Aplicação

```powershell
python main.py
```

### Passo 2: Selecionar Modo

- Clique em **"Live para Vídeo"**

### Passo 3: Selecionar Vídeo

- Clique em **"Procurar..."**
- Selecione seu vídeo de live (pode ser 3+ horas)

### Passo 4: Configurar

- **Modelo Whisper**: Escolha `large` (se tiver GPU) ou `medium` (CPU)
- **Idioma**: Escolha `pt` (Português)

### Passo 5: Processar

- Clique em **"🚀 Processar Vídeo"**
- Aguarde (pode levar 30-60 minutos para vídeos longos):
  - ✅ Transcrição com Whisper
  - ✅ Análise de IA com Ollama
  
### Passo 6: Revisar no Editor de Timeline

Quando o editor abrir:

#### Painel Esquerdo - Transcrição
- 🔴 **Vermelho**: IA marcou para REMOVER
- 🟢 **Verde**: IA marcou para MANTER  
- 🟠 **Laranja**: Você editou manualmente

#### Interações
- **Clique simples** na transcrição → Video pula para aquele momento
- **Duplo-clique** na transcrição → Alterna entre remover/manter

#### Painel Direito - Vídeo
- Use os controles: ▶️ Play, ⏸️ Pause
- Botões ⏮️ -10s e ⏭️ +10s para navegação rápida

#### Timeline (Parte Inferior)
- Clique na timeline para pular para qualquer parte
- Marcadores coloridos mostram segmentos
- Linha amarela = posição atual

### Passo 7: Renderizar

Quando estiver satisfeito com as edições:

1. Clique em **"🎬 Renderizar Vídeo Final"**
2. Confirme na janela que aparece
3. Aguarde o processo (2-5 minutos para vídeos de 3+ horas)
4. O vídeo será salvo com sufixo `_edited.mp4`

---

## ⚙️ Configurações Avançadas

### Mudando o Modelo Ollama

Edite `config.py`:
```python
OLLAMA_MODEL = "llama3.2"  # Mude para outro modelo
```

Modelos disponíveis: `llama3.2`, `mistral`, `codellama`, etc.

### Ajustando Cores da Timeline

Edite `config.py`:
```python
COLOR_FLAGGED_REMOVE = "#ff4444"  # Vermelho
COLOR_FLAGGED_KEEP = "#44ff44"    # Verde
COLOR_MANUALLY_TOGGLED = "#ffaa00" # Laranja
```

---

## 🔧 Solução de Problemas

### Erro: "Ollama não responde"

```powershell
# Certifique-se que o Ollama está rodando
ollama serve

# Em outro terminal, verifique se o modelo está baixado
ollama list

# Se não tiver, baixe
ollama pull llama3.2
```

### Erro: "python-vlc not found"

```powershell
# Instale o VLC primeiro
winget install VideoLAN.VLC

# Reinstale python-vlc
pip uninstall python-vlc
pip install python-vlc
```

### Vídeo não aparece no timeline

1. Verifique se o VLC está instalado
2. Reinicie a aplicação
3. Tente outro formato de vídeo (MP4 recomendado)

### Transcrição muito lenta

- Use modelo menor: `medium` ou `small` ao invés de `large`
- Certifique-se de ter instalado PyTorch com CUDA se tiver GPU:
  ```powershell
  pip install torch --index-url https://download.pytorch.org/whl/cu121
  ```

### IA está removendo partes importantes

No editor de timeline:
- **Duplo-clique** nos segmentos vermelhos que você quer manter
- Eles ficarão laranja (editado manualmente)
- Serão mantidos no vídeo final

---

## 📊 Dicas de Uso

### Para Melhores Resultados

1. **Vídeos mais longos** = análise de IA mais precisa
2. **Áudio limpo** = transcrição mais precisa  
3. **Gameplay consistente** = melhor identificação de partes repetitivas

### Economizando Tempo

- Use o modelo `medium` para testes rápidos
- Só use `large` ou `large-v3` para vídeo final
- Ajuste manualmente apenas os segmentos duvidosos

### Qualidade Final

- A renderização usa `-c copy` = **sem perda de qualidade**
- Cortes são limpos e sem artefatos
- Áudio mantém sincronização perfeita

---

## 🎯 Próximos Passos

Após dominar o básico, explore:

- Experimente diferentes modelos Ollama
- Ajuste suas preferências de cor em `config.py`
- Crie workflows para diferentes tipos de vídeo
- Compartilhe feedback para melhorias futuras!

---

**Divirta-se transformando suas lives em vídeos incríveis! 🚀**
