import json
import ollama
from config import OLLAMA_MODEL, OLLAMA_BASE_URL
from typing import List, Dict, Tuple


class AIAnalyzer:
    """Analyzes video transcripts to identify segments to remove using local LLM (Ollama)"""
    
    def __init__(self, model_name=OLLAMA_MODEL):
        self.model_name = model_name
        self.client = ollama.Client(host=OLLAMA_BASE_URL)
    
    def analyze_transcript(self, transcript_segments: List[Dict], video_duration: float = None) -> List[Dict]:
        """
        Analyze transcript segments and return flagged sections
        
        Args:
            transcript_segments: List of segments from Whisper with 'start', 'end', 'text'
            video_duration: Total video duration in seconds (optional, for filling end gaps)
        
        Returns:
            List of analysis results with format:
            {
                'start': float,
                'end': float,
                'text': str,
                'should_remove': bool,
                'reason': str,
                'confidence': float  # 0-1
            }
        """
        
        # Preprocess segments: Merger repetitivos
        cleaned_segments = self._preprocess_segments(transcript_segments)
        
        # Prepare transcript text with timestamps for AI
        transcript_text = self._format_transcript_for_ai(cleaned_segments)
        
        # Create analysis prompt
        prompt = self._create_analysis_prompt(transcript_text)
        
        analysis_results = []
        
        try:
            # Call Ollama API
            response = self.client.chat(
                model=self.model_name,
                messages=[
                    {
                        'role': 'system',
                        'content': self._get_system_prompt()
                    },
                    {
                        'role': 'user',
                        'content': prompt
                    }
                ],
                options={
                    'temperature': 0.3,  # Lower temperature for more consistent analysis
                    'num_ctx': 131072,   # High context window to process more video transcript context
                }
            )
            
            # Parse AI response
            ai_response = response['message']['content']
            analysis_results = self._parse_ai_response(ai_response, cleaned_segments)
            
        except Exception as e:
            print(f"Error during AI analysis: {e}")
            # Return all segments as neutral if AI fails
            analysis_results = [
                {
                    'start': seg['start'],
                    'end': seg['end'],
                    'text': seg['text'],
                    'should_remove': False,
                    'reason': 'AI analysis failed',
                    'confidence': 0.0
                }
                for seg in cleaned_segments
            ]
        
        # Fill silence gaps
        final_results = self._fill_gaps(analysis_results, video_duration)
        
        # --- LOGGING ---
        try:
            import datetime
            import os
            
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            log_dir = "logs"
            if not os.path.exists(log_dir):
                os.makedirs(log_dir)
                
            log_filename = os.path.join(log_dir, f"ai_analysis_log_{timestamp}.txt")
            
            with open(log_filename, 'w', encoding='utf-8') as f:
                f.write(f"=== Log de Análise da IA ({timestamp}) ===\n")
                f.write(f"Modelo utilizado: {self.model_name}\n\n")
                
                f.write("--- RESUMO ---\n")
                removed = [r for r in final_results if r.get('should_remove')]
                kept = [r for r in final_results if not r.get('should_remove')]
                f.write(f"Total de segmentos mantidos: {len(kept)}\n")
                f.write(f"Total de segmentos cortados: {len(removed)}\n\n")
                
                f.write("--- MOTIVOS DAS DECISÕES (CORTADOS) ---\n")
                for r in removed:
                    info = f"[{self._format_timestamp(r['start'])} -> {self._format_timestamp(r['end'])}] "
                    info += f"(Confiança: {r.get('confidence', 0):.2f})\n"
                    info += f"Texto: '{r['text']}'\n"
                    info += f"Motivo: {r.get('reason', 'N/A')}\n\n"
                    f.write(info)
                    print(f"[CORTADO] {self._format_timestamp(r['start'])} -> {self._format_timestamp(r['end'])} | Motivo: {r.get('reason', '')}")
                    
                f.write("--- MOTIVOS DAS DECISÕES (MANTIDOS) ---\n")
                for r in kept:
                    info = f"[{self._format_timestamp(r['start'])} -> {self._format_timestamp(r['end'])}] "
                    info += f"(Confiança: {r.get('confidence', 0):.2f})\n"
                    info += f"Texto: '{r['text']}'\n"
                    info += f"Motivo: {r.get('reason', 'N/A')}\n\n"
                    f.write(info)
                    
            print(f"\n=> Log detalhado da IA salvo em: {log_filename}")
        except Exception as e:
            print(f"Erro ao salvar log da IA: {e}")
        # --- FIM LOGGING ---
        
        return final_results

    def _preprocess_segments(self, segments: List[Dict]) -> List[Dict]:
        """
        Merge consecutive segments with same text (e.g. 'É velho')
        and very short segments
        """
        if not segments:
            return []
            
        merged = []
        current = segments[0].copy()
        
        for i in range(1, len(segments)):
            next_seg = segments[i]
            
            # Check if text is identical (ignoring case/whitespace)
            text1 = current['text'].strip().lower()
            text2 = next_seg['text'].strip().lower()
            
            # Check if time gap is small (< 1s)
            is_close = (next_seg['start'] - current['end']) < 1.0
            
            # Merge if identical text AND close in time
            if text1 == text2 and is_close:
                current['end'] = next_seg['end']
                # Keep original text casing from first occurrence
            else:
                merged.append(current)
                current = next_seg.copy()
        
        merged.append(current)
        return merged

    def _fill_gaps(self, segments: List[Dict], video_duration: float = None) -> List[Dict]:
        """
        Fill gaps between segments with 'Silence' segments
        """
        if not segments:
            return []
            
        filled = []
        last_end = 0.0
        
        for seg in segments:
            start = seg['start']
            
            # Check for gap > 0.5s
            if start - last_end > 0.5:
                # Add silence segment
                filled.append({
                    'start': last_end,
                    'end': start,
                    'text': '[Silêncio]',
                    'should_remove': True, # Remove silence by default
                    'reason': 'silence',
                    'confidence': 1.0
                })
            
            filled.append(seg)
            last_end = seg['end']
            
        # Check for gap at the end
        if video_duration and video_duration - last_end > 0.5:
            filled.append({
                'start': last_end,
                'end': video_duration,
                'text': '[Silêncio]',
                'should_remove': True,
                'reason': 'silence',
                'confidence': 1.0
            })
            
        return filled
    
    def _get_system_prompt(self) -> str:
        return """Você é um editor de vídeo especialista em gameplays e livestreams.
Seu objetivo é analisar APENAS A TRANSCRIÇÃO e identificar QUAIS PARTES DEVEM SER CORTADAS.
AVISO CRÍTICO: Você NÃO TEM ACESSO AO VÍDEO. Portanto, VOCÊ DEVE ASSUMIR QUE A GAMEPLAY ESTÁ ACONTECENDO EM 100% DO TEMPO no fundo.

REGRA DE OURO: ASSUMA QUE TUDO É GAMEPLAY a menos que o texto comprove o contrário. Na dúvida, NÃO CORTE (should_remove: false). 

O QUE CORTAR (should_remove: true):
- Apenas se o jogador disser explicitamente que está ausente (ex: "vou ao banheiro", "já volto", "fui pegar água").
- Apenas se o jogador citar com clareza problemas técnicos graves que o impedem de jogar (ex: "o jogo travou", "caiu a internet", "crashou").
- Silêncios (marcados como [Silêncio]).

O QUE MANTER (should_remove: false) - MANTENHA A QUALQUER CUSTO:
- TUDO que houver fala, a menos que caia nas regras de corte acima.
- Comentários sobre a situação do jogo, mesmo que não pareçam ação (ex: "nossa", "tá difícil", "perdemos", "revoltas", "reino", "paz").
- Assuntos aleatórios ou histórias, pois o jogador muito provavelmente está jogando enquanto conversa com o chat. MANTENHA.
- Expressões de frustração ou alegria (ex: "Ai que desgraça", "Pô, velho", "Aí!").

Responda em formato JSON contendo um array de segmentos. Para cada segmento, especifique:
- start_time: tempo inicial em segundos (float)
- end_time: tempo final em segundos (float)
- should_remove: true para CORTAR o segmento, false para MANTER o segmento
- reason: explicação detalhada e clara do motivo pelo qual você decidiu cortar ou manter. Responda em Português.
- confidence: 0 a 1 (sua confiança na decisão)"""
    
    def _create_analysis_prompt(self, transcript_text: str) -> str:
        return f"""Analise esta transcrição de uma livestream de gameplay.
Lembre-se: Você NÃO VÊ O VÍDEO. Assuma proativamente que o jogador está jogando ativamente o tempo todo.
SÓ REMOVA se o texto deixar ABSOLUTAMENTE CLARO que ele não está no PC ou o jogo fechou, ou se for um longo trecho de [Silêncio] isolado sem contexto interessante.
Qualquer comentário sobre o jogo ("revoltas", "país", "caindo", "paz") ou xingamentos de frustração são GAMEPLAY PURA e DEVEM SER MANTIDOS.
Na dúvida, a sua obrigação é marcar should_remove como false.

Transcrição no formato [HH:MM:SS] texto:
{transcript_text}

Responda APENAS com um array JSON no seguinte formato (substitua com a sua análise real):
[
  {{"start_time": 0.0, "end_time": 45.2, "should_remove": true, "reason": "O jogador diz explicitamente que vai ao banheiro e vai se ausentar.", "confidence": 0.95}},
  {{"start_time": 45.2, "end_time": 120.5, "should_remove": false, "reason": "O jogador está falando sobre as revoltas no país dele, comentando a situação atual da gameplay.", "confidence": 0.99}},
  {{"start_time": 120.5, "end_time": 150.0, "should_remove": false, "reason": "Assumindo que há gameplay no fundo, mantido pois não há indicação explícita para corte.", "confidence": 0.90}}
]"""
    
    def _format_transcript_for_ai(self, segments: List[Dict]) -> str:
        """Format transcript segments into readable text with timestamps"""
        formatted_lines = []
        
        for seg in segments:
            timestamp = self._format_timestamp(seg['start'])
            formatted_lines.append(f"[{timestamp}] {seg['text'].strip()}")
        
        return "\n".join(formatted_lines)
    
    def _format_timestamp(self, seconds: float) -> str:
        """Convert seconds to HH:MM:SS format"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    
    def _parse_ai_response(self, ai_response: str, original_segments: List[Dict]) -> List[Dict]:
        """Parse AI JSON response and match with original segments"""
        try:
            # Extract JSON from response (in case AI adds extra text)
            json_start = ai_response.find('[')
            json_end = ai_response.rfind(']') + 1
            
            if json_start == -1 or json_end == 0:
                raise ValueError("No JSON array found in AI response")
            
            json_str = ai_response[json_start:json_end]
            ai_segments = json.loads(json_str)
            
            # Map AI analysis back to original segments
            results = []
            
            for orig_seg in original_segments:
                # Find matching AI analysis (by overlapping time ranges)
                matching_ai = None
                for ai_seg in ai_segments:
                    if self._segments_overlap(
                        orig_seg['start'], orig_seg['end'],
                        ai_seg['start_time'], ai_seg['end_time']
                    ):
                        matching_ai = ai_seg
                        break
                
                if matching_ai:
                    results.append({
                        'start': orig_seg['start'],
                        'end': orig_seg['end'],
                        'text': orig_seg['text'],
                        'should_remove': matching_ai['should_remove'],
                        'reason': matching_ai['reason'],
                        'confidence': matching_ai['confidence']
                    })
                else:
                    # No AI analysis for this segment, default to keep
                    results.append({
                        'start': orig_seg['start'],
                        'end': orig_seg['end'],
                        'text': orig_seg['text'],
                        'should_remove': False,
                        'reason': 'no analysis',
                        'confidence': 0.5
                    })
            
            return results
            
        except Exception as e:
            print(f"Error parsing AI response: {e}")
            # Return all segments as neutral
            return [
                {
                    'start': seg['start'],
                    'end': seg['end'],
                    'text': seg['text'],
                    'should_remove': False,
                    'reason': 'parsing error',
                    'confidence': 0.0
                }
                for seg in original_segments
            ]
    
    def _segments_overlap(self, start1: float, end1: float, start2: float, end2: float) -> bool:
        """Check if two time segments overlap"""
        return not (end1 < start2 or end2 < start1)
