"""
Plagiarism Checker Module
Checks uploaded code against the repository database for plagiarism.
"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from enum import Enum

from .preprocessor import CodePreprocessor
from .tokenizer import CodeTokenizer
from .ast_analyzer import ASTAnalyzer
from .similarity import SimilarityCalculator, WeightedSimilarity
from .repository import CodeRepository


class PlagiarismLevel(Enum):
    """Plagiarism detection levels."""
    ORIGINAL = "Original"
    LOW = "Low Plagiarism"
    MODERATE = "Moderate Plagiarism"
    HIGH = "High Plagiarism"
    COPIED = "Likely Copied"


@dataclass
class MatchResult:
    """Represents a match found in the database."""
    source_name: str
    source_id: int
    similarity_score: float
    matched_content: str
    category: str
    source_origin: str


@dataclass
class PlagiarismReport:
    """Complete plagiarism check report."""
    overall_plagiarism_score: float
    plagiarism_level: PlagiarismLevel
    original_percentage: float
    matches: List[MatchResult]
    total_sources_checked: int
    highest_match: Optional[MatchResult]
    summary: str
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'overall_plagiarism_score': self.overall_plagiarism_score,
            'plagiarism_percentage': f"{self.overall_plagiarism_score * 100:.1f}%",
            'original_percentage': f"{self.original_percentage * 100:.1f}%",
            'plagiarism_level': self.plagiarism_level.value,
            'total_matches': len(self.matches),
            'total_sources_checked': self.total_sources_checked,
            'highest_match': {
                'source': self.highest_match.source_name,
                'similarity': f"{self.highest_match.similarity_score * 100:.1f}%"
            } if self.highest_match else None,
            'summary': self.summary
        }


class PlagiarismChecker:
    """
    Main plagiarism checking engine.
    Checks uploaded code against the repository database.
    """
    
    # Plagiarism level thresholds - More sensitive
    LEVEL_THRESHOLDS = {
        PlagiarismLevel.ORIGINAL: (0.0, 0.10),
        PlagiarismLevel.LOW: (0.10, 0.25),
        PlagiarismLevel.MODERATE: (0.25, 0.50),
        PlagiarismLevel.HIGH: (0.50, 0.75),
        PlagiarismLevel.COPIED: (0.75, 1.0)
    }
    
    def __init__(self, language: str = "python", db_path: str = "code_repository.db"):
        self.language = language.lower()
        self.preprocessor = CodePreprocessor(language)
        self.tokenizer = CodeTokenizer(language)
        self.ast_analyzer = ASTAnalyzer(language)
        self.similarity_calculator = WeightedSimilarity()
        self.repository = CodeRepository(db_path)
    
    def check_plagiarism(
        self,
        code: str,
        min_similarity: float = 0.15,
        max_matches: int = 10
    ) -> PlagiarismReport:
        """
        Check code for plagiarism against the database.
        
        Args:
            code: Source code to check
            min_similarity: Minimum similarity to report as match
            max_matches: Maximum number of matches to include
            
        Returns:
            PlagiarismReport with detailed results
        """
        # Preprocess the input code
        preprocessed_code, _ = self.preprocessor.preprocess(code)
        
        # Tokenize
        tokens = self.tokenizer.tokenize(preprocessed_code)
        token_types = [t.type.value for t in tokens]
        
        # Get fingerprint
        fingerprint = self.tokenizer.get_token_fingerprint(preprocessed_code)
        
        # Get all codes from repository
        all_codes = self.repository.get_all_codes(language=self.language)
        
        matches = []
        
        for db_code in all_codes:
            similarity = self._calculate_similarity(
                code, preprocessed_code, token_types, fingerprint, db_code
            )
            
            if similarity >= min_similarity:
                matches.append(MatchResult(
                    source_name=db_code['name'],
                    source_id=db_code['id'],
                    similarity_score=similarity,
                    matched_content=db_code['content'][:500] + "..." if len(db_code['content']) > 500 else db_code['content'],
                    category=db_code.get('category', 'Unknown'),
                    source_origin=db_code.get('source', 'Database')
                ))
        
        # Sort by similarity (highest first)
        matches.sort(key=lambda x: x.similarity_score, reverse=True)
        
        # Limit matches
        matches = matches[:max_matches]
        
        # Calculate overall plagiarism score
        # Use the highest match as the main indicator
        if matches:
            overall_score = matches[0].similarity_score
            # Also consider if there are multiple high matches
            high_matches = [m for m in matches if m.similarity_score > 0.5]
            if len(high_matches) > 1:
                # Multiple sources matched - slightly increase score
                overall_score = min(1.0, overall_score + 0.05 * (len(high_matches) - 1))
        else:
            overall_score = 0.0
        
        # Determine plagiarism level
        level = self._get_plagiarism_level(overall_score)
        
        # Calculate original percentage
        original_percentage = 1.0 - overall_score
        
        # Generate summary
        summary = self._generate_summary(overall_score, level, matches, len(all_codes))
        
        return PlagiarismReport(
            overall_plagiarism_score=overall_score,
            plagiarism_level=level,
            original_percentage=original_percentage,
            matches=matches,
            total_sources_checked=len(all_codes),
            highest_match=matches[0] if matches else None,
            summary=summary
        )
    
    def _calculate_similarity(
        self,
        original_code: str,
        preprocessed_code: str,
        token_types: List[str],
        fingerprint: str,
        db_code: Dict
    ) -> float:
        """Calculate similarity between input code and a database code."""
        
        # Preprocess database code
        db_preprocessor = CodePreprocessor(self.language)
        db_preprocessed, _ = db_preprocessor.preprocess(db_code['content'])
        
        # Tokenize database code
        db_tokens = self.tokenizer.tokenize(db_preprocessed)
        db_token_types = [t.type.value for t in db_tokens]
        
        # Token-based similarity
        token_result = self.similarity_calculator.calculate(token_types, db_token_types)
        token_similarity = token_result['weighted_average']
        
        # AST similarity
        ast_result = self.ast_analyzer.compare_structures(original_code, db_code['content'])
        ast_similarity = ast_result.get('overall_similarity', 0)
        
        # Fingerprint similarity
        db_fingerprint = self.tokenizer.get_token_fingerprint(db_preprocessed)
        fp_similarity = self._compare_fingerprints(fingerprint, db_fingerprint)
        
        # N-gram similarity for better accuracy
        ngram_sim = self._ngram_similarity(preprocessed_code, db_preprocessed)
        
        # Line-by-line similarity
        line_sim = self._line_similarity(original_code, db_code['content'])
        
        # Combined score with adjusted weights for better accuracy
        combined_score = (
            token_similarity * 0.25 +
            ast_similarity * 0.25 +
            fp_similarity * 0.15 +
            ngram_sim * 0.20 +
            line_sim * 0.15
        )
        
        # Boost score if multiple metrics show high similarity
        high_scores = sum(1 for s in [token_similarity, ast_similarity, ngram_sim, line_sim] if s > 0.5)
        if high_scores >= 3:
            combined_score = min(1.0, combined_score * 1.2)
        
        return combined_score
    
    def _ngram_similarity(self, code1: str, code2: str, n: int = 3) -> float:
        """Calculate n-gram based similarity."""
        def get_ngrams(text: str, n: int):
            text = text.replace(" ", "").replace("\n", "")
            return set(text[i:i+n] for i in range(len(text) - n + 1))
        
        if len(code1) < n or len(code2) < n:
            return 0.0
        
        ngrams1 = get_ngrams(code1, n)
        ngrams2 = get_ngrams(code2, n)
        
        if not ngrams1 or not ngrams2:
            return 0.0
        
        intersection = len(ngrams1 & ngrams2)
        union = len(ngrams1 | ngrams2)
        
        return intersection / union if union > 0 else 0.0
    
    def _line_similarity(self, code1: str, code2: str) -> float:
        """Calculate line-by-line similarity."""
        lines1 = [l.strip() for l in code1.split('\n') if l.strip() and not l.strip().startswith('#')]
        lines2 = [l.strip() for l in code2.split('\n') if l.strip() and not l.strip().startswith('#')]
        
        if not lines1 or not lines2:
            return 0.0
        
        # Count matching lines
        matching = 0
        for line in lines1:
            if len(line) > 5:  # Skip very short lines
                for db_line in lines2:
                    if self._lines_match(line, db_line):
                        matching += 1
                        break
        
        return matching / len(lines1) if lines1 else 0.0
    
    def _lines_match(self, line1: str, line2: str) -> bool:
        """Check if two lines are similar (ignoring variable names)."""
        # Normalize lines
        l1 = ''.join(line1.split()).lower()
        l2 = ''.join(line2.split()).lower()
        
        if l1 == l2:
            return True
        
        # Check structural similarity (same keywords/operators)
        import re
        keywords1 = set(re.findall(r'\b(if|else|for|while|return|def|class|import|from|in|and|or|not|True|False|None)\b', line1))
        keywords2 = set(re.findall(r'\b(if|else|for|while|return|def|class|import|from|in|and|or|not|True|False|None)\b', line2))
        
        operators1 = set(re.findall(r'[+\-*/%=<>!&|^~\[\]{}(),:]', line1))
        operators2 = set(re.findall(r'[+\-*/%=<>!&|^~\[\]{}(),:]', line2))
        
        if keywords1 == keywords2 and operators1 == operators2 and len(keywords1) > 0:
            return True
        
        return False
    
    def _compare_fingerprints(self, fp1: str, fp2: str) -> float:
        """Compare two fingerprints."""
        if not fp1 or not fp2:
            return 0.0
        
        parts1 = fp1.split('|')
        parts2 = fp2.split('|')
        
        calc = SimilarityCalculator()
        return calc.lcs_similarity(parts1, parts2)
    
    def _get_plagiarism_level(self, score: float) -> PlagiarismLevel:
        """Determine plagiarism level from score."""
        for level, (low, high) in self.LEVEL_THRESHOLDS.items():
            if low <= score < high:
                return level
        return PlagiarismLevel.COPIED
    
    def _generate_summary(
        self,
        score: float,
        level: PlagiarismLevel,
        matches: List[MatchResult],
        total_checked: int
    ) -> str:
        """Generate a human-readable summary."""
        
        if level == PlagiarismLevel.ORIGINAL:
            return f"✅ Your code appears to be ORIGINAL. No significant matches found in {total_checked} sources."
        
        elif level == PlagiarismLevel.LOW:
            return f"🟢 Low plagiarism detected ({score*100:.1f}%). Minor similarities with {len(matches)} source(s). This is typically acceptable."
        
        elif level == PlagiarismLevel.MODERATE:
            return f"🟡 Moderate plagiarism detected ({score*100:.1f}%). Found similarities with {len(matches)} source(s). Review recommended."
        
        elif level == PlagiarismLevel.HIGH:
            top_match = matches[0].source_name if matches else "Unknown"
            return f"🟠 HIGH plagiarism detected ({score*100:.1f}%)! Significant match with '{top_match}'. Revision strongly recommended."
        
        else:  # COPIED
            top_match = matches[0].source_name if matches else "Unknown"
            return f"🔴 LIKELY COPIED ({score*100:.1f}%)! Very high similarity with '{top_match}'. This code requires original work."
    
    def add_to_repository(
        self,
        code: str,
        name: str,
        category: str = None,
        source: str = "user_upload"
    ) -> tuple:
        """Add code to the repository for future checks."""
        return self.repository.add_code(
            name=name,
            content=code,
            language=self.language,
            category=category,
            source=source
        )
    
    def get_repository_stats(self) -> Dict[str, Any]:
        """Get repository statistics."""
        return self.repository.get_stats()


def check_code_plagiarism(
    code: str,
    language: str = "python",
    db_path: str = "code_repository.db"
) -> PlagiarismReport:
    """
    Convenience function to check plagiarism.
    
    Args:
        code: Source code to check
        language: Programming language
        db_path: Path to repository database
        
    Returns:
        PlagiarismReport
    """
    checker = PlagiarismChecker(language, db_path)
    return checker.check_plagiarism(code)
