import streamlit as st
import json
from pathlib import Path
import base64
import random

# --- Instructions for Light Mode ---
# To force the app to always be in light mode, please do the following:
# 1. Create a folder named ".streamlit" in the same directory as this app.py file.
# 2. Inside the .streamlit folder, create a file named "config.toml".
# 3. Add the following lines to the config.toml file:
#
# [theme]
# base="light"
#
# Save the file and rerun the Streamlit app.

# --- Configuration ---
# Set page configuration for a wider layout. Must be the first Streamlit command.
st.set_page_config(layout="wide")

# BASE_DIR = Path("/Users/oikantik/indicdocvqa/md_samples")
BASE_DIR = Path("md_samples")
LANGUAGE = "hi"  # Focus on Hindi for now

# Define paths for the selected language
MARKDOWN_DIR = BASE_DIR / LANGUAGE / "markdown"
CLEANED_QA_DIR = BASE_DIR / LANGUAGE / "qa_cleaned"
PDF_DIR = BASE_DIR / LANGUAGE / "pdf"  # Path to the PDF files

# Define 5 highlighter colors to cycle through
HIGHLIGHT_COLORS = ["#FFADAD", "#FFD6A5", "#FDFFB6", "#CAFFBF", "#9BF6FF"]

# --- Helper Functions ---

@st.cache_data
def get_available_markdown_files() -> list:
    """Scans the markdown directory, shuffles it, and returns a list of available file names."""
    if not MARKDOWN_DIR.is_dir():
        return []
    files = sorted([f.name for f in MARKDOWN_DIR.glob("*.md")])
    random.shuffle(files) # Shuffle the list of files for random display order
    return files

@st.cache_data
def load_qa_data(json_path: Path) -> dict:
    """Loads the entire cleaned JSON file."""
    if not json_path.exists():
        return None
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)
        return data

@st.cache_data
def read_markdown_content(md_path: Path) -> str:
    """Reads the content of the markdown file."""
    try:
        with open(md_path, "r", encoding="utf-8") as f:
            return f.read()
    except Exception:
        return ""

def highlight_text(text: str, spans: list) -> str:
    """
    Applies HTML mark tags to a text based on a list of (start, end, color) tuples.
    Handles multiple, possibly overlapping spans by processing them carefully.
    """
    spans.sort(key=lambda x: x[0])
    
    highlighted_parts = []
    last_index = 0
    
    for start, end, color in spans:
        if start > last_index:
            highlighted_parts.append(text[last_index:start])
        
        safe_start = max(start, last_index)
        highlighted_parts.append(
            f'<mark style="background-color:{color}; padding: 2px 5px; border-radius: 4px; line-height: 1.8;">'
            f'{text[safe_start:end]}'
            f'</mark>'
        )
        last_index = max(last_index, end)
        
    if last_index < len(text):
        highlighted_parts.append(text[last_index:])
    
    return "".join(highlighted_parts)

def show_pdf(pdf_path: Path):
    """Embeds the PDF in the Streamlit app."""
    try:
        with open(pdf_path, "rb") as f:
            base64_pdf = base64.b64encode(f.read()).decode('utf-8')
        # Embed PDF in an iframe
        pdf_display = f'<iframe src="data:application/pdf;base64,{base64_pdf}" width="100%" height="800px" type="application/pdf"></iframe>'
        st.markdown(pdf_display, unsafe_allow_html=True)
    except Exception as e:
        st.error(f"Failed to load PDF: {e}")

# --- Streamlit App UI ---

st.title("📄 DocVQA Pair Verification App")
st.markdown(f"Displaying data for language: **{LANGUAGE.upper()}**")

# Initialize session state for navigation
if 'file_list' not in st.session_state:
    st.session_state.file_list = get_available_markdown_files()
    st.session_state.current_index = 0

markdown_files = st.session_state.file_list

if not markdown_files:
    st.warning("No markdown files found in the specified directory.")
    st.error(f"Error: Markdown directory not found at `{MARKDOWN_DIR}`")
