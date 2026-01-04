"""
Code Repository Database Module
Stores and manages code samples for plagiarism checking.
"""

import os
import json
import hashlib
import sqlite3
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path


class CodeRepository:
    """Database for storing code samples to check plagiarism against."""
    
    def __init__(self, db_path: str = "code_repository.db"):
        self.db_path = db_path
        self._init_database()
    
    def _init_database(self):
        """Initialize the SQLite database."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Create tables
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS code_samples (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                language TEXT NOT NULL,
                content TEXT NOT NULL,
                content_hash TEXT UNIQUE NOT NULL,
                source TEXT,
                category TEXT,
                added_date TEXT NOT NULL,
                tokens TEXT,
                fingerprint TEXT
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                description TEXT
            )
        ''')
        
        # Create indexes for faster searching
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_language ON code_samples(language)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_category ON code_samples(category)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_hash ON code_samples(content_hash)')
        
        conn.commit()
        conn.close()
    
    def add_code(
        self,
        name: str,
        content: str,
        language: str = "python",
        source: str = None,
        category: str = None,
        tokens: str = None,
        fingerprint: str = None
    ) -> Tuple[bool, str]:
        """
        Add a code sample to the repository.
        
        Returns:
            Tuple of (success, message)
        """
        content_hash = hashlib.sha256(content.encode()).hexdigest()
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT INTO code_samples 
                (name, language, content, content_hash, source, category, added_date, tokens, fingerprint)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                name, language, content, content_hash, source, category,
                datetime.now().isoformat(), tokens, fingerprint
            ))
            conn.commit()
            return True, f"Code '{name}' added successfully"
        except sqlite3.IntegrityError:
            return False, "This exact code already exists in the database"
        finally:
            conn.close()
    
    def get_all_codes(self, language: str = None, category: str = None) -> List[Dict]:
        """Get all code samples, optionally filtered."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        query = "SELECT id, name, language, content, source, category, added_date, fingerprint FROM code_samples WHERE 1=1"
        params = []
        
        if language:
            query += " AND language = ?"
            params.append(language)
        
        if category:
            query += " AND category = ?"
            params.append(category)
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()
        
        return [
            {
                'id': row[0],
                'name': row[1],
                'language': row[2],
                'content': row[3],
                'source': row[4],
                'category': row[5],
                'added_date': row[6],
                'fingerprint': row[7]
            }
            for row in rows
        ]
    
    def get_code_by_id(self, code_id: int) -> Optional[Dict]:
        """Get a specific code sample by ID."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute(
            "SELECT id, name, language, content, source, category FROM code_samples WHERE id = ?",
            (code_id,)
        )
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return {
                'id': row[0],
                'name': row[1],
                'language': row[2],
                'content': row[3],
                'source': row[4],
                'category': row[5]
            }
        return None
    
    def delete_code(self, code_id: int) -> bool:
        """Delete a code sample."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("DELETE FROM code_samples WHERE id = ?", (code_id,))
        deleted = cursor.rowcount > 0
        
        conn.commit()
        conn.close()
        
        return deleted
    
    def get_stats(self) -> Dict[str, Any]:
        """Get repository statistics."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM code_samples")
        total = cursor.fetchone()[0]
        
        cursor.execute("SELECT language, COUNT(*) FROM code_samples GROUP BY language")
        by_language = dict(cursor.fetchall())
        
        cursor.execute("SELECT category, COUNT(*) FROM code_samples GROUP BY category")
        by_category = dict(cursor.fetchall())
        
        conn.close()
        
        return {
            'total_samples': total,
            'by_language': by_language,
            'by_category': by_category
        }
    
    def search_by_fingerprint(self, fingerprint: str, threshold: float = 0.5) -> List[Dict]:
        """Search for similar code by fingerprint."""
        all_codes = self.get_all_codes()
        matches = []
        
        for code in all_codes:
            if code['fingerprint']:
                similarity = self._compare_fingerprints(fingerprint, code['fingerprint'])
                if similarity >= threshold:
                    code['similarity'] = similarity
                    matches.append(code)
        
        return sorted(matches, key=lambda x: x['similarity'], reverse=True)
    
    def _compare_fingerprints(self, fp1: str, fp2: str) -> float:
        """Compare two fingerprints."""
        if not fp1 or not fp2:
            return 0.0
        
        parts1 = set(fp1.split('|'))
        parts2 = set(fp2.split('|'))
        
        if not parts1 or not parts2:
            return 0.0
        
        intersection = len(parts1 & parts2)
        union = len(parts1 | parts2)
        
        return intersection / union if union > 0 else 0.0
    
    def bulk_import(self, directory: str, language: str = None) -> Dict[str, int]:
        """
        Import all code files from a directory.
        
        Returns:
            Stats about imported files
        """
        from .utils import FileHandler
        
        stats = {'imported': 0, 'skipped': 0, 'errors': 0}
        
        path = Path(directory)
        if not path.exists():
            return stats
        
        extensions = {
            'python': ['.py'],
            'java': ['.java'],
            'javascript': ['.js'],
            'c': ['.c', '.h'],
            'cpp': ['.cpp', '.hpp']
        }
        
        if language:
            exts = extensions.get(language, [])
        else:
            exts = [ext for ext_list in extensions.values() for ext in ext_list]
        
        for ext in exts:
            for file_path in path.rglob(f'*{ext}'):
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                    
                    detected_lang = language or FileHandler.detect_language(file_path.suffix)
                    
                    success, _ = self.add_code(
                        name=file_path.name,
                        content=content,
                        language=detected_lang,
                        source=str(file_path),
                        category="imported"
                    )
                    
                    if success:
                        stats['imported'] += 1
                    else:
                        stats['skipped'] += 1
                        
                except Exception as e:
                    stats['errors'] += 1
        
        return stats


# Pre-built code samples for common algorithms
BUILTIN_CODE_SAMPLES = [
    {
        "name": "Bubble Sort",
        "language": "python",
        "category": "sorting",
        "content": '''def bubble_sort(arr):
    n = len(arr)
    for i in range(n):
        for j in range(0, n-i-1):
            if arr[j] > arr[j+1]:
                arr[j], arr[j+1] = arr[j+1], arr[j]
    return arr'''
    },
    {
        "name": "Selection Sort",
        "language": "python",
        "category": "sorting",
        "content": '''def selection_sort(arr):
    n = len(arr)
    for i in range(n):
        min_idx = i
        for j in range(i+1, n):
            if arr[j] < arr[min_idx]:
                min_idx = j
        arr[i], arr[min_idx] = arr[min_idx], arr[i]
    return arr'''
    },
    {
        "name": "Insertion Sort",
        "language": "python",
        "category": "sorting",
        "content": '''def insertion_sort(arr):
    for i in range(1, len(arr)):
        key = arr[i]
        j = i - 1
        while j >= 0 and arr[j] > key:
            arr[j + 1] = arr[j]
            j -= 1
        arr[j + 1] = key
    return arr'''
    },
    {
        "name": "Quick Sort",
        "language": "python",
        "category": "sorting",
        "content": '''def quick_sort(arr):
    if len(arr) <= 1:
        return arr
    pivot = arr[len(arr) // 2]
    left = [x for x in arr if x < pivot]
    middle = [x for x in arr if x == pivot]
    right = [x for x in arr if x > pivot]
    return quick_sort(left) + middle + quick_sort(right)'''
    },
    {
        "name": "Merge Sort",
        "language": "python",
        "category": "sorting",
        "content": '''def merge_sort(arr):
    if len(arr) <= 1:
        return arr
    mid = len(arr) // 2
    left = merge_sort(arr[:mid])
    right = merge_sort(arr[mid:])
    return merge(left, right)

def merge(left, right):
    result = []
    i = j = 0
    while i < len(left) and j < len(right):
        if left[i] < right[j]:
            result.append(left[i])
            i += 1
        else:
            result.append(right[j])
            j += 1
    result.extend(left[i:])
    result.extend(right[j:])
    return result'''
    },
    {
        "name": "Binary Search",
        "language": "python",
        "category": "searching",
        "content": '''def binary_search(arr, target):
    left, right = 0, len(arr) - 1
    while left <= right:
        mid = (left + right) // 2
        if arr[mid] == target:
            return mid
        elif arr[mid] < target:
            left = mid + 1
        else:
            right = mid - 1
    return -1'''
    },
    {
        "name": "Linear Search",
        "language": "python",
        "category": "searching",
        "content": '''def linear_search(arr, target):
    for i in range(len(arr)):
        if arr[i] == target:
            return i
    return -1'''
    },
    {
        "name": "Factorial Recursive",
        "language": "python",
        "category": "math",
        "content": '''def factorial(n):
    if n <= 1:
        return 1
    return n * factorial(n - 1)'''
    },
    {
        "name": "Factorial Iterative",
        "language": "python",
        "category": "math",
        "content": '''def factorial(n):
    result = 1
    for i in range(2, n + 1):
        result *= i
    return result'''
    },
    {
        "name": "Fibonacci Recursive",
        "language": "python",
        "category": "math",
        "content": '''def fibonacci(n):
    if n <= 1:
        return n
    return fibonacci(n-1) + fibonacci(n-2)'''
    },
    {
        "name": "Fibonacci Iterative",
        "language": "python",
        "category": "math",
        "content": '''def fibonacci(n):
    if n <= 1:
        return n
    a, b = 0, 1
    for _ in range(2, n + 1):
        a, b = b, a + b
    return b'''
    },
    {
        "name": "Fibonacci with Memoization",
        "language": "python",
        "category": "math",
        "content": '''def fibonacci(n, memo={}):
    if n in memo:
        return memo[n]
    if n <= 1:
        return n
    memo[n] = fibonacci(n-1, memo) + fibonacci(n-2, memo)
    return memo[n]'''
    },
    {
        "name": "Prime Check",
        "language": "python",
        "category": "math",
        "content": '''def is_prime(n):
    if n < 2:
        return False
    for i in range(2, int(n**0.5) + 1):
        if n % i == 0:
            return False
    return True'''
    },
    {
        "name": "Sieve of Eratosthenes",
        "language": "python",
        "category": "math",
        "content": '''def sieve_of_eratosthenes(n):
    primes = [True] * (n + 1)
    primes[0] = primes[1] = False
    for i in range(2, int(n**0.5) + 1):
        if primes[i]:
            for j in range(i*i, n + 1, i):
                primes[j] = False
    return [i for i in range(n + 1) if primes[i]]'''
    },
    {
        "name": "GCD Euclidean",
        "language": "python",
        "category": "math",
        "content": '''def gcd(a, b):
    while b:
        a, b = b, a % b
    return a'''
    },
    {
        "name": "LCM",
        "language": "python",
        "category": "math",
        "content": '''def lcm(a, b):
    return abs(a * b) // gcd(a, b)

def gcd(a, b):
    while b:
        a, b = b, a % b
    return a'''
    },
    {
        "name": "Reverse String",
        "language": "python",
        "category": "strings",
        "content": '''def reverse_string(s):
    return s[::-1]'''
    },
    {
        "name": "Palindrome Check",
        "language": "python",
        "category": "strings",
        "content": '''def is_palindrome(s):
    s = s.lower().replace(" ", "")
    return s == s[::-1]'''
    },
    {
        "name": "Anagram Check",
        "language": "python",
        "category": "strings",
        "content": '''def is_anagram(s1, s2):
    return sorted(s1.lower()) == sorted(s2.lower())'''
    },
    {
        "name": "Count Vowels",
        "language": "python",
        "category": "strings",
        "content": '''def count_vowels(s):
    vowels = "aeiouAEIOU"
    count = 0
    for char in s:
        if char in vowels:
            count += 1
    return count'''
    },
    {
        "name": "Linked List Node",
        "language": "python",
        "category": "data_structures",
        "content": '''class Node:
    def __init__(self, data):
        self.data = data
        self.next = None

class LinkedList:
    def __init__(self):
        self.head = None
    
    def append(self, data):
        new_node = Node(data)
        if not self.head:
            self.head = new_node
            return
        current = self.head
        while current.next:
            current = current.next
        current.next = new_node'''
    },
    {
        "name": "Stack Implementation",
        "language": "python",
        "category": "data_structures",
        "content": '''class Stack:
    def __init__(self):
        self.items = []
    
    def push(self, item):
        self.items.append(item)
    
    def pop(self):
        if not self.is_empty():
            return self.items.pop()
    
    def peek(self):
        if not self.is_empty():
            return self.items[-1]
    
    def is_empty(self):
        return len(self.items) == 0'''
    },
    {
        "name": "Queue Implementation",
        "language": "python",
        "category": "data_structures",
        "content": '''class Queue:
    def __init__(self):
        self.items = []
    
    def enqueue(self, item):
        self.items.append(item)
    
    def dequeue(self):
        if not self.is_empty():
            return self.items.pop(0)
    
    def is_empty(self):
        return len(self.items) == 0'''
    },
    {
        "name": "Binary Tree",
        "language": "python",
        "category": "data_structures",
        "content": '''class TreeNode:
    def __init__(self, val):
        self.val = val
        self.left = None
        self.right = None

def inorder(root):
    if root:
        inorder(root.left)
        print(root.val)
        inorder(root.right)

def preorder(root):
    if root:
        print(root.val)
        preorder(root.left)
        preorder(root.right)

def postorder(root):
    if root:
        postorder(root.left)
        postorder(root.right)
        print(root.val)'''
    },
    {
        "name": "BFS Graph",
        "language": "python",
        "category": "graphs",
        "content": '''from collections import deque

def bfs(graph, start):
    visited = set()
    queue = deque([start])
    visited.add(start)
    
    while queue:
        vertex = queue.popleft()
        print(vertex)
        
        for neighbor in graph[vertex]:
            if neighbor not in visited:
                visited.add(neighbor)
                queue.append(neighbor)'''
    },
    {
        "name": "DFS Graph",
        "language": "python",
        "category": "graphs",
        "content": '''def dfs(graph, start, visited=None):
    if visited is None:
        visited = set()
    
    visited.add(start)
    print(start)
    
    for neighbor in graph[start]:
        if neighbor not in visited:
            dfs(graph, neighbor, visited)'''
    },
    {
        "name": "Two Sum",
        "language": "python",
        "category": "leetcode",
        "content": '''def two_sum(nums, target):
    seen = {}
    for i, num in enumerate(nums):
        complement = target - num
        if complement in seen:
            return [seen[complement], i]
        seen[num] = i
    return []'''
    },
    {
        "name": "Reverse Linked List",
        "language": "python",
        "category": "leetcode",
        "content": '''def reverse_list(head):
    prev = None
    current = head
    while current:
        next_node = current.next
        current.next = prev
        prev = current
        current = next_node
    return prev'''
    },
    {
        "name": "Maximum Subarray",
        "language": "python",
        "category": "leetcode",
        "content": '''def max_subarray(nums):
    max_sum = current_sum = nums[0]
    for num in nums[1:]:
        current_sum = max(num, current_sum + num)
        max_sum = max(max_sum, current_sum)
    return max_sum'''
    },
    {
        "name": "Valid Parentheses",
        "language": "python",
        "category": "leetcode",
        "content": '''def is_valid(s):
    stack = []
    mapping = {')': '(', '}': '{', ']': '['}
    
    for char in s:
        if char in mapping:
            top = stack.pop() if stack else '#'
            if mapping[char] != top:
                return False
        else:
            stack.append(char)
    
    return not stack'''
    },
    # Additional common AI-generated patterns
    {
        "name": "Find Duplicate",
        "language": "python",
        "category": "arrays",
        "content": '''def find_duplicate(nums):
    seen = set()
    for num in nums:
        if num in seen:
            return num
        seen.add(num)
    return -1'''
    },
    {
        "name": "Remove Duplicates",
        "language": "python",
        "category": "arrays",
        "content": '''def remove_duplicates(arr):
    return list(set(arr))'''
    },
    {
        "name": "Find Max Min",
        "language": "python",
        "category": "arrays",
        "content": '''def find_max_min(arr):
    if not arr:
        return None, None
    return max(arr), min(arr)'''
    },
    {
        "name": "Sum of Array",
        "language": "python",
        "category": "arrays",
        "content": '''def sum_array(arr):
    total = 0
    for num in arr:
        total += num
    return total'''
    },
    {
        "name": "Average of Array",
        "language": "python",
        "category": "arrays",
        "content": '''def average(arr):
    if not arr:
        return 0
    return sum(arr) / len(arr)'''
    },
    {
        "name": "Count Occurrences",
        "language": "python",
        "category": "arrays",
        "content": '''def count_occurrences(arr, target):
    count = 0
    for item in arr:
        if item == target:
            count += 1
    return count'''
    },
    {
        "name": "Merge Two Sorted Arrays",
        "language": "python",
        "category": "arrays",
        "content": '''def merge_arrays(arr1, arr2):
    result = []
    i = j = 0
    while i < len(arr1) and j < len(arr2):
        if arr1[i] < arr2[j]:
            result.append(arr1[i])
            i += 1
        else:
            result.append(arr2[j])
            j += 1
    result.extend(arr1[i:])
    result.extend(arr2[j:])
    return result'''
    },
    {
        "name": "Rotate Array",
        "language": "python",
        "category": "arrays",
        "content": '''def rotate_array(arr, k):
    n = len(arr)
    k = k % n
    return arr[-k:] + arr[:-k]'''
    },
    {
        "name": "Power Function",
        "language": "python",
        "category": "math",
        "content": '''def power(base, exp):
    if exp == 0:
        return 1
    if exp < 0:
        return 1 / power(base, -exp)
    result = 1
    for _ in range(exp):
        result *= base
    return result'''
    },
    {
        "name": "Square Root",
        "language": "python",
        "category": "math",
        "content": '''def sqrt(n):
    if n < 0:
        return None
    if n == 0:
        return 0
    x = n
    while True:
        root = 0.5 * (x + n / x)
        if abs(root - x) < 0.0001:
            return root
        x = root'''
    },
    {
        "name": "Armstrong Number",
        "language": "python",
        "category": "math",
        "content": '''def is_armstrong(n):
    digits = str(n)
    num_digits = len(digits)
    total = sum(int(d) ** num_digits for d in digits)
    return total == n'''
    },
    {
        "name": "Perfect Number",
        "language": "python",
        "category": "math",
        "content": '''def is_perfect(n):
    if n <= 0:
        return False
    divisors_sum = sum(i for i in range(1, n) if n % i == 0)
    return divisors_sum == n'''
    },
    {
        "name": "Count Words",
        "language": "python",
        "category": "strings",
        "content": '''def count_words(s):
    words = s.split()
    return len(words)'''
    },
    {
        "name": "Capitalize Words",
        "language": "python",
        "category": "strings",
        "content": '''def capitalize_words(s):
    return ' '.join(word.capitalize() for word in s.split())'''
    },
    {
        "name": "Remove Spaces",
        "language": "python",
        "category": "strings",
        "content": '''def remove_spaces(s):
    return s.replace(" ", "")'''
    },
    {
        "name": "Character Frequency",
        "language": "python",
        "category": "strings",
        "content": '''def char_frequency(s):
    freq = {}
    for char in s:
        freq[char] = freq.get(char, 0) + 1
    return freq'''
    },
    {
        "name": "Longest Word",
        "language": "python",
        "category": "strings",
        "content": '''def longest_word(s):
    words = s.split()
    if not words:
        return ""
    return max(words, key=len)'''
    },
    {
        "name": "Binary Search Recursive",
        "language": "python",
        "category": "searching",
        "content": '''def binary_search_recursive(arr, target, left, right):
    if left > right:
        return -1
    mid = (left + right) // 2
    if arr[mid] == target:
        return mid
    elif arr[mid] < target:
        return binary_search_recursive(arr, target, mid + 1, right)
    else:
        return binary_search_recursive(arr, target, left, mid - 1)'''
    },
    {
        "name": "Heap Sort",
        "language": "python",
        "category": "sorting",
        "content": '''def heapify(arr, n, i):
    largest = i
    left = 2 * i + 1
    right = 2 * i + 2
    if left < n and arr[left] > arr[largest]:
        largest = left
    if right < n and arr[right] > arr[largest]:
        largest = right
    if largest != i:
        arr[i], arr[largest] = arr[largest], arr[i]
        heapify(arr, n, largest)

def heap_sort(arr):
    n = len(arr)
    for i in range(n // 2 - 1, -1, -1):
        heapify(arr, n, i)
    for i in range(n - 1, 0, -1):
        arr[i], arr[0] = arr[0], arr[i]
        heapify(arr, i, 0)
    return arr'''
    },
    {
        "name": "Counting Sort",
        "language": "python",
        "category": "sorting",
        "content": '''def counting_sort(arr):
    if not arr:
        return arr
    max_val = max(arr)
    min_val = min(arr)
    range_val = max_val - min_val + 1
    count = [0] * range_val
    output = [0] * len(arr)
    for num in arr:
        count[num - min_val] += 1
    for i in range(1, len(count)):
        count[i] += count[i - 1]
    for num in reversed(arr):
        output[count[num - min_val] - 1] = num
        count[num - min_val] -= 1
    return output'''
    },
    {
        "name": "Dijkstra Algorithm",
        "language": "python",
        "category": "graphs",
        "content": '''import heapq

def dijkstra(graph, start):
    distances = {node: float('infinity') for node in graph}
    distances[start] = 0
    pq = [(0, start)]
    
    while pq:
        current_dist, current = heapq.heappop(pq)
        if current_dist > distances[current]:
            continue
        for neighbor, weight in graph[current].items():
            distance = current_dist + weight
            if distance < distances[neighbor]:
                distances[neighbor] = distance
                heapq.heappush(pq, (distance, neighbor))
    return distances'''
    },
    {
        "name": "Detect Cycle in Graph",
        "language": "python",
        "category": "graphs",
        "content": '''def has_cycle(graph):
    visited = set()
    rec_stack = set()
    
    def dfs(node):
        visited.add(node)
        rec_stack.add(node)
        for neighbor in graph.get(node, []):
            if neighbor not in visited:
                if dfs(neighbor):
                    return True
            elif neighbor in rec_stack:
                return True
        rec_stack.remove(node)
        return False
    
    for node in graph:
        if node not in visited:
            if dfs(node):
                return True
    return False'''
    },
    {
        "name": "Flatten List",
        "language": "python",
        "category": "arrays",
        "content": '''def flatten(lst):
    result = []
    for item in lst:
        if isinstance(item, list):
            result.extend(flatten(item))
        else:
            result.append(item)
    return result'''
    },
    {
        "name": "Matrix Transpose",
        "language": "python",
        "category": "matrices",
        "content": '''def transpose(matrix):
    if not matrix:
        return []
    rows, cols = len(matrix), len(matrix[0])
    return [[matrix[i][j] for i in range(rows)] for j in range(cols)]'''
    },
    {
        "name": "Matrix Multiplication",
        "language": "python",
        "category": "matrices",
        "content": '''def matrix_multiply(A, B):
    if not A or not B or len(A[0]) != len(B):
        return None
    result = [[0] * len(B[0]) for _ in range(len(A))]
    for i in range(len(A)):
        for j in range(len(B[0])):
            for k in range(len(B)):
                result[i][j] += A[i][k] * B[k][j]
    return result'''
    },
    {
        "name": "Spiral Matrix",
        "language": "python",
        "category": "matrices",
        "content": '''def spiral_order(matrix):
    if not matrix:
        return []
    result = []
    top, bottom = 0, len(matrix) - 1
    left, right = 0, len(matrix[0]) - 1
    while top <= bottom and left <= right:
        for i in range(left, right + 1):
            result.append(matrix[top][i])
        top += 1
        for i in range(top, bottom + 1):
            result.append(matrix[i][right])
        right -= 1
        if top <= bottom:
            for i in range(right, left - 1, -1):
                result.append(matrix[bottom][i])
            bottom -= 1
        if left <= right:
            for i in range(bottom, top - 1, -1):
                result.append(matrix[i][left])
            left += 1
    return result'''
    },
    {
        "name": "File Read Write",
        "language": "python",
        "category": "file_io",
        "content": '''def read_file(filename):
    with open(filename, 'r') as f:
        return f.read()

def write_file(filename, content):
    with open(filename, 'w') as f:
        f.write(content)'''
    },
    {
        "name": "JSON Read Write",
        "language": "python",
        "category": "file_io",
        "content": '''import json

def read_json(filename):
    with open(filename, 'r') as f:
        return json.load(f)

def write_json(filename, data):
    with open(filename, 'w') as f:
        json.dump(data, f, indent=4)'''
    },
    {
        "name": "Calculator Class",
        "language": "python",
        "category": "classes",
        "content": '''class Calculator:
    def add(self, a, b):
        return a + b
    
    def subtract(self, a, b):
        return a - b
    
    def multiply(self, a, b):
        return a * b
    
    def divide(self, a, b):
        if b == 0:
            raise ValueError("Cannot divide by zero")
        return a / b'''
    },
    {
        "name": "Bank Account",
        "language": "python",
        "category": "classes",
        "content": '''class BankAccount:
    def __init__(self, owner, balance=0):
        self.owner = owner
        self.balance = balance
    
    def deposit(self, amount):
        if amount > 0:
            self.balance += amount
            return True
        return False
    
    def withdraw(self, amount):
        if 0 < amount <= self.balance:
            self.balance -= amount
            return True
        return False
    
    def get_balance(self):
        return self.balance'''
    },
    {
        "name": "Student Class",
        "language": "python",
        "category": "classes",
        "content": '''class Student:
    def __init__(self, name, age, grades=None):
        self.name = name
        self.age = age
        self.grades = grades or []
    
    def add_grade(self, grade):
        self.grades.append(grade)
    
    def get_average(self):
        if not self.grades:
            return 0
        return sum(self.grades) / len(self.grades)
    
    def __str__(self):
        return f"Student({self.name}, {self.age})"'''
    },
    {
        "name": "Decorator Example",
        "language": "python",
        "category": "decorators",
        "content": '''def timer_decorator(func):
    import time
    def wrapper(*args, **kwargs):
        start = time.time()
        result = func(*args, **kwargs)
        end = time.time()
        print(f"{func.__name__} took {end - start:.4f} seconds")
        return result
    return wrapper'''
    },
    {
        "name": "Memoization Decorator",
        "language": "python",
        "category": "decorators",
        "content": '''def memoize(func):
    cache = {}
    def wrapper(*args):
        if args not in cache:
            cache[args] = func(*args)
        return cache[args]
    return wrapper'''
    },
    {
        "name": "Singleton Pattern",
        "language": "python",
        "category": "design_patterns",
        "content": '''class Singleton:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance'''
    },
    {
        "name": "Factory Pattern",
        "language": "python",
        "category": "design_patterns",
        "content": '''class Animal:
    def speak(self):
        pass

class Dog(Animal):
    def speak(self):
        return "Woof!"

class Cat(Animal):
    def speak(self):
        return "Meow!"

class AnimalFactory:
    @staticmethod
    def create_animal(animal_type):
        if animal_type == "dog":
            return Dog()
        elif animal_type == "cat":
            return Cat()
        raise ValueError(f"Unknown animal: {animal_type}")'''
    },
    {
        "name": "List Comprehension Examples",
        "language": "python",
        "category": "comprehensions",
        "content": '''# Squares
squares = [x**2 for x in range(10)]

# Even numbers
evens = [x for x in range(20) if x % 2 == 0]

# Flatten 2D list
matrix = [[1,2,3], [4,5,6], [7,8,9]]
flat = [num for row in matrix for num in row]

# Dict comprehension
word_lengths = {word: len(word) for word in ["apple", "banana", "cherry"]}'''
    },
    {
        "name": "Lambda Functions",
        "language": "python",
        "category": "functional",
        "content": '''# Basic lambda
square = lambda x: x ** 2

# Sort with lambda
points = [(1, 2), (3, 1), (5, 4)]
sorted_points = sorted(points, key=lambda p: p[1])

# Filter with lambda
numbers = [1, 2, 3, 4, 5, 6]
evens = list(filter(lambda x: x % 2 == 0, numbers))

# Map with lambda
doubled = list(map(lambda x: x * 2, numbers))'''
    },
    {
        "name": "Exception Handling",
        "language": "python",
        "category": "exceptions",
        "content": '''def safe_divide(a, b):
    try:
        result = a / b
    except ZeroDivisionError:
        return "Error: Division by zero"
    except TypeError:
        return "Error: Invalid types"
    else:
        return result
    finally:
        print("Operation completed")'''
    },
    {
        "name": "Generator Function",
        "language": "python",
        "category": "generators",
        "content": '''def fibonacci_generator(n):
    a, b = 0, 1
    count = 0
    while count < n:
        yield a
        a, b = b, a + b
        count += 1'''
    },
    {
        "name": "Context Manager",
        "language": "python",
        "category": "context_managers",
        "content": '''class FileManager:
    def __init__(self, filename, mode):
        self.filename = filename
        self.mode = mode
        self.file = None
    
    def __enter__(self):
        self.file = open(self.filename, self.mode)
        return self.file
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.file:
            self.file.close()'''
    },
]


def initialize_repository(db_path: str = "code_repository.db") -> CodeRepository:
    """Initialize repository with built-in samples."""
    repo = CodeRepository(db_path)
    
    # Add built-in samples
    for sample in BUILTIN_CODE_SAMPLES:
        repo.add_code(
            name=sample["name"],
            content=sample["content"],
            language=sample["language"],
            category=sample["category"],
            source="builtin"
        )
    
    return repo
