"""
Utility Functions Module
File handling, report generation, and helper functions.
"""

import os
import json
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path


class FileHandler:
    """Handles file operations for the plagiarism detector."""
    
    SUPPORTED_EXTENSIONS = {
        'python': ['.py', '.pyw'],
        'java': ['.java'],
        'javascript': ['.js', '.jsx', '.mjs'],
        'typescript': ['.ts', '.tsx'],
        'c': ['.c', '.h'],
        'cpp': ['.cpp', '.cc', '.cxx', '.hpp', '.hh'],
        'csharp': ['.cs'],
        'go': ['.go'],
        'rust': ['.rs'],
        'ruby': ['.rb'],
        'php': ['.php']
    }
    
    @classmethod
    def read_file(cls, filepath: str) -> Tuple[str, str]:
        """
        Read a source code file.
        
        Args:
            filepath: Path to the file
            
        Returns:
            Tuple of (content, detected_language)
        """
        path = Path(filepath)
        
        if not path.exists():
            raise FileNotFoundError(f"File not found: {filepath}")
        
        # Detect language from extension
        ext = path.suffix.lower()
        language = cls.detect_language(ext)
        
        # Read file with multiple encoding attempts
        encodings = ['utf-8', 'latin-1', 'cp1252', 'ascii']
        
        for encoding in encodings:
            try:
                with open(filepath, 'r', encoding=encoding) as f:
                    content = f.read()
                return content, language
            except UnicodeDecodeError:
                continue
        
        raise ValueError(f"Could not read file with any supported encoding: {filepath}")
    
    @classmethod
    def detect_language(cls, extension: str) -> str:
        """
        Detect programming language from file extension.
        
        Args:
            extension: File extension (with dot)
            
        Returns:
            Language name
        """
        ext = extension.lower()
        
        for language, extensions in cls.SUPPORTED_EXTENSIONS.items():
            if ext in extensions:
                return language
        
        return 'unknown'
    
    @classmethod
    def get_files_in_directory(
        cls,
        directory: str,
        language: str = None,
        recursive: bool = True
    ) -> List[str]:
        """
        Get all source code files in a directory.
        
        Args:
            directory: Directory path
            language: Filter by language (optional)
            recursive: Search recursively
            
        Returns:
            List of file paths
        """
        path = Path(directory)
        
        if not path.exists():
            raise FileNotFoundError(f"Directory not found: {directory}")
        
        # Get extensions to search for
        if language:
            extensions = cls.SUPPORTED_EXTENSIONS.get(language.lower(), [])
        else:
            extensions = []
            for exts in cls.SUPPORTED_EXTENSIONS.values():
                extensions.extend(exts)
        
        files = []
        
        if recursive:
            for ext in extensions:
                files.extend(path.rglob(f"*{ext}"))
        else:
            for ext in extensions:
                files.extend(path.glob(f"*{ext}"))
        
        return [str(f) for f in files]
    
    @classmethod
    def save_report(
        cls,
        report: Dict[str, Any],
        filepath: str,
        format: str = 'json'
    ) -> str:
        """
        Save a report to file.
        
        Args:
            report: Report data
            filepath: Output file path
            format: Output format ('json', 'txt', 'html')
            
        Returns:
            Path to saved file
        """
        path = Path(filepath)
        path.parent.mkdir(parents=True, exist_ok=True)
        
        if format == 'json':
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(report, f, indent=2, default=str)
        
        elif format == 'txt':
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(cls._format_report_text(report))
        
        elif format == 'html':
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(cls._format_report_html(report))
        
        else:
            raise ValueError(f"Unsupported format: {format}")
        
        return str(path.absolute())
    
    @classmethod
    def _format_report_text(cls, report: Dict[str, Any]) -> str:
        """Format report as plain text."""
        lines = [
            "=" * 60,
            "CODE PLAGIARISM DETECTION REPORT",
            "=" * 60,
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "",
        ]
        
        if 'similarity_score' in report:
            lines.extend([
                f"Overall Similarity: {report.get('similarity_percentage', 'N/A')}",
                f"Risk Level: {report.get('risk_level', 'N/A')}",
                "",
                "Detailed Scores:",
                "-" * 40
            ])
            
            for key, value in report.get('detailed_scores', {}).items():
                lines.append(f"  {key}: {value:.4f}")
        
        if 'comparisons' in report:
            lines.extend([
                "",
                "Pairwise Comparisons:",
                "-" * 40
            ])
            
            for comp in report['comparisons']:
                lines.append(
                    f"  {comp['file1']} vs {comp['file2']}: "
                    f"{comp['similarity_percentage']} ({comp['risk_level']})"
                )
        
        lines.append("")
        lines.append("=" * 60)
        
        return '\n'.join(lines)
    
    @classmethod
    def _format_report_html(cls, report: Dict[str, Any]) -> str:
        """Format report as HTML."""
        html = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Plagiarism Detection Report</title>
    <style>
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            max-width: 900px;
            margin: 0 auto;
            padding: 20px;
            background: #f5f5f5;
        }
        .container {
            background: white;
            border-radius: 10px;
            padding: 30px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        h1 {
            color: #2c3e50;
            border-bottom: 3px solid #3498db;
            padding-bottom: 10px;
        }
        .score-card {
            display: flex;
            gap: 20px;
            margin: 20px 0;
        }
        .score-item {
            flex: 1;
            padding: 20px;
            border-radius: 8px;
            text-align: center;
        }
        .score-value {
            font-size: 2.5em;
            font-weight: bold;
        }
        .low { background: #d4edda; color: #155724; }
        .medium { background: #fff3cd; color: #856404; }
        .high { background: #f8d7da; color: #721c24; }
        .very-high { background: #721c24; color: white; }
        table {
            width: 100%;
            border-collapse: collapse;
            margin: 20px 0;
        }
        th, td {
            padding: 12px;
            text-align: left;
            border-bottom: 1px solid #ddd;
        }
        th {
            background: #3498db;
            color: white;
        }
        tr:hover {
            background: #f5f5f5;
        }
        .timestamp {
            color: #666;
            font-size: 0.9em;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>🔍 Code Plagiarism Detection Report</h1>
        <p class="timestamp">Generated: """ + datetime.now().strftime('%Y-%m-%d %H:%M:%S') + """</p>
"""
        
        if 'similarity_score' in report:
            risk_class = report.get('risk_level', 'low').lower().replace(' ', '-')
            html += f"""
        <div class="score-card">
            <div class="score-item {risk_class}">
                <div class="score-value">{report.get('similarity_percentage', 'N/A')}</div>
                <div>Similarity Score</div>
            </div>
            <div class="score-item {risk_class}">
                <div class="score-value">{report.get('risk_level', 'N/A')}</div>
                <div>Risk Level</div>
            </div>
        </div>
        
        <h2>📊 Detailed Scores</h2>
        <table>
            <tr><th>Metric</th><th>Score</th></tr>
"""
            for key, value in report.get('detailed_scores', {}).items():
                html += f"            <tr><td>{key.replace('_', ' ').title()}</td><td>{value:.4f}</td></tr>\n"
            
            html += "        </table>\n"
        
        if 'comparisons' in report:
            html += """
        <h2>📁 Pairwise Comparisons</h2>
        <table>
            <tr><th>File 1</th><th>File 2</th><th>Similarity</th><th>Risk Level</th></tr>
"""
            for comp in report['comparisons']:
                html += f"""            <tr>
                <td>{comp['file1']}</td>
                <td>{comp['file2']}</td>
                <td>{comp['similarity_percentage']}</td>
                <td>{comp['risk_level']}</td>
            </tr>
"""
            html += "        </table>\n"
        
        html += """
    </div>
</body>
</html>
"""
        return html


class ReportGenerator:
    """Generates comprehensive plagiarism reports."""
    
    def __init__(self):
        self.file_handler = FileHandler()
    
    def generate_single_comparison_report(
        self,
        result,  # DetectionResult
        file1_name: str = "File 1",
        file2_name: str = "File 2"
    ) -> Dict[str, Any]:
        """
        Generate a report for a single comparison.
        
        Args:
            result: DetectionResult from detector
            file1_name: Name of first file
            file2_name: Name of second file
            
        Returns:
            Report dictionary
        """
        report = {
            'report_type': 'single_comparison',
            'timestamp': datetime.now().isoformat(),
            'file1': file1_name,
            'file2': file2_name,
            'similarity_score': result.similarity_score,
            'similarity_percentage': f"{result.similarity_score * 100:.1f}%",
            'risk_level': result.risk_level.value,
            'detailed_scores': result.detailed_scores,
            'metadata': result.metadata,
            'similar_blocks': [
                {
                    'file1_range': f"Lines {block.file1_start}-{block.file1_end}",
                    'file2_range': f"Lines {block.file2_start}-{block.file2_end}",
                    'similarity': f"{block.similarity * 100:.1f}%"
                }
                for block in result.similar_blocks
            ]
        }
        
        return report
    
    def generate_batch_report(
        self,
        comparisons: List[Dict[str, Any]],
        title: str = "Batch Plagiarism Analysis"
    ) -> Dict[str, Any]:
        """
        Generate a report for batch comparison.
        
        Args:
            comparisons: List of comparison results
            title: Report title
            
        Returns:
            Report dictionary
        """
        # Calculate statistics
        scores = [c['similarity_score'] for c in comparisons]
        
        report = {
            'report_type': 'batch_comparison',
            'title': title,
            'timestamp': datetime.now().isoformat(),
            'total_comparisons': len(comparisons),
            'statistics': {
                'max_similarity': max(scores) if scores else 0,
                'min_similarity': min(scores) if scores else 0,
                'avg_similarity': sum(scores) / len(scores) if scores else 0,
                'high_risk_count': sum(1 for c in comparisons if c['risk_level'] in ['High', 'Very High'])
            },
            'comparisons': comparisons
        }
        
        return report
    
    def generate_summary(self, report: Dict[str, Any]) -> str:
        """
        Generate a text summary of the report.
        
        Args:
            report: Report dictionary
            
        Returns:
            Summary string
        """
        lines = [
            "📊 PLAGIARISM DETECTION SUMMARY",
            "=" * 40
        ]
        
        if report.get('report_type') == 'single_comparison':
            lines.extend([
                f"Files Compared: {report['file1']} ↔ {report['file2']}",
                f"Similarity: {report['similarity_percentage']}",
                f"Risk Level: {report['risk_level']}",
                f"Similar Blocks Found: {len(report.get('similar_blocks', []))}"
            ])
        
        elif report.get('report_type') == 'batch_comparison':
            stats = report.get('statistics', {})
            lines.extend([
                f"Total Comparisons: {report['total_comparisons']}",
                f"Max Similarity: {stats.get('max_similarity', 0) * 100:.1f}%",
                f"Avg Similarity: {stats.get('avg_similarity', 0) * 100:.1f}%",
                f"High Risk Pairs: {stats.get('high_risk_count', 0)}"
            ])
        
        return '\n'.join(lines)


def read_code_file(filepath: str) -> Tuple[str, str]:
    """
    Convenience function to read a code file.
    
    Returns:
        Tuple of (content, language)
    """
    return FileHandler.read_file(filepath)


def save_report(report: Dict, filepath: str, format: str = 'json') -> str:
    """
    Convenience function to save a report.
    
    Returns:
        Path to saved file
    """
    return FileHandler.save_report(report, filepath, format)
