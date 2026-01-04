"""
Main Plagiarism Detector Module
Combines all components for comprehensive plagiarism detection.
"""

from typing import List, Dict, Any, Tuple, Optional
from dataclasses import dataclass
from enum import Enum
import os

from .preprocessor import CodePreprocessor, preprocess_code
from .tokenizer import CodeTokenizer, tokenize_code, get_token_fingerprint
from .ast_analyzer import ASTAnalyzer, compare_ast_structures
from .similarity import SimilarityCalculator, WeightedSimilarity


class RiskLevel(Enum):
    """Plagiarism risk levels."""
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    VERY_HIGH = "Very High"


@dataclass
class SimilarBlock:
    """Represents a similar block of code."""
    file1_start: int
    file1_end: int
    file2_start: int
    file2_end: int
    similarity: float
    content1: str
    content2: str


@dataclass
class DetectionResult:
    """Contains complete plagiarism detection results."""
    similarity_score: float
    risk_level: RiskLevel
    detailed_scores: Dict[str, float]
    similar_blocks: List[SimilarBlock]
    metadata: Dict[str, Any]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert result to dictionary."""
        return {
            'similarity_score': self.similarity_score,
            'similarity_percentage': f"{self.similarity_score * 100:.1f}%",
            'risk_level': self.risk_level.value,
            'detailed_scores': self.detailed_scores,
            'similar_blocks_count': len(self.similar_blocks),
            'metadata': self.metadata
        }


class PlagiarismDetector:
    """Main plagiarism detection engine."""
    
    # Risk level thresholds
    RISK_THRESHOLDS = {
        RiskLevel.LOW: (0.0, 0.3),
        RiskLevel.MEDIUM: (0.3, 0.6),
        RiskLevel.HIGH: (0.6, 0.85),
        RiskLevel.VERY_HIGH: (0.85, 1.0)
    }
    
    def __init__(self, language: str = "python"):
        self.language = language.lower()
        self.preprocessor = CodePreprocessor(language)
        self.tokenizer = CodeTokenizer(language)
        self.ast_analyzer = ASTAnalyzer(language)
        self.similarity_calculator = WeightedSimilarity()
    
    def detect(
        self,
        code1: str,
        code2: str,
        include_blocks: bool = True
    ) -> DetectionResult:
        """
        Perform comprehensive plagiarism detection.
        
        Args:
            code1: First source code
            code2: Second source code
            include_blocks: Whether to find similar code blocks
            
        Returns:
            DetectionResult with comprehensive analysis
        """
        # Step 1: Preprocess both codes
        preprocessed1, meta1 = self.preprocessor.preprocess(code1)
        
        # Reset preprocessor for second code
        self.preprocessor = CodePreprocessor(self.language)
        preprocessed2, meta2 = self.preprocessor.preprocess(code2)
        
        # Step 2: Tokenize
        tokens1 = self.tokenizer.tokenize(preprocessed1)
        tokens2 = self.tokenizer.tokenize(preprocessed2)
        
        token_types1 = [t.type.value for t in tokens1]
        token_types2 = [t.type.value for t in tokens2]
        
        # Step 3: Calculate token-based similarity
        token_similarity = self.similarity_calculator.calculate(token_types1, token_types2)
        
        # Step 4: Calculate AST-based similarity
        ast_results = self.ast_analyzer.compare_structures(code1, code2)
        ast_similarity = ast_results.get('overall_similarity', 0)
        
        # Step 5: Calculate fingerprint similarity
        fp1 = self.tokenizer.get_token_fingerprint(preprocessed1)
        fp2 = self.tokenizer.get_token_fingerprint(preprocessed2)
        
        fingerprint_sim = self._calculate_fingerprint_similarity(fp1, fp2)
        
        # Step 6: Combine scores
        detailed_scores = {
            'token_similarity': token_similarity['weighted_average'],
            'ast_similarity': ast_similarity,
            'fingerprint_similarity': fingerprint_sim,
            'cosine': token_similarity['individual_scores'].get('cosine', 0),
            'jaccard': token_similarity['individual_scores'].get('jaccard', 0),
            'lcs': token_similarity['individual_scores'].get('lcs', 0)
        }
        
        # Calculate overall score (weighted combination)
        overall_score = (
            detailed_scores['token_similarity'] * 0.35 +
            detailed_scores['ast_similarity'] * 0.40 +
            detailed_scores['fingerprint_similarity'] * 0.25
        )
        
        # Step 7: Determine risk level
        risk_level = self._get_risk_level(overall_score)
        
        # Step 8: Find similar blocks if requested
        similar_blocks = []
        if include_blocks:
            similar_blocks = self._find_similar_blocks(code1, code2)
        
        # Compile metadata
        metadata = {
            'language': self.language,
            'code1_lines': len(code1.split('\n')),
            'code2_lines': len(code2.split('\n')),
            'code1_tokens': len(tokens1),
            'code2_tokens': len(tokens2),
            'preprocessing_meta1': meta1,
            'preprocessing_meta2': meta2
        }
        
        return DetectionResult(
            similarity_score=overall_score,
            risk_level=risk_level,
            detailed_scores=detailed_scores,
            similar_blocks=similar_blocks,
            metadata=metadata
        )
    
    def _calculate_fingerprint_similarity(self, fp1: str, fp2: str) -> float:
        """Calculate similarity between two fingerprints."""
        if not fp1 or not fp2:
            return 0.0
        
        parts1 = fp1.split('|')
        parts2 = fp2.split('|')
        
        # Use LCS-based similarity
        calc = SimilarityCalculator()
        return calc.lcs_similarity(parts1, parts2)
    
    def _get_risk_level(self, score: float) -> RiskLevel:
        """Determine risk level based on similarity score."""
        for level, (low, high) in self.RISK_THRESHOLDS.items():
            if low <= score < high:
                return level
        return RiskLevel.VERY_HIGH
    
    def _find_similar_blocks(
        self,
        code1: str,
        code2: str,
        min_lines: int = 3,
        min_similarity: float = 0.7
    ) -> List[SimilarBlock]:
        """
        Find similar code blocks between two files.
        
        Args:
            code1: First source code
            code2: Second source code
            min_lines: Minimum lines for a block
            min_similarity: Minimum similarity to consider a match
            
        Returns:
            List of similar blocks
        """
        import difflib
        
        lines1 = code1.split('\n')
        lines2 = code2.split('\n')
        
        similar_blocks = []
        matcher = difflib.SequenceMatcher(None, lines1, lines2)
        
        for block in matcher.get_matching_blocks():
            i, j, size = block
            
            if size >= min_lines:
                content1 = '\n'.join(lines1[i:i + size])
                content2 = '\n'.join(lines2[j:j + size])
                
                # Calculate block similarity
                block_similarity = 1.0  # Exact match from SequenceMatcher
                
                similar_blocks.append(SimilarBlock(
                    file1_start=i + 1,
                    file1_end=i + size,
                    file2_start=j + 1,
                    file2_end=j + size,
                    similarity=block_similarity,
                    content1=content1,
                    content2=content2
                ))
        
        return similar_blocks
    
    def detect_batch(
        self,
        codes: List[Tuple[str, str]],
        names: List[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Detect plagiarism across multiple code files.
        
        Args:
            codes: List of (name, code) tuples
            names: Optional list of file names
            
        Returns:
            List of pairwise comparison results
        """
        results = []
        n = len(codes)
        
        if names is None:
            names = [f"File_{i+1}" for i in range(n)]
        
        # Compare all pairs
        for i in range(n):
            for j in range(i + 1, n):
                result = self.detect(codes[i][1], codes[j][1], include_blocks=True)
                
                results.append({
                    'file1': names[i] if names else codes[i][0],
                    'file2': names[j] if names else codes[j][0],
                    'similarity_score': result.similarity_score,
                    'similarity_percentage': f"{result.similarity_score * 100:.1f}%",
                    'risk_level': result.risk_level.value,
                    'similar_blocks': len(result.similar_blocks)
                })
        
        # Sort by similarity score
        results.sort(key=lambda x: x['similarity_score'], reverse=True)
        
        return results


def detect_plagiarism(
    code1: str,
    code2: str,
    language: str = "python"
) -> DetectionResult:
    """
    Convenience function for plagiarism detection.
    
    Args:
        code1: First source code
        code2: Second source code
        language: Programming language
        
    Returns:
        DetectionResult
    """
    detector = PlagiarismDetector(language)
    return detector.detect(code1, code2)


def quick_similarity(code1: str, code2: str, language: str = "python") -> float:
    """
    Quick similarity check (returns just the score).
    
    Args:
        code1: First source code
        code2: Second source code
        language: Programming language
        
    Returns:
        Similarity score (0.0 to 1.0)
    """
    detector = PlagiarismDetector(language)
    result = detector.detect(code1, code2, include_blocks=False)
    return result.similarity_score
