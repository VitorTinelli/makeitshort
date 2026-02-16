# 🎥 Transcrição de Vídeos com Whisper AI

Aplicação para transcrever vídeos automaticamente usando IA - **Otimizado para Português** 🇧🇷

## ✨ Características

- 🎯 Otimizado para Português
- 🚀 Aceleração por GPU (NVIDIA)
- 📝 Múltiplos formatos: TXT, SRT, VTT, JSON
- 💻 Interface gráfica simples
- 🌍 Suporte para 90+ idiomas

## 📋 Requisitos

- Python 3.12 ou 3.13
- FFmpeg
- GPU NVIDIA (opcional, mas recomendado)

## 🚀 Instalação

### 1. Instalar FFmpeg

```powershell
winget install ffmpeg
```

### 2. Criar Ambiente Virtual

```powershell
py -3.12 -m venv venv
.\venv\Scripts\Activate.ps1
```

### 3. Instalar Dependências

**Com GPU (recomendado):**
```powershell
pip install openai-whisper tqdm
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121
```

**Apenas CPU:**
```powershell
pip install -r requirements.txt
```

## 🎯 Uso

```powershell
python main.py
```

1. Clique em "Selecionar..." e escolha seu vídeo
2. Configure o idioma (Português por padrão)
3. Escolha o modelo (large para GPU, medium para CPU)
4. Selecione o formato de saída
5. Clique em "Iniciar Transcrição"

## ⚙️ Modelos

- **tiny/base**: Rápido, menor precisão
- **small**: Bom equilíbrio
- **medium**: Recomendado para CPU
- **large/large-v3**: Melhor precisão, requer GPU

## 📄 Formatos de Saída

- **TXT**: Texto simples
- **SRT**: Legendas SubRip
- **VTT**: Legendas WebVTT
- **JSON**: Dados completos com timestamps

## 🔧 Solução de Problemas

**FFmpeg não encontrado:**
```powershell
winget install ffmpeg
```
Reinicie o terminal após a instalação.

**GPU não detectada:**
- Certifique-se de usar Python 3.12 ou 3.13
- Instale PyTorch com CUDA: `pip install torch --index-url https://download.pytorch.org/whl/cu121`

---

Desenvolvido com Whisper AI da OpenAI
