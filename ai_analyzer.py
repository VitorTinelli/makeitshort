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
        return """You are an expert video editor specialized in analyzing gaming livestream transcripts.
Your task is to identify segments that should be REMOVED from the final video to make it more engaging.

REMOVE segments that are:
- Technical issues, loading screens, or dead air
- Repetitive gameplay with no progression
- Off-topic conversations that are NOT funny or engaging
- Menu navigation without commentary
- Long pauses or silence

KEEP segments that are:
- Interesting gameplay moments
- Funny or entertaining commentary (even if off-topic)
- Story progression or achievements
- Viewer interaction and engagement
- Educational or tutorial-like content

Respond in JSON format with an array of segments. For each segment, specify:
- start_time: timestamp in seconds
- end_time: timestamp in seconds
- should_remove: true/false
- reason: brief explanation (max 50 chars)
- confidence: 0-1 (how confident you are)"""
    
    def _create_analysis_prompt(self, transcript_text: str) -> str:
        return f"""Analyze this gaming livestream transcript and identify segments to remove.
Focus on making the final video engaging while preserving funny and interesting moments.

Transcript:
{transcript_text}

Respond ONLY with a JSON array following this format:
[
  {{"start_time": 0.0, "end_time": 45.2, "should_remove": true, "reason": "technical issues", "confidence": 0.9}},
  {{"start_time": 45.2, "end_time": 120.5, "should_remove": false, "reason": "engaging gameplay", "confidence": 0.8}}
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
