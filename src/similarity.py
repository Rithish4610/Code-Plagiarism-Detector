"""
Similarity Algorithms Module
Implements: Cosine Similarity, Jaccard Similarity, LCS, and more.
"""

import math
from typing import List, Dict, Any, Tuple, Set
from collections import Counter
import difflib


class SimilarityCalculator:
    """Calculates similarity between code snippets using various algorithms."""
    
    def __init__(self):
        self.algorithms = {
            'cosine': self.cosine_similarity,
            'jaccard': self.jaccard_similarity,
            'lcs': self.lcs_similarity,
            'levenshtein': self.levenshtein_similarity,
            'token_ratio': self.token_ratio_similarity,
            'sequence_matcher': self.sequence_matcher_similarity
        }
    
    def calculate_all(self, seq1: List[str], seq2: List[str]) -> Dict[str, float]:
        """
        Calculate similarity using all available algorithms.
        
        Args:
            seq1: First sequence (tokens, lines, etc.)
            seq2: Second sequence
            
        Returns:
            Dictionary of algorithm names to similarity scores
        """
        results = {}
        for name, func in self.algorithms.items():
            try:
                results[name] = func(seq1, seq2)
            except Exception as e:
                results[name] = 0.0
        return results
    
    def cosine_similarity(self, seq1: List[str], seq2: List[str]) -> float:
        """
        Calculate cosine similarity between two sequences.
        
        Formula: (A · B) / (||A|| * ||B||)
        
        Args:
            seq1: First sequence
            seq2: Second sequence
            
        Returns:
            Similarity score (0.0 to 1.0)
        """
        # Create frequency vectors
        counter1 = Counter(seq1)
        counter2 = Counter(seq2)
        
        # Get all unique terms
        all_terms = set(counter1.keys()) | set(counter2.keys())
        
        if not all_terms:
            return 0.0
        
        # Calculate dot product
        dot_product = sum(counter1[term] * counter2[term] for term in all_terms)
        
        # Calculate magnitudes
        magnitude1 = math.sqrt(sum(count ** 2 for count in counter1.values()))
        magnitude2 = math.sqrt(sum(count ** 2 for count in counter2.values()))
        
        if magnitude1 == 0 or magnitude2 == 0:
            return 0.0
        
        return dot_product / (magnitude1 * magnitude2)
    
    def jaccard_similarity(self, seq1: List[str], seq2: List[str]) -> float:
        """
        Calculate Jaccard similarity between two sequences.
        
        Formula: |A ∩ B| / |A ∪ B|
        
        Args:
            seq1: First sequence
            seq2: Second sequence
            
        Returns:
            Similarity score (0.0 to 1.0)
        """
        set1 = set(seq1)
        set2 = set(seq2)
        
        intersection = len(set1 & set2)
        union = len(set1 | set2)
        
        if union == 0:
            return 0.0
        
        return intersection / union
    
    def lcs_similarity(self, seq1: List[str], seq2: List[str]) -> float:
        """
        Calculate similarity based on Longest Common Subsequence.
        
        Formula: 2 * |LCS| / (|A| + |B|)
        
        Args:
            seq1: First sequence
            seq2: Second sequence
            
        Returns:
            Similarity score (0.0 to 1.0)
        """
        lcs_length = self._lcs_length(seq1, seq2)
        total_length = len(seq1) + len(seq2)
        
        if total_length == 0:
            return 0.0
        
        return (2 * lcs_length) / total_length
    
    def _lcs_length(self, seq1: List[str], seq2: List[str]) -> int:
        """Calculate the length of the Longest Common Subsequence."""
        m, n = len(seq1), len(seq2)
        
        # Use space-optimized DP
        prev = [0] * (n + 1)
        curr = [0] * (n + 1)
        
        for i in range(1, m + 1):
            for j in range(1, n + 1):
                if seq1[i - 1] == seq2[j - 1]:
                    curr[j] = prev[j - 1] + 1
                else:
                    curr[j] = max(prev[j], curr[j - 1])
            prev, curr = curr, prev
        
        return prev[n]
    
    def levenshtein_similarity(self, seq1: List[str], seq2: List[str]) -> float:
        """
        Calculate similarity based on Levenshtein (edit) distance.
        
        Formula: 1 - (edit_distance / max(|A|, |B|))
        
        Args:
            seq1: First sequence
            seq2: Second sequence
            
        Returns:
            Similarity score (0.0 to 1.0)
        """
        distance = self._levenshtein_distance(seq1, seq2)
        max_len = max(len(seq1), len(seq2))
        
        if max_len == 0:
            return 1.0
        
        return 1.0 - (distance / max_len)
    
    def _levenshtein_distance(self, seq1: List[str], seq2: List[str]) -> int:
        """Calculate Levenshtein distance between two sequences."""
        m, n = len(seq1), len(seq2)
        
        # Create DP table
        dp = [[0] * (n + 1) for _ in range(m + 1)]
        
        # Initialize base cases
        for i in range(m + 1):
            dp[i][0] = i
        for j in range(n + 1):
            dp[0][j] = j
        
        # Fill DP table
        for i in range(1, m + 1):
            for j in range(1, n + 1):
                if seq1[i - 1] == seq2[j - 1]:
                    dp[i][j] = dp[i - 1][j - 1]
                else:
                    dp[i][j] = 1 + min(
                        dp[i - 1][j],      # Deletion
                        dp[i][j - 1],      # Insertion
                        dp[i - 1][j - 1]   # Substitution
                    )
        
        return dp[m][n]
    
    def token_ratio_similarity(self, seq1: List[str], seq2: List[str]) -> float:
        """
        Calculate similarity based on token overlap ratio.
        
        Args:
            seq1: First sequence
            seq2: Second sequence
            
        Returns:
            Similarity score (0.0 to 1.0)
        """
        counter1 = Counter(seq1)
        counter2 = Counter(seq2)
        
        # Calculate common tokens
        common = counter1 & counter2
        common_count = sum(common.values())
        
        total_count = sum(counter1.values()) + sum(counter2.values())
        
        if total_count == 0:
            return 0.0
        
        return (2 * common_count) / total_count
    
    def sequence_matcher_similarity(self, seq1: List[str], seq2: List[str]) -> float:
        """
        Calculate similarity using Python's SequenceMatcher.
        
        Args:
            seq1: First sequence
            seq2: Second sequence
            
        Returns:
            Similarity score (0.0 to 1.0)
        """
        matcher = difflib.SequenceMatcher(None, seq1, seq2)
        return matcher.ratio()
    
    def get_matching_blocks(self, seq1: List[str], seq2: List[str]) -> List[Tuple[int, int, int]]:
        """
        Get matching blocks between two sequences.
        
        Args:
            seq1: First sequence
            seq2: Second sequence
            
        Returns:
            List of (i, j, size) tuples indicating matching blocks
        """
        matcher = difflib.SequenceMatcher(None, seq1, seq2)
        return matcher.get_matching_blocks()
    
    def n_gram_similarity(self, text1: str, text2: str, n: int = 3) -> float:
        """
        Calculate n-gram similarity between two texts.
        
        Args:
            text1: First text
            text2: Second text
            n: Size of n-grams
            
        Returns:
            Similarity score (0.0 to 1.0)
        """
        def get_ngrams(text: str, n: int) -> Set[str]:
            return set(text[i:i + n] for i in range(len(text) - n + 1))
        
        ngrams1 = get_ngrams(text1, n)
        ngrams2 = get_ngrams(text2, n)
        
        if not ngrams1 or not ngrams2:
            return 0.0
        
        intersection = len(ngrams1 & ngrams2)
        union = len(ngrams1 | ngrams2)
        
        return intersection / union if union > 0 else 0.0


