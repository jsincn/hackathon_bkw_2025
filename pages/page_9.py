import requests
import streamlit as st
import json
from pathlib import Path
from io import BytesIO
try:
    from docx import Document
except ImportError:
    Document = None  # Will handle gracefully if not installed

from ui_functions import display_progressbar

try:
    from ui_functions import styling
except ImportError:
    def styling():
        st.markdown("<style>.report-entry{border:1px solid #444;padding:0.75rem;border-radius:6px;margin-bottom:0.75rem;background:#1e1e1e;} .report-code{font-weight:600;color:#ffcc66;} textarea{font-family:monospace;}</style>", unsafe_allow_html=True)

st.set_page_config(page_title="Report Builder", layout="wide")
styling()

my_bar = st.empty()


TEMPLATE_PATH = Path("templates/report_template.json")

def load_sections():
    """Load hierarchy with depth and stable unique id (path-like) preserving tree order."""
    data = json.loads(TEMPLATE_PATH.read_text(encoding="utf-8"))
    flat = []

    def walk(nodes, depth, path_prefix):
        order_counter = len(flat)  # natural incremental order
        for idx, n in enumerate(nodes):
            code = n.get("code")
            title = n.get("title")
            path_id = "/".join([p for p in (path_prefix + [code]) if p])
            flat.append({
                "id": path_id,           # stable unique identifier
                "order": order_counter,  # numeric order for sorting
                "code": code,
                "title": title,
                "depth": depth
            })
            order_counter += 1
            if n.get("children"):
                walk(n["children"], depth + 1, path_prefix + [code])
    walk(data.get("sections", []), 0, [])
    return flat

def rephrase_with_ollama(markdown_text: str, model: str = "llama3.2:1b") -> str:
    """Call local Ollama server to rephrase bullet points into cohesive paragraphs.
    Requires Ollama running locally: 'ollama serve'."""
    try:
        prompt = (f"Rephrase the following bullet points into a cohesive paragraph, maintaining the meaning and key points. Use proper grammar and flow. Do not add further headings or add new information:\n\n{markdown_text}")
        resp = requests.post(
            "http://localhost:11434/api/generate",
            json={"model": model, "prompt": prompt, "stream": False},
            timeout=60,
        )
        resp.raise_for_status()
        data = resp.json()
        return data.get("response", "")
    except Exception as e:
        return f"ERROR: {e}"  # surface error inline

# ----- Session State Initialization -----
if "all_sections" not in st.session_state:
    st.session_state.all_sections = load_sections()  # immutable ordering with depth
if "used_ids" not in st.session_state:
    st.session_state.used_ids = []  # stable path ids that have been finalized
if "report_entries" not in st.session_state:
    st.session_state.report_entries = []  # each entry: {code,title,points(markdown)}
if "stage" not in st.session_state:
    st.session_state.stage = "title"  # or "paragraph"
if "current_section" not in st.session_state:
    st.session_state.current_section = None
if "pending_sections" not in st.session_state:
    st.session_state.pending_sections = []  # queue of sections (ancestors + selected) awaiting editing
if "pending_index" not in st.session_state:
    st.session_state.pending_index = 0

def get_section_by_id(sec_id):
    for s in st.session_state.all_sections:
        if s["id"] == sec_id:
            return s
    return None

def compute_ancestors(section):
    """Return list of ancestor sections (excluding already used) in ascending depth order."""
    parts = section["id"].split("/")
    ancestors = []
    # build cumulative path
    path_parts = []
    for code in parts[:-1]:  # exclude the section itself
        path_parts.append(code)
        anc_id = "/".join(path_parts)
        anc_section = get_section_by_id(anc_id)
        if anc_section and anc_section["id"] not in st.session_state.used_ids:
            ancestors.append(anc_section)
    return ancestors

def begin_pending_chain(selected_section):
    ancestors = compute_ancestors(selected_section)
    chain = ancestors + [selected_section]
    # prepare editable copies
    editable_chain = []
    for s in chain:
        editable_chain.append({
            "id": s["id"],
            "order": s.get("order"),
            "code": s["code"],
            "title": s["title"],  # will allow editing
            "depth": s["depth"]
        })
    st.session_state.pending_sections = editable_chain
    st.session_state.pending_index = 0
    st.session_state.stage = "pending_edit"
    st.rerun()

