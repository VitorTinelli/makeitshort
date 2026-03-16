"""AI-powered transcript analysis using a local LLM (Ollama).

Identifies segments to remove from livestream recordings based on
transcript content, preserving gameplay moments.
"""

import datetime
import json
import logging
import os
from typing import Dict, List

from openai import OpenAI

from config import AI_BASE_URL, AI_MODEL
from utils import format_timestamp_hms

logger = logging.getLogger(__name__)


class AIAnalyzer:
    """Analyzes video transcripts to identify segments to remove."""

    def __init__(self, model_name: str = AI_MODEL):
        self.model_name = model_name
        
        # Use OpenAI compatible API (works with LM Studio out of the box).
        # Ensures URL has /v1 if missing, which is standard for openai python package
        base_url = AI_BASE_URL
        if not base_url.endswith("/v1") and "1234" in base_url:
             base_url = f"{base_url.rstrip('/')}/v1"
             
        self.client = OpenAI(base_url=base_url, api_key="lm-studio")

    def analyze_transcript(
        self,
        transcript_segments: List[Dict],
        video_duration: float = None,
    ) -> List[Dict]:
        """Analyze transcript segments and flag sections for removal.

        Args:
            transcript_segments: Whisper segments with 'start', 'end', 'text'.
            video_duration: Total video duration in seconds for gap filling.

        Returns:
            List of analysis dicts with 'start', 'end', 'text',
            'should_remove', 'reason', and 'confidence' keys.
        """
        cleaned_segments = self._merge_repeated_segments(transcript_segments)
        transcript_text = self._format_transcript_for_ai(cleaned_segments)
        prompt = self._build_analysis_prompt(transcript_text)

        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": self._get_system_prompt()},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.3,
            )

            ai_response = response.choices[0].message.content
            analysis_results = self._parse_ai_response(ai_response, cleaned_segments)

        except Exception as exc:
            logger.error("AI analysis failed: %s", exc)
            analysis_results = [
                self._neutral_segment(seg, reason="AI analysis failed")
                for seg in cleaned_segments
            ]

        final_results = self._fill_silence_gaps(analysis_results, video_duration)
        self._save_analysis_log(final_results)

        return final_results



    def _merge_repeated_segments(self, segments: List[Dict]) -> List[Dict]:
        """Merge consecutive segments with identical text and small time gaps."""
        if not segments:
            return []

        merged: List[Dict] = []
        current = segments[0].copy()

        for next_seg in segments[1:]:
            current_text = current["text"].strip().lower()
            next_text = next_seg["text"].strip().lower()
            is_close = (next_seg["start"] - current["end"]) < 1.0

            if current_text == next_text and is_close:
                current["end"] = next_seg["end"]
            else:
                merged.append(current)
                current = next_seg.copy()

        merged.append(current)
        return merged

    def _fill_silence_gaps(
        self,
        segments: List[Dict],
        video_duration: float = None,
    ) -> List[Dict]:
        """Insert '[Silêncio]' segments for gaps > 0.5s between segments."""
        if not segments:
            return []

        filled: List[Dict] = []
        last_end = 0.0

        for seg in segments:
            if seg["start"] - last_end > 0.5:
                filled.append({
                    "start": last_end,
                    "end": seg["start"],
                    "text": "[Silêncio]",
                    "should_remove": True,
                    "reason": "silence",
                    "confidence": 1.0,
                })
            filled.append(seg)
            last_end = seg["end"]

        if video_duration and video_duration - last_end > 0.5:
            filled.append({
                "start": last_end,
                "end": video_duration,
                "text": "[Silêncio]",
                "should_remove": True,
                "reason": "silence",
                "confidence": 1.0,
            })

        return filled



    def _get_system_prompt(self) -> str:
        return (
            "Você é um editor de vídeo especialista em gameplays e livestreams.\n"
            "Seu objetivo é analisar APENAS A TRANSCRIÇÃO e identificar QUAIS PARTES DEVEM SER CORTADAS.\n"
            "AVISO CRÍTICO: Você NÃO TEM ACESSO AO VÍDEO. Portanto, VOCÊ DEVE ASSUMIR QUE A GAMEPLAY "
            "ESTÁ ACONTECENDO EM 100% DO TEMPO no fundo.\n\n"
            "REGRA DE OURO: ASSUMA QUE TUDO É GAMEPLAY a menos que o texto comprove o contrário. "
            "Na dúvida, NÃO CORTE (should_remove: false).\n\n"
            "O QUE CORTAR (should_remove: true):\n"
            '- Apenas se o jogador disser explicitamente que está ausente (ex: "vou ao banheiro", '
            '"já volto", "fui pegar água").\n'
            "- Apenas se o jogador citar com clareza problemas técnicos graves que o impedem de jogar "
            '(ex: "o jogo travou", "caiu a internet", "crashou").\n'
            "- Silêncios (marcados como [Silêncio]).\n\n"
            "O QUE MANTER (should_remove: false) - MANTENHA A QUALQUER CUSTO:\n"
            "- TUDO que houver fala, a menos que caia nas regras de corte acima.\n"
            "- Comentários sobre a situação do jogo, mesmo que não pareçam ação.\n"
            "- Assuntos aleatórios ou histórias, pois o jogador provavelmente está jogando enquanto conversa.\n"
            "- Expressões de frustração ou alegria.\n\n"
            "Responda em formato JSON contendo um array de segmentos. Para cada segmento, especifique:\n"
            "- start_time: tempo inicial em segundos (float)\n"
            "- end_time: tempo final em segundos (float)\n"
            "- should_remove: true para CORTAR, false para MANTER\n"
            "- reason: explicação detalhada em Português\n"
            "- confidence: 0 a 1"
        )

    def _build_analysis_prompt(self, transcript_text: str) -> str:
        return (
            "Analise esta transcrição de uma livestream de gameplay.\n"
            "Lembre-se: Você NÃO VÊ O VÍDEO. Assuma proativamente que o jogador está jogando o tempo todo.\n"
            "- REMOVA se o texto deixar ABSOLUTAMENTE CLARO que ele não está no PC ou o jogo fechou, "
            "- REMOVA se analisado o contexto o assunto não tenha absolutamente nada a ver com gameplay, "
            "ou se for um longo trecho de [Silêncio] isolado sem contexto.\n"
            "Na dúvida, marque should_remove como false.\n\n"
            f"Transcrição no formato [HH:MM:SS] texto:\n{transcript_text}\n\n"
            "Responda APENAS com um array JSON no seguinte formato:\n"
            "[\n"
            '  {"start_time": 0.0, "end_time": 45.2, "should_remove": true, '
            '"reason": "O jogador diz que vai ao banheiro.", "confidence": 0.95},\n'
            '  {"start_time": 45.2, "end_time": 120.5, "should_remove": false, '
            '"reason": "Gameplay com comentários.", "confidence": 0.99}\n'
            "]"
        )



    def _format_transcript_for_ai(self, segments: List[Dict]) -> str:
        """Build a readable transcript with timestamps for the AI prompt."""
        return "\n".join(
            f"[{format_timestamp_hms(seg['start'])}] {seg['text'].strip()}"
            for seg in segments
        )

    def _parse_ai_response(
        self, ai_response: str, original_segments: List[Dict]
    ) -> List[Dict]:
        """Parse the AI JSON response and map it back to original segments."""
        try:
            json_start = ai_response.find("[")
            json_end = ai_response.rfind("]") + 1

            if json_start == -1 or json_end == 0:
                raise ValueError("No JSON array found in AI response")

            ai_segments = json.loads(ai_response[json_start:json_end])

            results: List[Dict] = []
            for orig_seg in original_segments:
                matching = next(
                    (
                        ai_seg
                        for ai_seg in ai_segments
                        if self._segments_overlap(
                            orig_seg["start"], orig_seg["end"],
                            ai_seg["start_time"], ai_seg["end_time"],
                        )
                    ),
                    None,
                )

                if matching:
                    results.append({
                        "start": orig_seg["start"],
                        "end": orig_seg["end"],
                        "text": orig_seg["text"],
                        "should_remove": matching["should_remove"],
                        "reason": matching["reason"],
                        "confidence": matching["confidence"],
                    })
                else:
                    results.append(
                        self._neutral_segment(orig_seg, reason="no analysis")
                    )

            return results

        except Exception as exc:
            logger.error("Failed to parse AI response: %s", exc)
            return [
                self._neutral_segment(seg, reason="parsing error")
                for seg in original_segments
            ]

    @staticmethod
    def _segments_overlap(
        start1: float, end1: float, start2: float, end2: float
    ) -> bool:
        """Return True if two time ranges overlap."""
        return not (end1 < start2 or end2 < start1)

    @staticmethod
    def _neutral_segment(seg: Dict, *, reason: str) -> Dict:
        """Build a neutral (keep) segment dict from an original segment."""
        return {
            "start": seg["start"],
            "end": seg["end"],
            "text": seg["text"],
            "should_remove": False,
            "reason": reason,
            "confidence": 0.0,
        }



    def _save_analysis_log(self, results: List[Dict]) -> None:
        """Persist a detailed analysis log to the ``logs/`` directory."""
        try:
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            os.makedirs("logs", exist_ok=True)
            log_path = os.path.join("logs", f"ai_analysis_log_{timestamp}.txt")

            removed = [r for r in results if r.get("should_remove")]
            kept = [r for r in results if not r.get("should_remove")]

            with open(log_path, "w", encoding="utf-8") as f:
                f.write(f"=== Log de Análise da IA ({timestamp}) ===\n")
                f.write(f"Modelo utilizado: {self.model_name}\n\n")

                f.write("--- RESUMO ---\n")
                f.write(f"Segmentos mantidos: {len(kept)}\n")
                f.write(f"Segmentos cortados: {len(removed)}\n\n")

                f.write("--- CORTADOS ---\n")
                for r in removed:
                    self._write_segment_log(f, r, "CORTADO")

                f.write("--- MANTIDOS ---\n")
                for r in kept:
                    self._write_segment_log(f, r, "MANTIDO")

            logger.info("Analysis log saved to %s", log_path)

        except Exception as exc:
            logger.error("Failed to save analysis log: %s", exc)

    @staticmethod
    def _write_segment_log(file, segment: Dict, label: str) -> None:
        start = format_timestamp_hms(segment["start"])
        end = format_timestamp_hms(segment["end"])
        confidence = segment.get("confidence", 0)
        text = segment["text"]
        reason = segment.get("reason", "N/A")

        file.write(
            f"[{start} -> {end}] (Confiança: {confidence:.2f})\n"
            f"  Texto: '{text}'\n"
            f"  Motivo: {reason}\n\n"
        )
