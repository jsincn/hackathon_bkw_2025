import requests
import os
import streamlit as st
import json
from pathlib import Path
from io import BytesIO
try:
    from docx import Document
except ImportError:
    Document = None  # Will handle gracefully if not installed

from ui_functions import display_progressbar, generateBackButton

try:
    from ui_functions import styling
except ImportError:
    def styling():
        st.markdown("<style>.report-entry{border:1px solid #444;padding:0.75rem;border-radius:6px;margin-bottom:0.75rem;background:#1e1e1e;} .report-code{font-weight:600;color:#ffcc66;} textarea{font-family:monospace;}</style>", unsafe_allow_html=True)

st.set_page_config(page_title="Berichtsgenerator", layout="wide")
styling()
st.session_state['current_step'] = 9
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

def rephrase_with_ollama(markdown_text: str, rephrase_with_data: str = "") -> str:
    """Rephrase using OpenAI ChatGPT API (if key available) else return error guidance.

    Keeps existing signature for UI compatibility. Expects OPENAI_KEY in environment.
    """
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return "ERROR: Missing OPENAI_API_KEY environment variable. Set it to use ChatGPT rephrasing."

    # Lazy import (so app still loads without dependency in other flows)
    try:
        from openai import OpenAI
    except Exception as e:  # pragma: no cover
        return f"ERROR: OpenAI library not available ({e}). Run 'pip install openai'."

    # Build table snippet (safe / truncated)
    table_md = ""
    if "roomlist" in st.session_state and st.session_state["roomlist"] is not None:
        try:
            df = st.session_state["roomlist"]
            df_lim = df.iloc[:25, :10]
            table_md = df_lim.to_markdown(index=False)
            if len(df) > 25:
                table_md += "\n... (truncated)"
        except Exception:
            table_md = ""

    context_note = f"Context focus: {rephrase_with_data}." if rephrase_with_data and rephrase_with_data != "-" else ""

    system_msg = (
        "You are a professional technical writer. Produce exactly one cohesive paragraph from the provided material. "
        "Keep original language (German stays German). Integrate provided bullet points and any tabular data naturally. "
        "Include the heading at the top if the user content begins with a code/title pattern (e.g., 'A.2.4 KG 224 – Wärmeversorgung'). "
        "Do not output bullet symbols; do not invent facts."
    )

    # Few-shot example to steer formatting (German technical style)
    example_heading = "A.2.4\tKG 224 – Wärmeversorgung"
    example_input_bullets = (
        "- Grundlastabdeckung des Wärmebedarfs mittels der thermischen Nutzung des am Gebäudestandort anliegenden Grundwassers durch eine Brunnenwasseranlage in Verbindung mit einer Wärmepumpenanlage\n"
        "- Spitzenlastabdeckung des Wärmebedarfs mit einem Anschluss an das Fernwärmenetz\n"
        "- Fernwärme Übergabestation mit Auslegung 70-85/50 °C primär, 70/45 °C sekundär"
    )
    example_assistant_paragraph = (
        "A.2.4 KG 224 – Wärmeversorgung Die Wärmeversorgung des Neubaus erfolgt grundlastseitig über die thermische Nutzung des am Standort anliegenden Grundwassers mittels einer Brunnenwasseranlage in Verbindung mit einer Wärmepumpenanlage. Zur Abdeckung der Spitzenlast wird ergänzend ein Anschluss an das Fernwärmenetz vorgesehen. Die Übergabestation wird als indirekter Anschluss mit Rücklauftemperaturbegrenzung auf 50 °C primär ausgeführt; dabei sind für die Bemessung der Wärmeübertrager Auslegungstemperaturen von gleitend 70–85/50 °C auf der Primärseite sowie 70/45 °C auf der Sekundärseite zu berücksichtigen."
    )

    user_parts = [context_note, "Key points:", markdown_text.strip()]
    if table_md:
        user_parts.append("Table snippet (markdown):\n" + table_md)
    user_content = "\n".join([p for p in user_parts if p])

    try:
        client = OpenAI(api_key=api_key)
        completion = client.chat.completions.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            messages=[
                {"role": "system", "content": system_msg},
                {"role": "user", "content": f"Beispiel (Heading + Bulletpunkte):\n{example_heading}\n{example_input_bullets}"},
                {"role": "assistant", "content": example_assistant_paragraph},
                {"role": "user", "content": user_content},
            ],
            temperature=0.3,
            max_tokens=400,
        )
        try:
            content = completion.choices[0].message.content if completion and completion.choices else ""
        except Exception:
            content = ""
        if content:
            return content.strip()
        return "ERROR: Empty completion response"
    except Exception as e:  # broad catch to surface meaningful info to user
        return f"ERROR: {e}"  # You may add logging here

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