class WeightedSimilarity:
    """Calculates weighted combination of multiple similarity metrics."""
    
    DEFAULT_WEIGHTS = {
        'cosine': 0.25,
        'jaccard': 0.15,
        'lcs': 0.25,
        'levenshtein': 0.15,
        'sequence_matcher': 0.20
    }
    
    def __init__(self, weights: Dict[str, float] = None):
        self.weights = weights or self.DEFAULT_WEIGHTS
        self.calculator = SimilarityCalculator()
    
    def calculate(self, seq1: List[str], seq2: List[str]) -> Dict[str, Any]:
        """
        Calculate weighted similarity score.
        
        Args:
            seq1: First sequence
            seq2: Second sequence
            
        Returns:
            Dictionary with individual scores and weighted average
        """
        individual_scores = self.calculator.calculate_all(seq1, seq2)
        
        # Calculate weighted average
        weighted_sum = sum(
            individual_scores.get(metric, 0) * weight
            for metric, weight in self.weights.items()
        )
        total_weight = sum(self.weights.values())
        
        weighted_average = weighted_sum / total_weight if total_weight > 0 else 0
        
        return {
            'individual_scores': individual_scores,
            'weighted_average': weighted_average,
            'weights_used': self.weights
        }


def calculate_similarity(
    seq1: List[str],
    seq2: List[str],
    method: str = 'cosine'
) -> float:
    """
    Convenience function to calculate similarity.
    
    Args:
        seq1: First sequence
        seq2: Second sequence
        method: Similarity method to use
        
    Returns:
        Similarity score
    """
    calculator = SimilarityCalculator()
    
    if method in calculator.algorithms:
        return calculator.algorithms[method](seq1, seq2)
    else:
        raise ValueError(f"Unknown similarity method: {method}")


def calculate_weighted_similarity(
    seq1: List[str],
    seq2: List[str],
    weights: Dict[str, float] = None
) -> Dict[str, Any]:
    """
    Calculate weighted similarity score.
    
    Args:
        seq1: First sequence
        seq2: Second sequence
        weights: Custom weights for each algorithm
        
    Returns:
        Similarity results dictionary
    """
    calculator = WeightedSimilarity(weights)
    return calculator.calculate(seq1, seq2)