def finalize_current_pending(points_text):
    idx = st.session_state.pending_index
    if idx >= len(st.session_state.pending_sections):
        return
    sec = st.session_state.pending_sections[idx]
    entry = {
        "id": sec["id"],
        "order": sec.get("order"),
        "code": sec["code"],
        "title": sec["title"],
        "depth": sec["depth"],
        "points": points_text.strip()
    }
    st.session_state.report_entries.append(entry)
    if sec["id"] not in st.session_state.used_ids:
        st.session_state.used_ids.append(sec["id"])
    st.session_state.pending_index += 1
    if st.session_state.pending_index >= len(st.session_state.pending_sections):
        # done
        st.session_state.stage = "title"
        st.session_state.pending_sections = []
        st.session_state.pending_index = 0
    st.rerun()

st.title("Report Builder")
st.caption("Add sections one by one. Use the previously generated data.")

col_left, col_right = st.columns([6,4])

def reset_to_title_stage():
    st.session_state.stage = "title"
    st.session_state.current_section = None
    st.rerun()

def submit_title(section_dict):
    st.session_state.current_section = section_dict
    st.session_state.stage = "paragraph"
    st.rerun()

def submit_paragraph(points_text):
    if not st.session_state.current_section:
        return
    entry = {
        "id": st.session_state.current_section["id"],
        "order": st.session_state.current_section.get("order"),
        "code": st.session_state.current_section["code"],
        "title": st.session_state.current_section["title"],
        "depth": st.session_state.current_section["depth"],
        "points": points_text.strip()
    }
    # append to maintain natural accumulation
    st.session_state.report_entries.append(entry)
    # mark id used
    sid = st.session_state.current_section["id"]
    if sid not in st.session_state.used_ids:
        st.session_state.used_ids.append(sid)
    reset_to_title_stage()

with col_left:
    st.subheader("Add Section")
    if st.session_state.stage == "title":
        # derive remaining from all_sections minus used_ids
        remaining = [s for s in st.session_state.all_sections if s["id"] not in st.session_state.used_ids]
        if not remaining:
            st.success("All template sections added.")
        else:
            # Provide selectbox to pick next section
            def indent_label(sec):
                return f"{'  ' * sec['depth']}{sec['code']} {sec['title']}"
            options = [indent_label(s) for s in remaining]
            selected = st.selectbox("Choose template section", options, index=0)
            selected_section = next(s for s in remaining if indent_label(s) == selected)
            # Prepopulate only the raw template title to avoid duplicate code in final heading
            custom_title = st.text_input("Title", value=selected_section['title'])
            if st.button("Next: Add Key Points"):
                # build editable selected with user custom title
                selected_section = {"id": selected_section["id"], "order": selected_section.get("order"), "code": selected_section["code"], "title": custom_title, "depth": selected_section["depth"]}
                begin_pending_chain(selected_section)
    elif st.session_state.stage == "paragraph":
        sec = st.session_state.current_section
        if sec is None:
            st.warning("No section selected. Returning to selection stage.")
            reset_to_title_stage()
        else:
            heading_level = min(sec['depth'] + 2, 6)
            hashes = "#" * heading_level
            clean_title = sec['title'].lstrip()
            st.markdown(f"{hashes} {sec['code']} {clean_title}")
            st.write("Enter key points (Markdown supported). For bullet points, start lines with '- ' or '* '.")
            points = st.text_area("Key Points", height=200, placeholder="- First point\n- Second point\n**Bold** items, links, etc.")
            c1, c2 = st.columns(2)
            with c1:
                if st.button("Add Section To Report"):
                    if points.strip():
                        submit_paragraph(points)
                    else:
                        st.warning("Please enter some content before adding.")
                if st.button("Rephrase with AI"):
                    if points.strip():
                        rephrased = rephrase_with_ollama(f"{hashes} {sec['code']} {clean_title}\n\n{points}")
                        if rephrased.startswith("ERROR:"):
                            st.error(rephrased)
                        else:
                            submit_paragraph(rephrased)
                            st.success("Rephrasing complete. Review and add to report.")
                            st.rerun()
                    else:
                        st.warning("Please enter some content to rephrase.")
            with c2:
                if st.button("Back"):
                    reset_to_title_stage()
    elif st.session_state.stage == "pending_edit":
        chain = st.session_state.pending_sections
        idx = st.session_state.pending_index
        if idx < len(chain):
            sec = chain[idx]
            heading_level = min(sec['depth'] + 2, 6)
            hashes = "#" * heading_level
            st.markdown(f"{hashes} {sec['code']} {sec['title']}")
            st.caption(f"Editing {'ancestor' if idx < len(chain)-1 else 'selected'} section {idx+1}/{len(chain)}")
            # Title edit
            new_title = st.text_input("Title", value=sec['title'], key=f"pending_title_{sec['id']}")
            sec['title'] = new_title
            points = st.text_area("Key Points (optional)", height=150, key=f"pending_points_{sec['id']}")
            c1, c2 = st.columns(2)
            with c1:
                if st.button("Save & Continue", key=f"save_continue_{sec['id']}"):
                    finalize_current_pending(points)
                if st.button("Rephrase with AI"):
                    if points.strip():
                        rephrased = rephrase_with_ollama(f"{hashes} {sec['code']} {new_title}\n\n{points}")
                        if rephrased.startswith("ERROR:"):
                            st.error(rephrased)
                        else:
                            # In pending_edit stage we must finalize current pending section, not submit_paragraph
                            finalize_current_pending(rephrased)
                            st.success("Rephrasing complete. Section saved.")
                    else:
                        st.warning("Please enter some content to rephrase.")
            with c2:
                if st.button("Skip (No Text)", key=f"skip_{sec['id']}"):
                    finalize_current_pending("")
        else:
            st.success("All pending sections processed.")

