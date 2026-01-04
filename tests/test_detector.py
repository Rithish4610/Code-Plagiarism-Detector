"""
Unit Tests for Code Plagiarism Detector
"""

import pytest
import sys
import os

# Add src to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.preprocessor import CodePreprocessor, preprocess_code
from src.tokenizer import CodeTokenizer, tokenize_code
from src.ast_analyzer import ASTAnalyzer, compare_ast_structures
from src.similarity import SimilarityCalculator, calculate_similarity
from src.detector import PlagiarismDetector, detect_plagiarism, RiskLevel


class TestPreprocessor:
    """Tests for the preprocessor module."""
    
    def test_remove_python_comments(self):
        """Test removal of Python comments."""
        code = '''
# This is a comment
def hello():
    """Docstring"""
    print("Hello")  # inline comment
'''
        preprocessor = CodePreprocessor("python")
        result = preprocessor.remove_comments(code)
        
        assert "# This is a comment" not in result
        assert "# inline comment" not in result
        assert '"""Docstring"""' not in result
        assert 'print("Hello")' in result
    
    def test_normalize_whitespace(self):
        """Test whitespace normalization."""
        code = '''def foo():
    x = 1
        y = 2
'''
        preprocessor = CodePreprocessor("python")
        result = preprocessor.normalize_whitespace(code)
        
        # Check lines are not empty
        lines = [l for l in result.split('\n') if l.strip()]
        assert len(lines) >= 3
    
    def test_variable_normalization(self):
        """Test variable name normalization."""
        code = '''
x = 5
y = 10
result = x + y
'''
        preprocessor = CodePreprocessor("python")
        result, metadata = preprocessor.preprocess(code)
        
        # Check that variables were mapped
        assert len(metadata['variable_map']) > 0


class TestTokenizer:
    """Tests for the tokenizer module."""
    
    def test_tokenize_simple_code(self):
        """Test tokenization of simple code."""
        code = "x = 5"
        tokenizer = CodeTokenizer("python")
        tokens = tokenizer.tokenize(code)
        
        assert len(tokens) > 0
        token_types = [t.type.value for t in tokens]
        assert "IDENTIFIER" in token_types
        assert "OPERATOR" in token_types
        assert "NUMBER" in token_types
    
    def test_tokenize_function(self):
        """Test tokenization of function definition."""
        code = '''def hello():
    return "Hello"
'''
        tokenizer = CodeTokenizer("python")
        tokens = tokenizer.tokenize(code)
        
        token_types = [t.type.value for t in tokens]
        assert "KEYWORD" in token_types  # 'def' and 'return'
    
    def test_get_token_fingerprint(self):
        """Test fingerprint generation."""
        code = "x = 5 + 3"
        tokenizer = CodeTokenizer("python")
        fingerprint = tokenizer.get_token_fingerprint(code)
        
        assert len(fingerprint) > 0
        assert "|" in fingerprint  # Fingerprint uses | as separator


class TestASTAnalyzer:
    """Tests for the AST analyzer module."""
    
    def test_parse_valid_code(self):
        """Test parsing valid Python code."""
        code = '''
def factorial(n):
    if n <= 1:
        return 1
    return n * factorial(n - 1)
'''
        analyzer = ASTAnalyzer("python")
        tree = analyzer.parse(code)
        
        assert tree is not None
    
    def test_parse_invalid_code(self):
        """Test parsing invalid Python code."""
        code = "def incomplete("
        analyzer = ASTAnalyzer("python")
        tree = analyzer.parse(code)
        
        assert tree is None
    
    def test_get_ast_features(self):
        """Test AST feature extraction."""
        code = '''
def hello():
    for i in range(5):
        if i > 2:
            print(i)
'''
        analyzer = ASTAnalyzer("python")
        features = analyzer.get_ast_features(code)
        
        assert features['function_count'] == 1
        assert features['loop_count'] == 1
        assert features['condition_count'] == 1
    
    def test_compare_similar_structures(self):
        """Test comparing similar code structures."""
        code1 = '''
def foo(x):
    if x > 0:
        return x * 2
    return 0
'''
        code2 = '''
def bar(y):
    if y > 0:
        return y * 2
    return 0
'''
        analyzer = ASTAnalyzer("python")
        result = analyzer.compare_structures(code1, code2)
        
        assert result['overall_similarity'] > 0.8