else:
    # --- Navigation Buttons ---
    nav_cols = st.columns([1, 8, 1])
    if nav_cols[0].button("⬅️"):
        st.session_state.current_index = (st.session_state.current_index - 1) % len(markdown_files)
    if nav_cols[2].button("➡️"):
        st.session_state.current_index = (st.session_state.current_index + 1) % len(markdown_files)

    # Get the current file to display based on the session state index
    selected_file = markdown_files[st.session_state.current_index]
    nav_cols[1].info(f"Displaying file {st.session_state.current_index + 1} of {len(markdown_files)}: **{selected_file}**")


    md_path = MARKDOWN_DIR / selected_file
    json_path = CLEANED_QA_DIR / Path(selected_file).with_suffix('.json')
    pdf_path = PDF_DIR / Path(selected_file).with_suffix('.pdf')

    col1, col2 = st.columns(2)

    qa_data = load_qa_data(json_path)
    markdown_content = read_markdown_content(md_path)

    spans_to_highlight = []
    
    # --- Right Column: Question-Answer Pairs ---
    with col2:
        # st.header("QA Pairs")
        if qa_data is None:
            st.warning(f"No cleaned QA file found for `{selected_file}`.")
            st.info(f"Expected to find file at: `{json_path}`")
        else:
            sub_domain = list(qa_data.keys())[0]
            all_pairs = qa_data[sub_domain]

            extractive_pairs, reasoning_pairs = [], []
            for pair in all_pairs:
                pair['sub_domain'] = sub_domain
                if pair.get('type') == 'extractive':
                    extractive_pairs.append(pair)
                else:
                    reasoning_pairs.append(pair)

            global_q_index = 0
            if extractive_pairs:
                st.header("📝 Extractive Questions")
                for pair in extractive_pairs:
                    color = HIGHLIGHT_COLORS[global_q_index % len(HIGHLIGHT_COLORS)]
                    st.subheader(f"Question {global_q_index + 1} (Sub-domain: {pair['sub_domain']})")
                    st.markdown(f"**{pair.get('question', 'N/A')}**")
                    
                    answer_text = pair.get('answer', {}).get('verbatim_text', 'N/A')
                    start = pair.get('answer', {}).get('answer_start')
                    end = pair.get('answer', {}).get('answer_end')
                    if start is not None and end is not None:
                        spans_to_highlight.append((start, end, color))

                    st.markdown(f'<div style="background-color:{color}; padding: 10px; border-radius: 5px;"><strong>Answer:</strong> {answer_text}</div>', unsafe_allow_html=True)
                    st.markdown("---")
                    global_q_index += 1

            if reasoning_pairs:
                st.header("🧠 Reasoning Questions")
                for pair in reasoning_pairs:
                    color = HIGHLIGHT_COLORS[global_q_index % len(HIGHLIGHT_COLORS)]
                    st.subheader(f"Question {global_q_index + 1} (Sub-domain: {pair['sub_domain']})")
                    st.markdown(f"**{pair.get('question', 'N/A')}**")
                    
                    answer_text = "N/A"
                    if 'answer' in pair:
                        answer_text = pair.get('answer', 'N/A')
                    elif 'answer_list' in pair:
                        answer_text = ', '.join(pair.get('answer_list', []))
                    
                    for evidence in pair.get('evidence', []):
                         start, end = evidence.get('char_span', (None, None))
                         if start is not None and end is not None:
                             spans_to_highlight.append((start, end, color))
                    
                    st.markdown(f'<div style="background-color:{color}; padding: 10px; border-radius: 5px;"><strong>Answer:</strong> {answer_text}</div>', unsafe_allow_html=True)
                    st.markdown("---")
                    global_q_index += 1

    # --- Left Column: Markdown Content ---
    with col1:
        st.header("📜 Markdown Content")
        if markdown_content:
            if spans_to_highlight:
                highlighted_md = highlight_text(markdown_content, spans_to_highlight)
                st.markdown(highlighted_md, unsafe_allow_html=True, help="Original source text with answers/evidence highlighted.")
            else:
                st.markdown(markdown_content, help="Original source text.")
        else:
            st.error(f"Could not read markdown file: {md_path}")

    st.divider()

    # --- Bottom Section: PDF Viewer ---
    st.header("📄 PDF Viewer")
    if pdf_path.exists():
        show_pdf(pdf_path)
    else:
        st.warning(f"PDF not found at: `{pdf_path}`")