with col_right:
    st.subheader("Current Report Preview")
    if st.session_state.report_entries:
        # Always template order: numeric order ascending
        ordered = sorted(st.session_state.report_entries, key=lambda x: x.get('order', 0))
        for e in ordered:
            heading_level = min(e['depth'] + 2, 6)
            hashes = "#" * heading_level
            # If title already starts with code, strip it to avoid duplication
            raw_title = e['title']
            if raw_title.startswith(e['code']):
                # remove leading code and optional space/dot duplication
                raw_title = raw_title[len(e['code']):].lstrip(" .")
            st.markdown(f"{hashes} {e['code']} {raw_title}")
            if e['points']:
                st.markdown(e['points'])  # render markdown properly
    else:
        st.info("No sections yet. Add one on the left.")

st.divider()
def export_markdown():
    # Retained for internal use (DOCX conversion) but no longer exposed as button
    lines = []
    ordered = sorted(st.session_state.report_entries, key=lambda x: x.get('order', 0))
    for e in ordered:
        heading_level = min(e['depth'] + 2, 6)
        hashes = "#" * heading_level
        raw_title = e['title']
        if raw_title.startswith(e['code']):
            raw_title = raw_title[len(e['code']):].lstrip(" .")
        lines.append(f"{hashes} {e['code']} {raw_title}\n{e['points']}")
    return "\n\n".join(lines)

report_markdown = export_markdown()
def export_docx():
    if Document is None:
        return None
    doc = Document()
    ordered = sorted(st.session_state.report_entries, key=lambda x: x.get('order', 0))
    for e in ordered:
        # Heading
        heading_level = min(e['depth'] + 1, 4)  # docx supports heading levels 1-9, keep shallow
        raw_title = e['title']
        if raw_title.startswith(e['code']):
            raw_title = raw_title[len(e['code']):].lstrip(" .")
        heading_text = f"{e['code']} {raw_title}".strip()
        doc.add_heading(heading_text, level=heading_level)
        # Points: treat markdown lightly (remove leading bullet markers)
        if e['points']:
            # Simple markdown to text conversion for bullets
            lines = []
            for line in e['points'].splitlines():
                stripped = line.lstrip('-* ').strip()
                lines.append(stripped)
            paragraph_text = '\n'.join(lines).strip()
            if paragraph_text:
                doc.add_paragraph(paragraph_text)
    bio = BytesIO()
    doc.save(bio)
    bio.seek(0)
    return bio

docx_bytes = export_docx()
st.markdown("<div style='margin-top:1rem'></div>", unsafe_allow_html=True)
if docx_bytes is not None and st.session_state.report_entries:
    st.download_button(
        label="📄 Generate & Download DOCX Report",
        data=docx_bytes.getvalue(),
        file_name="report.docx",
        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        use_container_width=True,
        type="primary"
    )
else:
    st.button("📄 Generate & Download DOCX Report", disabled=True, use_container_width=True)
    if Document is None:
        st.info("python-docx not installed; install and rerun to enable DOCX export.")
    elif not st.session_state.report_entries:
        st.info("Add sections to enable DOCX export.")

# Progressbar
with my_bar:
    display_progressbar()