class TestSimilarityCalculator:
    """Tests for similarity algorithms."""
    
    def test_cosine_similarity_identical(self):
        """Test cosine similarity with identical sequences."""
        calc = SimilarityCalculator()
        seq = ['a', 'b', 'c', 'd']
        
        result = calc.cosine_similarity(seq, seq)
        assert result == pytest.approx(1.0, rel=1e-2)
    
    def test_cosine_similarity_different(self):
        """Test cosine similarity with different sequences."""
        calc = SimilarityCalculator()
        seq1 = ['a', 'b', 'c']
        seq2 = ['x', 'y', 'z']
        
        result = calc.cosine_similarity(seq1, seq2)
        assert result == pytest.approx(0.0, abs=1e-2)
    
    def test_jaccard_similarity(self):
        """Test Jaccard similarity."""
        calc = SimilarityCalculator()
        seq1 = ['a', 'b', 'c', 'd']
        seq2 = ['c', 'd', 'e', 'f']
        
        result = calc.jaccard_similarity(seq1, seq2)
        # Intersection: {c, d}, Union: {a, b, c, d, e, f}
        expected = 2 / 6
        assert result == pytest.approx(expected, rel=1e-2)
    
    def test_lcs_similarity(self):
        """Test LCS similarity."""
        calc = SimilarityCalculator()
        seq1 = ['a', 'b', 'c', 'd', 'e']
        seq2 = ['a', 'x', 'c', 'y', 'e']
        
        result = calc.lcs_similarity(seq1, seq2)
        # LCS: {a, c, e} length 3
        # Formula: 2 * 3 / (5 + 5) = 0.6
        assert result == pytest.approx(0.6, rel=1e-2)
    
    def test_levenshtein_similarity(self):
        """Test Levenshtein similarity."""
        calc = SimilarityCalculator()
        seq1 = ['a', 'b', 'c']
        seq2 = ['a', 'b', 'c']
        
        result = calc.levenshtein_similarity(seq1, seq2)
        assert result == pytest.approx(1.0, rel=1e-2)


class TestPlagiarismDetector:
    """Tests for the main detector."""
    
    def test_detect_identical_code(self):
        """Test detection of identical code."""
        code = '''
def factorial(n):
    if n <= 1:
        return 1
    return n * factorial(n - 1)
'''
        detector = PlagiarismDetector("python")
        result = detector.detect(code, code)
        
        assert result.similarity_score > 0.95
        assert result.risk_level == RiskLevel.VERY_HIGH
    
    def test_detect_renamed_variables(self):
        """Test detection with renamed variables."""
        code1 = '''
def factorial(number):
    if number <= 1:
        return 1
    return number * factorial(number - 1)
'''
        code2 = '''
def compute_fact(n):
    if n <= 1:
        return 1
    return n * compute_fact(n - 1)
'''
        detector = PlagiarismDetector("python")
        result = detector.detect(code1, code2)
        
        # Should still detect high similarity
        assert result.similarity_score > 0.7
        assert result.risk_level in [RiskLevel.HIGH, RiskLevel.VERY_HIGH]
    
    def test_detect_different_code(self):
        """Test detection of completely different code."""
        code1 = '''
def factorial(n):
    if n <= 1:
        return 1
    return n * factorial(n - 1)
'''
        code2 = '''
class Person:
    def __init__(self, name):
        self.name = name
    
    def greet(self):
        print(f"Hello, {self.name}")
'''
        detector = PlagiarismDetector("python")
        result = detector.detect(code1, code2)
        
        # Should detect low similarity
        assert result.similarity_score < 0.5
        assert result.risk_level in [RiskLevel.LOW, RiskLevel.MEDIUM]
    
    def test_risk_levels(self):
        """Test risk level thresholds."""
        detector = PlagiarismDetector("python")
        
        assert detector._get_risk_level(0.1) == RiskLevel.LOW
        assert detector._get_risk_level(0.4) == RiskLevel.MEDIUM
        assert detector._get_risk_level(0.7) == RiskLevel.HIGH
        assert detector._get_risk_level(0.9) == RiskLevel.VERY_HIGH
    
    def test_batch_detection(self):
        """Test batch detection."""
        codes = [
            ("file1", "x = 1\ny = 2"),
            ("file2", "a = 1\nb = 2"),
            ("file3", "def foo(): pass")
        ]
        
        detector = PlagiarismDetector("python")
        results = detector.detect_batch(codes)
        
        # Should have 3 comparisons (3 choose 2)
        assert len(results) == 3


class TestConvenienceFunctions:
    """Test convenience functions."""
    
    def test_preprocess_code(self):
        """Test preprocess_code function."""
        code = "x = 5  # comment"
        result, metadata = preprocess_code(code)
        
        assert "# comment" not in result
    
    def test_tokenize_code(self):
        """Test tokenize_code function."""
        code = "x = 5"
        tokens = tokenize_code(code)
        
        assert len(tokens) > 0
    
    def test_calculate_similarity(self):
        """Test calculate_similarity function."""
        seq1 = ['a', 'b', 'c']
        seq2 = ['a', 'b', 'c']
        
        result = calculate_similarity(seq1, seq2, method='cosine')
        assert result == pytest.approx(1.0, rel=1e-2)
    
    def test_detect_plagiarism(self):
        """Test detect_plagiarism function."""
        code1 = "def foo(): return 1"
        code2 = "def bar(): return 1"
        
        result = detect_plagiarism(code1, code2)
        
        assert hasattr(result, 'similarity_score')
        assert hasattr(result, 'risk_level')


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
