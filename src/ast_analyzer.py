"""
AST (Abstract Syntax Tree) Analyzer Module
Compares logical structure of code instead of plain text.
"""

import ast
import hashlib
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from collections import defaultdict


@dataclass
class ASTNode:
    """Represents a simplified AST node."""
    node_type: str
    children: List['ASTNode']
    value: Optional[str] = None
    depth: int = 0
    
    def __repr__(self):
        return f"ASTNode({self.node_type}, depth={self.depth})"


class ASTAnalyzer:
    """Analyzes and compares Abstract Syntax Trees."""
    
    def __init__(self, language: str = "python"):
        self.language = language.lower()
    
    def parse(self, code: str) -> Optional[ast.AST]:
        """
        Parse code into an AST.
        
        Args:
            code: Source code string
            
        Returns:
            AST root node or None if parsing fails
        """
        try:
            return ast.parse(code)
        except SyntaxError as e:
            print(f"Syntax error while parsing: {e}")
            return None
    
    def get_structure_hash(self, code: str) -> str:
        """
        Generate a hash of the code's structure.
        Useful for quick identical structure detection.
        """
        tree = self.parse(code)
        if tree is None:
            return ""
        
        structure = self._extract_structure(tree)
        return hashlib.md5(structure.encode()).hexdigest()
    
    def _extract_structure(self, node: ast.AST, depth: int = 0) -> str:
        """Extract structural representation of AST."""
        parts = [node.__class__.__name__]
        
        for child in ast.iter_child_nodes(node):
            parts.append(self._extract_structure(child, depth + 1))
        
        return f"({','.join(parts)})"
    
    def get_node_sequence(self, code: str) -> List[str]:
        """
        Get a sequence of node types for comparison.
        
        Args:
            code: Source code string
            
        Returns:
            List of node type names
        """
        tree = self.parse(code)
        if tree is None:
            return []
        
        sequence = []
        self._collect_nodes(tree, sequence)
        return sequence
    
    def _collect_nodes(self, node: ast.AST, sequence: List[str]):
        """Recursively collect node types."""
        sequence.append(node.__class__.__name__)
        
        for child in ast.iter_child_nodes(node):
            self._collect_nodes(child, sequence)
    
    def get_function_signatures(self, code: str) -> List[Dict[str, Any]]:
        """
        Extract function signatures from code.
        
        Args:
            code: Source code string
            
        Returns:
            List of function signature dictionaries
        """
        tree = self.parse(code)
        if tree is None:
            return []
        
        signatures = []
        
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                sig = {
                    'name': node.name,
                    'args_count': len(node.args.args),
                    'has_defaults': len(node.args.defaults) > 0,
                    'has_vararg': node.args.vararg is not None,
                    'has_kwarg': node.args.kwarg is not None,
                    'decorators_count': len(node.decorator_list),
                    'body_size': len(node.body)
                }
                signatures.append(sig)
        
        return signatures
    
    def get_control_flow_pattern(self, code: str) -> List[str]:
        """
        Extract control flow pattern (if, for, while, etc.).
        
        Args:
            code: Source code string
            
        Returns:
            List of control flow elements
        """
        tree = self.parse(code)
        if tree is None:
            return []
        
        control_flow = []
        self._extract_control_flow(tree, control_flow)
        return control_flow
    
    def _extract_control_flow(self, node: ast.AST, flow: List[str], depth: int = 0):
        """Recursively extract control flow elements."""
        control_nodes = {
            ast.If: 'IF',
            ast.For: 'FOR',
            ast.While: 'WHILE',
            ast.Try: 'TRY',
            ast.With: 'WITH',
            ast.FunctionDef: 'FUNC',
            ast.ClassDef: 'CLASS',
            ast.Return: 'RETURN',
            ast.Break: 'BREAK',
            ast.Continue: 'CONTINUE',
        }
        
        if type(node) in control_nodes:
            flow.append(f"{control_nodes[type(node)]}:{depth}")
        
        for child in ast.iter_child_nodes(node):
            self._extract_control_flow(child, flow, depth + 1)
    
    def get_ast_features(self, code: str) -> Dict[str, Any]:
        """
        Extract comprehensive AST features for comparison.
        
        Args:
            code: Source code string
            
        Returns:
            Dictionary of features
        """
        tree = self.parse(code)
        if tree is None:
            return {}
        
        features = {
            'node_counts': defaultdict(int),
            'max_depth': 0,
            'function_count': 0,
            'class_count': 0,
            'loop_count': 0,
            'condition_count': 0,
            'import_count': 0,
            'call_count': 0,
            'assignment_count': 0
        }
        
        self._analyze_features(tree, features, 0)
        
        # Convert defaultdict to regular dict
        features['node_counts'] = dict(features['node_counts'])
        
        return features
    
    def _analyze_features(self, node: ast.AST, features: Dict, depth: int):
        """Recursively analyze AST features."""
        node_type = node.__class__.__name__
        features['node_counts'][node_type] += 1
        features['max_depth'] = max(features['max_depth'], depth)
        
        if isinstance(node, ast.FunctionDef):
            features['function_count'] += 1
        elif isinstance(node, ast.ClassDef):
            features['class_count'] += 1
        elif isinstance(node, (ast.For, ast.While)):
            features['loop_count'] += 1
        elif isinstance(node, ast.If):
            features['condition_count'] += 1
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            features['import_count'] += 1
        elif isinstance(node, ast.Call):
            features['call_count'] += 1
        elif isinstance(node, ast.Assign):
            features['assignment_count'] += 1
        
        for child in ast.iter_child_nodes(node):
            self._analyze_features(child, features, depth + 1)
    
    def compare_structures(self, code1: str, code2: str) -> Dict[str, Any]:
        """
        Compare the AST structures of two code snippets.
        
        Args:
            code1: First source code
            code2: Second source code
            
        Returns:
            Comparison results dictionary
        """
        features1 = self.get_ast_features(code1)
        features2 = self.get_ast_features(code2)
        
        if not features1 or not features2:
            return {'error': 'Could not parse one or both code snippets'}
        
        # Calculate structural similarity
        similarity_scores = {}
        
        # Compare node counts
        all_nodes = set(features1['node_counts'].keys()) | set(features2['node_counts'].keys())
        node_similarity = 0
        for node_type in all_nodes:
            count1 = features1['node_counts'].get(node_type, 0)
            count2 = features2['node_counts'].get(node_type, 0)
            if max(count1, count2) > 0:
                node_similarity += min(count1, count2) / max(count1, count2)
        
        if all_nodes:
            similarity_scores['node_similarity'] = node_similarity / len(all_nodes)
        else:
            similarity_scores['node_similarity'] = 0
        
        # Compare control flow
        flow1 = self.get_control_flow_pattern(code1)
        flow2 = self.get_control_flow_pattern(code2)
        
        if flow1 and flow2:
            common_flow = len(set(flow1) & set(flow2))
            total_flow = len(set(flow1) | set(flow2))
            similarity_scores['control_flow_similarity'] = common_flow / total_flow if total_flow > 0 else 0
        else:
            similarity_scores['control_flow_similarity'] = 0
        
        # Compare function signatures
        sigs1 = self.get_function_signatures(code1)
        sigs2 = self.get_function_signatures(code2)
        
        if sigs1 and sigs2:
            # Compare by structure, not names
            struct1 = [(s['args_count'], s['body_size']) for s in sigs1]
            struct2 = [(s['args_count'], s['body_size']) for s in sigs2]
            
            common_struct = len(set(struct1) & set(struct2))
            total_struct = len(set(struct1) | set(struct2))
            similarity_scores['function_similarity'] = common_struct / total_struct if total_struct > 0 else 0
        else:
            similarity_scores['function_similarity'] = 0
        
        # Overall structural similarity
        weights = {
            'node_similarity': 0.4,
            'control_flow_similarity': 0.35,
            'function_similarity': 0.25
        }
        
        overall_similarity = sum(
            similarity_scores[key] * weights[key]
            for key in weights
        )
        
        return {
            'overall_similarity': overall_similarity,
            'detailed_scores': similarity_scores,
            'features1': features1,
            'features2': features2
        }


def analyze_ast(code: str, language: str = "python") -> Dict[str, Any]:
    """
    Convenience function to analyze code AST.
    
    Args:
        code: Source code string
        language: Programming language
        
    Returns:
        AST features dictionary
    """
    analyzer = ASTAnalyzer(language)
    return analyzer.get_ast_features(code)


def compare_ast_structures(code1: str, code2: str, language: str = "python") -> Dict[str, Any]:
    """
    Compare AST structures of two code snippets.
    
    Args:
        code1: First source code
        code2: Second source code
        language: Programming language
        
    Returns:
        Comparison results
    """
    analyzer = ASTAnalyzer(language)
    return analyzer.compare_structures(code1, code2)
