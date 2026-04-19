import requests
import streamlit as st

st.set_page_config(page_title="Financial RAG", layout="wide")
st.title("Automated Financial Document Search & Synthesis")

base_url = st.text_input("API Base URL", value="http://127.0.0.1:8000")

st.subheader("1) Upload and ingest documents")
uploaded_files = st.file_uploader(
    "Upload 10-K / 10-Q / transcript PDFs",
    type=["pdf", "txt"],
    accept_multiple_files=True,
)

if st.button("Ingest uploaded files"):
    if not uploaded_files:
        st.warning("Please upload at least one PDF or TXT file.")
    else:
        files = [("files", (f.name, f.getvalue(), f.type or "application/octet-stream")) for f in uploaded_files]
        try:
            response = requests.post(f"{base_url}/ingest", files=files, timeout=300)
            if response.headers.get("content-type", "").startswith("application/json"):
                data = response.json()
                if response.ok:
                    st.success(f"Ingested {data['files_processed']} file(s), created {data['chunks_created']} chunk(s).")
                    st.json(data)
                else:
                    st.error(data.get("detail", "Ingest failed."))
            else:
                st.error(f"Ingest failed with non-JSON response. Status code: {response.status_code}")
                st.code(response.text[:1000])
        except Exception as e:
            st.error(f"Ingest request failed: {e}")

st.subheader("2) Ask a question")
question = st.text_area(
    "Example: Summarize the company’s credit risk disclosures and cite the source sections.",
    value="Summarize this document",
    height=100,
)
top_k = st.slider("Top K retrieved chunks", min_value=1, max_value=10, value=4)

if st.button("Ask"):
    try:
        response = requests.post(
            f"{base_url}/ask",
            json={"question": question, "top_k": top_k},
            timeout=300,
        )

        if response.headers.get("content-type", "").startswith("application/json"):
            data = response.json()
            if response.ok:
                st.markdown("### Answer")
                st.write(data.get("answer", ""))
                st.caption(f"Method used: {data.get('method', 'unknown')}")
                st.markdown("### Citations")
                for i, item in enumerate(data.get("citations", []), start=1):
                    st.markdown(f"**{i}. File:** {item.get('source_file')}  ")
                    st.markdown(f"**Pages:** {item.get('page_numbers')}  ")
                    st.markdown(f"**Chunk ID:** `{item.get('chunk_id')}`  ")
                    preview = item.get("preview")
                    if preview:
                        st.code(preview)
            else:
                st.error(data.get("detail", "Ask failed."))
        else:
            st.error(f"Ask failed with non-JSON response. Status code: {response.status_code}")
            st.code(response.text[:1000])
    except Exception as e:
        st.error(f"Ask request failed: {e}")
