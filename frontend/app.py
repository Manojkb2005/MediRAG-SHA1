
import sys
from pathlib import Path

# Add the project root to Python's import path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st

from frontend.services.api_client import APIClient, APIError


st.set_page_config(
    page_title="MediRAG",
    page_icon=":hospital:",
    layout="wide",
)

st.markdown(
    """
    <style>
    .main .block-container { max-width: 1200px; }
    [data-testid="stMetric"] { border: 1px solid #e5e7eb; border-radius: 10px; padding: 12px; }
    </style>
    """,
    unsafe_allow_html=True,
)


def api() -> APIClient:
    return APIClient(token=st.session_state.get("token"))


def safe_call(callback, *args, **kwargs):
    try:
        return callback(*args, **kwargs)
    except APIError as exc:
        st.error(str(exc))
        return None


def login_page() -> None:
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.title("MediRAG")
        st.caption("Role-aware synthetic healthcare record retrieval")
        with st.form("login"):
            email = st.text_input("Email")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Sign in", use_container_width=True)
        if submitted:
            try:
                result = api().login(email, password)
                st.session_state.token = result["access_token"]
                me = APIClient(token=result["access_token"]).me()
                st.session_state.user = me
                st.rerun()
            except APIError as exc:
                st.error(str(exc))


def dashboard_page(client: APIClient, user: dict) -> None:
    st.title("Dashboard")
    st.caption("Authorized information overview")
    col1, col2, col3 = st.columns(3)
    patients = safe_call(client.patients)
    with col1:
        st.metric("Authorized patients", len(patients or []))
    with col2:
        history = safe_call(client.summary_history)
        st.metric("Summary history", len(history or []))
    with col3:
        st.metric("Signed-in role", user["role"])

    st.subheader("Welcome")
    st.write(f"Signed in as **{user['full_name']}**.")
    st.info("This educational application uses synthetic data only. It is not a clinical decision-support system.")


def patient_page(client: APIClient) -> None:
    st.title("Patients")
    patients = safe_call(client.patients) or []
    if not patients:
        st.info("No authorized patients are available.")
        return
    labels = {f"{item['patient_reference']} - {item['full_name']}": item for item in patients}
    label = st.selectbox("Patient", list(labels))
    patient = labels[label]

    col1, col2 = st.columns([1, 2])
    with col1:
        st.subheader("Patient details")
        st.write(patient)
    with col2:
        st.subheader("Medical record history")
        records = safe_call(client.records, patient["id"]) or []
        if not records:
            st.info("No authorized records.")
        for record in records:
            with st.expander(f"{record['record_date']} - {record['title']}"):
                st.caption(record["category"])
                st.write(record["content"])


def document_page(client: APIClient) -> None:
    st.title("Documents")
    patients = safe_call(client.patients) or []
    if not patients:
        st.info("No authorized patients are available.")
        return
    labels = {f"{item['patient_reference']} - {item['full_name']}": item for item in patients}
    label = st.selectbox("Patient", list(labels), key="document_patient")
    patient = labels[label]

    role = st.session_state.user["role"]
    if role in {"DOCTOR", "NURSE"}:
        uploaded = st.file_uploader(
            "Upload a PDF, DOCX, or TXT document",
            type=["pdf", "docx", "txt"],
        )
        if uploaded and st.button("Process upload"):
            try:
                result = client.upload_document(patient["id"], uploaded.name, uploaded.getvalue())
                st.success(f"Upload status: {result['processing_status']}")
                if result["processing_error"]:
                    st.warning(result["processing_error"])
            except APIError as exc:
                st.error(str(exc))

    documents = safe_call(client.documents, patient["id"]) or []
    if not documents:
        st.info("No authorized documents.")
        return
    for document in documents:
        with st.expander(document["filename"]):
            st.write(f"Status: **{document['processing_status']}**")
            st.caption(f"Checksum: {document['checksum']}")
            if document["processing_error"]:
                st.warning(document["processing_error"])
            if st.button("Open original", key=f"download_{document['id']}"):
                try:
                    content = client.download_document(document["id"])
                    st.download_button(
                        "Download authorized original",
                        data=content,
                        file_name=document["filename"],
                        key=f"download_file_{document['id']}",
                    )
                except APIError as exc:
                    st.error(str(exc))


