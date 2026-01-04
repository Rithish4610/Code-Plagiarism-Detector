"""
Code Tokenizer Module
Converts source code into tokens for comparison.
"""

import re
import ast
from typing import List, Tuple, Dict, Any
from dataclasses import dataclass
from enum import Enum


class TokenType(Enum):
    """Types of tokens in source code."""
    KEYWORD = "KEYWORD"
    IDENTIFIER = "IDENTIFIER"
    OPERATOR = "OPERATOR"
    LITERAL = "LITERAL"
    DELIMITER = "DELIMITER"
    STRING = "STRING"
    NUMBER = "NUMBER"
    NEWLINE = "NEWLINE"
    INDENT = "INDENT"
    DEDENT = "DEDENT"
    UNKNOWN = "UNKNOWN"


@dataclass
class Token:
    """Represents a single token."""
    type: TokenType
    value: str
    line: int = 0
    column: int = 0
    
    def __repr__(self):
        return f"Token({self.type.value}, '{self.value}')"
    
    def to_tuple(self) -> Tuple[str, str]:
        return (self.type.value, self.value)


class CodeTokenizer:
    """Tokenizes source code for plagiarism detection."""
    
    # Python keywords
    PYTHON_KEYWORDS = {
        'False', 'None', 'True', 'and', 'as', 'assert', 'async', 'await',
        'break', 'class', 'continue', 'def', 'del', 'elif', 'else', 'except',
        'finally', 'for', 'from', 'global', 'if', 'import', 'in', 'is',
        'lambda', 'nonlocal', 'not', 'or', 'pass', 'raise', 'return', 'try',
        'while', 'with', 'yield'
    }
    
    # Java keywords
    JAVA_KEYWORDS = {
        'abstract', 'assert', 'boolean', 'break', 'byte', 'case', 'catch',
        'char', 'class', 'const', 'continue', 'default', 'do', 'double',
        'else', 'enum', 'extends', 'final', 'finally', 'float', 'for',
        'goto', 'if', 'implements', 'import', 'instanceof', 'int',
        'interface', 'long', 'native', 'new', 'package', 'private',
        'protected', 'public', 'return', 'short', 'static', 'strictfp',
        'super', 'switch', 'synchronized', 'this', 'throw', 'throws',
        'transient', 'try', 'void', 'volatile', 'while'
    }
    
    # Operators
    OPERATORS = {
        '+', '-', '*', '/', '%', '**', '//', '=', '==', '!=', '<', '>',
        '<=', '>=', '+=', '-=', '*=', '/=', '%=', '**=', '//=', '&', '|',
        '^', '~', '<<', '>>', '&&', '||', '!', '++', '--', '?', ':'
    }
    
    # Delimiters
    DELIMITERS = {'(', ')', '[', ']', '{', '}', ',', '.', ';', '@', '->'}
    
    def __init__(self, language: str = "python"):
        self.language = language.lower()
        self.keywords = self.PYTHON_KEYWORDS if language == "python" else self.JAVA_KEYWORDS
    
    def tokenize(self, code: str) -> List[Token]:
        """
        Tokenize source code into a list of tokens.
        
        Args:
            code: Source code string
            
        Returns:
            List of Token objects
        """
        tokens = []
        lines = code.split('\n')
        
        for line_num, line in enumerate(lines, 1):
            line_tokens = self._tokenize_line(line, line_num)
            tokens.extend(line_tokens)
            
            # Add newline token
            if line.strip():
                tokens.append(Token(TokenType.NEWLINE, '\\n', line_num))
        
        return tokens
    
    def _tokenize_line(self, line: str, line_num: int) -> List[Token]:
        """Tokenize a single line of code."""
        tokens = []
        
        # Handle indentation
        stripped = line.lstrip()
        indent_level = len(line) - len(stripped)
        if indent_level > 0:
            tokens.append(Token(TokenType.INDENT, ' ' * indent_level, line_num, 0))
        
        # Tokenize the rest of the line
        i = 0
        while i < len(stripped):
            char = stripped[i]
            
            # Skip whitespace
            if char.isspace():
                i += 1
                continue
            
            # String literals
            if char in '"\'':
                token, length = self._extract_string(stripped[i:])
                tokens.append(Token(TokenType.STRING, token, line_num, i))
                i += length
                continue
            
            # Numbers
            if char.isdigit() or (char == '.' and i + 1 < len(stripped) and stripped[i + 1].isdigit()):
                token, length = self._extract_number(stripped[i:])
                tokens.append(Token(TokenType.NUMBER, token, line_num, i))
                i += length
                continue
            
            # Identifiers and keywords
            if char.isalpha() or char == '_':
                token, length = self._extract_identifier(stripped[i:])
                token_type = TokenType.KEYWORD if token in self.keywords else TokenType.IDENTIFIER
                tokens.append(Token(token_type, token, line_num, i))
                i += length
                continue
            
            # Multi-character operators
            if i + 1 < len(stripped):
                two_char = stripped[i:i + 2]
                if two_char in self.OPERATORS:
                    tokens.append(Token(TokenType.OPERATOR, two_char, line_num, i))
                    i += 2
                    continue
            
            # Single-character operators
            if char in self.OPERATORS:
                tokens.append(Token(TokenType.OPERATOR, char, line_num, i))
                i += 1
                continue
            
            # Delimiters
            if char in self.DELIMITERS:
                tokens.append(Token(TokenType.DELIMITER, char, line_num, i))
                i += 1
                continue
            
            # Unknown token
            tokens.append(Token(TokenType.UNKNOWN, char, line_num, i))
            i += 1
        
        return tokens
    
    def _extract_string(self, text: str) -> Tuple[str, int]:
        """Extract a string literal."""
        quote = text[0]
        i = 1
        escaped = False
        
        while i < len(text):
            if escaped:
                escaped = False
                i += 1
                continue
            
            if text[i] == '\\':
                escaped = True
                i += 1
                continue
            
            if text[i] == quote:
                return text[:i + 1], i + 1
            
            i += 1
        
        return text, len(text)
    
    def _extract_number(self, text: str) -> Tuple[str, int]:
        """Extract a numeric literal."""
        i = 0
        has_dot = False
        has_exp = False
        
        while i < len(text):
            char = text[i]
            
            if char.isdigit():
                i += 1
            elif char == '.' and not has_dot:
                has_dot = True
                i += 1
            elif char in 'eE' and not has_exp:
                has_exp = True
                i += 1
                if i < len(text) and text[i] in '+-':
                    i += 1
            elif char in 'xXoObB' and i == 1 and text[0] == '0':
                # Hex, octal, binary
                i += 1
            elif char.isalnum() and has_exp:
                # Part of scientific notation
                i += 1
            else:
                break
        
        return text[:i], i
    
    def _extract_identifier(self, text: str) -> Tuple[str, int]:
        """Extract an identifier."""
        i = 0
        while i < len(text) and (text[i].isalnum() or text[i] == '_'):
            i += 1
        return text[:i], i
    
    def get_token_sequence(self, code: str) -> List[str]:
        """
        Get a simplified token sequence (just token types).
        Useful for quick comparison.
        """
        tokens = self.tokenize(code)
        return [t.type.value for t in tokens if t.type not in (TokenType.NEWLINE, TokenType.INDENT)]
    
    def get_token_fingerprint(self, code: str) -> str:
        """
        Generate a fingerprint string from tokens.
        Used for fast similarity comparison.
        """
        tokens = self.tokenize(code)
        fingerprint_parts = []
        
        for token in tokens:
            if token.type == TokenType.KEYWORD:
                fingerprint_parts.append(f"K:{token.value}")
            elif token.type == TokenType.OPERATOR:
                fingerprint_parts.append(f"O:{token.value}")
            elif token.type == TokenType.DELIMITER:
                fingerprint_parts.append(f"D:{token.value}")
            elif token.type == TokenType.IDENTIFIER:
                fingerprint_parts.append("I")
            elif token.type == TokenType.STRING:
                fingerprint_parts.append("S")
            elif token.type == TokenType.NUMBER:
                fingerprint_parts.append("N")
        
        return '|'.join(fingerprint_parts)


def tokenize_code(code: str, language: str = "python") -> List[Token]:
    """
    Convenience function to tokenize code.
    
    Args:
        code: Source code string
        language: Programming language
        
    Returns:
        List of tokens
    """
    tokenizer = CodeTokenizer(language)
    return tokenizer.tokenize(code)


def get_token_fingerprint(code: str, language: str = "python") -> str:
    """
    Get a fingerprint for quick comparison.
    
    Args:
        code: Source code string
        language: Programming language
        
    Returns:
        Fingerprint string
    """
    tokenizer = CodeTokenizer(language)
    return tokenizer.get_token_fingerprint(code)
