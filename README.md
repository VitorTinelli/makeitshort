# 🎥 MakeItShort - Transforme Lives em Vídeos Incríveis

Aplicação para processar vídeos longos com IA - **Otimizado para Português** 🇧🇷

## ✨ Características

### 🎬 Live para Vídeo
- 🤖 Análise inteligente com IA local (Ollama)
- ✂️ Identificação automática de partes para remover
- 🎨 Editor de timeline visual interativo
- 📝 Transcrição sincronizada com vídeo
- ⚡ Renderização rápida sem re-encoding

### 📝 Transcrição de Vídeos
- 🎯 Otimizado para Português
- 🚀 Aceleração por GPU (NVIDIA)
- 📝 Múltiplos formatos: TXT, SRT, VTT, JSON
- 💻 Interface gráfica simples
- 🌍 Suporte para 90+ idiomas

## 📋 Requisitos

- Python 3.12 ou 3.13
- FFmpeg
- VLC Media Player
- Ollama (para análise de IA)
- GPU NVIDIA (opcional, mas recomendado)

## 🚀 Instalação

### 1. Instalar FFmpeg

```powershell
winget install ffmpeg
```

### 2. Instalar VLC Media Player

```powershell
winget install VideoLAN.VLC
```

### 3. Instalar Ollama

```powershell
winget install Ollama.Ollama
```

Após instalar, inicie o Ollama e baixe o modelo:
```powershell
ollama serve
ollama pull llama3.2
```

### 4. Criar Ambiente Virtual

```powershell
py -3.12 -m venv venv
.\\venv\\Scripts\\Activate.ps1
```

### 5. Instalar Dependências

**Com GPU (recomendado):**
```powershell
pip install -r requirements.txt
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121
```

**Apenas CPU:**
```powershell
pip install -r requirements.txt
```

## 🎯 Uso

### Live para Vídeo

```powershell
python main.py
```

1. Selecione "Live para Vídeo"
2. Escolha o vídeo da live
3. Configure modelo Whisper e idioma
4. Clique em "Processar Vídeo"
5. Aguarde transcrição e análise de IA
6. No editor de timeline:
   - **Clique** na transcrição para navegar no vídeo
   - **Duplo-clique** para alternar manter/remover
   - Use os controles de vídeo (play, pause, seek)
   - Visualize a timeline com marcadores coloridos
7. Clique em "Renderizar Vídeo Final"

### Transcrição Simples

A interface de transcrição original ainda está disponível através do modo selector.

## ⚙️ Modelos Whisper

- **tiny/base**: Rápido, menor precisão
- **small**: Bom equilíbrio
- **medium**: Recomendado para CPU
- **large/large-v3**: Melhor precisão, requer GPU

## 🎨 Timeline Editor

- 🔴 **Vermelho**: IA detectou para remover
- 🟢 **Verde**: IA marcou para manter
- 🟠 **Laranja**: Editado manualmente

## 📄 Formatos de Saída

- **TXT**: Texto simples
- **SRT**: Legendas SubRip
- **VTT**: Legendas WebVTT
- **JSON**: Dados completos com timestamps

## 📋 Logs

A aplicação grava logs automaticamente em `logs/makeitshort.log` (rotação a cada 5 MB, até 3 backups). Logs detalhados de cada análise de IA também são salvos em `logs/ai_analysis_log_*.txt`.

## 🔧 Solução de Problemas

**FFmpeg não encontrado:**
```powershell
winget install ffmpeg
```
Reinicie o terminal após a instalação.

**Ollama não responde:**
```powershell
ollama serve
ollama pull llama3.2
```
Certifique-se de que o Ollama está rodando antes de processar vídeos.

**python-vlc não funciona:**
1. Instale o VLC Media Player: `winget install VideoLAN.VLC`
2. Reinstale python-vlc: `pip uninstall python-vlc && pip install python-vlc`

**GPU não detectada:**
- Certifique-se de usar Python 3.12 ou 3.13
- Instale PyTorch com CUDA: `pip install torch --index-url https://download.pytorch.org/whl/cu121`

## 🏗️ Estrutura do Projeto

```
makeitshort/
├── main.py                 # Ponto de entrada (GUI de transcrição)
├── mode_selector.py        # Seletor de modo
├── live_to_video.py        # Workflow Live para Vídeo
├── timeline_editor.py      # Editor de timeline
├── ai_analyzer.py          # Análise de IA com Ollama
├── video_cutter.py         # Corte e renderização
├── transcribe.py           # Transcrição Whisper
├── utils.py                # Utilitários compartilhados
├── config.py               # Configurações e constantes
├── logger.py               # Logging centralizado
└── logs/                   # Diretório de logs (gerado automaticamente)
```

---

Desenvolvido com Whisper AI da OpenAI e Ollama
