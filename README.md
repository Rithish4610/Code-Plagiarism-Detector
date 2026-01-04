# 🔍 Intelligent Code Plagiarism Checker

A software system that checks your code for plagiarism against a database of known code patterns, algorithms, and solutions. Upload a single file and get a plagiarism report!

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![Streamlit](https://img.shields.io/badge/Streamlit-1.28+-red.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)

## 📌 Features

- ✅ **Single File Check**: Upload one file to check for plagiarism
- ✅ **Database Matching**: Checks against 30+ built-in code patterns
- ✅ **Multi-Algorithm Detection**: Combines Cosine, Jaccard, LCS similarity
- ✅ **AST Analysis**: Compares logical structure, not just text
- ✅ **Expandable Database**: Add your own code samples
- ✅ **Detailed Reports**: Shows matched sources with similarity %
- ✅ **Visual Results**: Interactive web UI with plagiarism levels

## 🎯 How It Works

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│  Upload Code    │ --> │ Analyze Against │ --> │  Plagiarism     │
│  (Single File)  │     │    Database     │     │    Report       │
└─────────────────┘     └─────────────────┘     └─────────────────┘
                               │
                    ┌──────────┴──────────┐
                    │   Code Repository   │
                    │  - Sorting Algos    │
                    │  - Data Structures  │
                    │  - LeetCode         │
                    │  - Common Patterns  │
                    └─────────────────────┘
```

## 🛠️ Technology Stack

| Component | Technology |
|-----------|------------|
| Frontend | Streamlit |
| Backend | Python |
| Database | SQLite |
| Analysis | AST, NLP techniques |
| Algorithms | Cosine, Jaccard, LCS |

## 📁 Project Structure

```
Code plagiarism detector/
├── app.py                  # Streamlit web application
├── requirements.txt        # Python dependencies
├── README.md              # Project documentation
├── code_repository.db     # SQLite database (auto-created)
│
├── src/                   # Core modules
│   ├── __init__.py
│   ├── preprocessor.py    # Code preprocessing
│   ├── tokenizer.py       # Tokenization
│   ├── ast_analyzer.py    # AST analysis
│   ├── similarity.py      # Similarity algorithms
│   ├── detector.py        # Detection engine
│   ├── checker.py         # Main plagiarism checker
│   ├── repository.py      # Code database management
│   └── utils.py           # Utility functions
│
├── samples/               # Test samples
│   ├── python/
│   └── java/
│
└── tests/                 # Unit tests
    └── test_detector.py
```

## 🚀 Quick Start

### 1. Clone the Repository
```bash
git clone https://github.com/yourusername/code-plagiarism-checker.git
cd code-plagiarism-checker
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Run the Application
```bash
streamlit run app.py
```

### 4. Open in Browser
Navigate to `http://localhost:8501`

## 💻 Usage

### Web Interface
1. Open the Streamlit app
2. **Paste Code** or **Upload File**
3. Click "Check for Plagiarism"
4. View the **Plagiarism Report** with:
   - Plagiarism percentage
   - Original content percentage
   - Matched sources from database
   - Similarity scores

### Python API
```python
from src.checker import PlagiarismChecker

# Initialize checker
checker = PlagiarismChecker(language="python")

# Check code for plagiarism
code = """
def binary_search(arr, target):
    left, right = 0, len(arr) - 1
    while left <= right:
        mid = (left + right) // 2
        if arr[mid] == target:
            return mid
        elif arr[mid] < target:
            left = mid + 1
        else:
            right = mid - 1
    return -1
"""

report = checker.check_plagiarism(code)

print(f"Plagiarism: {report.overall_plagiarism_score:.1%}")
print(f"Original: {report.original_percentage:.1%}")
print(f"Level: {report.plagiarism_level.value}")
print(f"Matches: {len(report.matches)}")
```

## 📊 Plagiarism Levels

| Score | Level | Interpretation |
|-------|-------|----------------|
| 0-15% | ✅ Original | Your code is original |
| 15-35% | 🟢 Low | Minor similarities, acceptable |
| 35-60% | 🟡 Moderate | Review recommended |
| 60-85% | 🟠 High | Significant matches found |
| 85-100% | 🔴 Copied | Likely copied code |

## 📚 Built-in Code Database

The system comes with **30+ code samples** including:

| Category | Examples |
|----------|----------|
| **Sorting** | Bubble Sort, Quick Sort, Merge Sort |
| **Searching** | Binary Search, Linear Search |
| **Math** | Factorial, Fibonacci, Prime Check, GCD |
| **Strings** | Palindrome, Anagram, Reverse |
| **Data Structures** | Stack, Queue, Linked List, Tree |
| **Graphs** | BFS, DFS |
| **LeetCode** | Two Sum, Valid Parentheses, Max Subarray |

### Adding Custom Code to Database

```python
from src.repository import CodeRepository

repo = CodeRepository()
repo.add_code(
    name="My Algorithm",
    content="def my_algo(): ...",
    language="python",
    category="custom"
)
```

## 🧪 Testing

Run the test suite:
```bash
pytest tests/ -v
```

## 🌍 Real-World Applications

- **Universities**: Check student code submissions
- **Coding Platforms**: Detect copied solutions
- **Hiring Assessments**: Verify candidate originality
- **Academic Integrity**: Ensure original work

## 🔮 Future Enhancements

- [ ] Online code search (GitHub, StackOverflow)
- [ ] Deep learning for semantic similarity
- [ ] More programming languages
- [ ] Bulk file import to database
- [ ] API endpoints for integration

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🤝 Contributing

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 👨‍💻 Author

**Your Name**
- GitHub: [@yourusername](https://github.com/yourusername)

## ⭐ Support

If you found this project helpful, please give it a ⭐ on GitHub!

---

<p align="center">
  Made with ❤️ for Academic Integrity
</p>