st.title("Berichtsgenerator")
st.caption("Fügen Sie Abschnitte einzeln hinzu. Nutzen Sie die zuvor erzeugten Daten.")

col_left, col_right = st.columns([6,4])

def reset_to_title_stage():
    st.session_state.stage = "Titel"
    st.session_state.current_section = None
    st.rerun()

def submit_title(section_dict):
    st.session_state.current_section = section_dict
    st.session_state.stage = "Paragraph"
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
    st.subheader("Paragraph hinzufügen")
    if st.session_state.stage == "title":
        # derive remaining from all_sections minus used_ids
        remaining = [s for s in st.session_state.all_sections if s["id"] not in st.session_state.used_ids]
        if not remaining:
            st.success("Alle Template-Kapitel wurden hinzugefügt.")
        else:
            # Provide selectbox to pick next section
            def indent_label(sec):
                return f"{'  ' * sec['depth']}{sec['code']} {sec['title']}"
            options = [indent_label(s) for s in remaining]
            selected = st.selectbox("Vorlagenabschnitt auswählen", options, index=0)
            selected_section = next(s for s in remaining if indent_label(s) == selected)
            # Prepopulate only the raw template title to avoid duplicate code in final heading
            custom_title = st.text_input("Titel", value=selected_section['title'])
            if st.button("Stichpunkte hinzufügen", icon=":material/note_add:"):
                # build editable selected with user custom title
                selected_section = {"id": selected_section["id"], "order": selected_section.get("order"), "code": selected_section["code"], "title": custom_title, "depth": selected_section["depth"]}
                begin_pending_chain(selected_section)
    elif st.session_state.stage == "paragraph":
        sec = st.session_state.current_section
        if sec is None:
            st.warning("Kein Abschnitt gewählt. Zur Auswahl zurück.")
            reset_to_title_stage()
        else:
            heading_level = min(sec['depth'] + 2, 6)
            hashes = "#" * heading_level
            clean_title = sec['title'].lstrip()
            st.markdown(f"{hashes} {sec['code']} {clean_title}")
            st.write("Geben Sie Stichpunkte ein (Markdown unterstützt). Für Aufzählungen beginnen Sie Zeilen mit '- ' oder '* '.")
            points = st.text_area("Stichpunkte", height=200, placeholder="- Erster Punkt\n- Zweiter Punkt\n**Fett** Hervorhebungen, Links, etc.")
            col_left, col_right = st.columns([1,1])
            with col_left:
                save_clicked = st.button("Speichern", key=f"save_continue_{sec['id']}", icon=":material/save:")
                back_clicked = st.button("Zurück", key="btn_back_section")
            with col_right:
                rephrase_with_data = st.selectbox("Ausformulieren mit", ["-", "Kostenschätzung", "Heizungsabschätzung", "HLK-Schätzung", "Raumdaten", "Kühllastschätzung"], key=f"select_model_pending_{sec['id']}")
                rephrase_clicked = st.button("Ausformulieren", key=f"rephrase_pending_{sec['id']}", icon=":material/auto_fix_high:")
            if save_clicked:
                if points.strip():
                    submit_paragraph(points)
                else:
                    st.warning("Bitte geben Sie Inhalte ein, bevor Sie hinzufügen.")
            if rephrase_clicked:
                if points.strip():
                    rephrased = rephrase_with_ollama(f"{hashes} {sec['code']} {clean_title}\n\n{points}", rephrase_with_data)
                    if rephrased.startswith("ERROR:"):
                        st.error(rephrased)
                    else:
                        submit_paragraph(rephrased)
                        st.success("Ausformulierung abgeschlossen. Abschnitt hinzugefügt.")
                        st.rerun()
                else:
                    st.warning("Bitte geben Sie Inhalte ein, um auszuformulieren.")
            if back_clicked:
                reset_to_title_stage()
    elif st.session_state.stage == "pending_edit":
        chain = st.session_state.pending_sections
        idx = st.session_state.pending_index
        if idx < len(chain):
            sec = chain[idx]
            heading_level = min(sec['depth'] + 2, 6)
            hashes = "#" * heading_level
            st.markdown(f"{hashes} {sec['code']} {sec['title']}")
            st.caption(f"Bearbeite {'übergeordneten' if idx < len(chain)-1 else 'gewählten'} Abschnitt {idx+1}/{len(chain)}")
            # Title edit
            new_title = st.text_input("Titel", value=sec['title'], key=f"pending_title_{sec['id']}")
            sec['title'] = new_title
            points = st.text_area("Stichpunkte (optional)", height=150, key=f"pending_points_{sec['id']}")
            col_a, col_b = st.columns([1,1])
            with col_a:
                save_clicked = st.button("Speichern", key=f"save_continue_{sec['id']}", icon=":material/save:")
                skip_clicked = st.button("Überspringen", key="btn_back_section", icon=":material/skip_next:")
            with col_b:
                rephrase_with_data = st.selectbox("Ausformulieren mit", ["-", "Kostenschätzung", "Heizungsabschätzung", "HLK-Schätzung", "Raumdaten", "Kühllastschätzung"], key=f"select_model_pending_{sec['id']}")
                rephrase_clicked = st.button("Ausformulieren", key=f"rephrase_pending_{sec['id']}", icon=":material/auto_fix_high:")
            if save_clicked:
                finalize_current_pending(points)
            if rephrase_clicked:
                if points.strip():
                    rephrased = rephrase_with_ollama(f"{hashes} {sec['code']} {new_title}\n\n{points}", rephrase_with_data)
                    if rephrased.startswith("ERROR:"):
                        st.error(rephrased)
                    else:
                        finalize_current_pending(rephrased)
                        st.success("Ausformulierung abgeschlossen. Abschnitt gespeichert.")
                else:
                    st.warning("Bitte geben Sie Inhalte ein, um auszuformulieren.")
            if skip_clicked:
                finalize_current_pending("")
        else:
            st.success("Alle ausstehenden Abschnitte verarbeitet.")

with col_right:
    st.subheader("Aktuelle Berichtsvorschau")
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
        st.info("Noch keine Abschnitte. Fügen Sie links einen hinzu.")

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
        label="📄 DOCX-Bericht erstellen & herunterladen",
        data=docx_bytes.getvalue(),
        file_name="report.docx",
        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        use_container_width=True,
        type="primary"
    )
else:
    st.button("📄 DOCX-Bericht erstellen & herunterladen", disabled=True, use_container_width=True)
    if Document is None:
        st.info("python-docx nicht installiert; installieren und neu starten, um DOCX-Export zu aktivieren.")
    elif not st.session_state.report_entries:
        st.info("Fügen Sie Abschnitte hinzu, um den DOCX-Export zu aktivieren.")

# Navigation
    generateBackButton()
# Progressbar
with my_bar:
    display_progressbar()