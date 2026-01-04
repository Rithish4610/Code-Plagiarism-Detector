"""
Code Preprocessor Module
Handles: Comment removal, whitespace normalization, variable renaming
"""

import re
import ast
import keyword
from typing import Tuple, List, Dict


class CodePreprocessor:
    """Preprocesses source code for plagiarism detection."""
    
    def __init__(self, language: str = "python"):
        self.language = language.lower()
        self.variable_counter = 0
        self.function_counter = 0
        self.variable_map: Dict[str, str] = {}
        self.function_map: Dict[str, str] = {}
        
    def preprocess(self, code: str) -> Tuple[str, Dict]:
        """
        Main preprocessing pipeline.
        Returns: (preprocessed_code, metadata)
        """
        self.variable_counter = 0
        self.function_counter = 0
        self.variable_map = {}
        self.function_map = {}
        
        # Step 1: Remove comments
        code = self.remove_comments(code)
        
        # Step 2: Normalize whitespace
        code = self.normalize_whitespace(code)
        
        # Step 3: Normalize variables and functions
        code = self.normalize_identifiers(code)
        
        metadata = {
            "variable_map": self.variable_map,
            "function_map": self.function_map,
            "language": self.language
        }
        
        return code, metadata
    
    def remove_comments(self, code: str) -> str:
        """Remove all comments from the code."""
        if self.language == "python":
            return self._remove_python_comments(code)
        elif self.language in ["java", "c", "cpp", "javascript"]:
            return self._remove_c_style_comments(code)
        return code
    
    def _remove_python_comments(self, code: str) -> str:
        """Remove Python comments (# and triple quotes)."""
        # Remove triple-quoted strings (docstrings)
        code = re.sub(r'"""[\s\S]*?"""', '', code)
        code = re.sub(r"'''[\s\S]*?'''", '', code)
        
        # Remove single-line comments
        code = re.sub(r'#.*$', '', code, flags=re.MULTILINE)
        
        return code
    
    def _remove_c_style_comments(self, code: str) -> str:
        """Remove C-style comments (// and /* */)."""
        # Remove multi-line comments
        code = re.sub(r'/\*[\s\S]*?\*/', '', code)
        
        # Remove single-line comments
        code = re.sub(r'//.*$', '', code, flags=re.MULTILINE)
        
        return code
    
    def normalize_whitespace(self, code: str) -> str:
        """Normalize indentation and remove extra whitespace."""
        lines = code.split('\n')
        normalized_lines = []
        
        for line in lines:
            # Strip trailing whitespace
            line = line.rstrip()
            
            # Skip empty lines
            if line.strip():
                # Normalize leading whitespace to single spaces
                stripped = line.lstrip()
                indent_count = len(line) - len(stripped)
                # Convert tabs to 4 spaces, then normalize
                normalized_indent = ' ' * (indent_count // 4 + (1 if indent_count % 4 else 0))
                normalized_lines.append(normalized_indent + stripped)
        
        return '\n'.join(normalized_lines)
    
    def normalize_identifiers(self, code: str) -> str:
        """Rename variables and functions to generic names."""
        if self.language == "python":
            return self._normalize_python_identifiers(code)
        elif self.language == "java":
            return self._normalize_java_identifiers(code)
        return code
    
    def _normalize_python_identifiers(self, code: str) -> str:
        """Normalize Python variable and function names."""
        try:
            tree = ast.parse(code)
            
            # Collect all user-defined names
            user_vars = set()
            user_funcs = set()
            
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    if not node.name.startswith('_'):
                        user_funcs.add(node.name)
                    # Add function arguments
                    for arg in node.args.args:
                        user_vars.add(arg.arg)
                elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
                    if not node.id.startswith('_') and node.id not in keyword.kwlist:
                        user_vars.add(node.id)
            
            # Create mappings
            for var in sorted(user_vars):
                if var not in self.variable_map and var not in keyword.kwlist:
                    self.variable_map[var] = f"var{self.variable_counter}"
                    self.variable_counter += 1
            
            for func in sorted(user_funcs):
                if func not in self.function_map:
                    self.function_map[func] = f"func{self.function_counter}"
                    self.function_counter += 1
            
            # Replace identifiers in code
            for old_name, new_name in sorted(self.function_map.items(), key=lambda x: -len(x[0])):
                code = re.sub(rf'\b{re.escape(old_name)}\b', new_name, code)
            
            for old_name, new_name in sorted(self.variable_map.items(), key=lambda x: -len(x[0])):
                code = re.sub(rf'\b{re.escape(old_name)}\b', new_name, code)
                
        except SyntaxError:
            # If parsing fails, use regex-based approach
            code = self._regex_normalize(code)
        
        return code
    
    def _normalize_java_identifiers(self, code: str) -> str:
        """Normalize Java variable and function names using regex."""
        java_keywords = {
            'abstract', 'assert', 'boolean', 'break', 'byte', 'case', 'catch',
            'char', 'class', 'const', 'continue', 'default', 'do', 'double',
            'else', 'enum', 'extends', 'final', 'finally', 'float', 'for',
            'goto', 'if', 'implements', 'import', 'instanceof', 'int',
            'interface', 'long', 'native', 'new', 'package', 'private',
            'protected', 'public', 'return', 'short', 'static', 'strictfp',
            'super', 'switch', 'synchronized', 'this', 'throw', 'throws',
            'transient', 'try', 'void', 'volatile', 'while', 'true', 'false', 'null'
        }
        
        # Find method definitions
        method_pattern = r'(?:public|private|protected|static|\s)*\s+\w+\s+(\w+)\s*\('
        methods = re.findall(method_pattern, code)
        
        for method in methods:
            if method not in java_keywords and method not in self.function_map:
                self.function_map[method] = f"func{self.function_counter}"
                self.function_counter += 1
        
        # Find variable declarations
        var_pattern = r'(?:int|float|double|String|boolean|char|long|short|byte)\s+(\w+)'
        variables = re.findall(var_pattern, code)
        
        for var in variables:
            if var not in java_keywords and var not in self.variable_map:
                self.variable_map[var] = f"var{self.variable_counter}"
                self.variable_counter += 1
        
        # Replace identifiers
        for old_name, new_name in sorted(self.function_map.items(), key=lambda x: -len(x[0])):
            code = re.sub(rf'\b{re.escape(old_name)}\b', new_name, code)
        
        for old_name, new_name in sorted(self.variable_map.items(), key=lambda x: -len(x[0])):
            code = re.sub(rf'\b{re.escape(old_name)}\b', new_name, code)
        
        return code
    
    def _regex_normalize(self, code: str) -> str:
        """Fallback regex-based normalization."""
        # Simple pattern matching for variable assignments
        pattern = r'\b([a-z_][a-z0-9_]*)\s*='
        matches = re.findall(pattern, code, re.IGNORECASE)
        
        python_keywords = set(keyword.kwlist)
        
        for match in matches:
            if match.lower() not in python_keywords and match not in self.variable_map:
                self.variable_map[match] = f"var{self.variable_counter}"
                self.variable_counter += 1
        
        for old_name, new_name in sorted(self.variable_map.items(), key=lambda x: -len(x[0])):
            code = re.sub(rf'\b{re.escape(old_name)}\b', new_name, code)
        
        return code


def preprocess_code(code: str, language: str = "python") -> Tuple[str, Dict]:
    """
    Convenience function to preprocess code.
    
    Args:
        code: Source code string
        language: Programming language
        
    Returns:
        Tuple of (preprocessed_code, metadata)
    """
    preprocessor = CodePreprocessor(language)
    return preprocessor.preprocess(code)
