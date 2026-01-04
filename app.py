"""
Streamlit Web Application for Code Plagiarism Detection
Upload code and check for plagiarism against our database.
"""

import streamlit as st
import sys
import os

# Add src to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.checker import PlagiarismChecker, PlagiarismLevel
from src.repository import CodeRepository, initialize_repository, BUILTIN_CODE_SAMPLES

# Page configuration
st.set_page_config(
    page_title="Code Plagiarism Checker",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize database on first run
@st.cache_resource
def get_repository():
    """Initialize repository with built-in samples."""
    db_path = "code_repository.db"
    repo = initialize_repository(db_path)
    return repo, db_path

repo, db_path = get_repository()

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        color: #1e3a5f;
        text-align: center;
        margin-bottom: 0.5rem;
    }
    .sub-header {
        font-size: 1.1rem;
        color: #666;
        text-align: center;
        margin-bottom: 2rem;
    }
    .result-card {
        padding: 2rem;
        border-radius: 15px;
        text-align: center;
        margin: 1rem 0;
    }
    .original {
        background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
        color: white;
    }
    .low {
        background: linear-gradient(135deg, #56ab2f 0%, #a8e063 100%);
        color: white;
    }
    .moderate {
        background: linear-gradient(135deg, #F2994A 0%, #F2C94C 100%);
        color: white;
    }
    .high {
        background: linear-gradient(135deg, #eb3349 0%, #f45c43 100%);
        color: white;
    }
    .copied {
        background: linear-gradient(135deg, #8E0E00 0%, #1F1C18 100%);
        color: white;
    }
    .score-big {
        font-size: 4rem;
        font-weight: bold;
        margin: 0;
    }
    .score-label {
        font-size: 1.2rem;
        margin: 0;
    }
    .match-card {
        background: #f8f9fa;
        border-left: 4px solid #3498db;
        padding: 1rem;
        margin: 0.5rem 0;
        border-radius: 0 8px 8px 0;
    }
    .match-high {
        border-left-color: #e74c3c;
    }
    .match-moderate {
        border-left-color: #f39c12;
    }
    .match-low {
        border-left-color: #27ae60;
    }
    .stat-box {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 1.5rem;
        border-radius: 10px;
        color: white;
        text-align: center;
    }
    .info-box {
        background: #e8f4f8;
        border: 1px solid #bee5eb;
        border-radius: 8px;
        padding: 1rem;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)


def get_level_class(level: PlagiarismLevel) -> str:
    """Get CSS class based on plagiarism level."""
    mapping = {
        PlagiarismLevel.ORIGINAL: 'original',
        PlagiarismLevel.LOW: 'low',
        PlagiarismLevel.MODERATE: 'moderate',
        PlagiarismLevel.HIGH: 'high',
        PlagiarismLevel.COPIED: 'copied'
    }
    return mapping.get(level, 'moderate')


def get_match_class(similarity: float) -> str:
    """Get CSS class for match card."""
    if similarity >= 0.7:
        return 'match-high'
    elif similarity >= 0.5:
        return 'match-moderate'
    return 'match-low'


def display_plagiarism_result(report):
    """Display the plagiarism check results."""
    level_class = get_level_class(report.plagiarism_level)
    
    # Main result card
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown(f"""
        <div class="result-card {level_class}">
            <p class="score-big">{report.overall_plagiarism_score * 100:.0f}%</p>
            <p class="score-label">Plagiarism Detected</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown(f"""
        <div class="result-card {level_class}">
            <p class="score-big">{report.original_percentage * 100:.0f}%</p>
            <p class="score-label">Original Content</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        emoji = {
            PlagiarismLevel.ORIGINAL: "✅",
            PlagiarismLevel.LOW: "🟢",
            PlagiarismLevel.MODERATE: "🟡",
            PlagiarismLevel.HIGH: "🟠",
            PlagiarismLevel.COPIED: "🔴"
        }.get(report.plagiarism_level, "⚪")
        
        st.markdown(f"""
        <div class="result-card {level_class}">
            <p class="score-big">{emoji}</p>
            <p class="score-label">{report.plagiarism_level.value}</p>
        </div>
        """, unsafe_allow_html=True)
    
    # Summary
    st.markdown(f"""
    <div class="info-box">
        <strong>📋 Summary:</strong> {report.summary}
    </div>
    """, unsafe_allow_html=True)
    
    # Stats
    st.markdown("### 📊 Analysis Details")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Sources Checked", report.total_sources_checked)
    with col2:
        st.metric("Matches Found", len(report.matches))
    with col3:
        if report.highest_match:
            st.metric("Highest Match", f"{report.highest_match.similarity_score * 100:.1f}%")
        else:
            st.metric("Highest Match", "None")


def display_matches(matches):
    """Display matched sources."""
    if not matches:
        st.success("🎉 No significant matches found! Your code appears to be original.")
        return
    
    st.markdown("### 🔗 Matched Sources")
    
    for i, match in enumerate(matches, 1):
        match_class = get_match_class(match.similarity_score)
        
        with st.expander(
            f"**Match #{i}:** {match.source_name} — {match.similarity_score * 100:.1f}% similarity",
            expanded=(i <= 3)
        ):
            col1, col2 = st.columns([1, 3])
            
            with col1:
                st.metric("Similarity", f"{match.similarity_score * 100:.1f}%")
                st.write(f"**Category:** {match.category}")
                st.write(f"**Source:** {match.source_origin}")
            
            with col2:
                st.markdown("**Matched Code:**")
                st.code(match.matched_content, language='python')


def main():
    """Main application."""
    
    # Header
    st.markdown('<h1 class="main-header">🔍 Code Plagiarism Checker</h1>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">Upload your code to check for plagiarism against our database of known code patterns</p>', unsafe_allow_html=True)
    
    # Sidebar
    with st.sidebar:
        st.header("⚙️ Settings")
        
        language = st.selectbox(
            "Programming Language",
            ["python", "java", "javascript", "c", "cpp"],
            index=0
        )
        
        min_similarity = st.slider(
            "Minimum Similarity Threshold",
            min_value=0.1,
            max_value=0.9,
            value=0.3,
            step=0.1,
            help="Only show matches above this similarity level"
        )
        
        st.markdown("---")
        
        # Repository Stats
        st.header("📚 Database Stats")
        stats = repo.get_stats()
        
        st.markdown(f"""
        <div class="stat-box">
            <h2 style="margin:0;">{stats['total_samples']}</h2>
            <p style="margin:0;">Code Samples</p>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("**By Language:**")
        for lang, count in stats.get('by_language', {}).items():
            st.write(f"• {lang}: {count}")
        
        st.markdown("**By Category:**")
        for cat, count in stats.get('by_category', {}).items():
            if cat:
                st.write(f"• {cat}: {count}")
        
        st.markdown("---")
        
        st.header("ℹ️ How It Works")
        st.markdown("""
        1. **Upload** your code file or paste code
        2. **Analysis** checks against our database
        3. **Report** shows plagiarism percentage
        4. **Sources** displays matching code
        
        Our database includes:
        - Common algorithms
        - Data structures
        - LeetCode solutions
        - Standard patterns
        """)
    
    # Main content - Tabs
    tabs = st.tabs(["📝 Check Code", "📁 Upload File", "➕ Add to Database", "📚 View Database"])
    
    # Tab 1: Text Input
    with tabs[0]:
        st.markdown("### Paste your code to check for plagiarism")
        
        code = st.text_area(
            "Your Code",
            height=400,
            placeholder="Paste your code here to check for plagiarism...",
            label_visibility="collapsed"
        )
        
        col1, col2 = st.columns([3, 1])
        
        with col1:
            check_button = st.button(
                "🔍 Check for Plagiarism",
                type="primary",
                use_container_width=True
            )
        
        with col2:
            clear_button = st.button("🗑️ Clear", use_container_width=True)
        
        if check_button:
            if code.strip():
                with st.spinner("🔍 Analyzing your code against database..."):
                    checker = PlagiarismChecker(language, db_path)
                    report = checker.check_plagiarism(code, min_similarity=min_similarity)
                
                st.markdown("---")
                st.markdown("## 📈 Plagiarism Report")
                
                display_plagiarism_result(report)
                st.markdown("---")
                display_matches(report.matches)
                
                # Download report
                st.markdown("---")
                report_data = report.to_dict()
                st.download_button(
                    "📥 Download Report",
                    data=str(report_data),
                    file_name="plagiarism_report.json",
                    mime="application/json"
                )
            else:
                st.warning("⚠️ Please enter some code to check.")
    
    # Tab 2: File Upload
    with tabs[1]:
        st.markdown("### Upload a code file to check")
        
        uploaded_file = st.file_uploader(
            "Choose a file",
            type=['py', 'java', 'js', 'c', 'cpp', 'cs', 'go', 'rs', 'txt'],
            key="plagiarism_check_file"
        )
        
        if uploaded_file:
            code = uploaded_file.read().decode('utf-8')
            
            st.markdown("**Preview:**")
            st.code(code[:2000] + ("..." if len(code) > 2000 else ""), language=language)
            
            if st.button("🔍 Check This File", type="primary", use_container_width=True):
                with st.spinner("🔍 Analyzing your code against database..."):
                    checker = PlagiarismChecker(language, db_path)
                    report = checker.check_plagiarism(code, min_similarity=min_similarity)
                
                st.markdown("---")
                st.markdown("## 📈 Plagiarism Report")
                st.markdown(f"**File:** {uploaded_file.name}")
                
                display_plagiarism_result(report)
                st.markdown("---")
                display_matches(report.matches)
    
    # Tab 3: Add to Database
    with tabs[2]:
        st.markdown("### Add new code to the database")
        st.info("💡 Add code samples to expand the plagiarism detection database.")
        
        col1, col2 = st.columns(2)
        
        with col1:
            new_name = st.text_input("Code Name", placeholder="e.g., Binary Search Tree")
        
        with col2:
            new_category = st.selectbox(
                "Category",
                ["sorting", "searching", "math", "strings", "data_structures", 
                 "graphs", "leetcode", "dynamic_programming", "other"]
            )
        
        new_code = st.text_area(
            "Code",
            height=300,
            placeholder="Paste the code to add to database..."
        )
        
        if st.button("➕ Add to Database", type="primary"):
            if new_name and new_code:
                success, message = repo.add_code(
                    name=new_name,
                    content=new_code,
                    language=language,
                    category=new_category,
                    source="user_added"
                )
                
                if success:
                    st.success(f"✅ {message}")
                    st.cache_resource.clear()
                else:
                    st.error(f"❌ {message}")
            else:
                st.warning("⚠️ Please fill in all fields.")
    
    # Tab 4: View Database
    with tabs[3]:
        st.markdown("### Code Repository Database")
        
        # Filter options
        col1, col2 = st.columns(2)
        with col1:
            filter_lang = st.selectbox(
                "Filter by Language",
                ["All"] + list(set(c.get('language', '') for c in repo.get_all_codes())),
                key="filter_lang"
            )
        with col2:
            filter_cat = st.selectbox(
                "Filter by Category",
                ["All"] + list(set(c.get('category', '') for c in repo.get_all_codes() if c.get('category'))),
                key="filter_cat"
            )
        
        # Get filtered codes
        codes = repo.get_all_codes(
            language=filter_lang if filter_lang != "All" else None,
            category=filter_cat if filter_cat != "All" else None
        )
        
        st.markdown(f"**Showing {len(codes)} code samples**")
        
        for code_item in codes:
            with st.expander(f"📄 {code_item['name']} ({code_item['language']})"):
                col1, col2 = st.columns([3, 1])
                
                with col1:
                    st.code(code_item['content'], language=code_item['language'])
                
                with col2:
                    st.write(f"**Category:** {code_item.get('category', 'N/A')}")
                    st.write(f"**Source:** {code_item.get('source', 'N/A')}")
                    st.write(f"**Added:** {code_item.get('added_date', 'N/A')[:10] if code_item.get('added_date') else 'N/A'}")
                    
                    if st.button("🗑️ Delete", key=f"del_{code_item['id']}"):
                        if repo.delete_code(code_item['id']):
                            st.success("Deleted!")
                            st.rerun()
    
    # Footer
    st.markdown("---")
    st.markdown(
        """
        <div style="text-align: center; color: #666; padding: 1rem;">
            <p>🔍 <strong>Code Plagiarism Checker</strong> | Checks your code against a database of known patterns</p>
            <p>Database includes: Sorting algorithms, Data structures, LeetCode solutions, and more</p>
        </div>
        """,
        unsafe_allow_html=True
    )


if __name__ == "__main__":
    main()