def search_page(client: APIClient) -> None:
    st.title("AI Search")
    patients = safe_call(client.patients) or []
    if not patients:
        st.info("No authorized patients are available.")
        return
    labels = {f"{item['patient_reference']} - {item['full_name']}": item for item in patients}
    patient_label = st.selectbox("Patient", list(labels), key="search_patient")
    patient_reference = labels[patient_label]["patient_reference"]
    category = st.selectbox(
        "Record category",
        ["", "MEDICAL_HISTORY", "LAB_REPORT", "PRESCRIPTION", "DISCHARGE_SUMMARY",
         "VITALS", "ALLERGY", "IMAGING_REPORT", "INSURANCE", "BILLING", "OTHER"],
    )
    query = st.text_area("Natural-language query", height=100)
    if st.button("Search", use_container_width=True) and query.strip():
        try:
            result = client.rag_query(query, patient_reference, category or None)
        except APIError as exc:
            st.error(str(exc))
            return
        st.warning(result["warning"])
        st.info(result["answer"])
        st.subheader("Retrieved sources")
        for index, source in enumerate(result["sources"], start=1):
            with st.expander(f"{index}. {source['title']} - {source['category']}"):
                st.caption(
                    f"{source['record_date']}"
                    + (f" | Page {source['page']}" if source.get("page") is not None else "")
                    + (f" | Section {source['section']}" if source.get("section") is not None else "")
                )
                st.write(source["excerpt"])
                st.metric("Relevance", source["score"])
                if source["source_type"] == "DOCUMENT_CHUNK" and source.get("document_id"):
                    try:
                        content = client.download_document(source["document_id"])
                        st.download_button(
                            "Open authorized original",
                            data=content,
                            file_name=source["title"],
                            key=f"source_download_{source['source_id']}",
                        )
                    except APIError as exc:
                        st.error(str(exc))


def summary_page(client: APIClient) -> None:
    st.title("AI Summary")
    patients = safe_call(client.patients) or []
    if not patients:
        st.info("No authorized patients are available.")
        return
    labels = {f"{item['patient_reference']} - {item['full_name']}": item for item in patients}
    patient_label = st.selectbox("Patient", list(labels), key="summary_patient")
    patient_reference = labels[patient_label]["patient_reference"]
    role = st.session_state.user["role"]
    options = {
        "ADMIN": [],
        "DOCTOR": ["GENERAL", "DOCTOR"],
        "NURSE": ["GENERAL", "NURSE"],
        "PHARMACIST": ["GENERAL", "PHARMACIST"],
        "INSURANCE_PROVIDER": ["INSURANCE"],
    }[role]
    if not options:
        st.warning("Administrators do not have automatic clinical summary access.")
        return
    summary_type = st.selectbox("Summary type", options)
    category = st.selectbox(
        "Optional record category",
        ["", "MEDICAL_HISTORY", "LAB_REPORT", "PRESCRIPTION", "DISCHARGE_SUMMARY",
         "VITALS", "ALLERGY", "IMAGING_REPORT", "INSURANCE", "BILLING", "OTHER"],
        key="summary_category",
    )
    if st.button("Generate summary", use_container_width=True):
        try:
            result = client.generate_summary(
                patient_reference,
                summary_type,
                category or None,
            )
        except APIError as exc:
            st.error(str(exc))
            return
        st.warning(result["warning"])
        st.subheader("AI-generated content")
        st.write(result["generated_summary"])
        st.caption(f"Model/provider: {result['model_name']} ({result['provider_status']})")
        st.subheader("Source references")
        for source in result["sources"]:
            with st.expander(f"{source['title']} - {source['category']}"):
                st.caption(
                    f"{source['record_date']}"
                    + (f" | Page {source['page']}" if source.get("page") is not None else "")
                    + (f" | Section {source['section']}" if source.get("section") is not None else "")
                )
                st.write(source["excerpt"])


def audit_page(client: APIClient) -> None:
    st.title("Audit log")
    if st.session_state.user["role"] != "ADMIN":
        st.error("Administrator access required.")
        return
    logs = safe_call(client.audit_logs) or []
    if not logs:
        st.info("No audit entries.")
        return
    st.dataframe(logs, use_container_width=True, hide_index=True)


def main() -> None:
    if "token" not in st.session_state:
        login_page()
        return

    client = api()
    if "user" not in st.session_state:
        try:
            st.session_state.user = client.me()
        except APIError:
            st.session_state.pop("token", None)
            login_page()
            return

    st.sidebar.title("MediRAG")
    st.sidebar.write(st.session_state.user["full_name"])
    st.sidebar.caption(st.session_state.user["role"])
    if st.sidebar.button("Sign out"):
        st.session_state.clear()
        st.rerun()

    section = st.sidebar.radio(
        "Workspace",
        ["Dashboard", "Patients", "Documents", "AI Search", "AI Summary", "Audit log"],
    )
    if section == "Dashboard":
        dashboard_page(client, st.session_state.user)
    elif section == "Patients":
        patient_page(client)
    elif section == "Documents":
        document_page(client)
    elif section == "AI Search":
        search_page(client)
    elif section == "AI Summary":
        summary_page(client)
    else:
        audit_page(client)


if __name__ == "__main__":
    main()
